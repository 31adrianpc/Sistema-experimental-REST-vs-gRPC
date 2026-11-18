# Verificación de la tarea 6.2.2 — cribado e investigación de las corridas atípicas

Medio de verificación de la tarea 6.2.2 sobre la campaña de R6, la serie `r6`: 162 corridas
válidas sobre la revisión congelada A2 = `98d92ec` (`plan-r6.md`). Sostiene tres afirmaciones:

1. La regla de cribado de H.6.8 está aplicada a los 18 escenarios y a las seis variables de
   respuesta de H.6.3, con un programa versionado, sobre el dataset por corrida de la 6.2.3:
   marca 35 corridas.
2. Cada corrida marcada está investigada según H.6.8: los criterios de validez de H.2.5, los
   contadores de estrangulamiento, los límites de los contenedores, la configuración del equipo y
   la procedencia. Ninguna tiene un error experimental.
3. Ninguna corrida se excluye ni se invalida: las 35 se conservan.

No se lanza ninguna sesión ni ningún contenedor. Todo es lectura de `runs/`, salvo
`runs/r6/analisis/cribado.csv`, que escribe el programa del cribado.

Cada resultado va junto al comando que lo genera. Son ejecuciones reales del 18 nov 2026, de 15:29
a 15:39 (UTC−5), con el árbol de trabajo limpio y HEAD = A = `5c7e653`. Sus salidas están en
`~/r6-verificacion-6.2.2/`, fuera del repositorio (sección 10). Los dos guiones de la
investigación se versionan en `docs/verificacion-6.2.2/`, idénticos byte a byte a los que se
ejecutaron (sección 9). Este documento se commitea después, en una revisión que solo añade
documentación y esos dos guiones.

**La regla se fijó después de observar `r6-p0071` y `r6-p0143`.** Las dos réplicas de gRPC con
N = 50 y payload grande que se separan de las otras siete se registraron al cerrar WP 6.1
(`plan-r6.md`, «Particularidades de R6», observación c), antes de redactar la regla de H.6.8 en
su forma actual. La regla no se eligió por lo que marca: se aplica igual a los 18 escenarios y a
las seis variables, y no excluye nada.

---

## 1. Condiciones

| | |
|---|---|
| HEAD | `5c7e653`, «6.2.2 Añade la regla de cribado de corridas atípicas» (A); árbol limpio |
| Contenedores en marcha | Ninguno (`docker ps -q`, al empezar la tarea y al redactar este documento) |
| Revisión de la campaña (A2) | `98d92ec6c23409888323543ba6a607a01e472e75` |
| Dataset | `runs/r6/analisis/dataset_corridas.csv`, generado con `be67767` (6.2.3), SHA-256 `b388f991370e614444705a16fa1aabbf378b97f2625498ce270f641c2b53a3d0`: 162 filas, todas con `valida` = `si`, 18 escenarios de 9 réplicas y ningún NA en las seis variables |
| Código de validez | `run_checks.py`, `validate_capture.py`, `host_config.py`, `run_record.py` y `harness.py` sin cambios entre A2 y A: `git diff --stat 98d92ec 5c7e653 -- measurement/` solo da `analyze_series.py` (6.2.3), `listas/r6-bloques.csv`, `screen_outliers.py` y las pruebas de los dos; `deploy/` no cambia |

---

## 2. La regla

Texto de H.6.8, corregido por el autor, que la tarea cumple:

> Ninguna corrida se excluye de forma automática. [...] Las corridas que se investigan se
> seleccionan con una regla de cribado: se marca toda corrida cuyo valor, en alguna de las seis
> variables de respuesta de H.6.3, queda fuera del intervalo formado por la mediana de las
> réplicas de su escenario más o menos tres veces su desviación absoluta mediana, escalada por
> 1,4826. [...] La regla no excluye corridas, solo selecciona las que se investigan. [...] El
> tratamiento sigue a Jain (p. 265): cada corrida marcada se investiga con los criterios de validez
> de H.2.5 y con los contadores de estrangulamiento, y se comprueba en sus metadatos que los
> límites de CPU y de memoria de los contenedores y la configuración del equipo eran los declarados
> [...]. Si se encuentra un error experimental, la corrida se invalida y se repite. Si no, se
> conserva, y el análisis se informa con ella y sin ella.

Las seis variables: `x_200_por_s`, `r_mediana_ms`, `r_p99_ms`, `d_suma_servicios_ms`,
`mem_media_suma_servicios_mib` y `fanout_media_ms`. El escenario es la combinación de versión,
concurrencia y payload.

Concreciones aprobadas por el autor el 18 nov 2026, con las que el autor actualiza H.6.8
(«intervalo cerrado» y «corrida válida»):

- **El intervalo es cerrado y el límite no marca.** Una corrida se marca solo si
  |x − mediana| > 3 · 1,4826 · MAD; a exactamente 3 MAD escaladas queda dentro.
- **Solo entran las corridas válidas** (`valida` = `si`), en la mediana, en la MAD y en el
  cribado. En `r6` lo son las 162.
- **Una MAD nula es un error.** Si la MAD de algún escenario y variable vale 0, la distancia no
  está definida: el programa termina con código 2, lista esos casos y no marca nada por
  convención. En `r6` no hubo ninguno.
- **Un NA o un valor no numérico en una variable de una corrida válida es un error**, no se
  omite. En `r6` no hubo ninguno.
- **Aritmética exacta**, con fracciones a partir del texto decimal del dataset, para que la
  comparación con el límite no dependa del redondeo de coma flotante.
- La mediana de un número par de valores es la media de los dos centrales (con 9 réplicas no se
  da).

---

## 3. El programa y el cribado

`measurement/screen_outliers.py`, en A. Lee `runs/<serie>/analisis/dataset_corridas.csv` y escribe
`runs/<serie>/analisis/cribado.csv`: una fila por corrida válida y variable, con el valor, la
mediana y la MAD escalada exactos, la distancia en MAD escaladas (los dígitos de repr del float
más próximo, sin exponente, como el dataset), el lado y si queda marcada. Sus pruebas,
`measurement/tests/test_screen_outliers.py`, cubren la mediana y la MAD con un número impar y par
de valores, el factor 1,4826, el límite exacto por los dos lados, la exclusión de las corridas no
válidas, el error con MAD = 0 y los demás errores.

```
python3 -m unittest discover -s measurement/tests -t measurement
```
```
Ran 200 tests in 90.737s

OK
```

Sobre A, con el árbol limpio (`suite-5c7e653.txt`).

```
python3 measurement/screen_outliers.py r6
```
```
Serie r6: 162 corridas en el dataset, 162 válidas en el cribado; 972 pares corrida-variable
Marcas: 70, en 35 corridas
```

Código de salida 0. `cribado.csv`: SHA-256
`9ed4f65138fc38bebfbeab8cd9c40177f1504c2aaee5e9453deaab648d109bbe`. La salida completa, con cada
marca, está en `cribado-r6-5c7e653.txt`.

---

## 4. Las corridas marcadas

Sin valores de las variables: para cada marca, la variable, el lado (↑ por encima de la mediana,
↓ por debajo) y la distancia a la mediana en MAD escaladas.

| Corrida | Escenario | Variable, lado y distancia |
|---|---|---|
| `r6-p0006-rest-c50-mediano-r3` | rest/50/mediano | `r_p99_ms` ↑ 3,87 |
| `r6-p0011-rest-c10-pequeno-r2` | rest/10/pequeno | `x_200_por_s` ↓ 4,13; `r_mediana_ms` ↑ 3,24; `fanout_media_ms` ↑ 4,14 |
| `r6-p0014-rest-c1-grande-r1` | rest/1/grande | `x_200_por_s` ↓ 4,42; `r_mediana_ms` ↑ 3,03 |
| `r6-p0018-grpc-c1-grande-r1` | grpc/1/grande | `r_mediana_ms` ↑ 4,73 |
| `r6-p0021-rest-c1-mediano-r2` | rest/1/mediano | `x_200_por_s` ↑ 3,04 |
| `r6-p0023-grpc-c50-pequeno-r1` | grpc/50/pequeno | `r_p99_ms` ↓ 3,04; `d_suma_servicios_ms` ↓ 3,90 |
| `r6-p0032-grpc-c10-pequeno-r3` | grpc/10/pequeno | `r_p99_ms` ↑ 3,21 |
| `r6-p0033-grpc-c50-grande-r2` | grpc/50/grande | `mem_media_suma_servicios_mib` ↑ 3,88 |
| `r6-p0038-rest-c1-mediano-r3` | rest/1/mediano | `x_200_por_s` ↑ 6,37; `r_mediana_ms` ↓ 3,33; `fanout_media_ms` ↓ 3,76 |
| `r6-p0044-grpc-c50-mediano-r3` | grpc/50/mediano | `mem_media_suma_servicios_mib` ↓ 3,13 |
| `r6-p0050-grpc-c1-mediano-r1` | grpc/1/mediano | `fanout_media_ms` ↑ 4,41 |
| `r6-p0058-rest-c10-mediano-r6` | rest/10/mediano | `r_mediana_ms` ↓ 3,02 |
| `r6-p0060-rest-c1-grande-r4` | rest/1/grande | `x_200_por_s` ↓ 6,04; `r_mediana_ms` ↑ 3,78; `fanout_media_ms` ↑ 3,13 |
| `r6-p0071-grpc-c50-grande-r4` | grpc/50/grande | `x_200_por_s` ↓ 24,41; `r_mediana_ms` ↑ 20,13; `fanout_media_ms` ↑ 23,20 |
| `r6-p0074-rest-c1-mediano-r5` | rest/1/mediano | `x_200_por_s` ↓ 4,07 |
| `r6-p0080-rest-c1-pequeno-r5` | rest/1/pequeno | `d_suma_servicios_ms` ↓ 3,62; `fanout_media_ms` ↓ 4,06 |
| `r6-p0086-rest-c1-mediano-r4` | rest/1/mediano | `x_200_por_s` ↑ 3,12 |
| `r6-p0087-rest-c50-mediano-r4` | rest/50/mediano | `x_200_por_s` ↓ 3,60; `fanout_media_ms` ↑ 5,94 |
| `r6-p0103-grpc-c50-grande-r5` | grpc/50/grande | `x_200_por_s` ↓ 5,78; `r_mediana_ms` ↑ 4,79; `r_p99_ms` ↓ 4,30; `fanout_media_ms` ↑ 9,61 |
| `r6-p0112-grpc-c10-mediano-r8` | grpc/10/mediano | `x_200_por_s` ↓ 3,71; `r_mediana_ms` ↑ 3,97; `r_p99_ms` ↑ 3,50; `d_suma_servicios_ms` ↑ 4,96; `fanout_media_ms` ↑ 4,11 |
| `r6-p0113-rest-c1-pequeno-r9` | rest/1/pequeno | `d_suma_servicios_ms` ↓ 3,02 |
| `r6-p0114-rest-c1-pequeno-r7` | rest/1/pequeno | `d_suma_servicios_ms` ↓ 3,01; `fanout_media_ms` ↓ 3,87 |
| `r6-p0120-grpc-c1-mediano-r9` | grpc/1/mediano | `d_suma_servicios_ms` ↓ 3,46 |
| `r6-p0126-grpc-c10-grande-r8` | grpc/10/grande | `r_mediana_ms` ↑ 4,79 |
| `r6-p0134-grpc-c10-mediano-r7` | grpc/10/mediano | `x_200_por_s` ↓ 4,72; `r_mediana_ms` ↑ 4,95; `r_p99_ms` ↑ 3,75; `d_suma_servicios_ms` ↑ 4,99; `fanout_media_ms` ↑ 4,88 |
| `r6-p0136-grpc-c1-grande-r8` | grpc/1/grande | `x_200_por_s` ↓ 6,13; `r_mediana_ms` ↑ 21,13; `d_suma_servicios_ms` ↑ 4,72 |
| `r6-p0137-rest-c1-pequeno-r8` | rest/1/pequeno | `d_suma_servicios_ms` ↓ 3,70; `fanout_media_ms` ↓ 4,29 |
| `r6-p0138-rest-c1-mediano-r9` | rest/1/mediano | `mem_media_suma_servicios_mib` ↑ 4,26 |
| `r6-p0139-grpc-c50-mediano-r8` | grpc/50/mediano | `x_200_por_s` ↓ 4,34; `r_mediana_ms` ↑ 3,69; `d_suma_servicios_ms` ↑ 10,42; `fanout_media_ms` ↑ 6,79 |
| `r6-p0140-rest-c10-mediano-r9` | rest/10/mediano | `r_p99_ms` ↑ 4,97 |
| `r6-p0141-rest-c50-mediano-r8` | rest/50/mediano | `r_p99_ms` ↑ 3,36 |
| `r6-p0143-grpc-c50-grande-r8` | grpc/50/grande | `x_200_por_s` ↓ 24,40; `r_mediana_ms` ↑ 20,44; `fanout_media_ms` ↑ 23,26 |
| `r6-p0145-grpc-c50-mediano-r7` | grpc/50/mediano | `x_200_por_s` ↓ 3,09; `r_mediana_ms` ↑ 3,20; `d_suma_servicios_ms` ↑ 5,49; `fanout_media_ms` ↑ 3,81 |
| `r6-p0146-grpc-c50-pequeno-r7` | grpc/50/pequeno | `r_p99_ms` ↑ 4,22 |
| `r6-p0162-rest-c10-pequeno-r8` | rest/10/pequeno | `r_p99_ms` ↑ 9,87 |

Tabla generada de `cribado.csv`, con las distancias redondeadas a dos decimales.

- **Por escenario:** 14 de los 18 tienen al menos una corrida marcada. Sin marcas:
  grpc/1/pequeno, rest/10/grande, rest/50/grande y rest/50/pequeno.
- **Por variable:** `x_200_por_s` 16, `r_mediana_ms` 15, `fanout_media_ms` 15,
  `d_suma_servicios_ms` 11, `r_p99_ms` 10 y `mem_media_suma_servicios_mib` 3.
- **Por lado:** 42 por encima y 28 por debajo.
- **`r6-p0071` y `r6-p0143` están marcadas,** en las mismas tres variables y con los mismos lados.

---

## 5. Observación: el número de marcas

70 marcas en 972 pares corrida-variable están muy por encima de lo que daría la regla con datos
normales: P(|Z| > 3) ≈ 0,27 %, unas 2,6 marcas. Es una propiedad conocida de la MAD con 9
réplicas: estimada con tan pocas observaciones, la MAD es muy variable, y cuando las réplicas de
un escenario están muy agrupadas resulta pequeña, de modo que desviaciones pequeñas ya superan las
3 MAD escaladas. Se registra como propiedad de la regla, sin proponer ningún cambio: la regla está
fijada en H.6.8, y cambiarla después de ver qué marca sería una decisión a posteriori. Como la
regla solo selecciona las corridas que se investigan, su efecto es el número de investigaciones,
no el dataset.

---

## 6. La investigación de las corridas marcadas

Guion de solo lectura, `docs/verificacion-6.2.2/investigate_marked.py`. Exige las SHA-256 de
`dataset_corridas.csv` y de `cribado.csv` de las secciones 1 y 3, toma de A2 con `git show` el
código y la configuración que deciden cada criterio y aplica a cada una de las 35 corridas 98
comprobaciones, con un veredicto por corrida y comprobación en `investigacion/veredictos.csv`.

Referencias de A2, con `git show 98d92ec:<archivo>`:

| SHA-256 | Archivo |
|---|---|
| `988560b2fe6841ff930b3fd62cb8e35b25abfae54e71259845409049a730b75a` | `measurement/run_checks.py` |
| `89d2d3d61c34ac90f04ae79fe2547c7f24b56c3508111b0c37c484ee3f28b8e2` | `measurement/validate_capture.py` |
| `951b5c1796ef9d34c351d9df678a923c5316bd736f1d56ebf759f48c4865ca64` | `measurement/run_record.py` |
| `62c1ac8507914d8e774e5a3a8719660fdf5987c9c82cfb0882a8efbcc72cd712` | `measurement/host_config.py` |
| `12e985e3c82cd3050f11121228467e3ffaa6a6079c923357c899a97fb5920476` | `measurement/harness.py` (constantes de espera: margen del fin de k6 de 95 s; lectura posterior, 5 s) |
| `672f820cd4f6089a62294a859d0c0cd623a98df11efbdd044af48914db02db32` | `deploy/compose.common.yml` |
| `36b3795814863938b9f3b12bb617b663f89bed51765a720d930928a91c72faa0` | `deploy/docker-compose.rest.yml` |
| `44e68376948cceb1eb737496b203968a8d98e11776ac7feafce99983d3bd5af6` | `deploy/docker-compose.grpc.yml` |

Los criterios:

- **a) Validez de H.2.5 (32 comprobaciones).** Lo registrado —resultado `completada`, válida y sin
  causas en los metadatos, en `corridas.csv` y en `comprobaciones.csv`, con la fila de
  `corridas.csv` igual a la de los metadatos— y, recalculado sobre los archivos con las funciones
  de A2:
  - la tasa de error de la fase de medición, con las marcas de la medición recalculadas e iguales
    a las registradas;
  - los vencimientos de toda la corrida y `up` = 1 en todas las lecturas;
  - la captura: códigos de salida 0 de k6, el lector, el exportador y el conversor; los cinco
    archivos; los tres validadores de A2 vueltos a ejecutar; las filas de solicitudes iguales a las
    enviadas y a las `http_reqs` de la salida en bruto; la carga dentro de [`t_inicio_us`,
    `t_fin_us`]; la regla de series de H.5.4 del lector y del orquestador; el balance de flujo
    exacto; y ninguna incidencia del lector;
  - la muerte de contenedor: los siete en marcha al terminar, sin `OOMKilled` ni eventos `oom`,
    `oom_kill` u `oom_group_kill`;
  - los límites de espera de A2: el fin de k6 dentro de la duración más 95 s, la lectura posterior
    a la carga dentro de 5 s, y el orden de las marcas de la corrida.

  Además, la comprobación propia de `comprobaciones.csv` —10 000 respuestas 200 o más en la
  medición—, que no es criterio de validez. La causa `equipo` se comprueba en d).
- **b) Estrangulamiento (3).** El aumento de `nr_throttled` y `throttled_usec` en la ventana de
  los siete contenedores, recalculado del archivo del lector con la función de A2 e igual al de
  los metadatos.
- **c) Límites (9).** `cpuset.cpus.effective`, `memory.max`, `memory.swap.max` y `cpu.max` de cada
  uno de los siete contenedores, de los metadatos, frente a `compose.common.yml` de A2
  (`cpuset`, `mem_limit` y `memswap_limit`; sin cuota de CPU, `cpu.max` = `max 100000`);
  `limite_cpu` y `limite_memoria` de `corridas.csv`; y que el despliegue de la versión en A2 hereda
  los siete de `compose.common.yml` sin redefinir ningún límite.
- **d) Equipo (4).** Lo pedido en los metadatos igual a `host_config.requested_state()` de A2; el
  estado al empezar y al terminar sin ninguna diferencia según `host_config.mismatches` de A2; y el
  estado al terminar idéntico al de empezar.
- **e) Procedencia (48).** Cada campo de procedencia de la corrida igual al de las demás corridas
  de su versión, sobre las 81 de cada versión: la revisión y las etiquetas y atestaciones de
  revisión, iguales a A2; los ids de las imágenes de los cuatro servicios y del lector; la imagen
  base y la suma de `domain` de los cuatro servicios, la misma suma en la fila y en los cuatro; las
  imágenes de los observadores; el kernel y las versiones de Docker, Compose y Python. En ninguna de las dos
  versiones hay un campo de procedencia con más de un valor.
- **Integridad (2), además de a) a e).** Los archivos de la carpeta de la corrida son exactamente
  los del manifiesto `verificacion-6.2.1.sha256`, con las mismas SHA-256.

```
python3 docs/verificacion-6.2.2/investigate_marked.py
```

Resultado (`investigacion/informe.txt`, con la tabla corrida por corrida):

| | a | b | c | d | e | Integridad | Error experimental |
|---|---|---|---|---|---|---|---|
| Cada una de las 35 corridas | 32/32 | 3/3 | 9/9 | 4/4 | 48/48 | 2/2 | No |

- **3 430 de 3 430 comprobaciones se cumplen.** `r6-p0071` y `r6-p0143` no tienen ninguna
  comprobación sin cumplir.
- **Estrangulamiento:** 0 y 0 en los siete contenedores de las 35 corridas. Ningún contenedor
  tiene cuota de CPU, como declara A2, de modo que el estrangulamiento por cuota no podía darse.
- **Límites declarados en A2:** los cuatro servicios y k6, 1 GiB; Prometheus, 256 MiB; el lector,
  128 MiB; todos sin swap y sin cuota; conjuntos de CPU 8-11 (orquestador), 0-1, 2-3 y 4-5
  (workers), 6-7 (Prometheus y el lector) y 12-15 (k6). Los despliegues `rest` y `grpc` no
  redefinen ninguno.

No se investiga el mecanismo del rendimiento de ninguna corrida ni se comparan valores: eso queda
para el análisis.

---

## 7. Control negativo

Un guion que no encuentra fallos solo es evidencia si es capaz de encontrarlos.
`docs/verificacion-6.2.2/negative_control.py` copia `r6-p0071` a un directorio temporal, le aplica
seis alteraciones deliberadas y le pasa la investigación con las mismas referencias. `runs/` no se
toca.

| Alteración | Criterio | Detectada |
|---|---|---|
| El regulador de la CPU 9 en `powersave` al terminar | d | Sí: estado al terminar ≠ lo pedido, y ≠ estado al empezar |
| k6 parado, con código de salida 137 | a | Sí: muerte de contenedor |
| `memory.max` de catalog en 512 MiB | c | Sí: límites de catalog frente a A2 |
| `nr_throttled` de k6 en 4 en los metadatos | b | Sí: metadatos ≠ recálculo |
| Suma de `domain` de pricing falsa | e | Sí: campo ≠ el de la versión, y sumas de `domain` distintas |
| Una de cada 50 solicitudes con estado 500 (2 %) | a | Sí: tasa de error (recalculada y frente a los metadatos) y balance de flujo |

Como las alteraciones cambian los metadatos y las solicitudes de la copia, falla también la
integridad frente al manifiesto.

```
python3 docs/verificacion-6.2.2/negative_control.py
```

Salida en `negative_control.txt`: 11 comprobaciones sin cumplir, al menos una en cada criterio de
a) a e) y en la integridad.

---

## 8. Limitaciones

- **Lo que no pudo recalcularse.** La muerte de contenedor (`docker inspect` y `memory.events`),
  el estado del equipo (sysfs y cgroups) y los límites de cada contenedor (los archivos de su
  cgroup) se comprueban con lo que escribió el registro de ejecución en los metadatos de cada
  corrida: los contenedores ya no existen y el estado del equipo de entonces no puede volver a
  leerse. Lo que se deriva de los archivos de la corrida —tasa de error, vencimientos, `up`,
  captura, series, balance y estrangulamiento— sí está recalculado con el código de A2.
- **El control negativo** prueba que el guion detecta las seis alteraciones de la sección 7, no
  cualquier error posible.
- **Los guiones tienen rutas fijas:** el repositorio en `/home/apc/Documentos/Tesis/tesis-rest-vs-grpc`
  y la salida en `~/r6-verificacion-6.2.2/investigacion/`. Se versionan idénticos a los que se
  ejecutaron; su cadena de documentación dice que están fuera del repositorio, como estaban al
  ejecutarse. Usan PyYAML (6.0.1, la del sistema) para leer los archivos de Compose; el código de
  `measurement/` sigue usando solo la biblioteca estándar.

---

## 9. Conclusión y cómo volver a ejecutarlo

**Ninguna de las 35 corridas marcadas tiene un error experimental. Las 35 corridas se conservan
(H.6.8):** ninguna se invalida ni se repite. Cómo se aplica «el análisis se informa con ella y sin
ella» a 35 corridas conservadas se fija al iniciar WP 6.3, antes de mirar las diferencias entre
protocolos.

Los guiones, en `docs/verificacion-6.2.2/`:

| SHA-256 | Archivo |
|---|---|
| `b81f25fa9b564d8b363e85f6a7f44214c14a547c179274da0a0d4ecc42f96346` | `investigate_marked.py` |
| `b627b81cfad4dc6db9b5efe2eb76ccff6b3fac085f08418b48b687d1d98f5826` | `negative_control.py` |

Desde la raíz del repositorio, con `runs/` como en la sección 1:

```
python3 measurement/screen_outliers.py r6
python3 docs/verificacion-6.2.2/investigate_marked.py
python3 docs/verificacion-6.2.2/negative_control.py
```

El primero reescribe `cribado.csv`, que debe dar la SHA-256 de la sección 3; los otros dos solo
escriben en `~/r6-verificacion-6.2.2/investigacion/` y en un directorio temporal. `veredictos.csv`
no depende de la revisión desde la que se ejecuta; `informe.txt`, sí, en su primera línea, que
registra el HEAD.

---

## 10. Índice de las salidas

En `~/r6-verificacion-6.2.2/`:

| Archivo | Contenido |
|---|---|
| `suite-5c7e653.txt` | La suite completa sobre A, sección 3 |
| `cribado-r6-5c7e653.txt` | La salida del cribado y la SHA-256 de `cribado.csv`, secciones 3 y 4 |
| `investigate_marked.py`, `negative_control.py` | Los guiones, idénticos a los de `docs/verificacion-6.2.2/` |
| `investigacion/informe.txt` | Referencias de A2, límites declarados y la tabla por corrida, sección 6 |
| `investigacion/veredictos.csv` | Las 3 430 comprobaciones, con su veredicto y su detalle |
| `investigacion/a2/` | Los archivos de A2 tomados con `git show` |
| `negative_control.txt` | La salida del control negativo, sección 7 |

`runs/r6/analisis/cribado.csv`, no versionado, como el resto de `runs/`.
