# Plan de trabajo — Resultado 6

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de trabajo. No es el cronograma completo del
proyecto; solo cubre R6.

## Enfoque

R6 ejecuta la campaña de medición con los escenarios de R5 —2 versiones × 3 niveles de
concurrencia (N = 1, 10 y 50) × 3 niveles de payload, r = 9, 162 corridas en 3 bloques de 54— y
analiza sus datos con el esquema del anexo H. La campaña corre con el registro de ejecución
(`measurement/session.py`) sobre una revisión congelada, y su documentación se escribe después de
la campaña, para que ninguna sesión cambie de revisión. Este repositorio registra el estado de las
tareas, la congelación y su verificación, y la ejecución de cada bloque.

## Paquetes de trabajo

| ID | Tareas | Horas | Estado |
|---|---|---|---|
| WP 6.1 | 6.1.1 a 6.1.4 | 12 | Cerrado (17 nov 2026) |
| WP 6.2 | 6.2.1 a 6.2.3 | 4 | Cerrado (19 nov 2026) |
| WP 6.3 | 6.3.1 a 6.3.4 | 9.5 | Cerrado (20 nov 2026) |

Los desgloses y las actividades V6.1 y V6.2 reproducen literalmente los identificadores, los
nombres de tarea y las horas del Anexo A del documento de tesis; las horas de cada paquete son la
suma de las de sus tareas.

## Desglose de WP 6.1

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 6.1.1 | Verificar estado inicial del entorno antes de cada sesión de ejecución (total acumulado) | 2 | Cerrada (17 nov 2026); última comprobación el 16 nov 2026, antes del bloque 3 |
| 6.1.2 | Ejecutar la primera mitad de las corridas, en orden aleatorio, con supervisión activa (*) | 4 | Cerrada (17 nov 2026) |
| 6.1.3 | Ejecutar la segunda mitad de las corridas, en orden aleatorio, con supervisión activa (*) | 4 | Cerrada (17 nov 2026) |
| 6.1.4 | Repetir las corridas inválidas en una posición nueva del orden de ejecución (contingencia riesgo 2) | 2 | Cerrada (17 nov 2026), sin corridas |

(*) La nota del Anexo A dice: «Duración sujeta a revisión una vez definido el número de
escenarios y repeticiones en R5». R5 lo definió: 162 corridas, unas 11,3 h de máquina, unas 3,75 h
por bloque (`plan-r5.md`). **Las 4 h + 4 h se mantienen**, porque las sesiones corren sin
intervención y su duración es tiempo de máquina, no de atención.

**Supervisión activa** es, en 6.1.2 y 6.1.3:
- las comprobaciones de la tarea 6.1.1 antes de cada sesión;
- las comprobaciones automáticas del registro de ejecución durante la sesión;
- la revisión de la validez de cada bloque al terminar.

**Las tareas 6.1.2 y 6.1.3 se ejecutan como los tres bloques de J.7** (opción C, decisión del
autor), y no como dos mitades de 81 corridas: se cierran juntas, con un único commit
(«Particularidades de R6»).

## Desglose de WP 6.2

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 6.2.1 | Exportar los datos de k6, del lector de cgroups y de Prometheus y verificar la tasa de captura del 100 % | 1.5 | Cerrada (18 nov 2026); la copia en Google Drive, verificada el 19 nov 2026 |
| 6.2.2 | Detectar y gestionar outliers en el dataset | 1 | Cerrada (18 nov 2026) |
| 6.2.3 | Consolidar y estructurar el dataset final | 1.5 | Cerrada (19 nov 2026) |

## Desglose de WP 6.3

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 6.3.1 | Aplicar análisis descriptivo por escenario y protocolo (tendencia central, dispersión, percentiles) | 3 | Cerrada (19 nov 2026) |
| 6.3.2 | Verificar los supuestos del modelo sobre los residuos y elegir la escala de análisis | 1.5 | Cerrada (19 nov 2026) |
| 6.3.3 | Calcular intervalos de confianza por escenario y análisis de varianza factorial por métrica | 2 | Cerrada (19 nov 2026) |
| 6.3.4 | Redactar resultados e interpretación del análisis estadístico | 3 | Cerrada (20 nov 2026) |

## Actividades de verificación del curso

V6.1 y V6.2 son actividades de verificación del curso y no pertenecen a ningún paquete de trabajo.

| ID | Actividad | Horas | Estado |
|---|---|---|---|
| V6.1 | Autorevisión del dataset consolidado (completitud y calidad) | 1 | Cerrada (19 nov 2026) |
| V6.2 | Autorevisión del análisis estadístico y coherencia de resultados | 1 | Cerrada (20 nov 2026) |

## Orden por dependencia

Los identificadores no indican el orden:

traslados de R5 → 6.1.1 → bloques 1–3 → 6.1.4 → 6.2.1 → 6.2.2 → 6.2.3 → V6.1 → 6.3.1 ∥ 6.3.2 →
6.3.3 → 6.3.4 → V6.2

## Criterios de cierre

- **WP 6.1:** las 162 corridas del diseño están ejecutadas sobre la revisión congelada, y cada uno
  de los 18 escenarios tiene sus 9 réplicas válidas; las corridas inválidas, si las hay, se han
  repetido en la lista final de la tarea 6.1.4.

  Este criterio se redactó al cerrar el paquete, a partir de los nombres de sus tareas y de la
  decisión D10 (entrada 21), y no antes de ejecutarlo.

- **WP 6.2:** la captura del 100 % de las 162 corridas está verificada y los datos crudos están
  protegidos con un manifiesto SHA-256 versionado y copias verificadas (6.2.1); la regla de cribado
  de H.6.8 está aplicada a los 18 escenarios y a las seis variables de respuesta, y cada corrida
  marcada está investigada según H.6.8, con su resultado registrado y sin ninguna exclusión
  automática (6.2.2); el dataset consolidado, con una fila por corrida y los campos fijados en la
  6.2.3, está versionado y se reproduce a partir de los datos crudos con el programa de análisis
  de una revisión registrada (6.2.3); y la autorrevisión V6.1 está hecha.

  Este criterio se registró al iniciar la 6.2.2, después de cerrar la 6.2.1.

- **WP 6.3:** con los guiones versionados en `analysis/`, ejecutados sobre `dataset/r6-dataset.csv`
  en una revisión registrada, y con sus resultados versionados en `results/r6/`, que se reproducen
  byte a byte:
  - el análisis descriptivo por escenario y protocolo de H.6.4, con las descriptivas
    complementarias, está calculado (6.3.1);
  - la escala de cada una de las seis variables de respuesta está elegida con la regla de Box-Cox, y
    sus supuestos, examinados con las cinco pruebas visuales de H.6.7 (6.3.2);
  - los intervalos de H.6.5 por escenario, el análisis de varianza de H.6.6 por variable y la
    sensibilidad de H.6.8 están calculados (6.3.3);
  - y los resultados y su interpretación están redactados en el documento de tesis (6.3.4).

  Este criterio se registró al iniciar el paquete, el 19 nov 2026, antes de ejecutar el análisis
  sobre el dataset de la campaña.

  *Nota al cierre (20 nov 2026).* El criterio no se reescribe. La escala no se eligió con la regla
  de Box-Cox, sino con el paso 1 de H.6.7: el cambio de regla se registró el 19 nov 2026, después
  de ver λ en la primera ejecución, que se detuvo, y antes de ver ninguna diferencia entre
  protocolos (Anexo L, L.1, y «WP 6.3 se inicia el 19 nov 2026», en esta sección).

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
6.1.1 Fija el calentamiento de 140 s en el generador de listas
```

## Particularidades de R6

Única sección que no forma parte del esqueleto común de los planes. Recoge lo que distingue a
este resultado.

**Los traslados de R5 se commitean con el identificador 6.1.1, sin horas propias** (decisión del
autor). Sus horas reales salen de la holgura semanal.

| Asunto trasladado (`plan-r5.md`) | Dónde se atendió |
|---|---|
| El calentamiento de 140 s en `measurement/make_run_list.py` | A1 = `9cc3879`: `WARMUP_S = 140`, `--first-replica` obligatorio y metadato `primera_replica` |
| Las tres listas de bloque de la campaña | A2 = `98d92ec`: `measurement/listas/r6-block1.csv` a `r6-block3.csv` |
| Congelar `domain` y verificar la equivalencia sobre la revisión congelada | A2, verificada el 16 nov 2026 (`verificacion-6.1.1.md`) |
| La lista final de corridas inválidas, con su propia semilla | Tarea 6.1.4 |

**Commits de la 6.1.1.**

| Commit | Contenido |
|---|---|
| `9cc3879` (A1) | Calentamiento de 140 s y `--first-replica` en el generador de listas; `VerificationListTest` comprueba que la sesión sigue aceptando `v531` a `v534`, sin compararlas con el generador. 165 pruebas OK |
| `98d92ec` (A2) | Las tres listas de bloque, reproducidas byte a byte desde A1 |

**Serie y listas.** La campaña es la serie `r6`. Cada bloque tiene su lista, generada con su propia
semilla mediante `--first-replica`, y la numeración de réplicas y posiciones continúa entre
bloques:

| Lista | Réplicas | Semilla | Posiciones | SHA-256 |
|---|---|---|---|---|
| `r6-block1.csv` | 1–3 | 2026111601 | 1–54 | `2360f987cfdf9d17548f66e19b1318556e27a807c2d8ad4c11de247c57a15ecf` |
| `r6-block2.csv` | 4–6 | 2026111602 | 55–108 | `e3efd2bba8ae1046e90f4423b2020ad82d3c28b2e42ab608333344724c3b8ceb` |
| `r6-block3.csv` | 7–9 | 2026111603 | 109–162 | `5e02df9a9b31db16844076f8404372c1480f651e6b2f47e881e578b6ff17cd92` |

La semilla 2026111604 quedó fijada para la lista final de la tarea 6.1.4; no se usó.

**Revisión congelada: A2 = `98d92ec`.** La campaña corre entera sobre A2, y la documentación de
R6 se escribe después de la campaña, en revisiones que solo tocan `docs/` y `CLAUDE.md`. Las listas
que se crearan durante la campaña —la de una sesión abortada o la final de la 6.1.4— irían a
`runs/listas/`, que no se versiona, para no cambiar de revisión (entrada 21).

**Verificación de la congelación (16 nov 2026, 03:35–03:41).** Sobre A2 y con las imágenes de la
campaña pasan las cinco comprobaciones de `verificacion-6.1.1.md`:
- (i) la suite de R2 en las 2 versiones × 3 niveles, con tasa de error funcional del 0 %;
- (ii) el jar de `domain`, idéntico en las ocho imágenes: jar `1cfd7398…`, contenido `cc220afc…`;
- (iii) el grafo de módulos y las dependencias de ejecución de cada versión;
- (iv) la misma longitud y el mismo SHA-256 del cuerpo por id entre versiones, para los ids 1–1000
  y los 10 de referencia, en los tres niveles;
- (v) `domain` sin cambios desde `c688445`.

Dos diferencias de condiciones respecto de la tarea 4.1.10: sin `--no-cache`, porque se verifican
las imágenes de la campaña, de `build_images.py`, y con los límites de `compose.common.yml`. La
configuración del equipo no se aplicó, porque solo la aplica el registro de ejecución.

**Las tareas 6.1.2 y 6.1.3 se cierran con un único commit (opción C, decisión del autor).** «Las
tareas 6.1.2 y 6.1.3 se ejecutan como los tres bloques de J.7 y se cierran con un único commit,
excepción declarada a la regla 2 de la disciplina de commits, con el mismo criterio que las tareas
4.2.2 y 4.2.3 (plan-r4.md). Sus horas no cambian». Los bloques son de 54 corridas y no coinciden con
dos mitades de 81: el bloque 2 contendría corridas de las dos tareas. Es una excepción declarada a
«ningún commit cruza la frontera entre dos tareas» (`CLAUDE.md`, disciplina de commits, regla 2).

**Ejecución: tres sesiones, el 16 nov 2026 (UTC−5).** Cada bloque se ejecutó en una sesión, con
`python3 measurement/session.py r6 measurement/listas/r6-blockN.csv`, sobre A2 y con las imágenes
de la sección anterior. El comando se reconstruye a partir de los metadatos de las corridas, que
registran la serie y la ruta de la lista; no de un registro de la terminal. Horas del inicio de la primera corrida y del fin de la última, de
`runs/r6/corridas.csv`; `lista_sha256`, de los metadatos de cada corrida, un valor por sesión:

| Bloque | Primera corrida | Última corrida | Corridas válidas | `lista_sha256` |
|---|---|---|---|---|
| 1 | 03:47:47 (`r6-p0001`) | 07:50:30 (`r6-p0054`) | 54 de 54 | `2360f987…` |
| 2 | 10:30:18 (`r6-p0055`) | 14:33:20 (`r6-p0108`) | 54 de 54 | `e3efd2bb…` |
| 3 | 15:27:28 (`r6-p0109`) | 19:29:43 (`r6-p0162`) | 54 de 54 | `5e02df9a…` |

**Duración.** Estimada en R5: unas 11,3 h de máquina, unas 3,75 h por bloque, con 40 s de
sobrecarga por corrida (`plan-r5.md`). Real: unas 12,1 h, unas 4 h 03 min por bloque, con unos
60 s de sobrecarga media por corrida. Las horas de 6.1.2 y 6.1.3 no cambian (nota (*)).

**Revisión de la validez tras cada bloque.** Las 54 corridas de cada bloque son válidas, con sus
tres réplicas de cada escenario. Por bloque, de `runs/r6/analisis/`:

| Bloque | Réplicas | Mínimo de respuestas 200 en la medición | Margen mínimo de memoria frente a 1 GiB | Lecturas de memoria excluidas |
|---|---|---|---|---|
| 1 | 1–3 | 38 276 | 369,7 MiB | 8 |
| 2 | 4–6 | 38 163 | 382,5 MiB | 1 |
| 3 | 7–9 | 38 552 | 369,6 MiB | 4 |

**Revisión de la validez de la serie completa.**
- 162 corridas válidas, sin causas de invalidez; 9 réplicas válidas por escenario, las réplicas
  1–9, una vez cada una; posiciones 1–162.
- Captura del 100 % (H.5.4) en las 162 (`indicador_r4.csv`).
- 0 vencimientos, 0 errores, 0 estrangulamiento y 0 incidencias del lector; balance de flujo
  exacto en las 162.
- Ningún aborto por Δ: catalog e inventory declararon al arrancar el nivel pedido en las 162.
- Mínimo de 38 163 respuestas 200 en la fase de medición (`r6-p0060`).
- `max` y `oom_kill` a 0 en todos los contenedores; margen mínimo de memoria de 369,6 MiB respecto
  de 1 GiB, por `memory.current` (`r6-p0119`, orquestador).
- La misma revisión, la misma suma de `domain`, la misma imagen base, el mismo kernel y los mismos
  límites en las 162 corridas, con una procedencia por versión: los ids de las imágenes de cada
  versión son propios, el del lector incluido (observación b).
- Tres valores de `lista_sha256`, uno por sesión.

**Observaciones.**
- **a) k6 frente al orquestador.** El criterio de saturación de k6 se cumple en las 162 corridas.
  La celda más ajustada es gRPC con N = 50 y payload pequeño, con márgenes de 2,25 a 4,17 puntos
  (`r6-p0023` y `r6-p0076`).
- **b) La imagen del lector tiene un id distinto en cada versión.** Difieren solo en la etiqueta
  `com.docker.compose.project`, que pone Compose; las capas son las mismas
  (`verificacion-6.1.1.md`, §5).
- **c) Dos réplicas de gRPC con N = 50 y payload grande se separan de las otras siete:**
  `r6-p0071-grpc-c50-grande-r4` y `r6-p0143-grpc-c50-grande-r8`, de bloques distintos (2 y 3), con
  throughput y CPU del orquestador casi idénticos entre sí. Son válidas, y su tratamiento queda para
  la tarea 6.2.2, con la regla de outliers que se aplique a toda la serie.
- **d) Lecturas de memoria excluidas** por la regla de la entrada 38: 13 en la serie, en 10
  corridas —3 del orquestador, 6 de catalog, 4 de inventory y 0 de pricing—
  (`comprobaciones.csv`). No invalidan ninguna corrida.
- **e) El análisis da el calentamiento propuesto como «indeterminado»** (`calentamiento.csv`): tres
  trayectorias de memoria sin codo. La regla oficial, con l_max = 60, declara sin codo todo codo por
  encima de l_max − 5 = 55 s. Las tres son las de R5:
  - pricing gRPC con N = 1 y payload grande, la que fijó los 140 s (138 s en `v533`);
  - pricing REST en esa celda, que dio 69 s en `v533`;
  - el orquestador REST con N = 50 y payload grande, la trayectoria no estacionaria.

  No cambia el calentamiento.
- **f) Bytes por respuesta.** La respuesta del orquestador al id 1 mide 231, 20 231 y 200 231 B
  con `pequeno`, `mediano` y `grande` (`verificacion-6.1.1.md`, §4.5), con una diferencia exacta de
  2·Δ. El Anexo J, J.9, informa 359, 20 376 y 200 552 B por respuesta medidos en k6; las medias de
  `bytes_k6.csv` de `r6` son 359,14, 20 376,14 y 200 552,14 B, las cifras de J.9. Son medidas
  distintas.
- **g) Disco.** Las corridas ocupan 22,5 GiB exactos (24 180 551 680 B) en `runs/r6-p0*`, en la
  partición de `/home`. La partición de Docker, `/`, tenía 14 GiB libres al terminar la campaña
  (`df -h`). Antes, el reporte de la sesión de verificación (16 nov 2026, antes del bloque 1) indicó
  14 GB libres en `/`; el autor observó 14 GiB libres después del bloque 1, y la revisión del
  bloque 2 indicó 14 GiB. Ninguna de esas dos salidas se conservó en archivo.

**Datos de la serie.** No están versionados: `runs/` está en `.gitignore`. Cada corrida está en
`runs/r6-p<posición>-…/`, con su fila en `runs/r6/corridas.csv`, y el análisis de la serie, en
`runs/r6/analisis/`, escrito por `python3 measurement/analyze_series.py r6`.

**La tarea 6.1.4 se cierra sin corridas.** No hubo corridas inválidas ni sesiones abortadas en
ninguno de los tres bloques, de modo que no hubo nada que repetir:
- no se generó la lista final de la tarea, y la semilla 2026111604, fijada para ella, no se usó;
- la herramienta propuesta en la sesión de la 6.1.1, `final_list.py`, cuyo diseño aprobó el autor y
  que no se implementó: no hacía falta, y escribirla sin usarla añadiría al repositorio código sin
  verificar en uso. Su regla de selección aprobada: una corrida por cada (versión, N, payload,
  réplica) con al menos una fila no válida y ninguna válida, conservando la réplica original, con
  las corridas abortadas contadas como no válidas, barajada con la semilla 2026111604 y con
  posiciones desde 163.

**WP 6.1 cerrado (17 nov 2026)** sobre la serie `r6` y la revisión A2 = `98d92ec`: las 162 corridas
del diseño, válidas, con 9 réplicas válidas por escenario. Lo siguiente es WP 6.2.

**La tarea 6.2.1 se cierra el 18 nov 2026** (`verificacion-6.2.1.md`), sin recalcular ninguna
métrica ni ejecutar el análisis:
- los datos de las 162 corridas están completos y en el formato de H.5.3, comprobado línea a línea
  en las 162 y con los tipos en una muestra de una corrida por celda;
- la captura es del 100 % (H.5.4) en las 162, de `indicador_r4.csv` y los metadatos de cada
  corrida, con las salidas del análisis generadas sobre A2;
- los datos crudos quedan identificados por el manifiesto `verificacion-6.2.1.sha256`, de los
  1 134 archivos de las carpetas de corrida y `r6/corridas.csv`, sin `r6/analisis/`, que es
  derivado;
- la copia, `r6-campana-98d92ec.tar.gz`, verificada por extracción, está dividida en 12 partes,
  cuyos MD5 se versionan en `verificacion-6.2.1.md5`. Hay una copia en USB, del 18 nov 2026,
  verificada por el autor. La copia en Google Drive, en una carpeta privada de la cuenta PUCP del
  autor, se registró el 19 nov 2026 en un commit posterior con el identificador 6.2.1, verificada
  por descarga: `md5sum -c` coincide en las 12 partes descargadas y su concatenación reproduce la
  SHA-256 del archivo completo (`verificacion-6.2.1.md`, sección 6.5).

**La tarea 6.2.2 se cierra el 18 nov 2026** (`verificacion-6.2.2.md`), sin excluir ni invalidar
ninguna corrida:
- la regla de cribado de H.6.8, con el intervalo cerrado y solo las corridas válidas, está
  implementada en `measurement/screen_outliers.py` (A = `5c7e653`) y aplicada a los 18 escenarios
  y a las seis variables de respuesta del dataset de la 6.2.3: marca 35 corridas, con 70 marcas en
  972 pares, `r6-p0071` y `r6-p0143` entre ellas. La regla se fijó después de observar esas dos
  (observación c);
- el número de marcas es una propiedad de la MAD con 9 réplicas, y no cambia la regla;
- cada corrida marcada está investigada con los criterios de validez de H.2.5, el estrangulamiento,
  los límites de los contenedores, el estado del equipo y la procedencia, frente a A2, con los
  guiones de `docs/verificacion-6.2.2/` y un control negativo de seis alteraciones: ninguna tiene
  un error experimental;
- las 35 se conservan (H.6.8). Cómo se aplica «el análisis se informa con ella y sin ella» a 35
  corridas conservadas se fija al iniciar WP 6.3, antes de mirar las diferencias entre protocolos.

**La tarea 6.2.3 se cierra el 19 nov 2026** (`verificacion-6.2.3.md`):
- `measurement/analyze_series.py` escribe `dataset_corridas.csv`, una fila por corrida con 57
  columnas, con las definiciones del autor registradas en la verificación (parte A, `be67767`); los
  25 archivos que escribía el análisis de A2 siguen idénticos byte a byte, y el dataset es coherente
  con las demás salidas;
- `measurement/consolidate_dataset.py` (`03374fa`) le añade la marca del cribado de la 6.2.2,
  `cribado_marcada` y `cribado_variables`, tras comprobar las SHA-256 de sus dos entradas;
- el dataset final de la campaña está versionado en `dataset/r6-dataset.csv`, 162 filas y 59
  columnas, con SHA-256 `7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c`, y su
  diccionario de columnas, con unidad, definición y origen de cada una, en
  `dataset/r6-diccionario.csv`;
- las 57 columnas son las de `dataset_corridas.csv`, campo a campo, y la marca es la de las 35
  corridas de la 6.2.2, con las mismas variables;
- los tres archivos se reproducen desde los datos crudos con los programas de `03374fa`, con las
  mismas SHA-256, y los datos crudos siguen intactos frente al manifiesto de la 6.2.1.

**La actividad V6.1 se cierra el 19 nov 2026.** La hizo el autor con el asistente del chat, y se
repitió con un guion propio, `docs/verificacion-v6.1/self_review.py`, de solo lectura y sobre
`dataset/r6-dataset.csv` (SHA-256 `7143103b…5c5c`), con los mismos resultados:
- completitud: 162 filas y 59 columnas, con la cabecera del diccionario en su orden y ninguna celda
  vacía ni NA; las 162 válidas y con captura; los 18 escenarios con las réplicas 1–9 y las
  posiciones 1–162, una vez cada una; `id_corrida`, el bloque y la marca del cribado, coherentes con
  sus campos (35 corridas marcadas y 70 marcas); y las lecturas de memoria excluidas en la fase, 5
  en 5 corridas, las de `verificacion-6.2.3.md`, sección 4;
- relaciones entre columnas, en las 162 corridas: percentiles ordenados; media de R ≥ fan-out;
  cada rama ≤ fan-out; N_ef ≤ N; 0 ≤ U ≤ 1 en los siete contenedores; D, memoria y Z positivas;
  máximo de memoria ≥ media, por servicio y en la suma;
- identidades, en las 162 corridas, con un error relativo máximo de 8,1·10⁻¹⁴: D = U · ncpu / X en
  los siete contenedores, con el número de CPU de `deploy/compose.common.yml`; `d_suma_servicios_ms`
  como suma de las cuatro D de servicio; N_ef = X · R, y Z = N / X − R. Las dos últimas están
  definidas con todas las solicitudes de la fase, y se comprueban con X y R de las respuestas 200,
  que coinciden porque la serie no tiene errores ni vencimientos;
- deriva de la memoria del sistema: medianas de las 9 réplicas de 27,6 MiB/min en gRPC con N = 1
  y payload pequeño (1,45 % por minuto, la mediana de la pendiente entre la de la memoria; 1,44 %
  como mediana de los porcentajes de cada corrida), 17,3 en REST con N = 50 y payload grande y 6,8
  en REST con N = 1 y payload mediano; en los otros 15 escenarios, medianas de menos de 0,2 % por
  minuto (la mayor, 0,19 %, en gRPC con N = 50 y payload grande), aunque algunas corridas sueltas
  llegan a 0,37 % (gRPC con N = 1 y payload grande).

Un control negativo, sobre una copia del dataset con siete alteraciones deliberadas y fuera del
repositorio, hizo fallar cada tipo de comprobación.

**WP 6.2 cerrado (19 nov 2026).** Lo siguiente es WP 6.3.

**WP 6.3 se inicia el 19 nov 2026.** El análisis está en `analysis/`, en R base y MASS (R 4.6.1,
MASS 7.3-66), con sus pruebas en `analysis/tests/`, y escribe en `results/r6/`. Las decisiones del
método se fijaron antes de ejecutarlo sobre el dataset de la campaña, salvo la regla de escala, que
se cambió después de la primera ejecución, como se registra abajo. Las seis variables se
presentan en el orden de la Tabla H.12: mediana del tiempo de respuesta, percentil 99,
throughput, demanda de CPU del sistema, memoria media del sistema y tiempo medio del fan-out.

Decisiones del autor:
- **Escala (H.6.7).**
  - *Regla inicial, fijada al iniciar el paquete.* Box-Cox (`MASS::boxcox`) sobre el modelo
    factorial completo, con λ estimado y su intervalo de confianza del 95 %. Si el intervalo
    incluye 1, no se transforma; si no, se usa el valor simple de {−1, −0,5, 0, 0,5, 2} que esté
    dentro del intervalo y más cerca de λ estimado; si ninguno está dentro, el análisis se detiene
    y se reporta.
  - *La primera ejecución se detuvo* (19 nov 2026, sobre `49e0f32`). La regla solo eligió escala
    para el throughput: la raíz, con λ = 0,63 e intervalo [0,48; 0,78]. En la mediana y el
    percentil 99 de R, la demanda de CPU y el fan-out, ningún valor simple caía dentro del
    intervalo; en la memoria, el intervalo no quedaba acotado por abajo en [−10, 10]. Con 162
    corridas, Box-Cox estima λ con mucha precisión, con intervalos de ±0,07 a ±0,14 en esas cuatro
    variables, y un intervalo tan estrecho rara vez contiene alguno de los valores simples, que
    distan 0,5 entre sí. Las salidas de esa ejecución, sin versionar, se borraron.
  - *Cambio de regla: decisión del autor del 19 nov 2026, tomada después de ver λ y antes de ver
    las diferencias entre protocolos de H.6.5 y H.6.6.* La escala se elige con el paso 1 de H.6.7,
    que es su criterio —«se grafica la desviación estándar de las réplicas de cada combinación
    frente a su media; la forma de la relación indica la transformación; si la desviación crece en
    proporción a la media, corresponde el logaritmo» (Jain, 1991, Tabla 15.9, p. 262)—, hecho
    cuantitativo:
    1. regresión de log(desviación estándar) sobre log(media) en las 18 combinaciones,
       s ∝ media^b, con b estimado y su intervalo de confianza del 95 %, con t de 16 grados de
       libertad;
    2. candidatos de la Tabla 15.9: b = 0 (sin transformar, λ = 1), 0,5 (raíz, λ = 0,5),
       1 (logaritmo, λ = 0), 1,5 (λ = −0,5) y 2 (inversa, λ = −1). Si el intervalo de b incluye 1,
       se usa el logaritmo; si no, el candidato dentro del intervalo más cercano a b estimado; si
       ninguno está dentro, el análisis se detiene;
    3. Box-Cox se mantiene como paso 2 y se informa: λ estimado, su intervalo, la caída de la
       log-verosimilitud en el λ elegido y si este queda dentro del intervalo.

    Antes del cambio se habían visto los perfiles de Box-Cox y las figuras de desviación frente a
    media de la primera ejecución, con la media de algunas combinaciones de cada versión, y
    ninguna diferencia de H.6.5 ni ningún efecto de H.6.6.
- **Sensibilidad (H.6.8).** «El análisis se informa con ella y sin ella» se aplica a las 35
  corridas marcadas repitiendo H.6.5 y H.6.6 sin ellas, por variable: el análisis de cada variable
  excluye solo las corridas cuya `cribado_variables` contiene esa variable. El diseño queda
  desequilibrado: sumas de cuadrados de tipo III, con contrastes de suma, y el porcentaje de
  variación se calcula con esas sumas. Se informa si cambia el signo de alguna diferencia por
  escenario, su significancia o el porcentaje de cada efecto.
- **Memoria.** Tabla de la pendiente de la memoria del sistema y de cada servicio por escenario
  (mediana, mínimo y máximo de las 9 réplicas, en MiB/min y en porcentaje de la media por minuto).
  REST con N = 50 y payload grande se informa como no estacionaria, con su pendiente (H.5.2); la
  deriva de los demás escenarios se declara como limitación y no cambia el análisis.
- **Grados de libertad de H.6.5.** El procedimiento de observaciones no pareadas de Jain (1991,
  §13.4.2, pp. 209–210): la diferencia de medias y su error estándar, los de Welch, y el número
  efectivo de grados de libertad de Jain,
  ν = (s_a²/n_a + s_b²/n_b)² / [(1/(n_a+1))·(s_a²/n_a)² + (1/(n_b+1))·(s_b²/n_b)²] − 2. Es el
  cálculo de `unpaired_ci` de `measurement/analyze_series.py` (D-410), y el intervalo es el mismo:
  ν se redondea hacia abajo y t[0,975; ν] sale de la misma tabla, de 1 a 30, con la convención de
  la entrada 5 (D-394).

Decisiones de implementación, aprobadas por el autor en la revisión de los guiones:
- la transformación es la forma de Box-Cox, (y^λ − 1)/λ, o log y con λ = 0, creciente en y, para
  que el signo de REST − gRPC conserve su sentido en cualquier escala; los porcentajes y las F no
  dependen de la forma;
- ν se calcula en coma flotante y se redondea hacia abajo con una tolerancia de 10⁻⁹, para que un
  ν que vale exactamente un entero no pierda un grado, como `analyze_series.py` con fracciones
  exactas; los intervalos de H.6.4 (t de 8 grados) y de los efectos de H.6.6 (t de 144) usan el
  cuantil exacto, `qt`, porque sus grados de libertad son enteros;
- el paso 1 de la escala usa la media y la desviación estándar, con n − 1, de las 9 réplicas de
  cada combinación, las de H.6.4, con logaritmos naturales; un empate entre dos candidatos detiene
  el análisis, como la falta de candidato. Además de la figura de la desviación estándar frente a
  la media, se dibuja la misma relación en ejes logarítmicos, con la recta ajustada;
- λ de Box-Cox se busca en [−10, 10], con una rejilla de 0,01 que se refina con `optimize` y
  `uniroot`; un extremo del intervalo que la rejilla no alcanza se informa como NA;
- la sensibilidad usa la escala elegida con las 162 corridas;
- las desviaciones típicas de los efectos son las de Jain, y el guion principal las compara con los
  errores estándar de `lm` con contrastes de suma, y se detiene si difieren.

**Las tareas 6.3.1, 6.3.2 y 6.3.3 se cierran el 19 nov 2026** (`verificacion-6.3.md`), con el
análisis ejecutado sobre `0396fa3` y sus resultados versionados en `results/r6/`:
- 6.3.1: el descriptivo de H.6.4 y las 27 descriptivas complementarias, por escenario y protocolo;
- 6.3.2: la escala de las seis variables es el logaritmo, elegida con la regla del paso 1 de H.6.7
  tras el cambio de regla registrado arriba, posterior a ver λ y anterior a ver las diferencias
  entre protocolos; Box-Cox se informa como contraste, y las cinco pruebas visuales están
  descritas;
- 6.3.3: los intervalos de H.6.5 por escenario, el análisis de varianza de H.6.6 por variable, la
  sensibilidad de H.6.8 y las pendientes de la memoria;
- las 170 pruebas de `analysis/tests/` pasan sobre `0396fa3`, y una segunda ejecución reproduce
  los resultados byte a byte, salvo `procedencia.csv`.

**Commits de corrección de cifras de la 6.3.3.** Cifras de `verificacion-6.3.md` que no salían
del valor completo de `results/r6/` con `round` de R; ninguno toca `results/r6/`:

| Commit | Contenido |
|---|---|
| `503493e` | Redondeo de razones e intervalos de H.6.5 y de porcentajes de H.6.6, y la regla de redondeo declarada al principio |
| `212364b` | Rango de las medias en la elección de la escala |
| `35ad876` | Semiancho del intervalo de λ, 0,07–0,16, y F de la interacción AC de la memoria, 9,80; los encontró V6.2 |
| `f7fe0e3` | Deriva por worker de gRPC con N = 1 y payload pequeño, de 9,05 a 9,19 MiB/min; la encontró V6.2 |

**La tarea 6.3.4 se cierra el 20 nov 2026.** Los resultados y su interpretación están redactados
en el documento de tesis, fuera del repositorio: el capítulo 6 y los anexos K («Reporte de
ejecución de la campaña experimental») y L («Resultados del análisis estadístico»).

**La actividad V6.2 se cierra el 20 nov 2026** (`verificacion-v6.2.md`). Contrastó con
`results/r6/`, `dataset/r6-dataset.csv` y los documentos de verificación once afirmaciones del
capítulo 6 y todas las cifras de los anexos K y L:
- el primer contraste dio tres afirmaciones del capítulo incorrectas —la diferencia mínima de la
  memoria, el CV máximo de REST y la deriva máxima de la memoria—, y cuatro frases de los anexos
  correctas solo al redondear o imprecisas; el autor las corrigió, y el segundo contraste, sobre el
  texto final, no encontró ninguna diferencia;
- las 26 tablas de datos del anexo L, regeneradas fila a fila, y las 70 marcas de la Tabla K.6,
  recalculadas desde el dataset, coinciden;
- con sus guiones, en `docs/verificacion-v6.2/`, encontró además una frase del anexo K inexacta
  por worker, que el autor corrigió;
- encontró tres cifras erróneas en `verificacion-6.3.md`, corregidas en `35ad876` y `f7fe0e3`.

**WP 6.3 cerrado (20 nov 2026).** Con él, R6 queda cerrado.
