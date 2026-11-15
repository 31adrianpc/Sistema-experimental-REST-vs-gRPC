"""Parámetros de una corrida, lista de la sesión y registro en corridas.csv (tareas 4.1.12 y
4.2.1).

Lo usan measurement/harness.py y measurement/session.py. No ejecuta nada: valida, calcula y
escribe. Las decisiones están en docs/decisiones-pendientes.md, en la entrada del registro de
ejecución.

Cada serie tiene su propio registro, runs/<serie>/corridas.csv, de modo que el de la campaña solo
contiene sus corridas (tarea 4.2.1). Tiene una fila por intento de corrida, con exactamente los
campos de la sección H.5.3 del anexo H, en su orden. Ningún intento desaparece del registro: una
corrida interrumpida o abortada se escribe igual, como no válida, con los campos que no se llegaron
a obtener en un valor definido y nunca vacíos.

Usa solo la biblioteca estándar de Python.
"""

import csv
import os
import re
from dataclasses import dataclass
from pathlib import Path

# Sistema medido (anexo D y deploy/), en el orden en que se escriben los límites.
SERVICES = ("orchestrator-service", "catalog-service", "inventory-service", "pricing-service")
VERSIONS = ("rest", "grpc")

# Nombre del registro de una serie, en runs/<serie>/. Hasta la tarea 4.2.1 había un solo registro
# para todas las series, con el mismo nombre, directamente en runs/.
REGISTRY_NAME = "corridas.csv"

# Campos de corridas.csv (anexo H, H.5.3), en este orden.
CORRIDAS_HEADER = (
    "id_corrida", "version", "concurrencia", "payload", "replica", "posicion",
    "t_inicio_us", "t_inicio_medicion_us", "t_fin_medicion_us", "t_fin_us",
    "revision", "suma_domain", "imagen", "kernel", "limite_cpu", "limite_memoria",
    "solicitudes_enviadas", "valida", "causa_invalidez")
INTEGER_FIELDS = ("concurrencia", "replica", "posicion", "t_inicio_us", "t_inicio_medicion_us",
                  "t_fin_medicion_us", "t_fin_us", "solicitudes_enviadas")

# Cabecera de la lista de corridas que recibe la sesión. «captura» se añadió en la tarea 4.2.1,
# sin valor por defecto: una lista con la cabecera anterior se rechaza entera.
RUN_LIST_HEADER = ("version", "concurrencia", "payload", "replica", "posicion",
                   "calentamiento_s", "medicion_s", "cierre_s", "captura")

# Niveles de payload (tarea 5.2.2, entrada 3 de docs/decisiones-pendientes.md). La etiqueta de la
# columna payload pasa a los workers en la variable SCATTERGATHER_PAYLOAD, y su Δ lo decide solo
# PayloadSizePolicy, en domain: aquí no hay tabla de Δ. Se validan aquí para rechazar una lista
# entera antes de configurar el equipo; quien decide al fin es el arranque de catalog e inventory,
# que no arrancan con otra etiqueta, y el registro de ejecución, que comprueba la que declaran.
PAYLOAD_LEVELS = ("pequeno", "mediano", "grande")

# Líneas de metadatos de una lista de corridas: antes de la cabecera, cada una con «# clave: valor»
# (tarea 5.3.1). Las escriben measurement/make_run_list.py —la semilla, entre otras— y
# measurement/remaining_runs.py —la lista de origen—. La sesión las ignora al ejecutar y las
# copia a los metadatos de cada corrida.
LIST_COMMENT = "#"
LIST_METADATA = re.compile(r"#\s*([^:]+?)\s*:\s*(.*?)\s*")

# Modo de captura de una corrida (tarea 4.2.1): «si», con el lector de cgroups y Prometheus;
# «no», sin ellos, para medir la sobrecarga de la captura (anexo H, H.5.1).
CAPTURE_MODES = ("si", "no")

# Valor de un campo de texto que no se llegó a obtener en una corrida interrumpida o abortada.
NOT_OBTAINED = "no-obtenido"

# La serie y el payload forman parte del id de corrida, que forma parte de nombres de archivo y
# de contenedor: solo minúsculas y dígitos.
LABEL_PATTERN = re.compile(r"[a-z0-9]+")
POSITIVE = re.compile(r"[1-9][0-9]*")
NON_NEGATIVE = re.compile(r"0|[1-9][0-9]*")

US_PER_S = 1_000_000


@dataclass(frozen=True)
class RunParams:
    """Parámetros de una corrida, tal como los recibe el arnés. Ninguno tiene valor por defecto.

    payload es la etiqueta del nivel de payload, una de PAYLOAD_LEVELS: el registro de ejecución
    la pasa a los workers y comprueba la que declaran al arrancar (tarea 5.3.1). capture es «si»
    o «no»: si la
    corrida levanta el lector de cgroups y Prometheus. No forma parte del id; la posición ya lo
    hace único.
    """
    series: str
    version: str
    concurrency: int
    payload: str
    replica: int
    position: int
    warmup_s: int
    measurement_s: int
    cooldown_s: int
    capture: str

    def __post_init__(self):
        errors = []
        if not LABEL_PATTERN.fullmatch(self.series):
            errors.append(f"serie no válida (solo minúsculas y dígitos): {self.series!r}")
        if self.version not in VERSIONS:
            errors.append(f"versión no válida: {self.version!r}")
        if self.payload not in PAYLOAD_LEVELS:
            errors.append(f"payload no válido ({', '.join(PAYLOAD_LEVELS)}): {self.payload!r}")
        if self.capture not in CAPTURE_MODES:
            errors.append(f"captura no válida (si o no): {self.capture!r}")
        for name in ("concurrency", "replica", "position", "measurement_s"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                errors.append(f"{name} debe ser un entero positivo: {value!r}")
        for name in ("warmup_s", "cooldown_s"):
            value = getattr(self, name)
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                errors.append(f"{name} debe ser un entero no negativo: {value!r}")
        if errors:
            raise ValueError("; ".join(errors))

    @property
    def run_id(self):
        """<serie>-p<posición, 4 cifras>-<versión>-c<concurrencia>-<payload>-r<réplica>.

        La posición hace único el id dentro de una serie aunque la réplica se repita: una
        corrida inválida se repite en otra posición. La serie separa la prueba preliminar de la
        campaña, que vuelven a numerar las posiciones.
        """
        return (f"{self.series}-p{self.position:04d}-{self.version}-c{self.concurrency}-"
                f"{self.payload}-r{self.replica}")

    @property
    def duration_s(self):
        """Duración de la carga de k6: calentamiento, medición y cierre."""
        return self.warmup_s + self.measurement_s + self.cooldown_s

    def as_metadata(self):
        return {
            "serie": self.series, "version": self.version, "concurrencia": self.concurrency,
            "payload": self.payload, "replica": self.replica, "posicion": self.position,
            "calentamiento_s": self.warmup_s, "medicion_s": self.measurement_s,
            "cierre_s": self.cooldown_s, "captura": self.capture,
        }


def split_list_metadata(text):
    """Separa las líneas de metadatos iniciales de una lista: (metadatos, número de líneas, resto).

    Las líneas de metadatos son las que empiezan por «#» antes de la cabecera, con la forma
    «# clave: valor». Una línea que empieza por «#» sin esa forma, o una clave repetida, es un
    error: lanza ValueError.
    """
    lines = text.splitlines(keepends=True)
    metadata = {}
    count = 0
    for line in lines:
        if not line.startswith(LIST_COMMENT):
            break
        count += 1
        match = LIST_METADATA.fullmatch(line.rstrip("\r\n"))
        if match is None:
            raise ValueError(f"línea {count}: los metadatos tienen la forma «# clave: valor»")
        key, value = match.groups()
        if key in metadata:
            raise ValueError(f"línea {count}: clave de metadatos repetida: {key}")
        metadata[key] = value
    return metadata, count, "".join(lines[count:])


def list_metadata(path):
    """Metadatos de las líneas «# clave: valor» que preceden a la cabecera de una lista."""
    with open(path, newline="") as f:
        return split_list_metadata(f.read())[0]


def format_list_metadata(metadata):
    """Líneas de metadatos de una lista, en el orden del diccionario."""
    lines = []
    for key, value in metadata.items():
        key, value = str(key), str(value)
        if not key or ":" in key or "\n" in key or "\n" in value or key != key.strip():
            raise ValueError(f"metadato no representable: {key!r}: {value!r}")
        lines.append(f"{LIST_COMMENT} {key}: {value}\n")
    return "".join(lines)


def parse_run_list(path, series):
    """Corridas de la lista de una sesión, en el orden del archivo.

    CSV con la cabecera RUN_LIST_HEADER y una corrida por fila, todos los campos obligatorios,
    precedido opcionalmente de líneas de metadatos «# clave: valor», que no cuentan como corridas.
    Valida la lista entera antes de devolver nada, y reúne todos los errores con su línea, contada
    en el archivo.
    """
    errors = []
    runs = []
    with open(path, newline="") as f:
        try:
            _, skipped, body = split_list_metadata(f.read())
        except ValueError as e:
            raise ValueError(f"{path}: {e}") from None
        reader = csv.reader(body.splitlines(keepends=True))
        header = next(reader, None)
        if header is None or tuple(header) != RUN_LIST_HEADER:
            hint = ("; le falta la columna captura, que no tiene valor por defecto"
                    if header is not None and tuple(header) == RUN_LIST_HEADER[:-1] else "")
            raise ValueError(f"{path}: la cabecera debe ser {','.join(RUN_LIST_HEADER)}; es "
                             f"{header}{hint}")
        for row in reader:
            line = reader.line_num + skipped
            if not row or all(not cell.strip() for cell in row):
                errors.append(f"línea {line}: vacía")
                continue
            if len(row) != len(RUN_LIST_HEADER):
                errors.append(f"línea {line}: {len(row)} campos, se esperaban "
                              f"{len(RUN_LIST_HEADER)}")
                continue
            values = dict(zip(RUN_LIST_HEADER, row))
            bad = [name for name in ("concurrencia", "replica", "posicion", "medicion_s")
                   if not POSITIVE.fullmatch(values[name])]
            bad += [name for name in ("calentamiento_s", "cierre_s")
                    if not NON_NEGATIVE.fullmatch(values[name])]
            if bad:
                errors.append(f"línea {line}: no son enteros válidos: {', '.join(bad)}")
                continue
            try:
                runs.append((line, RunParams(
                    series=series, version=values["version"],
                    concurrency=int(values["concurrencia"]), payload=values["payload"],
                    replica=int(values["replica"]), position=int(values["posicion"]),
                    warmup_s=int(values["calentamiento_s"]),
                    measurement_s=int(values["medicion_s"]), cooldown_s=int(values["cierre_s"]),
                    capture=values["captura"])))
            except ValueError as e:
                errors.append(f"línea {line}: {e}")
    if not runs and not errors:
        errors.append("la lista no tiene ninguna corrida")
    seen_positions = {}
    seen_ids = {}
    for line, params in runs:
        if params.position in seen_positions:
            errors.append(f"línea {line}: posición {params.position} repetida (línea "
                          f"{seen_positions[params.position]})")
        seen_positions.setdefault(params.position, line)
        if params.run_id in seen_ids:
            errors.append(f"línea {line}: id {params.run_id} repetido")
        seen_ids.setdefault(params.run_id, line)
    if errors:
        raise ValueError(f"{path}: " + "; ".join(errors))
    return [params for _, params in runs]


def measurement_marks(t_start_us, t_end_us, load_start_us, warmup_s, measurement_s):
    """Marcas de la fase de medición (anexo H, H.5.2), recortadas a la ventana de la corrida.

    El inicio de la carga, L0, es el instante de inicio de la primera solicitud que registra k6.
    La medición empieza en L0 + calentamiento y dura lo que diga medición. Las dos marcas se
    recortan a [t_inicio_us, t_fin_us], de modo que en todas las filas se cumple
    t_inicio ≤ inicio de la medición ≤ fin de la medición ≤ t_fin, también en una corrida
    interrumpida antes de terminar la medición. Sin L0 —ninguna solicitud registrada— la fase de
    medición es vacía y se sitúa al final de la ventana: las dos marcas valen t_fin_us.
    """
    if load_start_us is None:
        return t_end_us, t_end_us
    start = min(max(load_start_us + warmup_s * US_PER_S, t_start_us), t_end_us)
    end = min(start + measurement_s * US_PER_S, t_end_us)
    return start, end


def make_row(params, *, t_start_us, t_measure_start_us, t_measure_end_us, t_end_us, revision,
             domain_sum, image, kernel, cpu_limits, memory_limits, requests_sent, valid,
             causes):
    """Fila de corridas.csv como diccionario de cadenas, ya comprobada con check_row."""
    row = {
        "id_corrida": params.run_id,
        "version": params.version,
        "concurrencia": str(params.concurrency),
        "payload": params.payload,
        "replica": str(params.replica),
        "posicion": str(params.position),
        "t_inicio_us": str(t_start_us),
        "t_inicio_medicion_us": str(t_measure_start_us),
        "t_fin_medicion_us": str(t_measure_end_us),
        "t_fin_us": str(t_end_us),
        "revision": revision,
        "suma_domain": domain_sum,
        "imagen": image,
        "kernel": kernel,
        "limite_cpu": cpu_limits,
        "limite_memoria": memory_limits,
        "solicitudes_enviadas": str(requests_sent),
        "valida": "true" if valid else "false",
        "causa_invalidez": "" if valid else "; ".join(causes),
    }
    problems = check_row(row)
    if problems:
        raise ValueError(f"fila de {params.run_id} no válida: " + "; ".join(problems))
    return row


def check_row(row):
    """Problemas de una fila de corridas.csv; vacía si cumple el formato de H.5.3 y H.5.4.

    Sin campos vacíos salvo causa_invalidez en las válidas; enteros donde H.5.3 pide enteros;
    valida true o false; y el orden de las cuatro marcas de tiempo.
    """
    problems = []
    if tuple(row) != CORRIDAS_HEADER:
        problems.append("los campos no son los de H.5.3, en su orden")
        return problems
    for name, value in row.items():
        if name != "causa_invalidez" and value == "":
            problems.append(f"{name} vacío")
    for name in INTEGER_FIELDS:
        if not NON_NEGATIVE.fullmatch(row[name]):
            problems.append(f"{name} no es un entero no negativo: {row[name]!r}")
    if row["valida"] not in ("true", "false"):
        problems.append(f"valida no es true ni false: {row['valida']!r}")
    elif row["valida"] == "true" and row["causa_invalidez"] != "":
        problems.append("una corrida válida no lleva causa de invalidez")
    elif row["valida"] == "false" and row["causa_invalidez"] == "":
        problems.append("una corrida no válida lleva su causa")
    if not problems:
        marks = [int(row[name]) for name in ("t_inicio_us", "t_inicio_medicion_us",
                                             "t_fin_medicion_us", "t_fin_us")]
        if marks != sorted(marks):
            problems.append("las marcas no cumplen t_inicio ≤ inicio de la medición ≤ fin de la "
                            f"medición ≤ t_fin: {marks}")
    return problems


def series_registry(runs_dir, series):
    """Ruta del registro de la serie, runs/<serie>/corridas.csv, si la serie puede correr.

    Valida la serie antes de construir ninguna ruta con ella. Lanza ValueError si la serie no es
    válida; si existe el registro antiguo, runs/corridas.csv, común a todas las series; si
    runs/<serie>/ existe y no contiene corridas.csv, como runs/listas/; o si el registro de la
    serie no tiene la cabecera de H.5.3. No crea nada: runs/<serie>/ se crea al escribir la
    primera fila de la serie.
    """
    if not isinstance(series, str) or not LABEL_PATTERN.fullmatch(series):
        raise ValueError(f"serie no válida (solo minúsculas y dígitos): {series!r}")
    runs_dir = Path(runs_dir)
    legacy = runs_dir / REGISTRY_NAME
    if legacy.exists():
        raise ValueError(f"existe {runs_dir.name}/{REGISTRY_NAME}, el registro antiguo, común a "
                         f"todas las series: hay que migrarlo al registro de su serie, "
                         f"{runs_dir.name}/<serie>/{REGISTRY_NAME}, antes de correr")
    directory = runs_dir / series
    path = directory / REGISTRY_NAME
    if directory.exists() and not path.is_file():
        raise ValueError(f"{runs_dir.name}/{series}/ existe y no es el registro de una serie")
    check_registry(path)
    return path


def read_header(path):
    """Cabecera de corridas.csv, o None si no existe el archivo."""
    try:
        with open(path, newline="") as f:
            return next(csv.reader(f), None)
    except FileNotFoundError:
        return None


def check_registry(path):
    """Comprueba que corridas.csv no existe o tiene la cabecera de H.5.3. Lanza ValueError."""
    header = read_header(path)
    if header is not None and tuple(header) != CORRIDAS_HEADER:
        raise ValueError(f"{path} no tiene la cabecera de H.5.3: {header}")


def recorded_ids(path):
    """ids de corrida ya registrados en corridas.csv."""
    if read_header(path) is None:
        return set()
    with open(path, newline="") as f:
        return {row["id_corrida"] for row in csv.DictReader(f)}


def append_row(path, row):
    """Añade la fila al final de corridas.csv, creándolo con su cabecera si no existe.

    Crea también la carpeta de la serie si no existe: solo aquí, al escribir la primera fila, para
    que un fallo anterior no deje una carpeta vacía que bloquee la serie. Una sola escritura por
    fila, vaciada al disco antes de volver: el registro principal no debe perder un intento aunque
    el equipo se apague después.
    """
    check_registry(path)
    new = read_header(path) is None
    Path(path).parent.mkdir(exist_ok=True)
    with open(path, "a", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        if new:
            writer.writerow(CORRIDAS_HEADER)
        writer.writerow([row[name] for name in CORRIDAS_HEADER])
        f.flush()
        os.fsync(f.fileno())
