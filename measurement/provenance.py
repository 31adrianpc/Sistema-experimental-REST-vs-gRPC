"""Procedencia de las imágenes de una corrida (tarea 4.1.12).

Lo usan measurement/harness.py, measurement/session.py y measurement/build_images.py. El
registro de ejecución se niega a correr si el árbol de trabajo no está limpio o si las imágenes
no salieron de la revisión actual, y registra de las imágenes desplegadas la suma del jar de
domain y el digest de la imagen base de ejecución.

- Revisión. Cada imagen construida lleva la etiqueta pe.edu.pucp.scattergather.revision con el
  hash del commit del que salió. La pone deploy/compose.common.yml al construir, con el valor de
  SCATTERGATHER_REVISION que fija measurement/build_images.py, que se niega a construir si el árbol
  no está limpio. Sin ese programa la etiqueta vale sin-revision, y el registro se niega a correr.
- Imagen base. Sale de la atestación de procedencia (SLSA) que BuildKit adjunta a cada imagen: su
  lista de dependencias resueltas registra la imagen base con su digest. Es el único lugar de la
  imagen desplegada que guarda ese digest. Se lee con docker save, porque el almacén de containerd
  no es legible sin privilegios. Como corroboración, las capas de esa imagen base, presente en el
  equipo, deben ser las primeras de la imagen de servicio. Una imagen sin atestación es un fallo
  de procedencia.
- Suma de domain. SHA-256 de BOOT-INF/lib/domain-*.jar dentro de /app/app.jar, el método de
  docs/verificacion-4.1.10.md, §5.1.

docker save tarda unos 5 s por imagen. Lo leído se guarda por id de imagen, que es el digest de su
contenido y no puede quedar desfasado; en cada corrida se comprueba que los contenedores ejecutan
esos ids.

Usa solo la biblioteca estándar de Python.
"""

import hashlib
import io
import json
import subprocess
import tarfile
import urllib.parse
import zipfile
from dataclasses import dataclass

from run_record import SERVICES

REVISION_LABEL = "pe.edu.pucp.scattergather.revision"
PROJECTS = {"rest": "scattergather-rest", "grpc": "scattergather-grpc"}
READER_SERVICE = "cgroup-reader"
# Imagen base de ejecución de los ocho Dockerfile (entrada 22).
RUNTIME_BASE = "eclipse-temurin"
APP_JAR = "/app/app.jar"
DOMAIN_JAR_PREFIX = "BOOT-INF/lib/domain-"

ATTESTATION_TYPE = "attestation-manifest"
PROVENANCE_PREFIX = "https://slsa.dev/provenance/"
# Los blobs que interesan son índices, manifiestos y la atestación, de pocos KiB; las capas, de
# cientos de MiB, se saltan sin guardarlas.
SMALL_BLOB = 1 << 20


class ProvenanceError(Exception):
    """Las imágenes o el árbol no permiten demostrar que la corrida usa el sistema declarado."""


@dataclass(frozen=True)
class ImageProvenance:
    """Lo que el registro lee de una imagen de servicio."""
    image_id: str
    revision_label: str
    attestation_revision: str
    base_uri: str
    base_digest: str
    domain_jar: str
    domain_sum: str

    def as_metadata(self):
        return {"id": self.image_id, "etiqueta_revision": self.revision_label,
                "atestacion_revision": self.attestation_revision, "base": self.base_uri,
                "base_digest": self.base_digest, "jar_domain": self.domain_jar,
                "suma_domain": self.domain_sum}


def run(args, **kwargs):
    # Sesión propia: un Ctrl-C en la terminal no corta a medias una orden de docker o de git.
    return subprocess.run(args, capture_output=True, start_new_session=True, **kwargs)


def git_head(repo):
    return run(["git", "rev-parse", "HEAD"], cwd=repo, text=True, check=True).stdout.strip()


def git_changes(repo):
    """Cambios sin commitear, incluidos los archivos sin seguimiento: cualquiera podría entrar al
    contexto de construcción de una imagen. Los ignorados no cuentan."""
    out = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=repo, text=True,
              check=True).stdout
    return [line for line in out.splitlines() if line.strip()]


def image_name(version, service):
    """Nombre que Compose da a la imagen construida de un servicio: <proyecto>-<servicio>."""
    return f"{PROJECTS[version]}-{service}"


def inspect_image(ref):
    """docker image inspect de una imagen, o None si no existe."""
    result = run(["docker", "image", "inspect", ref], text=True)
    if result.returncode != 0:
        return None
    return json.loads(result.stdout)[0]


def parse_oci_archive(fileobj):
    """Atestación de procedencia de la salida de docker save, leída en flujo.

    Devuelve {"index": digest del índice de la imagen, "image_manifest": digest del manifiesto de
    la plataforma, "resolved_dependencies": [{uri, digest}], "vcs_revision": revisión o None}.
    Lanza ProvenanceError si no hay atestación de procedencia.
    """
    blobs = {}
    with tarfile.open(fileobj=fileobj, mode="r|") as archive:
        for member in archive:
            if member.isfile() and member.size <= SMALL_BLOB:
                blobs[member.name] = archive.extractfile(member).read()

    def blob(digest):
        algorithm, _, value = digest.partition(":")
        data = blobs.get(f"blobs/{algorithm}/{value}")
        if data is None:
            raise ProvenanceError(f"falta el blob {digest} en la salida de docker save")
        return json.loads(data)

    if "index.json" not in blobs:
        raise ProvenanceError("la salida de docker save no tiene index.json")
    top = json.loads(blobs["index.json"])
    if len(top.get("manifests", [])) != 1:
        raise ProvenanceError("se esperaba una sola imagen en la salida de docker save")
    index_digest = top["manifests"][0]["digest"]
    index = blob(index_digest)
    manifests = index.get("manifests", [])
    attestations = [m for m in manifests if m.get("annotations", {}).get(
        "vnd.docker.reference.type") == ATTESTATION_TYPE]
    images = [m for m in manifests if m not in attestations]
    if len(images) != 1:
        raise ProvenanceError(f"se esperaba un único manifiesto de imagen; hay {len(images)}")
    image_manifest = images[0]["digest"]
    provenance = None
    for attestation in attestations:
        if attestation["annotations"].get("vnd.docker.reference.digest") != image_manifest:
            continue
        for layer in blob(attestation["digest"]).get("layers", []):
            predicate = layer.get("annotations", {}).get("in-toto.io/predicate-type", "")
            if predicate.startswith(PROVENANCE_PREFIX):
                provenance = blob(layer["digest"])
    if provenance is None:
        raise ProvenanceError("la imagen no trae atestación de procedencia")

    predicate = provenance.get("predicate", {})
    if "buildDefinition" in predicate:
        # SLSA v1, la que produce BuildKit por defecto.
        dependencies = predicate["buildDefinition"].get("resolvedDependencies", [])
        vcs = (predicate.get("runDetails", {}).get("metadata", {})
               .get("buildkit_metadata", {}).get("vcs", {}))
    else:
        # SLSA v0.2.
        dependencies = predicate.get("materials", [])
        vcs = predicate.get("metadata", {}).get("https://mobyproject.org/buildkit@v1#metadata",
                                                {}).get("vcs", {})
    resolved = [{"uri": d.get("uri", ""),
                 "digest": "sha256:" + d.get("digest", {}).get("sha256", "")}
                for d in dependencies]
    return {"index": index_digest, "image_manifest": image_manifest,
            "resolved_dependencies": resolved, "vcs_revision": vcs.get("revision")}


def runtime_base(dependencies):
    """La dependencia resuelta que es la imagen base de ejecución: (uri, digest)."""
    found = []
    for dependency in dependencies:
        parsed = urllib.parse.urlparse(dependency["uri"])
        name = parsed.path.removeprefix("docker/").partition("@")[0]
        if parsed.scheme == "pkg" and name in (RUNTIME_BASE, f"library/{RUNTIME_BASE}"):
            found.append((dependency["uri"], dependency["digest"]))
    if len(found) != 1:
        raise ProvenanceError(f"se esperaba una dependencia {RUNTIME_BASE} en la atestación; "
                              f"hay {len(found)}")
    return found[0]


def read_attestation(ref):
    """Atestación de procedencia de una imagen local, con docker save."""
    process = subprocess.Popen(["docker", "save", ref], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)
    try:
        info = parse_oci_archive(process.stdout)
    finally:
        process.stdout.close()
        stderr = process.stderr.read().decode("utf-8", "replace")
        code = process.wait()
    if code != 0:
        raise ProvenanceError(f"docker save {ref} falló: {stderr.strip()}")
    return info


def domain_sum_from_app_tar(tar_bytes):
    """(nombre, SHA-256) del jar de domain dentro de app.jar, a partir de la salida de docker cp."""
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as archive:
        member = archive.extractfile("app.jar")
        if member is None:
            raise ProvenanceError("docker cp no devolvió app.jar")
        jar = member.read()
    with zipfile.ZipFile(io.BytesIO(jar)) as app:
        names = [n for n in app.namelist()
                 if n.startswith(DOMAIN_JAR_PREFIX) and n.endswith(".jar")]
        if len(names) != 1:
            raise ProvenanceError(f"se esperaba un jar de domain en app.jar; hay {len(names)}")
        return names[0], hashlib.sha256(app.read(names[0])).hexdigest()


def domain_sum(image_id):
    """Suma del jar de domain de una imagen: docker create, docker cp y docker rm."""
    created = run(["docker", "create", image_id], text=True)
    if created.returncode != 0:
        raise ProvenanceError(f"docker create {image_id} falló: {created.stderr.strip()}")
    container = created.stdout.strip()
    try:
        copied = run(["docker", "cp", f"{container}:{APP_JAR}", "-"])
        if copied.returncode != 0:
            raise ProvenanceError(f"docker cp de {APP_JAR} falló: "
                                  f"{copied.stderr.decode('utf-8', 'replace').strip()}")
        return domain_sum_from_app_tar(copied.stdout)
    finally:
        run(["docker", "rm", container])


class ProvenanceCache:
    """Lo leído de cada imagen de servicio, por id de imagen."""

    def __init__(self):
        self._images = {}

    def service_image(self, image_id, label):
        if image_id not in self._images:
            attestation = read_attestation(image_id)
            if attestation["index"] != image_id:
                raise ProvenanceError(f"docker save devolvió el índice {attestation['index']}, no "
                                      f"{image_id}")
            base_uri, base_digest = runtime_base(attestation["resolved_dependencies"])
            jar, checksum = domain_sum(image_id)
            self._images[image_id] = ImageProvenance(
                image_id=image_id, revision_label=label,
                attestation_revision=attestation["vcs_revision"], base_uri=base_uri,
                base_digest=base_digest, domain_jar=jar, domain_sum=checksum)
        return self._images[image_id]


def check_version(version, head, cache):
    """Comprueba las imágenes de una versión y devuelve lo que el registro anota de ellas.

    Lanza ProvenanceError si falta una imagen, si una etiqueta o la revisión de una atestación no
    es la de HEAD, si una imagen de servicio no trae atestación, si sus capas no empiezan por las
    de la imagen base, o si las cuatro no tienen la misma base y la misma suma de domain.
    """
    services = {}
    for service in SERVICES + (READER_SERVICE,):
        name = image_name(version, service)
        image = inspect_image(name)
        if image is None:
            raise ProvenanceError(f"no existe la imagen {name}: construye las imágenes con "
                                  f"measurement/build_images.py")
        label = (image.get("Config", {}).get("Labels") or {}).get(REVISION_LABEL)
        if label != head:
            raise ProvenanceError(f"{name} no salió de la revisión actual: etiqueta {label!r}, "
                                  f"HEAD {head}. Reconstruye con measurement/build_images.py")
        if service == READER_SERVICE:
            services[service] = {"id": image["Id"], "etiqueta_revision": label}
            continue
        info = cache.service_image(image["Id"], label)
        if info.attestation_revision is not None and info.attestation_revision != head:
            raise ProvenanceError(f"{name}: la atestación registra la revisión "
                                  f"{info.attestation_revision}, no HEAD {head}")
        base = inspect_image(f"{RUNTIME_BASE}@{info.base_digest}")
        if base is None:
            raise ProvenanceError(f"no está en el equipo la imagen base "
                                  f"{RUNTIME_BASE}@{info.base_digest}, con la que se corrobora "
                                  f"la de {name}")
        base_layers = base["RootFS"]["Layers"]
        if image["RootFS"]["Layers"][:len(base_layers)] != base_layers:
            raise ProvenanceError(f"las capas de {name} no empiezan por las de su imagen base, "
                                  f"{info.base_digest}")
        services[service] = info
    infos = [services[s] for s in SERVICES]
    if len({i.domain_sum for i in infos}) != 1:
        raise ProvenanceError("las cuatro imágenes no tienen la misma suma de domain: "
                              + ", ".join(f"{s}={services[s].domain_sum}" for s in SERVICES))
    if len({i.base_digest for i in infos}) != 1:
        raise ProvenanceError("las cuatro imágenes no tienen la misma imagen base")
    return services
