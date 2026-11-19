# Verificación de la tarea 6.2.1 — captura del 100 % y protección de los datos de la campaña

Medio de verificación de los datos de la campaña de R6, la serie `r6`: 162 corridas válidas sobre
la revisión congelada A2 = `98d92ec` (`plan-r6.md`). Sostiene cuatro afirmaciones:

1. Los datos de las 162 corridas están completos: cada corrida tiene en su carpeta los tres CSV de
   H.5.3, sus metadatos y el registro de su ejecución, y ninguna carpeta falta ni sobra respecto de
   `runs/r6/corridas.csv`.
2. Los tres CSV y `corridas.csv` tienen el formato de H.5.3, con los tipos de la Tabla H.10.
3. Las 162 corridas cumplen la regla de registros esperados de H.5.4: la captura es del 100 %.
4. Los datos crudos, que no se versionan, quedan identificados por un manifiesto SHA-256
   versionado, `verificacion-6.2.1.sha256`, y protegidos por una copia comprimida, verificada,
   fuera del disco del equipo.

No se recalcula ninguna métrica, no se ejecuta el análisis y no se lanza ninguna sesión ni ningún
contenedor: todo es lectura de `runs/` y de las salidas existentes de `runs/r6/analisis/`.

Cada resultado va junto al comando que lo genera. Las secciones 2 a 5 son ejecuciones reales del
17 nov 2026, de 17:04 a 17:28 (UTC−5), y las secciones 6.1 a 6.4, del 18 nov 2026, de 11:26 a
12:32, con el árbol de trabajo limpio y HEAD = `3123eb8`. Sus salidas están en
`~/r6-verificacion-6.2.1/`, fuera del repositorio, y los guiones que las produjeron, también en
`docs/verificacion-6.2.1/` (sección 7). Este documento se commitea después, en una revisión que
solo añade documentación. La sección 6.5, la copia en Google Drive, se añadió el 19 nov 2026 en
un commit posterior con el mismo identificador.

---

## 1. Condiciones

| | |
|---|---|
| HEAD | `3123eb8`, «V5.1 Registra el cierre de la autorrevisión de R5»; árbol limpio |
| Contenedores en marcha | Ninguno (`docker ps -q`) |
| Revisión de la campaña (A2) | `98d92ec6c23409888323543ba6a607a01e472e75` |
| `measurement/` | Sin cambios desde A2: `git diff --stat 98d92ec HEAD -- measurement` vacío. Entre A2 y HEAD solo cambian `CLAUDE.md` y `docs/` |
| Datos | `runs/r6-p0001-…` a `runs/r6-p0162-…` y `runs/r6/corridas.csv`, no versionados (`runs/` está en `.gitignore`) |

---

## 2. Inventario

```
python3 ~/r6-verificacion-6.2.1/inventario.py runs
```

- `corridas.csv`: la cabecera de H.5.3 y 162 filas; 162 ids únicos, posiciones 1–162, 18 celdas
  con 9 réplicas cada una.
- 162 carpetas `runs/r6-p*`, las mismas que los ids de `corridas.csv`: ninguna sobra y ninguna
  falta.
- Cada carpeta tiene exactamente siete archivos, sin subdirectorios ni enlaces:

| Archivo | Qué es | Archivos | Bytes |
|---|---|---|---|
| `solicitudes_<id>.csv` | H.5.3, de k6 | 162 | 9 529 485 950 |
| `contenedores_<id>.csv` | H.5.3, del lector de cgroups | 162 | 1 715 531 202 |
| `orquestador_<id>.csv` | H.5.3, de Prometheus | 162 | 86 185 377 |
| `metadatos_<id>.json` | Metadatos de la corrida | 162 | 3 840 458 |
| `registro_<id>.log` | Registro de su ejecución | 162 | 5 888 966 |
| `k6_<id>.csv.gz` | Salida nativa de k6, en bruto | 162 | 12 836 242 996 |
| `incidencias_<id>.csv` | Incidencias del lector (entrada 32) | 162 | 6 480 |
| **Total** | | **1 134** | **24 177 181 429 (22,517 GiB)** |

Las 162 `incidencias_<id>.csv` contienen solo su cabecera. Los 24 177 181 429 B son el tamaño de los
archivos (`du -sb`); los 24 180 551 680 B de `plan-r6.md`, observación g), son el espacio asignado
en disco (`du --block-size=1`).

---

## 3. Formato (H.5.3 y Tabla H.10)

Tipos de la Tabla H.10: en `solicitudes`, `id_corrida` es texto, `t_inicio_us` y `estado_http`
enteros y `duracion_ms` decimal; en `contenedores`, `id_corrida`, `contenedor`, `archivo` y `campo`
son texto, y `t_us` y `valor` enteros, `valor` en microsegundos para la CPU y en bytes para la
memoria; en `orquestador`, `id_corrida`, `metrica` y `etiquetas` son texto, `t_us` entero y `valor`
decimal. Tiempos en microsegundos desde el 1 de enero de 1970 (UTC) y decimales con punto. Los
campos de `corridas.csv` son los de la entrada 36 de `decisiones-pendientes.md`.

### 3.1 En las 162 corridas

- **Cabeceras.** La de los tres CSV de cada corrida es la de H.5.3 (`inventario.py`).
- **Cada línea de datos de los tres CSV**, contra la expresión regular de sus tipos, con `grep -cvE`
  y `LC_ALL=C` (`formato_todas.sh`):
  - `solicitudes`: `^<id>,[0-9]{16},[0-9]+(\.[0-9]+)?,[0-9]+$`;
  - `contenedores`: `^<id>,[0-9]{16},(<uno de los 7 contenedores>),(cpu\.stat|memory\.stat|memory\.current),[a-z0-9_.]+,[0-9]+$`;
  - `orquestador`: `^<id>,[0-9]{16},[a-z_]+,(-|[a-z]+=[a-z_]+(;[a-z]+=[a-z_]+)*),-?[0-9]+(\.[0-9]+)?$`.

  El `id_corrida` de cada fila es el de su carpeta, y las 16 cifras de los tiempos son las de una
  marca en microsegundos de 2026 (en milisegundos tendría 13, y en nanosegundos, 19).
  **Resultado: 0 líneas no conformes** en los tres archivos de las 162 corridas.
- **`corridas.csv`, campo a campo** (`inventario.py`): los enteros; las cuatro marcas, de 16
  cifras, en orden y con 60 s exactos de medición; `revision` (40 hexadecimales), `suma_domain`
  (64) e `imagen` (`sha256:` y 64), con un único valor cada uno en las 162; `kernel`,
  `limite_cpu` y `limite_memoria`, con su formato y un único valor; `valida` = `true`; ningún campo
  vacío salvo `causa_invalidez`, vacío en las 162; y el `id_corrida` correspondiente a su posición,
  versión, concurrencia, payload y réplica. **Sin problemas.**

### 3.2 En una muestra de 18 corridas

La muestra tiene una corrida por celda, la de menor posición de cada una, elegida por posición y no
por su contenido: `r6-p0001`, `p0002`, `p0003`, `p0004`, `p0005`, `p0008`, `p0009`, `p0010`,
`p0011`, `p0014`, `p0015`, `p0019`, `p0023`, `p0024`, `p0028`, `p0029`, `p0039` y `p0045`.

```
python3 ~/r6-verificacion-6.2.1/formato_muestra.py runs
```

Lee todas las filas de los tres CSV de cada corrida de la muestra y comprueba, además de lo de 3.1:
- que cada valor se convierte a su tipo: entero, o `Decimal` sin coma ni exponente;
- que las filas de `solicitudes` son tantas como `solicitudes_enviadas` de `corridas.csv`;
- que los tiempos son microsegundos de la ventana de la corrida, [`t_inicio_us`, `t_fin_us`]: las
  solicitudes empiezan entre 0,63 y 0,75 s después de `t_inicio_us` y terminan, con su duración,
  antes de `t_fin_us`; las lecturas de Prometheus caen dentro de la ventana.

**Resultado: 0 filas no conformes.**

Las pasadas del lector se aceptan hasta una pasada fuera de la ventana, la tolerancia de bordes de
H.5.4, y se cuentan aparte. En las 18 corridas, la primera pasada cae entre 0,12 y 0,16 s antes de
`t_inicio_us`, que se toma con el lector ya en su primera pasada (entrada 36); en 5 de ellas
—`p0008`, `p0010`, `p0028`, `p0029` y `p0045`— hay además una pasada después de `t_fin_us`.

---

## 4. Captura del 100 % (H.5.4)

```
python3 ~/r6-verificacion-6.2.1/captura.py runs
```

Usa las salidas existentes de `runs/r6/analisis/` y los metadatos de cada corrida, sin ejecutar el
análisis. `indicador_r4.csv` no calcula las comprobaciones: las lee de `metadatos_<id>.json`, donde
las escribió el registro de ejecución, sobre A2, al terminar cada corrida. `captura.py` lee las dos
fuentes y las cruza.

**`indicador_r4.csv`:** 162 filas, las mismas corridas que `corridas.csv`; sus ocho comprobaciones
—`series_contenedores`, `series_orquestador`, los tres validadores, `filas_igual_http_reqs`,
`balance_de_flujo` y `sin_campos_vacios`— dan `si` en las 162, y la fila final
`todas_las_corridas_con_captura`, `si`.

**Las condiciones de H.5.4, de los metadatos:**

| Condición | Resultado en las 162 corridas |
|---|---|
| Series muestreadas completas, con una lectura de tolerancia en los bordes | Lector: 7 contenedores; orquestador: 25 claves (las 24 series y `up`); tolerancia 1, 0 claves fuera de tolerancia, 0 que falten. Lecturas esperadas: 211 en 160 corridas y 212 en 2 |
| Filas de `solicitudes` = solicitudes enviadas que informa k6 | Iguales, y también iguales a `solicitudes_enviadas` de `corridas.csv` |
| Balance de flujo exacto, con un margen de 2 ms | Diferencia 0, con el aumento de `scattergather_fanout_seconds_count` igual a las respuestas 200. La lectura previa cae entre 24,8 y 139,4 ms antes de la primera solicitud, y la posterior, entre 843,3 y 976,5 ms después de la última respuesta |
| Ningún campo vacío, salvo `causa_invalidez` en las válidas | La comprobación b) de los tres validadores pasa, y `causa_invalidez` está vacío: las 162 son válidas |

**Estado de los observadores, en las 162:** códigos de salida 0 de k6, de su contenedor, del
lector, del exportador de Prometheus, del conversor y de `down`; los tres validadores con código 0;
`incidencias_lector` vacío; `up` = 1 en todas las lecturas; 0 estrangulamiento en los siete
contenedores; `captura` pasa, sin problemas; resultado `completada`, sin criterios no evaluados; 0
vencimientos y 0 errores.

**Revisión con que se generaron las salidas del análisis: A2 = `98d92ec`.** Las escribió
`python3 measurement/analyze_series.py r6` en la sesión de revisión del bloque 3 y de la serie
completa, el 16 nov 2026, en unos 14 min 27 s, y terminó a las 20:39. Su reporte indicó el árbol
limpio y HEAD = `98d92ec` al empezar y al terminar; esa salida no se conservó en archivo. Lo
corroboran:
- los 25 archivos de `runs/r6/analisis/` tienen fecha de modificación del 16 nov 2026, 20:39:09,
  posterior a la última fila de `corridas.csv` (19:30:33). Esa era su fecha cuando se
  verificaron; el análisis de la 6.2.3 los reescribió el 18 nov 2026, con contenido idéntico byte
  a byte (`verificacion-6.2.3.md`, sección 4);
- según `git reflog`, HEAD estuvo en `98d92ec` desde el 16 nov 2026, 03:34, hasta el commit
  siguiente, `0194111`, del 17 nov 2026, 16:08.

Como `measurement/` no cambia entre `98d92ec` y `3123eb8`, el código del análisis es también el de
HEAD.

---

## 5. El manifiesto: `verificacion-6.2.1.sha256`

Generado el 17 nov 2026 a las 17:25:59 (UTC−5), desde `runs/`:

```
cd runs
{ find r6-p* -type f; echo r6/corridas.csv; } | LC_ALL=C sort \
  | xargs -P 8 -n 16 sha256sum | LC_ALL=C sort -k2 > ~/r6-verificacion-6.2.1/manifiesto.sha256
```

- 1 135 líneas en el formato de `sha256sum`, con rutas relativas a `runs/` y ordenadas por ruta:
  los 1 134 archivos de las 162 carpetas `r6-p*/`, la salida nativa de k6 incluida, y
  `r6/corridas.csv`.
- 155 872 B; SHA-256 del manifiesto,
  `920b2dd5a73f96524ae6886d538b44d669828c9b51dfb6ba1b450e64c53c56d0`.
- Se versiona en `docs/verificacion-6.2.1.sha256`, idéntico al generado (`cmp`), y no en
  `measurement/`, para que `measurement/` siga sin cambios desde A2.

**Qué excluye.** `runs/r6/analisis/`, porque es derivado: `analyze_series.py` lo reescribe entero en
cada ejecución, y se reproduce desde los archivos del manifiesto con `measurement/` de A2.
Incluirlo haría que el manifiesto dejara de validar tras cualquier análisis posterior, como los de
las tareas 6.2.2 y 6.2.3, sin que los datos crudos hubieran cambiado. Tampoco incluye el resto de
`runs/` —otras series, `listas/`, `diag-fijacion/`—, que no es de la campaña; las listas de `r6`
están versionadas en `measurement/listas/`.

**Verificación**, el mismo día, y de nuevo con la copia versionada:

```
cd runs
LC_ALL=C sha256sum -c ../docs/verificacion-6.2.1.sha256
```

1 135 líneas `OK`, ninguna otra y código de salida 0.

---

## 6. La copia de los datos

### 6.1 El archivo completo

| | |
|---|---|
| Nombre | `r6-campana-98d92ec.tar.gz` |
| Tamaño | 12 480 303 787 B (11,62 GiB) |
| SHA-256 | `02be50a76f6a0a63106e1fe8b9923ef52b6c85ae69e2b4d3057b2bc4b112eaae` |
| MD5 | `cbd719cdbb1c6840ebc199128a7ad127` |
| Creado | 18 nov 2026, de 11:26:27 a 11:27:11 (UTC−5), en 43,6 s |

Creado desde `runs/`, con `LC_ALL=C` y con `lista_archivos.txt`, las 1 135 rutas del manifiesto en
su orden:

```
cd runs
tar -cf - --no-recursion -T ~/r6-verificacion-6.2.1/lista_archivos.txt \
    -C ~/r6-verificacion-6.2.1 --transform='s,^manifiesto\.sha256$,verificacion-6.2.1.sha256,' \
    manifiesto.sha256 \
  | pigz -6 -p 20 > ~/r6-respaldo/r6-campana-98d92ec.tar.gz
```

Contiene exactamente los 1 135 archivos del manifiesto, con sus rutas relativas a `runs/`, y el
manifiesto en la raíz como `verificacion-6.2.1.sha256`: 1 136 miembros. `tar -tzf` da esa misma
lista, línea a línea (`diff`), y `pigz -t` lo da por íntegro. La compresión reduce sobre todo los
CSV; la salida nativa de k6, que ya viene en gzip, baja solo un 14 %.

**Verificación por extracción**, el mismo día: el archivo se extrajo en un directorio temporal de
`/home` (`mktemp -d`), en 106,1 s. La extracción tenía 1 136 archivos, y su manifiesto era idéntico
byte a byte al generado (`cmp`). `LC_ALL=C sha256sum -c verificacion-6.2.1.sha256`, ejecutado en
ella, dio 1 135 `OK`, ninguna otra línea y código 0. Después se borró la extracción.

### 6.2 Las partes

Para copiarlo y subirlo por partes, el archivo se dividió en 12 partes de 1 GiB, la última de
669 143 723 B, el 18 nov 2026 a las 12:30:47 (UTC−5):

```
split -b 1G -d -a 2 ~/r6-respaldo/r6-campana-98d92ec.tar.gz \
  ~/r6-respaldo/partes/r6-campana-98d92ec.tar.gz.part-
```

| Parte | Bytes | MD5 | SHA-256 |
|---|---|---|---|
| `r6-campana-98d92ec.tar.gz.part-00` | 1 073 741 824 | `65086968fc5c0c40e5b15354e642cb4f` | `2be0312b10ecd48bf957f7ae3471ea4150085db33553cb137f107fba61f4a303` |
| `r6-campana-98d92ec.tar.gz.part-01` | 1 073 741 824 | `9c4470114613c9049099ee4db4802521` | `74a1cc5e42d420dc48cedda180f884c79ac1bc9b78ba938d5bdb8bc3acf3498b` |
| `r6-campana-98d92ec.tar.gz.part-02` | 1 073 741 824 | `aa30e87de1f8b809d17ca9a9a9afcb11` | `18d55efd6055f5dd3bb11923aab244ecd243c5893732d34816eea19c7eeecd55` |
| `r6-campana-98d92ec.tar.gz.part-03` | 1 073 741 824 | `e3981b2e656a880a03154b7371822be3` | `89600fc1c560f4e0aca2831793d795a4209387865e2e454d635a50926d8328cf` |
| `r6-campana-98d92ec.tar.gz.part-04` | 1 073 741 824 | `b1c3b126ca352e39a7f55d36a5368c73` | `50afd1d7ff68150116d92247158b8e8a34cfb3824bcc7ffd580d5e41fcdd6a11` |
| `r6-campana-98d92ec.tar.gz.part-05` | 1 073 741 824 | `1a50180be7b0f6a6427b96bb80e65af9` | `3a590e0812679656fe9ead5ff3a214863fa01a96072b0c8eec14154a7870bec6` |
| `r6-campana-98d92ec.tar.gz.part-06` | 1 073 741 824 | `ed1996e5384513ea8309cc6195d2c12c` | `00db48687a072d02f836b821a3ec1fc8956ccc04eb14cbd837d68844290d511a` |
| `r6-campana-98d92ec.tar.gz.part-07` | 1 073 741 824 | `9d1b5682002581f3bc2e78414e9667cb` | `0f58c6767b18c1dd2c251613ca970d7e57e3ebe32453e78653e2ba21e603aa7e` |
| `r6-campana-98d92ec.tar.gz.part-08` | 1 073 741 824 | `c7a59125d3b3765d3ed7039dbb8cd7e7` | `83a822470e7a81825a05da78ec554bda7dc4613ecbf53a931bb34ae7f2ba0675` |
| `r6-campana-98d92ec.tar.gz.part-09` | 1 073 741 824 | `6dbf80eb33a4aa8551833dddf17103f8` | `35c39846a0e8e7012233522fc0b91f1274686656e365e95a7b22e0c3b09ccad3` |
| `r6-campana-98d92ec.tar.gz.part-10` | 1 073 741 824 | `707602e2328785e7d4ee8346e14a5da7` | `a859e3def46ed862b89cbee9b54c257dcf66e59d449a1f049cf1c4164e7b4d38` |
| `r6-campana-98d92ec.tar.gz.part-11` | 669 143 723 | `5881dce5a148a4e70a1ab3731885dbd8` | `e37a60afce4aef208ca72dc8529ee35fff4491a315b96edba857c07e779be5e2` |

La suma de los tamaños es la del archivo completo, y la concatenación de las partes en orden lo
reproduce: `cat r6-campana-98d92ec.tar.gz.part-?? | sha256sum` da
`02be50a76f6a0a63106e1fe8b9923ef52b6c85ae69e2b4d3057b2bc4b112eaae`.

Los MD5 de las partes se versionan en `docs/verificacion-6.2.1.md5`, en el formato de `md5sum`, para
repetir la verificación de una copia desde el repositorio: en el directorio de las partes,

```
LC_ALL=C md5sum -c <repositorio>/docs/verificacion-6.2.1.md5
```

### 6.3 Cómo se reconstruyen los datos

```
cat r6-campana-98d92ec.tar.gz.part-?? > r6-campana-98d92ec.tar.gz
sha256sum r6-campana-98d92ec.tar.gz
# debe dar 02be50a76f6a0a63106e1fe8b9923ef52b6c85ae69e2b4d3057b2bc4b112eaae
tar -xzf r6-campana-98d92ec.tar.gz -C <destino>
cd <destino>
LC_ALL=C sha256sum -c verificacion-6.2.1.sha256
```

El patrón `part-??` las ordena de `00` a `11`. La extracción deja en `<destino>` las carpetas de
corrida y `r6/corridas.csv` con las rutas de `runs/`, de modo que el análisis se repite con
`python3 measurement/analyze_series.py r6 --runs-dir <destino>`.

### 6.4 Dónde están las copias

| Copia | Estado |
|---|---|
| Disco del equipo | `~/r6-respaldo/r6-campana-98d92ec.tar.gz` y `~/r6-respaldo/partes/`, fuera del repositorio |
| USB | 18 nov 2026: las 12 partes y su archivo de MD5. Verificada por el autor con `md5sum -c partes.md5`: las 12 coinciden |
| Google Drive (cuenta PUCP) | Las 12 partes, en una carpeta privada. Verificada el 19 nov 2026, por descarga, por el autor y de nuevo por el asistente (sección 6.5) |

### 6.5 La copia en Google Drive

Las 12 partes están en una carpeta privada de Google Drive de la cuenta PUCP del autor, con id
`1-LsgpndsrHXOKQaGh3vJdoJdCN_uG71K`. Los tamaños que da Drive son los de la tabla de 6.2: once
partes de 1 073 741 824 B y la `part-11`, de 669 143 723 B.

| Parte | Id en Google Drive |
|---|---|
| `r6-campana-98d92ec.tar.gz.part-00` | `1zA22IYh2qXfbPptZiPoBZ55JIjqrsTUq` |
| `r6-campana-98d92ec.tar.gz.part-01` | `1KTJsHbq12zwNZJPPDpqV9L1rOCxSJtvJ` |
| `r6-campana-98d92ec.tar.gz.part-02` | `1Ppfv-WwUImFy81ku1YdV8jlsgOoVTPgr` |
| `r6-campana-98d92ec.tar.gz.part-03` | `1brbbFTua2skGA6iCdc-Azj0EOjqeQEKq` |
| `r6-campana-98d92ec.tar.gz.part-04` | `1N1z9qSklBuHPhOSVrjbmd2TYPIK9qXer` |
| `r6-campana-98d92ec.tar.gz.part-05` | `1e0ii6PVh1XuwBL66DfZEY4kwy-9sEUR2` |
| `r6-campana-98d92ec.tar.gz.part-06` | `1uU-NC4hsUrNniVy8Kc_F8_SQLWLSUH6p` |
| `r6-campana-98d92ec.tar.gz.part-07` | `1T24Rf5BY-d7_zis4M84rLttPbo1XAwok` |
| `r6-campana-98d92ec.tar.gz.part-08` | `1lQnkrVQe5BLtBbrZAkrtQwacgbvyrI-s` |
| `r6-campana-98d92ec.tar.gz.part-09` | `1UaTkH3N6KJ7vW3qn9lL-K5yId352sfG_` |
| `r6-campana-98d92ec.tar.gz.part-10` | `1ChGYdUiWdOltLXl23obeucbxydS6bWFV` |
| `r6-campana-98d92ec.tar.gz.part-11` | `1gNhlejvYSgxcratgk1DA2EvADG73n6aI` |

**Método.** La sección 6.4 preveía comparar el MD5 que mostrara Drive para cada parte con el de la
tabla de 6.2. El conector de Google Drive que se usó no da el MD5 de los archivos, solo su
tamaño, así que la copia se verificó por descarga: el 19 nov 2026, el autor descargó las 12
partes de Drive a `~/Descargas/`, copió allí `partes.md5` y ejecutó `md5sum -c partes.md5`, con
coincidencia en las 12. Ese `partes.md5` es idéntico byte a byte a `docs/verificacion-6.2.1.md5`
(`cmp`).

**Repetición**, el mismo día a las 15:37 (UTC−5), con el árbol limpio y HEAD = `47be768`, sobre
las partes descargadas:

```
cd ~/Descargas
LC_ALL=C md5sum -c <repositorio>/docs/verificacion-6.2.1.md5
cat r6-campana-98d92ec.tar.gz.part-{00,01,02,03,04,05,06,07,08,09,10,11} | sha256sum
```

- `md5sum -c`: 12 líneas `OK`, ninguna otra y código de salida 0.
- La concatenación en orden da
  `02be50a76f6a0a63106e1fe8b9923ef52b6c85ae69e2b4d3057b2bc4b112eaae`, la SHA-256 del archivo
  completo de 6.1.

**Qué copia se verificó.** Las partes de `~/Descargas/` son archivos regulares con un solo enlace
cada uno, y sus inodos son distintos de los de `~/r6-respaldo/partes/`, en el mismo sistema de
archivos (`stat -c '%n %i %h'`): no son enlaces a la copia del equipo, de modo que la verificación
se hizo sobre lo descargado de Drive. Sus fechas de modificación, el 19 nov 2026 entre las
15:20:49 y las 15:26:21 (UTC−5), dejan constancia de cuándo terminó cada descarga.

| Parte | Inodo en `~/Descargas/` | Inodo en `~/r6-respaldo/partes/` | Modificación (19 nov 2026, UTC−5) |
|---|---|---|---|
| `part-00` | 1055558 | 1448948 | 15:20:49 |
| `part-01` | 1055605 | 1448949 | 15:21:26 |
| `part-02` | 1055674 | 1448950 | 15:22:07 |
| `part-03` | 1055601 | 1448951 | 15:23:35 |
| `part-04` | 1055690 | 1448952 | 15:24:30 |
| `part-05` | 1055554 | 1448970 | 15:25:53 |
| `part-06` | 1055698 | 1449015 | 15:26:11 |
| `part-07` | 1055700 | 1449022 | 15:26:18 |
| `part-08` | 1055702 | 1449024 | 15:26:20 |
| `part-09` | 1055704 | 1449036 | 15:26:21 |
| `part-10` | 1055706 | 1449037 | 15:26:21 |
| `part-11` | 1055708 | 1449039 | 15:25:33 |

---

## 7. Índice de las salidas

En `~/r6-verificacion-6.2.1/`:

| Archivo | Contenido |
|---|---|
| `inventario.py`, `inventario.txt` | Sección 2 y `corridas.csv` y cabeceras de la sección 3.1 |
| `formato_todas.sh`, `formato_todas.txt`, `formato_todas.time` | Líneas no conformes por corrida y archivo, sección 3.1 |
| `formato_muestra.py`, `formato_muestra.txt` | Sección 3.2 |
| `captura.py`, `captura.txt` | Sección 4 |
| `manifiesto.sha256`, `manifiesto_check.txt` | El manifiesto y su comprobación, sección 5 |
| `estimacion.sh`, `estimacion.txt` | Razón de compresión por tipo de archivo, previa a la copia |
| `lista_archivos.txt`, `miembros_tar.txt` | Rutas que recibió `tar` y miembros del archivo, sección 6.1 |
| `extraccion_check.txt` | `sha256sum -c` sobre la extracción, sección 6.1 |
| `respaldo.sha256`, `respaldo.md5` | Sumas del archivo completo |
| `partes.txt`, `partes_tamanos.txt`, `partes.md5`, `partes.sha256` | Partes, sus sumas y la comprobación de la concatenación, sección 6.2 |
| `drive/md5_check.txt` | `md5sum -c` sobre las partes descargadas de Google Drive, sección 6.5 |
| `drive/reconstruccion.sha256` | SHA-256 de la concatenación de las partes descargadas, sección 6.5 |
| `drive/fechas_partes.txt` | Fecha de modificación y tamaño de las partes descargadas, sección 6.5 |

Los guiones que produjeron salidas citadas están versionados, idénticos a los de
`~/r6-verificacion-6.2.1/` (`cmp`), en `docs/verificacion-6.2.1/`:

| SHA-256 | Archivo |
|---|---|
| `e4a32b925b82f1793dc85b4dc82e7c37be1461956edc56436ca9dd005db15170` | `inventario.py` |
| `e2e4c878bec75846c90314d4f07f9e6e9f87a3b94a3c055be6ea34fc894116c2` | `formato_todas.sh` |
| `19a78bb64906d01f1a45515f9b984b366779bffb66418c1d082771f9c35180b1` | `formato_muestra.py` |
| `07f432630c2b7dac04605d50dbd2287b2a71c4d5ad8917ddb5b4c6bc347fd6eb` | `captura.py` |
| `62ca121cbd6b057c7f78aacd3cc41373e7cedbc5aa220ba1226814b6306defa1` | `estimacion.sh` |

Los demás resultados de las secciones 5 y 6 salen de los comandos que figuran en ellas.
