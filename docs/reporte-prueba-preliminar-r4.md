# Reporte de prueba preliminar de validación — R4

Medio de verificación de R4, junto con los archivos de configuración de las herramientas de
medición (`plan-r4.md`, «Enfoque»). Cierra las tareas 4.2.2 y 4.2.3 y recoge los resultados de
la sesión preliminar `v422`, cuyo método fija la entrada 37 de `decisiones-pendientes.md`. Lo
revisa el autor en la actividad V4.1.

Todas las cifras salen de ejecuciones reales: la sesión `v422`, lanzada por el autor el 26 y
27 oct 2026 sobre `8958dd5`, y su análisis, ejecutado el 27 oct 2026 sobre la misma revisión y con
el árbol limpio. Este documento se commitea después, en una revisión que solo añade documentación.
Los datos no se versionan (sección 13).

---

## 1. Objetivo e indicador de R4

La prueba preliminar comprueba que la infraestructura de medición captura lo que el anexo H
espera, en las dos versiones y en los niveles de concurrencia que usará la campaña, y fija los
parámetros que el anexo dejó pendientes de R4: el intervalo de muestreo (H.5.1), la duración del
calentamiento (H.5.2) y la aceptación de los límites de memoria.

**Indicador de R4** (criterio de cierre de WP 4.2, `plan-r4.md`): cada corrida con captura, en las
dos versiones, cumple la regla de registros esperados de H.5.4, con el 100 % de los registros
esperados y ningún valor nulo.

---

## 2. Configuración

| | |
|---|---|
| Revisión | `8958dd5e4477c92ee8e90f5255ed015509ccc9a7`, la misma en las 24 filas de `corridas.csv` |
| Imágenes | construidas con `measurement/build_images.py` sobre `8958dd5`; `imagen` = `sha256:49e21e16…` y `suma_domain` = `be043c74…` en todas las corridas |
| Sistema | kernel 7.0.0-38-generic, Docker 29.8.1, Compose 5.5.1, Python 3.12.3 |
| Equipo, al empezar y al terminar cada corrida | `intel_pstate` activo, regulador `performance` en todas las CPU, `no_turbo` = 1, `user.slice` en 16–19 y `writeback` con la máscara `f0000` (CPU 16–19); idéntico en las 24 corridas |
| Conjuntos de CPU y memoria | orquestador 8–11, catalog 0–1, inventory 2–3, pricing 4–5, 1 GiB sin swap cada uno; k6 12–15 y 1 GiB; Prometheus 6–7 y 256 MiB; lector 6–7 y 128 MiB; sin cuota de CPU (`cpu.max` = `max`) |
| JVM | `-XX:+UseG1GC -Xms512m -Xmx512m -XX:+ExitOnOutOfMemoryError`, sin `AlwaysPreTouch` |
| Lista | `runs/listas/v422.csv`, SHA-256 `73e6a5f3d0beccacdd7d42506b894561809eae6f3680ba1331bb95f03132cc90`, el mismo que registran los metadatos de cada corrida; orden generado con `random.Random(20261026).shuffle` (entrada 37, decisión 6) |
| Duraciones | calentamiento de 30 s, medición de 60 s y cierre de 10 s; payload `base` |
| Sesión | de las 23:30 del 26 oct a las 00:28 del 27 oct 2026 (UTC−5) |

Las 24 posiciones coinciden una a una con la tabla de la decisión 6 de la entrada 37: 18 corridas
con captura (REST y gRPC × N = 1, 10 y 50 × réplicas 1–3) y 6 sin captura (REST y gRPC × N = 10 ×
réplicas 1–3).

---

## 3. Las 24 corridas y su validez

Las 24 corridas terminaron como `completada` y son válidas, sin ninguna causa de invalidez. La
tasa de error de la fase de medición es del 0 % en todas: todas las solicitudes de la fase
dieron 200.

| Corrida | Captura | Solicitudes en la medición | X (200/s) | Válida |
|---|---|---|---|---|
| `v422-p0001-rest-c50-base-r2` | sí | 380 520 | 6 342,0 | sí |
| `v422-p0002-grpc-c10-base-r2` | no | 837 174 | 13 952,9 | sí |
| `v422-p0003-grpc-c50-base-r3` | sí | 1 007 891 | 16 798,2 | sí |
| `v422-p0004-rest-c10-base-r2` | sí | 348 939 | 5 815,6 | sí |
| `v422-p0005-rest-c10-base-r1` | sí | 346 533 | 5 775,6 | sí |
| `v422-p0006-rest-c1-base-r2` | sí | 128 089 | 2 134,8 | sí |
| `v422-p0007-grpc-c1-base-r3` | sí | 199 848 | 3 330,8 | sí |
| `v422-p0008-rest-c10-base-r3` | sí | 342 756 | 5 712,6 | sí |
| `v422-p0009-rest-c50-base-r3` | sí | 377 272 | 6 287,9 | sí |
| `v422-p0010-grpc-c10-base-r2` | sí | 832 677 | 13 878,0 | sí |
| `v422-p0011-grpc-c10-base-r3` | sí | 830 304 | 13 838,4 | sí |
| `v422-p0012-rest-c10-base-r3` | no | 348 913 | 5 815,2 | sí |
| `v422-p0013-grpc-c10-base-r1` | sí | 829 263 | 13 821,0 | sí |
| `v422-p0014-grpc-c1-base-r1` | sí | 203 057 | 3 384,3 | sí |
| `v422-p0015-grpc-c50-base-r2` | sí | 1 007 077 | 16 784,6 | sí |
| `v422-p0016-grpc-c10-base-r1` | no | 828 346 | 13 805,8 | sí |
| `v422-p0017-grpc-c10-base-r3` | no | 839 581 | 13 993,0 | sí |
| `v422-p0018-rest-c1-base-r3` | sí | 129 154 | 2 152,6 | sí |
| `v422-p0019-grpc-c50-base-r1` | sí | 1 004 588 | 16 743,1 | sí |
| `v422-p0020-rest-c1-base-r1` | sí | 128 245 | 2 137,4 | sí |
| `v422-p0021-rest-c10-base-r2` | no | 348 347 | 5 805,8 | sí |
| `v422-p0022-rest-c50-base-r1` | sí | 373 921 | 6 232,0 | sí |
| `v422-p0023-grpc-c1-base-r2` | sí | 201 522 | 3 358,7 | sí |
| `v422-p0024-rest-c10-base-r1` | no | 350 820 | 5 847,0 | sí |

Las seis corridas sin captura registran `modo_captura` = `no` y los once criterios no evaluados
de la entrada 37; las 18 con captura, la lista vacía. Ningún contenedor registró estrangulamiento
de CPU, y el lector no anotó ninguna incidencia.

---

## 4. Indicador de R4

`indicador_r4.csv`: las nueve comprobaciones de captura de cada corrida con captura.

Qué comprueba cada columna de `indicador_r4.csv`, numeradas tras `id_corrida`
(`analyze_series.py`, `indicator` e `INDICATOR_CHECKS`). Ninguna abre los archivos de captura:
la 1 se lee de `corridas.csv` y las demás, de los metadatos que escribió el registro de ejecución.

1. `valida`: el veredicto de la corrida en `corridas.csv`. No figura en la tabla.
2. `series_contenedores`: en `contenedores_<id>.csv`, las lecturas de cada contenedor, archivo
   y campo dentro de [`t_inicio_us`, `t_fin_us`] frente a ⌊duración / 1 s⌋, con ±1 lectura, y
   los siete contenedores presentes.
3. `series_orquestador`: la misma regla en `orquestador_<id>.csv`, para cada métrica y
   etiquetas, con las 25 series presentes.
4. `validador_contenedores`: código de salida 0 de `validate_capture.py` sobre
   `contenedores_<id>.csv`.
5. `validador_orquestador`: lo mismo sobre `orquestador_<id>.csv`.
6. `validador_solicitudes`: lo mismo sobre `solicitudes_<id>.csv`, con las solicitudes enviadas.
7. `filas_igual_http_reqs`: filas de `solicitudes_<id>.csv` igual a las enviadas, sin tolerancia.
8. `balance_de_flujo`: respuestas 200 de k6 frente al aumento de
   `scattergather_fanout_seconds_count` entre P_pre y P_post, con diferencia 0.
9. `sin_campos_vacios`: la línea «b) Campos vacíos: pasa» en la salida de los tres validadores.

- La 7 repite la comprobación a) del validador de solicitudes, y la 9, la b) de los tres
  validadores: ambas son redundantes con las columnas 4 a 6.
- Las columnas 2 y 3 no son redundantes con la 4 y la 5: miden contra la ventana de
  `corridas.csv` con ±1 lectura, y los validadores, la presencia exacta en cada pasada del
  archivo.
- `valida` no entra en la línea final, que solo usa las columnas 2 a 9 (D-411).
- En las 18 corridas con captura hay 567 pares distintos de contenedor, archivo y campo en
  `contenedores_<id>.csv`, 7 contenedores × 81, y 25 de métrica y etiquetas en
  `orquestador_<id>.csv`, las 24 series del orquestador más `up`.

| Corrida | Series de contenedores | Series del orquestador | Validador de contenedores | Validador del orquestador | Validador de solicitudes | Filas = `http_reqs` | Balance de flujo | Sin campos vacíos |
|---|---|---|---|---|---|---|---|---|
| `p0001-rest-c50-r2` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0003-grpc-c50-r3` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0004-rest-c10-r2` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0005-rest-c10-r1` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0006-rest-c1-r2` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0007-grpc-c1-r3` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0008-rest-c10-r3` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0009-rest-c50-r3` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0010-grpc-c10-r2` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0011-grpc-c10-r3` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0013-grpc-c10-r1` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0014-grpc-c1-r1` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0015-grpc-c50-r2` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0018-rest-c1-r3` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0019-grpc-c50-r1` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0020-rest-c1-r1` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0022-rest-c50-r1` | sí | sí | sí | sí | sí | sí | sí | sí |
| `p0023-grpc-c1-r2` | sí | sí | sí | sí | sí | sí | sí | sí |

Línea final: `todas_las_corridas_con_captura` = **sí**. Las 18 corridas, nueve REST y nueve gRPC,
cumplen el 100 % de los registros esperados sin valores nulos.

---

## 5. Sobrecarga de la captura

`sobrecarga.csv`, con N = 10 y el método de la entrada 37, decisión 4. La reducción es
(media_no − media_si) / media_no, y sus extremos, los del intervalo de la diferencia divididos
entre la misma media.

| | REST | gRPC |
|---|---|---|
| n con captura / sin captura | 3 / 3 | 3 / 3 |
| X con captura: media (desv.) | 5 767,9 (51,9) | 13 845,8 (29,2) |
| X sin captura: media (desv.) | 5 822,7 (21,6) | 13 917,2 (98,6) |
| Diferencia (sin − con) · s | 54,7 · 32,48 | 71,4 · 59,36 |
| ν → usado · t[0,975; ν] | 3,342 → 3 · 3,182 | 2,695 → 2 · 4,303 |
| IC 95 % de la diferencia | −48,6 a 158,1 | −184,0 a 326,8 |
| **Reducción [IC 95 %]** | **0,94 % [−0,83 %, 2,71 %]** | **0,51 % [−1,32 %, 2,35 %]** |
| Resultado frente al 5 % de H.5.1 | cumple | cumple |
| Media de las medianas de R, con / sin captura | 1,590 / 1,576 ms | 0,572 / 0,568 ms |
| Utilización del lector, en su conjunto de CPU | 0,121 % | 0,122 % |
| Utilización de Prometheus, en su conjunto de CPU | 0,055 % | 0,086 % |

El extremo superior de la reducción queda por debajo del 5 % en las dos versiones: el intervalo
de muestreo de 1 s se mantiene. No hizo falta la segunda ronda del resultado no concluyente ni
añadir N = 50.

---

## 6. Calentamiento

`calentamiento.csv`, con el método de la entrada 37, decisión 5: trayectorias de 90 s desde L0,
promediadas entre las 3 réplicas, l_max = 60. Codo de cada trayectoria, en segundos:

| Versión, N | R | Orquestador | catalog | inventory | pricing |
|---|---|---|---|---|---|
| REST, 1 | 27 | 45 | 30 | 34 | 39 |
| REST, 10 | 18 | 50 | 53 | 54 | 20 |
| REST, 50 | 19 | 16 | 32 | 40 | 51 |
| gRPC, 1 | 17 | 42 | 33 | 32 | 32 |
| gRPC, 10 | 13 | 31 | 47 | 51 | 51 |
| gRPC, 50 | 15 | 36 | 42 | 45 | 45 |

Ninguna trayectoria sale «sin codo» ni «sin transitorio». El codo máximo es 54 s (REST, N = 10,
inventory), a 1 s del umbral de «sin codo» (l_max − 5 = 55). **Calentamiento propuesto: 55 s.**
rc(l_max) vale entre −0,59 y −0,83 para R, entre 0,025 y 0,043 para la memoria de los
orquestadores y entre 0,087 y 0,176 para la de los workers.

Los codos de R (13–27 s) quedan dentro de los 30 s de calentamiento de la sesión; los de la
memoria, en 22 de 24 trayectorias, después. Qué los produce, en la sección 12.

---

## 7. Rendimiento por versión y N

Media de las 3 réplicas y, entre corchetes, su rango. X y las medidas de R, solo con respuestas
200; utilización como fracción del conjunto de CPU; D, la CPU del orquestador por solicitud 200.

| Versión, N | X (200/s) | Mediana de R (ms) | p99 de R (ms) | U orquestador | D orquestador (ms) |
|---|---|---|---|---|---|
| REST, 1 | 2 142 [2 135–2 153] | 0,395 [0,394–0,396] | 0,551 [0,544–0,561] | 50,2 [49,3–50,8] % | 0,938 [0,917–0,952] |
| REST, 10 | 5 768 [5 713–5 816] | 1,590 [1,574–1,608] | 3,419 [3,386–3,443] | 97,0 [96,8–97,2] % | 0,673 [0,667–0,680] |
| REST, 10 sin captura | 5 823 [5 806–5 847] | 1,576 [1,567–1,582] | 3,304 [3,276–3,340] | — | — |
| REST, 50 | 6 287 [6 232–6 342] | 7,683 [7,609–7,754] | 13,409 [13,360–13,505] | 98,6 [98,5–98,6] % | 0,627 [0,622–0,633] |
| gRPC, 1 | 3 358 [3 331–3 384] | 0,227 [0,224–0,229] | 0,355 [0,348–0,363] | 28,7 [27,8–29,2] % | 0,342 [0,329–0,351] |
| gRPC, 10 | 13 846 [13 821–13 878] | 0,572 [0,570–0,573] | 1,659 [1,656–1,664] | 88,9 [88,8–88,9] % | 0,257 [0,256–0,257] |
| gRPC, 10 sin captura | 13 917 [13 806–13 993] | 0,568 [0,565–0,575] | 1,651 [1,641–1,671] | — | — |
| gRPC, 50 | 16 775 [16 743–16 798] | 2,317 [2,313–2,325] | 11,238 [11,204–11,259] | 90,1 [89,8–90,3] % | 0,215 [0,214–0,216] |

Las corridas sin captura no tienen lector, y por eso no tienen CPU ni memoria.

| Versión, N | Heap usado del orquestador, mín.–máx. (MiB) | Media del fan-out (ms) |
|---|---|---|
| REST, 1 | 17,5–318,5 | 0,254 [0,251–0,256] |
| REST, 10 | 23,4–326,1 | 1,316 [1,306–1,330] |
| REST, 50 | 29,0–328,8 | 6,706 [6,644–6,772] |
| gRPC, 1 | 22,0–323,5 | 0,119 [0,118–0,119] |
| gRPC, 10 | 19,5–324,7 | 0,333 [0,331–0,335] |
| gRPC, 50 | 25,5–329,6 | 1,164 [1,159–1,171] |

---

## 8. Memoria y márgenes

Criterio de la entrada 37, decisión 8: **`memory.events` dio `max` = 0 y `oom_kill` = 0 en los
cuatro servicios de las 24 corridas**, con captura y sin ella, leído al terminar la carga. Los
límites de memoria quedan aceptados para N = 1, 10 y 50.

Máximo de cada corrida, con media y rango de las 3 réplicas. El margen es 1024 MiB menos el
mayor `memory.current` de las réplicas. El residuo es el máximo de
`memory.current − (anon + file + kernel + sock)`; `sock`, el residuo y `memory.current` se toman en
todas las pasadas de la corrida, y `anon + kernel + sock`, en la fase de medición.

| Versión, N | Servicio | anon+kernel+sock máx. (MiB) | memory.current máx. (MiB) | Margen mínimo (MiB) | sock máx. (MiB) | Residuo máx. (MiB) |
|---|---|---|---|---|---|---|
| REST, 1 | Orquestador | 543,3 [539,9–548,6] | 546,2 [542,9–551,6] | 472,4 | 0,012 | 3,13 |
| REST, 1 | catalog | 460,9 [457,8–464,3] | 462,1 [459,0–465,5] | 558,5 | 0,004 | 1,84 |
| REST, 1 | inventory | 459,6 [456,1–466,3] | 460,8 [457,3–467,5] | 556,5 | 0,008 | 1,47 |
| REST, 1 | pricing | 457,1 [454,2–462,6] | 458,3 [455,6–463,9] | 560,1 | 0,004 | 2,15 |
| REST, 10 | Orquestador | 552,0 [548,0–557,7] | 563,6 [560,2–569,9] | 454,1 | 0,078 | 11,69 |
| REST, 10 | catalog | 458,4 [455,0–463,9] | 459,6 [456,1–465,2] | 558,8 | 0,039 | 1,43 |
| REST, 10 | inventory | 465,4 [457,0–474,3] | 466,6 [458,1–475,6] | 548,4 | 0,039 | 1,35 |
| REST, 10 | pricing | 464,8 [462,1–466,4] | 465,9 [463,1–467,6] | 556,4 | 0,039 | 1,73 |
| REST, 50 | Orquestador | 562,9 [558,6–567,4] | 571,4 [567,2–578,2] | 445,8 | 0,316 | 3,05 |
| REST, 50 | catalog | 467,2 [466,3–468,1] | 468,4 [467,6–469,2] | 554,8 | 0,195 | 1,28 |
| REST, 50 | inventory | 471,2 [467,9–475,8] | 472,4 [468,9–477,0] | 547,0 | 0,195 | 1,25 |
| REST, 50 | pricing | 468,6 [467,9–469,9] | 469,8 [469,0–471,2] | 552,8 | 0,195 | 1,34 |
| gRPC, 1 | Orquestador | 565,8 [556,3–580,3] | 569,1 [559,6–583,5] | 440,5 | 0,012 | 3,95 |
| gRPC, 1 | catalog | 444,7 [437,4–453,3] | 446,0 [438,9–454,6] | 569,4 | 0,004 | 1,35 |
| gRPC, 1 | inventory | 436,9 [434,2–441,1] | 438,0 [435,3–442,6] | 581,4 | 0,004 | 1,35 |
| gRPC, 1 | pricing | 444,0 [440,3–446,0] | 445,3 [441,6–447,3] | 576,7 | 0,004 | 1,34 |
| gRPC, 10 | Orquestador | 569,1 [563,6–577,2] | 571,9 [566,4–579,9] | 444,1 | 0,047 | 4,69 |
| gRPC, 10 | catalog | 449,6 [445,4–452,5] | 450,9 [446,7–453,7] | 570,3 | 0,008 | 1,75 |
| gRPC, 10 | inventory | 449,0 [444,6–455,0] | 450,3 [445,8–456,2] | 567,8 | 0,008 | 1,54 |
| gRPC, 10 | pricing | 447,4 [443,8–450,4] | 448,7 [445,0–451,6] | 572,4 | 0,012 | 1,48 |
| gRPC, 50 | Orquestador | 577,8 [573,7–581,4] | 580,6 [576,7–584,2] | 439,8 | 0,195 | 3,77 |
| gRPC, 50 | catalog | 448,0 [446,0–450,1] | 449,3 [447,3–451,4] | 572,6 | 0,027 | 1,28 |
| gRPC, 50 | inventory | 445,6 [443,1–448,0] | 446,8 [444,3–449,3] | 574,7 | 0,020 | 1,58 |
| gRPC, 50 | pricing | 451,9 [449,4–453,8] | 453,2 [450,6–455,0] | 569,0 | 0,008 | 2,40 |

El margen mínimo es de **439,8 MiB**, por `memory.current`, en el orquestador gRPC con N = 50; en
`v421s` fue de 440,0 MiB, en el mismo servicio. Los workers quedan por encima de 547 MiB de
margen.

**`sock` y el doble conteo** (entrada 18). Si `kernel` incluyera a `sock`, se contaría dos veces.
Dividiendo el `sock` máximo de cada servicio y corrida entre la media de su
`anon + kernel + sock` en la fase, el peor caso es el orquestador REST de `p0022` (N = 50): 0,316
entre 558,1 MiB, un **0,057 %**. Con la cota más conservadora de la entrada 18 —el mayor `sock`
de la sesión entre la menor media de un servicio, 432,4 MiB en el inventory gRPC de `p0023`, con
N = 1—, menor que el 0,08 %.

---

## 9. k6: N_ef, Z y el criterio de saturación

Leyes operacionales con todas las solicitudes de la fase (entrada 37): N_ef = X·R y
Z = N / X − R. Criterio de la entrada 35: k6 no es el cuello de botella mientras su utilización
sea menor que la del orquestador, las dos como fracción de su conjunto de CPU.

| Versión, N | N_ef | Z (µs) | U k6 | U orquestador | U orq. − U k6 (puntos) |
|---|---|---|---|---|---|
| REST, 1 | 0,869 [0,868–0,870] | 61,2 [61,0–61,4] | 11,1 [11,1–11,2] % | 50,2 [49,3–50,8] % | 38,1–39,7 |
| REST, 10 | 9,533 [9,529–9,539] | 81,0 [80,7–81,5] | 32,0 [31,7–32,2] % | 97,0 [96,8–97,2] % | 64,8–65,5 |
| REST, 10 sin captura | 9,527 [9,527–9,527] | 81,2 [80,9–81,4] | — | — | — |
| REST, 50 | 49,412 [49,401–49,418] | 93,5 [92,7–94,4] | 37,1 [36,8–37,3] % | 98,6 [98,5–98,6] % | 61,2–61,8 |
| gRPC, 1 | 0,800 [0,799–0,801] | 59,4 [59,2–59,6] | 17,2 [17,0–17,3] % | 28,7 [27,8–29,2] % | 10,5–12,2 |
| gRPC, 10 | 8,726 [8,724–8,727] | 92,0 [91,9–92,1] | 71,9 [71,7–72,2] % | 88,9 [88,8–88,9] % | 16,7–17,1 |
| gRPC, 10 sin captura | 8,719 [8,712–8,731] | 92,1 [91,9–92,3] | — | — | — |
| gRPC, 50 | 48,192 [48,188–48,194] | 107,8 [107,5–107,9] | 86,5 [86,4–86,7] % | 90,1 [89,8–90,3] % | 3,2–3,9 |

El criterio se cumple en las 18 corridas con captura. Con N = 50, en gRPC, k6 queda a entre 3,2 y
3,9 puntos del orquestador. Z crece con la carga de k6, como anticipaba la entrada 35. El déficit
de N_ef frente a N es de 0,20 a 1,81 usuarios en gRPC y de 0,13 a 0,59 en REST.

---

## 10. Varianza

`varianza.csv`: coeficiente de variación entre las 3 réplicas con captura.

| Versión, N | X | Mediana de R | p99 de R | D orquestador | D suma de servicios | Memoria media, suma de los cuatro |
|---|---|---|---|---|---|---|
| REST, 1 | 0,45 % | 0,34 % | 1,57 % | 2,02 % | 1,67 % | 0,48 % |
| REST, 10 | 0,90 % | 1,08 % | 0,85 % | 1,01 % | 0,78 % | 0,67 % |
| REST, 50 | 0,87 % | 0,94 % | 0,62 % | 0,92 % | 0,77 % | 0,40 % |
| gRPC, 1 | 0,80 % | 0,99 % | 2,13 % | 3,46 % | 2,30 % | 1,48 % |
| gRPC, 10 | 0,21 % | 0,27 % | 0,24 % | 0,13 % | 0,23 % | 0,31 % |
| gRPC, 50 | 0,17 % | 0,27 % | 0,27 % | 0,36 % | 0,17 % | 0,10 % |

Con 3 réplicas es una estimación tosca (entrada 37, limitación de la decisión 6).

---

## 11. Hilos

Total de hilos de plataforma del proceso principal de cada servicio en el paso 10, con la carga
terminada (entrada 37, decisión 9). Rango de las 3 réplicas.

| Versión, N | Orquestador | catalog | inventory | pricing |
|---|---|---|---|---|
| REST, 1 | 38–39 | 27 | 27 | 27 |
| REST, 10 | 38–39 | 35–36 | 35–36 | 35–36 |
| REST, 10 sin captura | 38–39 | 35–36 | 35–36 | 36 |
| REST, 50 | 38 | 63–66 | 65 | 63–66 |
| gRPC, 1 | 35 | 25 | 25 | 25 |
| gRPC, 10 | 35 | 25–26 | 25 | 25 |
| gRPC, 10 sin captura | 35 | 25 | 25 | 25 |
| gRPC, 50 | 35 | 25 | 25 | 25 |

Ninguna lectura falló, y `terminados_al_leer` = 0 en todas.

- **Workers REST.** La diferencia está entera en los portadores de hilos virtuales
  (`ForkJoinPool-1-…`): 2 con N = 1, 10–11 con N = 10 y 38–41 con N = 50. En los workers gRPC
  quedan en 2, con un 3 aislado en un catalog con N = 10.
- **Orquestador REST:** 4 o 5 portadores, frente a los 5 de `v421s`.
- **Orquestador gRPC:** 35, frente a los 38 de `v421s`. Faltan los 3 hilos de
  `grpc-default-executor`. La entrada 19 describe ese executor como un pool en caché cuyos hilos
  se retiran tras un minuto sin uso; en `v422` la carga dura 100 s, frente a 45 s en `v421s`.
  *Inferencia, no comprobada.*

---

## 12. Reanálisis por tramos del ensayo de `-XX:+AlwaysPreTouch`

Las corridas del ensayo de la tarea 4.2.4 (entrada 5) midieron desde L0 + 10 s, y `v422` muestra
que R tarda hasta 13–27 s en estabilizarse. El reanálisis separa el régimen estable del
transitorio en las mismas 12 corridas: sin el flag, `v421` y `v424s`; con él, `v424` y `v424c`;
3 por versión y condición, con N = 10.

**Método.** Por intervalos de 1 s desde L0: X y la mediana de R con las respuestas 200, cada
solicitud asignada al segundo en que termina. Por tramos [a, b) desde L0: X, la mediana de R, por
rango más cercano, y D del orquestador, con la diferencia de `usage_usec` entre la primera y la
última pasada del lector dentro del tramo, por segundo y entre X. Diferencia con flag menos sin
flag e intervalo del 95 % para observaciones no pareadas (Jain, 1991, §13.4.2, p. 210, con ν
redondeado hacia abajo; `unpaired_ci` de `analyze_series.py`). Porcentajes relativos a la media
sin flag. En las 12 corridas, la medición va de L0 + 10 s a L0 + 40 s, de modo que los tres tramos
quedan dentro de ella. La media de X de los dos primeros tramos reproduce la X de la entrada 5:
4 678,9 frente a 4 679 en `v421-p0001`.

**Segundo en que se estabiliza R**, leído en la trayectoria: el primer segundo en que la
mediana entra en su meseta y ya no sale; cuando la caída brusca y la meseta no coinciden, los
dos.

| Corrida | Flag | Versión | Estabiliza |
|---|---|---|---|
| `v421-p0001` | no | REST | 19 |
| `v424s-p0001` | no | REST | 19 |
| `v424s-p0004` | no | REST | 17 (caída) / 21 (meseta) |
| `v424-p0001` | sí | REST | 31 |
| `v424c-p0001` | sí | REST | 29 |
| `v424c-p0004` | sí | REST | 31 |
| `v421-p0002` | no | gRPC | 13 / 16 |
| `v424s-p0002` | no | gRPC | 13 / 17 |
| `v424s-p0003` | no | gRPC | 14 / 16 |
| `v424-p0002` | sí | gRPC | 23 |
| `v424c-p0002` | sí | gRPC | 23 |
| `v424c-p0003` | sí | gRPC | 23 |

X sigue la misma forma: sube poco a poco y salta a su meseta en el mismo segundo que R. Con el
flag la subida es más lenta, y el transitorio dura unos 10 s más en REST y unos 7 s más en gRPC.

**Tramo s10–s25.**

| Versión | Métrica | Sin flag: media (desv.) | Con flag: media (desv.) | Diferencia | IC 95 % | ν → usado |
|---|---|---|---|---|---|---|
| REST | X (200/s) | 3 709,7 (168,9) | 2 466,6 (86,3) | −1 243,0 (−33,5 %) | −1 591,5 a −894,6 (−42,9 a −24,1 %) | 3,96 → 3 |
| REST | Mediana de R (ms) | 1,809 (0,017) | 3,693 (0,159) | +1,883 (+104,1 %) | 1,485 a 2,281 | 2,09 → 2 |
| REST | D orquestador (ms) | 1,054 (0,048) | 1,604 (0,057) | +0,550 (+52,2 %) | 0,440 a 0,660 | 5,80 → 5 |
| gRPC | X (200/s) | 11 177,4 (396,4) | 7 831,3 (240,4) | −3 346,1 (−29,9 %) | −4 089,2 a −2 603,0 (−36,6 a −23,3 %) | 4,59 → 4 |
| gRPC | Mediana de R (ms) | 0,614 (0,007) | 1,012 (0,041) | +0,398 (+64,7 %) | 0,296 a 0,500 | 2,21 → 2 |
| gRPC | D orquestador (ms) | 0,318 (0,013) | 0,480 (0,016) | +0,162 (+50,8 %) | 0,132 a 0,192 | 5,61 → 5 |

**Tramo s25–s40.**

| Versión | Métrica | Sin flag: media (desv.) | Con flag: media (desv.) | Diferencia | IC 95 % | ν → usado |
|---|---|---|---|---|---|---|
| REST | X (200/s) | 5 766,4 (16,3) | 5 064,0 (160,6) | −702,3 (−12,2 %) | −1 103,4 a −301,2 (−19,1 a −5,2 %) | 2,08 → 2 |
| REST | Mediana de R (ms) | 1,571 (0,010) | 1,726 (0,038) | +0,155 (+9,9 %) | 0,057 a 0,252 | 2,53 → 2 |
| REST | D orquestador (ms) | 0,669 (0,002) | 0,768 (0,025) | +0,099 (+14,8 %) | 0,036 a 0,162 | 2,06 → 2 |
| gRPC | X (200/s) | 13 629,5 (71,0) | 13 653,7 (25,0) | +24,2 (+0,18 %) | −162,9 a 211,3 (−1,19 a +1,55 %) | 2,98 → 2 |
| gRPC | Mediana de R (ms) | 0,5734 (0,0039) | 0,5743 (0,0013) | +0,0009 (+0,16 %) | −0,0093 a 0,0111 | 2,92 → 2 |
| gRPC | D orquestador (ms) | 0,2567 (0,0011) | 0,2572 (0,0003) | +0,0005 (+0,20 %) | −0,0023 a 0,0033 | 2,41 → 2 |

En REST con el flag, este tramo todavía contiene entre 4 y 6 s del transitorio (estabiliza en
s29–s31). En gRPC empieza 2 s después de la estabilización más tardía.

**Tramo s32–s40, solo REST,** el primero que deja fuera el transitorio de las seis corridas REST.
Tiene 8 pasadas del lector.

| Métrica | Sin flag: media (desv.) | Con flag: media (desv.) | Diferencia | IC 95 % | ν → usado |
|---|---|---|---|---|---|
| X (200/s) | 5 798,3 (35,9) | 5 676,8 (53,6) | −121,5 (−2,09 %) | −224,9 a −18,0 (−3,88 a −0,31 %) | 4,98 → 4 |
| Mediana de R (ms) | 1,571 (0,012) | 1,605 (0,011) | +0,033 (+2,13 %) | 0,010 a 0,057 | 5,91 → 5 |
| D orquestador (ms) | 0,667 (0,005) | 0,682 (0,007) | +0,015 (+2,23 %) | 0,002 a 0,028 | 5,19 → 5 |

**Lectura.** En régimen estable, el flag no cambia gRPC: en s25–s40, los tres intervalos
contienen el 0, con estimaciones de alrededor del 0,2 %. En REST, el intervalo de X en s32–s40 no
contiene el 0: queda un efecto estable de alrededor del −2 %, frente al −20,5 % que dio la fase
completa en la entrada 5. La mayor parte del efecto registrado en la entrada 5 era del transitorio.
La proporción de X gRPC/REST en régimen estable es de 2,35 sin el flag y de 2,41 con él,
calculada con la X gRPC de s32–s40 (13 630,7 y 13 699,0/s), frente a 2,62 y 2,85 en la entrada 5.
La consecuencia para la retirada del flag está en la corrección de la entrada 5.

---

## 13. Observaciones y limitaciones

- **Memoria con subidas tardías.** Medido sobre las trayectorias promedio: la subida desde s30
  —el fin del calentamiento de la sesión— hasta la meseta, la media de s80–s89.
  - En los orquestadores —salvo el gRPC con N = 1— y en los workers REST con N = 10 y 50, la
    subida es de 0,7 a 3,6 MiB, menos del 0,8 % del nivel, con codos de 16 a 54 s: una deriva lenta
    que la regla del 99 % alcanza porque es proporcional al transitorio. Entre ellos están los
    codos más tardíos de la sesión (50, 51, 53 y 54 s), incluido el de 54 s que fija el
    calentamiento propuesto: 2,8 MiB, el 0,59 %.
  - En los workers gRPC con N = 10 y 50 hay un segundo escalón, de unos 7 MiB entre s45 y s60
    (1,5 %); la subida total desde s30 es de 9,4 a 10,4 MiB, entre el 2,1 y el 2,3 %. Codos de 42 a
    51 s.
  - Con N = 1, la subida principal de los workers todavía no ha terminado en s30: de 26 a 70 MiB
    (del 5,7 al 15,8 %) en inventory y pricing REST y en los tres workers gRPC, con codos de 32 a
    39 s, y de 11,6 MiB (2,5 %) en catalog REST, con codo de 30 s; en el orquestador gRPC, 16,9 MiB
    (3,0 %), con codo de 42 s. Es el caso más lento, como esperaba la entrada 18.
- **`sock` con N = 50.** Llega a 0,316 MiB en el orquestador REST y a 0,195 MiB en sus workers y en
  el orquestador gRPC, frente a 0,098 MiB con N = 10 en la entrada 18. Con el margen de la
  sección 8, el doble conteo sería menor que el 0,06 % por servicio.
- **Residuo de 11,69 MiB en `p0004`.** El máximo de `memory.current − (anon + file + kernel +
  sock)` del orquestador REST de `v422-p0004` (N = 10, r2) es de 11,69 MiB; en las otras 17
  corridas con captura, el del orquestador va de 2,86 a 4,69 MiB. No se ha explicado. El criterio
  de la comprobación e) del validador sigue sin fijar (entrada 18).
- **Hilos de los workers REST.** Crecen con N por los portadores de hilos virtuales (sección 11):
  27, 35–36 y 63–66 hilos en total. Los workers gRPC se mantienen en 25. La hipótesis de los
  portadores de compensación remite a la entrada 14, abierta para antes de la campaña.
- **k6 cerca del orquestador en gRPC con N = 50.** El criterio de saturación se cumple, con 3,2 a
  3,9 puntos de margen. Con un k6 de 4 CPU, N = 50 es el techo de concurrencia que este generador
  puede ofrecer sin acercarse al cuello de botella.
- **Tres réplicas.** La varianza y los codos se estiman con 3 réplicas por combinación (entrada 37).
- **Reanálisis del ensayo.** Los tramos s25–s40 y s32–s40 tienen 15 y 8 s; con n = 3 por
  condición, ν queda entre 2 y 5.

---

## 14. Conclusiones

1. **Indicador de R4: cumplido.** Las 18 corridas con captura, nueve por versión, cumplen el 100 %
   de los registros esperados de H.5.4 sin valores nulos (sección 4), y las 24 corridas son
   válidas.
2. **Intervalo de muestreo de 1 s: se mantiene.** La reducción del throughput por la captura es
   del 0,94 % en REST y del 0,51 % en gRPC, con el extremo superior del intervalo en el 2,71 % y el
   2,35 %, por debajo del 5 % de H.5.1 (sección 5).
3. **Calentamiento de 55 s,** el que da la regla de la entrada 37 tal como se fijó antes de la
   sesión, sin cambiarla a la vista de los datos (sección 6). El cierre se mantiene en 10 s.
4. **N = 50 como techo de concurrencia con este generador:** con un k6 de 4 CPU, en gRPC queda a
   3–4 puntos de la utilización del orquestador (sección 9). Los límites de memoria se aceptan para
   N = 1, 10 y 50 (sección 8).

---

## 15. Cómo se reproduce

Los datos no se versionan: `runs/` está en `.gitignore`. Están en `runs/v422-p*/`, con el
registro en `runs/v422/corridas.csv` y la lista en `runs/listas/v422.csv`; los del ensayo, en
`runs/v421-p*/`, `runs/v424-p*/`, `runs/v424s-p*/` y `runs/v424c-p*/`, con sus registros en
`runs/<serie>/corridas.csv`.

1. **Análisis de la serie,** desde la raíz del repositorio en `8958dd5`:
   `python3 measurement/analyze_series.py v422`. Escribe `resumen_corridas.csv`,
   `indicador_r4.csv`, `sobrecarga.csv`, `calentamiento.csv`, `varianza.csv` y las seis
   `trayectorias_<versión>_c<N>.csv` en `runs/v422/analisis/`, sin modificar nada de lo leído. Las
   secciones 3 a 6 y 10 salen de esos archivos; la validez y los hilos, además, de
   `metadatos_<id>.json`.
2. **Agregaciones por versión y N** (secciones 7 a 9 y 11), con guiones del asistente que no se
   versionan. Sobre `resumen_corridas.csv`, agrupado por versión, N y modo de captura: la media de
   las 3 réplicas y su mínimo y máximo para cada columna; el margen, 1024 MiB menos el mayor
   `current_max_mib_<servicio>` de las réplicas; el `sock` y el residuo, el máximo de las réplicas.
   Los portadores salen del recuento `ForkJoinPool-1-` de `hilos.por_nombre` en los metadatos. La
   cota del doble conteo de `sock` es `sock_max_mib_<servicio>` entre `mem_media_mib_<servicio>` de
   la misma corrida. Las subidas tardías de la memoria, sobre la columna `_promedio` de
   `trayectorias_*.csv`: la media de los segundos 80–89 menos el valor del segundo 30.
3. **Reanálisis por tramos** (sección 12), con un guion del asistente que no se versiona e importa
   `analyze_series.py` y `run_checks.py` de `measurement/`: L0 con
   `run_checks.scan_requests`; el fin de cada solicitud con `run_checks.request_end_ns`; la mediana
   con `nearest_rank(…, 50)`; la CPU con las pasadas de `usage_usec` del orquestador en
   `contenedores_<id>.csv` cuya marca cae en [L0 + a, L0 + b); y el intervalo con `unpaired_ci`,
   que calcula ν con fracciones exactas y lo redondea hacia abajo.
