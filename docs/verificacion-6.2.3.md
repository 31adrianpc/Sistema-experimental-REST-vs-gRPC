# Verificación de la tarea 6.2.3 — dataset final de la campaña

Medio de verificación de la tarea 6.2.3 sobre la campaña de R6, la serie `r6`: 162 corridas
válidas sobre la revisión congelada A2 = `98d92ec` (`plan-r6.md`). La tarea tiene dos partes:

- **Parte A** (`be67767`, «6.2.3 Añade al análisis los campos por corrida del dataset»):
  `measurement/analyze_series.py` escribe `runs/<serie>/analisis/dataset_corridas.csv`, una fila
  por corrida con 57 columnas.
- **Cierre** (`03374fa`, «6.2.3 Añade la consolidación del dataset con la marca del cribado»):
  `measurement/consolidate_dataset.py` une ese archivo con `cribado.csv` de la tarea 6.2.2, y su
  resultado se versiona como `dataset/r6-dataset.csv`, con el diccionario de columnas
  `dataset/r6-diccionario.csv`.

Sostiene cuatro afirmaciones:

1. Los campos del dataset por corrida están definidos y programados con las decisiones del autor
   de la sección 2, y el análisis de A2 no cambia: los 25 archivos que escribía siguen idénticos
   byte a byte.
2. `dataset_corridas.csv` es coherente con las demás salidas del análisis.
3. `dataset/r6-dataset.csv` contiene las 57 columnas de `dataset_corridas.csv` sin cambios y la
   marca del cribado de las 35 corridas de `verificacion-6.2.2.md`.
4. El dataset final se reproduce a partir de los datos crudos con los programas de `03374fa`, con
   las mismas SHA-256.

No se lanza ninguna sesión ni ningún contenedor (`docker ps -q` vacío al empezar y al terminar).
Ninguna ejecución escribe en `runs/`, salvo la de la parte A, que reescribió
`runs/r6/analisis/` (sección 1). No se informa ningún valor de las variables ni se comparan los
protocolos: las cifras de este documento son recuentos, huellas, diferencias entre dos cálculos
de una misma magnitud y tolerancias.

**Ejecuciones.** Las de la parte A se hicieron el 18 nov 2026 con HEAD = `be67767`. Las del
cierre, y la repetición de las comprobaciones de la parte A, el 18 nov 2026, de 16:10 a 17:56
(UTC−5), con HEAD = `03374fa` y el árbol de trabajo limpio, con dos salvedades: la suite de
`be67767` de la sección 3 se ejecutó en un worktree temporal de esa revisión, y la regresión sobre
`analisis-A/` de la sección 4 (17:55), que solo lee fuera del repositorio, se ejecutó con el
dataset y el diccionario ya copiados en `dataset/`, sin commitear. Sus salidas están en
`~/r6-verificacion-6.2.3a/` (parte A) y `~/r6-verificacion-6.2.3/` (cierre), fuera del
repositorio (sección 13). Este documento se commitea después, en una revisión que añade el
dataset, su diccionario y documentación, sin tocar `measurement/`.

---

## 1. Condiciones

| | |
|---|---|
| Revisión de la campaña (A2) | `98d92ec6c23409888323543ba6a607a01e472e75` |
| Parte A | `be677676ae8b73a20a6910f810610bcbed84edea`. `git diff --stat 98d92ec be67767 -- measurement/ deploy/` solo da `analyze_series.py`, `listas/r6-bloques.csv` y `tests/test_analyze_series.py` |
| Cierre | `03374fa6768babeb0a65cd711f9ffb2cd69e53f8`. `git diff --stat be67767 03374fa -- measurement/ deploy/` solo da `screen_outliers.py` (6.2.2), `consolidate_dataset.py` y las pruebas de los dos: `analyze_series.py` es el de la parte A (SHA-256 `1406aa57794babf249925282075df5ffaea35a9f9a1e7686e2b3df59d64a2c74` en las dos revisiones) |
| Datos crudos | Los 1 135 archivos del manifiesto `verificacion-6.2.1.sha256`, intactos al terminar (sección 11) |
| Ejecución del análisis de la parte A | `python3 measurement/analyze_series.py r6 --bloques measurement/listas/r6-bloques.csv`, del 18 nov 2026, de 14:59:56 a 15:13:40, con el árbol limpio y HEAD = `be67767` al empezar y al terminar, código 0 (`analisis-A.log`). Reescribió `runs/r6/analisis/`, como cada ejecución del análisis; `runs/r6/analisis/` no está en el manifiesto de la 6.2.1, porque es derivado |

---

## 2. Parte A: los campos del dataset por corrida

`dataset_corridas.csv` tiene una fila por corrida de `corridas.csv`, en su orden, y 57 columnas: la
identificación y el bloque; las seis variables de respuesta de H.6.3 (Tabla H.12); y, como
descriptivas, la media, el p90 y el p95 del tiempo de respuesta, la utilización y la demanda de los
siete contenedores, la media y el máximo de la memoria de cada servicio, el máximo de la suma de
servicios, el tiempo medio de cada rama, N_ef y Z, las lecturas excluidas de la fase y las
pendientes de la memoria. La definición de cada columna, con su unidad y su origen, está en
`dataset/r6-diccionario.csv` (sección 10). Lo que no estaba definido en ningún documento antes de
la tarea lo fijó el autor, y se registra aquí:

- **Demanda del sistema, `d_suma_servicios_ms`: una razón de sumas.** La CPU de los cuatro
  servicios en la fase de medición, entre las respuestas 200 de la fase (H.2.1). Como las cuatro
  demandas de servicio tienen el mismo denominador, es igual a su suma.
- **Memoria del sistema, `mem_media_suma_servicios_mib`: la media de la serie de sumas.** Para
  cada pasada del lector en la fase se suma la memoria de los cuatro servicios (anon + kernel +
  sock, entrada 18), y se promedian esas sumas (`memory_sum_mean`). Una pasada con alguna lectura
  inconsistente (entrada 38) o incompleta se descarta entera, porque la suma exige los cuatro
  servicios en la misma pasada. Por eso, con exclusiones, no es la suma de las cuatro medias de
  servicio, que solo descartan la lectura inconsistente (comprobación d, sección 4).
- **Máximo del sistema, `mem_max_suma_servicios_mib`:** el máximo de esa misma serie de sumas, no
  la suma de los cuatro máximos.
- **Tiempo de cada rama, `rama_media_ms_<servicio>`:** como el del fan-out, el aumento de
  `scattergather_branch_seconds_sum` entre el de `_count` de su etiqueta `branch`, entre la primera
  y la última lectura de Prometheus de la fase (entrada 23).
- **Lecturas excluidas, `lecturas_excluidas_medicion_<servicio>`: solo las de la fase.**
  `comprobaciones.csv` cuenta las de toda la corrida; el dataset, solo las que afectan a sus
  cálculos.
- **Pendiente de la memoria, `mem_pendiente_mib_min_*`:** la de mínimos cuadrados de la memoria
  frente al tiempo, sobre las pasadas de la fase sin lecturas inconsistentes, en MiB por minuto,
  de cada servicio y de la suma de servicios. Es descriptiva, sin intervalo ni prueba, y es una
  elección propia, aprobada por el autor, como medida de la deriva de la memoria en la fase
  (H.5.2).
- **Bloque, `bloque`: desde `lista_sha256`.** Cada corrida registra en sus metadatos la SHA-256 de
  la lista con que la ejecutó su sesión. `--bloques` recibe la tabla `lista_sha256,bloque`; la de
  `r6` es `measurement/listas/r6-bloques.csv`, y sus tres sumas son las de
  `measurement/listas/r6-block1.csv`, `r6-block2.csv` y `r6-block3.csv` (comprobado en este
  bloque, `parte-a/parte-a-03374fa.txt`, punto 3). Una suma que no está en la tabla es un error:
  el análisis termina con código 2 sin escribir nada. Sin `--bloques`, el bloque es NA.
- **Precisión completa, sin exponente.** Los valores no se redondean: cada número va con los
  dígitos de `repr` del float, que lo reproducen exactamente, escritos en notación decimal.
- **NA para los ausentes.** Un campo que no puede calcularse va como `NA`, nunca vacío ni 0. En
  `r6` no hay ninguno.

---

## 3. Parte A: las pruebas

`be67767` añadió a `measurement/tests/test_analyze_series.py` diez pruebas del dataset: dos
corridas completas, la exclusión de la pasada con una lectura inconsistente, los bloques desde la
tabla, la suma de lista desconocida como error sin escribir nada, la precisión completa sin
exponente, la pendiente de una recta conocida y con marcas de tiempo absolutas, el bloque de cada
corrida desde su suma, las tablas mal formadas y la tabla de `r6`.

La salida de la suite de la sesión de la parte A no se conservó. Se volvió a ejecutar en este
bloque, sobre `be67767`, en un worktree temporal, con `runs` como enlace simbólico al `runs/` del
repositorio, que necesitan las dos pruebas sobre `v531` (sin él, se omiten):

```
python3 -m unittest discover -s measurement/tests -t measurement
```
```
Ran 175 tests in 90.280s

OK
```

Código 0 (`suite-be67767.txt`). El único cambio del worktree era el propio enlace, que la regla
`runs/` de `.gitignore` no cubre por no ser un directorio; `runs/v531` tiene las mismas SHA-256
antes y después, y el worktree se eliminó al terminar.

---

## 4. Parte A: regresión y coherencia

**Regresión: los 25 archivos de A2, idénticos byte a byte.** `~/r6-verificacion-6.2.3a/analisis-98d92ec/`
es la copia, hecha el 18 nov 2026 a las 14:10 antes de ejecutar la parte A, de los 25 archivos que
escribió el análisis de A2 el 16 nov 2026 a las 20:39 (`verificacion-6.2.1.md`, sección 4), con
sus SHA-256 en `analisis-98d92ec.sha256`. Los 25 que escribió la parte A, copiados en
`analisis-A/`, son idénticos a ellos (`regresion.txt`), y la parte A solo añade
`dataset_corridas.csv` (`archivos-ref.txt` frente a `archivos-A.txt`). En este bloque, con HEAD =
`03374fa` (`parte-a/parte-a-03374fa.txt`, puntos 1 y 2, y `parte-a/regresion-A-03374fa.txt`):

```
cd ~/r6-verificacion-6.2.3a/analisis-98d92ec && LC_ALL=C sha256sum -c ../analisis-98d92ec.sha256
cd ~/r6-verificacion-6.2.3a/analisis-A && LC_ALL=C sha256sum -c ../analisis-98d92ec.sha256
cd runs/r6/analisis && LC_ALL=C sha256sum -c ~/r6-verificacion-6.2.3a/analisis-98d92ec.sha256
```

25 `OK` en los tres casos, con código 0: la copia de A2 está íntegra, la salida de la parte A
es idéntica a ella, y también lo es `runs/r6/analisis/` hoy, donde solo hay además
`dataset_corridas.csv` y `cribado.csv`.

**Coherencia.** El guion de solo lectura `comprobaciones.py`, de `~/r6-verificacion-6.2.3a/`,
copiado sin cambios a `~/r6-verificacion-6.2.3/parte-a/` (SHA-256
`69772c2bfe2cce457fd4a2484e1c003b1167141bd122525f644d2b67ca9f5a76`), compara `dataset_corridas.csv`
con las demás salidas del análisis. Se ejecutó en la parte A (`comprobaciones.txt`) y de nuevo en
este bloque, con el mismo resultado:

```
python3 ~/r6-verificacion-6.2.3/parte-a/comprobaciones.py "$PWD"
```

| Comprobación | Resultado |
|---|---|
| Estructura | 162 filas, una por corrida, en el orden de `corridas.csv`; ningún NA en las 57 columnas; 54 filas por bloque, con un solo `lista_sha256` por bloque; 18 escenarios de 9 réplicas |
| a) Demanda del sistema = suma de las cuatro `d_<servicio>_ms` de `resumen_corridas.csv` | En las 162, dentro del redondeo del resumen (4 decimales en cada una: 4 × 0,00005 ms) |
| b) Media por celda de la demanda y de la memoria del sistema = las de `varianza.csv` | En las 18 celdas, dentro del redondeo de `varianza.csv` (0,00005) |
| c) Tiempo de cada rama ≤ tiempo del fan-out | 486 de 486 ramas |
| d) Memoria del sistema = suma de las cuatro medias de servicio, sin exclusiones | 157 corridas, con una diferencia máxima de 2,3 · 10⁻¹³ MiB, redondeo de coma flotante. Las otras 5 tienen una pasada excluida; abajo |
| e) Columnas compartidas con `resumen_corridas.csv` | 38 columnas × 162 corridas = 6 156 valores, 0 distintos, hasta el redondeo del resumen |

**Las 5 pasadas excluidas.** En cinco corridas, un servicio tiene una lectura inconsistente en la
fase (`parte-a/exclusiones-03374fa.txt`, de `exclusiones.py`):

| Corrida | Servicio | Lecturas excluidas en la fase | En toda la corrida | Pasadas excluidas de la suma |
|---|---|---|---|---|
| `r6-p0037-grpc-c50-grande-r1` | catalogo | 1 | 1 | 1 |
| `r6-p0040-grpc-c10-grande-r1` | catalogo | 1 | 1 | 1 |
| `r6-p0045-rest-c50-grande-r3` | catalogo | 1 | 2 | 1 |
| `r6-p0047-grpc-c10-grande-r3` | catalogo | 1 | 1 | 1 |
| `r6-p0117-rest-c1-mediano-r7` | inventario | 1 | 2 | 1 |

En cada una, la media de ese servicio descarta solo su lectura inconsistente, y las de los otros
tres conservan la suya de esa pasada; la serie de sumas descarta la pasada entera. Las dos medias
promedian, por tanto, conjuntos de pasadas distintos, y la memoria del sistema difiere de la suma
de las cuatro medias en a lo sumo 0,0192 MiB. Es la consecuencia de la definición de la
sección 2, no un error. Las corridas con pasadas excluidas de la suma son exactamente las que
tienen lecturas excluidas en la fase.

En toda la campaña hay 13 lecturas inconsistentes (`comprobaciones.csv`) y 5 en la fase; en
ningún servicio ni corrida las de la fase superan a las de la corrida. Las otras 8 caen fuera de
la fase: 6 en otras cinco corridas, que no tienen ninguna en la fase, y una más en cada una de
`r6-p0045` y `r6-p0117`. No afectan a ningún campo del dataset.

---

## 5. Cierre: el programa de la unión

`measurement/consolidate_dataset.py`, en `03374fa` (SHA-256
`116e5b401a25279dcee04a4e1ecc0cab42708e822c335cdca4e63e83ca99e3f3`):

```
python3 measurement/consolidate_dataset.py <serie> --sha256-dataset <hex> --sha256-cribado <hex> \
    --salida <archivo> [--runs-dir <directorio>]
```

Lee `dataset_corridas.csv` y `cribado.csv` de `<runs-dir>/<serie>/analisis/` y escribe el dataset
final en `--salida`: las columnas de `dataset_corridas.csv`, copiadas como texto, sin convertirlas,
y al final dos columnas de la marca del cribado (H.6.8), aprobadas por el autor:

- `cribado_marcada`: `si`, si alguna de las seis variables de respuesta de la corrida está marcada
  en `cribado.csv`; `no`, si ninguna lo está.
- `cribado_variables`: las variables marcadas, en el orden de las columnas del dataset, separadas
  por «;», o
  `ninguna`.

Las corridas no válidas, que no entran en el cribado, llevan `NA` en las dos; en `r6` no hay
ninguna. Los valores, las medianas y las distancias no se copian: están en `cribado.csv`, que se
reproduce con `screen_outliers.py`.

Termina con código 2, lista todos los casos y no escribe nada si:
- la SHA-256 de alguno de los dos archivos no es la indicada; las dos son obligatorias, y el
  programa no guarda las de ninguna serie;
- la cabecera de `dataset_corridas.csv` no es la de `analyze_series.dataset_header()`, o la de
  `cribado.csv` no es la de `screen_outliers.py`; o una fila tiene otro número de campos;
- un `id_corrida` se repite en el dataset, o `valida` no es `si` ni `no`;
- los `id_corrida` de `cribado.csv` no son exactamente los de las corridas válidas del dataset;
- una corrida válida no tiene exactamente sus seis filas, una por variable;
- la versión, la concurrencia o el payload de una fila de `cribado.csv` no son los de su corrida,
  o `marcada` no es `si` ni `no`;
- el archivo de salida ya existe: no sobrescribe.

Lee cada entrada una sola vez y calcula la SHA-256 de los mismos bytes que une. Escribe en UTF-8,
con fin de línea `\n`, en el orden de filas del dataset.

**Pruebas.** `measurement/tests/test_consolidate_dataset.py`, 26 pruebas sin Docker: la unión
correcta, con las 57 columnas copiadas como texto; el orden de las columnas del dataset aunque
`cribado.csv` llegue
en otro; `ninguna`; `NA` en las no válidas; ids distintos en los dos sentidos; una corrida con 5
filas; una SHA-256 que no coincide, de cada archivo, sin crear la salida; una salida que ya existe,
que queda intacta; y los demás errores de la lista. La suite completa, sobre `03374fa`, con el
árbol limpio (`suite-03374fa.txt`):

```
Ran 226 tests in 90.250s

OK
```

Código 0: las 200 de `fa50df4` y las 26 nuevas.

---

## 6. Cierre: la unión sobre `r6`

```
python3 measurement/consolidate_dataset.py r6 \
    --sha256-dataset b388f991370e614444705a16fa1aabbf378b97f2625498ce270f641c2b53a3d0 \
    --sha256-cribado 9ed4f65138fc38bebfbeab8cd9c40177f1504c2aaee5e9453deaab648d109bbe \
    --salida ~/r6-verificacion-6.2.3/r6-dataset.csv
```
```
Serie r6: 162 corridas; 35 marcadas, 127 sin marcas y 0 no válidas (NA)
Archivo: /home/apc/r6-verificacion-6.2.3/r6-dataset.csv, 59 columnas, SHA-256 7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c
```

Código 0 (`consolidacion-r6.txt`). Las dos SHA-256 de entrada son las de `dataset_corridas.csv`,
escrito por la parte A, y de `cribado.csv`, escrito por la 6.2.2 (`verificacion-6.2.2.md`,
secciones 1 y 3).

---

## 7. El dataset final

| | |
|---|---|
| Ruta | `dataset/r6-dataset.csv` |
| SHA-256 | `7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c` |
| Tamaño | 142 560 B |
| Filas | 162 y la cabecera |
| Columnas | 59: las 57 de `dataset_corridas.csv`, en su orden, y `cribado_marcada` y `cribado_variables` |
| Diccionario | `dataset/r6-diccionario.csv`, SHA-256 `5208e8ba1869ca71a7568c00416c3ae0b593f93c45cd69e29187d552da02e82a` |

Es una copia del de la sección 6, idéntica byte a byte (`cmp`). El directorio `dataset/` es nuevo,
en la raíz del repositorio, y `.gitignore` no lo excluye.

---

## 8. Comprobaciones del dataset final

Guion de solo lectura `~/r6-verificacion-6.2.3/comprobaciones.py`, sobre el dataset de la
sección 6 (`comprobaciones.txt`). Las doce pasan:

```
python3 ~/r6-verificacion-6.2.3/comprobaciones.py ~/r6-verificacion-6.2.3/r6-dataset.csv
```

| Comprobación | Resultado |
|---|---|
| Filas y columnas | 162 filas; la cabecera y las 162 filas, con 59 campos |
| Cabecera | Las 57 de `dataset_corridas.csv`, en su orden, y las dos de la marca |
| Ningún NA | 0 en 9 558 campos |
| Las 57 columnas, campo a campo, como texto | 162 × 57 = 9 234 campos frente a `dataset_corridas.csv`, 0 distintos; las filas, en el mismo orden |
| 35 corridas con `cribado_marcada` = `si` | Las mismas 35 que la tabla de la sección 4 de `verificacion-6.2.2.md`, con las mismas variables en el mismo orden: 70 marcas |
| Frente a `cribado.csv` | Las mismas variables en las mismas corridas, en el orden de las columnas del dataset, sin repetidas |
| Las 127 restantes | `no` y `ninguna` |

Las variables de cada corrida marcada se extraen por separado de la tabla de la 6.2.2 y de
`cribado.csv`, de modo que el dataset se compara con las dos fuentes.

---

## 9. Reproducibilidad

Los tres archivos se regeneraron desde los datos crudos en un directorio temporal, sin escribir en
`runs/r6/analisis/`: un `runs` con enlaces simbólicos a las 162 carpetas de corrida y una copia de
`r6/corridas.csv`, sin `r6/analisis/`. `analyze_series.py` busca las corridas en
`<runs-dir>/<id_corrida>/` y solo escribe en `<runs-dir>/<serie>/analisis/`.

```
python3 measurement/analyze_series.py r6 --runs-dir <tmp>/runs --bloques measurement/listas/r6-bloques.csv
python3 measurement/screen_outliers.py r6 --runs-dir <tmp>/runs
python3 measurement/consolidate_dataset.py r6 --sha256-dataset b388f991… --sha256-cribado 9ed4f651… \
    --salida <tmp>/r6-dataset.csv --runs-dir <tmp>/runs
```

Los tres con código 0; el análisis tardó unos 14 min (`regeneracion.txt`):

| Archivo regenerado | SHA-256 | Referencia | `cmp` |
|---|---|---|---|
| `dataset_corridas.csv` | `b388f991370e614444705a16fa1aabbf378b97f2625498ce270f641c2b53a3d0` | `runs/r6/analisis/` | Idéntico |
| `cribado.csv` | `9ed4f65138fc38bebfbeab8cd9c40177f1504c2aaee5e9453deaab648d109bbe` | `runs/r6/analisis/` | Idéntico |
| `r6-dataset.csv` | `7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c` | El de la sección 6 | Idéntico |

Además, los 27 archivos del análisis regenerado son idénticos byte a byte a los 27 de
`runs/r6/analisis/`. Lo regenerado se conserva en `~/r6-verificacion-6.2.3/regeneracion/`.

---

## 10. El diccionario de columnas

`dataset/r6-diccionario.csv`, en UTF-8, con la cabecera `columna,unidad,definicion,origen` y una
fila por columna del dataset, en su orden: 59. Columnas sin unidad, `-`. Lo generó
`~/r6-verificacion-6.2.3/make_dictionary.py`, que termina con error si las columnas del
diccionario no son exactamente la cabecera del dataset, en su orden.

El origen cita la sección del anexo H o la decisión registrada en `docs/` que fija cada columna,
tal como las citan `analyze_series.py`, `screen_outliers.py` y los documentos de `docs/`. Las
entradas son las de `docs/decisiones-pendientes.md`, y los identificadores D-, los de
`docs/decisiones-tomadas.md`. Las 20 columnas cuya definición fijó la parte A o el cierre citan
este documento.

**Origen contrastado con el anexo H.** La primera versión del diccionario tomaba las secciones
del anexo H de las citas del repositorio. El autor las contrastó con el anexo, confirmó las
atribuciones a H.2.1 y H.2.4 y corrigió el origen de 21 filas, el 19 nov 2026: `captura` (H.5.1);
`bloque` (H.6.9, anexo J, J.7, y la tabla de los bloques de `plan-r6.md`); la utilización y la
demanda de k6, Prometheus y el lector (H.2.1, D y U; H.2.4; H.3, Tabla H.7); las tres ramas
(H.2.1, Tabla H.3; H.4, P2); las cuatro lecturas excluidas (H.2.1); y las cinco pendientes de la
memoria (H.5.2 para su uso, y este documento para su definición). Se corrigieron las referencias
al anexo y se conservaron las de `docs/`, salvo `plan-r5.md` en `bloque`, sustituida por la tabla
de `plan-r6.md`. El diccionario se regeneró con el mismo guion, con la misma comprobación de la
cabecera (`diccionario.txt`); la primera versión, `r6-diccionario-v1.csv`, y su guion,
`make_dictionary-v1.py`, se conservan. Las columnas, las unidades y las definiciones no cambian.

**Orden de `cribado_variables`, corregido el 19 nov 2026.** La definición de la columna decía «en
el orden de H.6.3», y este documento también. El orden es el de las columnas del dataset:
`x_200_por_s`, `r_mediana_ms`, `r_p99_ms`, `d_suma_servicios_ms`, `mem_media_suma_servicios_mib`
y `fanout_media_ms`. La Tabla H.12 empieza por la mediana del tiempo de respuesta y pone el
throughput en tercer lugar. Se corrigió a mano esa fila del diccionario, sin regenerarlo, y las
tres menciones de este documento. El dataset no cambia, ni su SHA-256. El diccionario pasa de la
SHA-256 `7402627bc248f59a356eb2ed91730a1a21075b6c1e3e40528f5f4e7da3286284` a `5208e8ba1869ca71a7568c00416c3ae0b593f93c45cd69e29187d552da02e82a`, la de la sección 7.

---

## 11. Los datos crudos, intactos

- Los 28 archivos de `runs/r6/` —`corridas.csv` y los 27 de `analisis/`— tienen las mismas
  SHA-256 antes y después de la regeneración (`runs-r6-antes.sha256` = `runs-r6-despues.sha256`).
- Desde `runs/`, `sha256sum -c ../docs/verificacion-6.2.1.sha256` termina con código 0: 1 135 de
  1 135 archivos coinciden con el manifiesto (`manifiesto-6.2.1.txt`). Sin `LC_ALL=C`,
  `sha256sum` escribe «La suma coincide» en lugar de `OK`.

---

## 12. Cómo volver a ejecutarlo

Desde la raíz del repositorio, con `runs/` como en la sección 1. Para no reescribir
`runs/r6/analisis/`, se usa un `--runs-dir` como el de la sección 9:

```
python3 measurement/analyze_series.py r6 --bloques measurement/listas/r6-bloques.csv
python3 measurement/screen_outliers.py r6
python3 measurement/consolidate_dataset.py r6 \
    --sha256-dataset b388f991370e614444705a16fa1aabbf378b97f2625498ce270f641c2b53a3d0 \
    --sha256-cribado 9ed4f65138fc38bebfbeab8cd9c40177f1504c2aaee5e9453deaab648d109bbe \
    --salida <archivo nuevo>
```

El resultado debe dar la SHA-256 de la sección 7.

---

## 13. Índice de las salidas

En `~/r6-verificacion-6.2.3a/` (parte A, HEAD = `be67767`):

| Archivo | Contenido |
|---|---|
| `analisis-A.log` | La salida del análisis de la parte A, sección 1 |
| `analisis-A/`, `analisis-A.sha256` | Los 26 archivos que escribió, y sus SHA-256 |
| `analisis-98d92ec/`, `analisis-98d92ec.sha256` | Los 25 de A2, copiados antes, y sus SHA-256 |
| `archivos-A.txt`, `archivos-ref.txt`, `regresion.txt` | La regresión, sección 4 |
| `comprobaciones.py`, `comprobaciones.txt` | La coherencia, sección 4 |
| `exclusiones.txt` | Las lecturas excluidas, sección 4 |

En `~/r6-verificacion-6.2.3/` (cierre, HEAD = `03374fa`):

| Archivo | Contenido |
|---|---|
| `suite-03374fa.txt` | La suite completa sobre `03374fa`, sección 5 |
| `suite-be67767.txt` | La suite de la parte A, sección 3 |
| `parte-a/` | La regresión, la tabla de bloques, la coherencia y las exclusiones, repetidas sobre `03374fa`, con `comprobaciones.py` y `exclusiones.py`, secciones 2 y 4 |
| `consolidacion-r6.txt`, `r6-dataset.csv` | La unión sobre `r6` y su resultado, secciones 6 y 7 |
| `comprobaciones.py`, `comprobaciones.txt` | Las comprobaciones del dataset final, sección 8 |
| `regeneracion.txt`, `regeneracion-analyze.txt`, `regeneracion-dir.txt`, `regeneracion/` | La reproducibilidad, sección 9 |
| `make_dictionary.py`, `diccionario.txt` | El generador del diccionario y su ejecución, sección 10 |
| `make_dictionary-v1.py`, `r6-diccionario-v1.csv` | La primera versión del generador y del diccionario, sección 10 |
| `runs-r6-antes.sha256`, `runs-r6-despues.sha256`, `manifiesto-6.2.1.txt`, `manifiesto-6.2.1.out` | Los datos crudos, sección 11 |
