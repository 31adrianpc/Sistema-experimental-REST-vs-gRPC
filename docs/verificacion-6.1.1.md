# Verificación de la tarea 6.1.1 — congelación de la revisión de la campaña

Medio de verificación de la congelación de la revisión sobre la que corrió la campaña de R6, la
serie `r6`. Sostiene cuatro afirmaciones:

1. Las tres listas de bloque de la campaña salen del generador de **A1**, `9cc3879`, y se
   reproducen byte a byte desde él; las de R5 que generó una herramienta, `v531` y `v532`, se
   reproducen desde `f51cabd`.
2. Sobre la revisión congelada, **A2**, `98d92ec`, las dos versiones son funcionalmente
   equivalentes en los tres niveles de payload: comprobaciones (i) a (v) de la sección 4.
3. Las ocho imágenes de servicio contienen el mismo jar de `domain`, byte a byte, y son las mismas,
   por id, que ejecutaron las 162 corridas de la serie `r6`.
4. Las dos imágenes del lector de cgroups difieren solo en una etiqueta que pone Compose; ninguna
   capa con contenido difiere (comprobación 1.c, sección 5).

Es la verificación de equivalencia que la entrada 17 de `decisiones-pendientes.md` exigía antes
de la campaña; la de la tarea 4.1.10 (`verificacion-4.1.10.md`) fue una prueba de regresión de la
instrumentación.

Cada resultado va junto al comando que lo genera. Las secciones 2 a 4 son ejecuciones reales del
16 nov 2026, de 03:32 a 03:42 (UTC−5), con el árbol de trabajo limpio; sus salidas están en
`~/r6-verificacion-6.1.1/`, fuera del repositorio, con el guion que las produjo
(`run_verification.sh` y `fetch_responses.py`) y el resumen `REPORTE-bloque3.md`. Las comprobaciones
de la sección 5 y de la sección 2.4 se hicieron el mismo día, después de la campaña y en solo
lectura, sobre las imágenes de la campaña y con A2 en HEAD. Este documento se commitea después, en
una revisión que solo añade documentación.

---

## 1. Condiciones

| | |
|---|---|
| Revisión congelada (A2) | `98d92ec6c23409888323543ba6a607a01e472e75`, «6.1.1 Añade las listas de los tres bloques de la campaña» |
| Revisión del generador (A1) | `9cc387989ac6ee47e85786975e82f36982f7aa81`, «6.1.1 Fija el calentamiento de 140 s en el generador de listas» |
| Docker | Engine 29.8.1, Compose v5.5.1 |
| Maven del host | 3.9.16, por Maven Wrapper |
| Imágenes | Las de la campaña, construidas con `python3 measurement/build_images.py` sobre A2 |
| Límites de recursos | Los de `deploy/compose.common.yml`, los mismos de la campaña |
| Configuración del equipo | No aplicada: exige sudo, que solo aplica el registro de ejecución en las sesiones |

**Dos diferencias de condiciones respecto de la tarea 4.1.10:**
- **Sin `--no-cache`.** Las imágenes verificadas son las de la campaña, las que construye
  `build_images.py` con la etiqueta de la revisión, y no unas construidas aparte sin caché. Así la
  verificación recae sobre los artefactos que se midieron; la sección 3 lo comprueba por id.
- **Con los límites de `compose.common.yml`.** La 4.1.10 corrió sin límites, para que un fallo solo
  pudiera atribuirse a la instrumentación; aquí se verifica el despliegue tal como se mide.

---

## 2. Las revisiones A1 y A2 y las listas de la campaña

### 2.1 A1: el generador de listas de R6

A1 modifica solo `measurement/make_run_list.py` y su prueba:
- `WARMUP_S = 140` (D7; entradas 10 y 37), en lugar de 55 s;
- argumento obligatorio `--first-replica`, sin valor por defecto, y metadato `primera_replica` en
  la lista, para generar cada bloque con su propia semilla y continuar la numeración de réplicas;
- `VerificationListTest` se reescribió: comprueba que la sesión sigue aceptando las listas de R5,
  `v531` a `v534`, sin compararlas con el generador, que ya no las reproduce (sección 2.4).

```
python3 -m unittest discover -s measurement/tests -t measurement
```

Resultado: `Ran 165 tests`, `OK`. A2 solo añade las tres listas, de modo que el código de
`measurement/` es el mismo en A1 y en A2.

### 2.2 Las tres listas

Con el árbol en A1 (`01-listas.txt`):

```
python3 measurement/make_run_list.py --versions rest,grpc --concurrencies 1,10,50 \
    --payloads pequeno,mediano,grande --replicas-per-block 3 --blocks 1 \
    --first-replica 1 --seed 2026111601 --first-position 1 \
    --output measurement/listas/r6-block1.csv
python3 measurement/make_run_list.py ... --first-replica 4 --seed 2026111602 --first-position 55 \
    --output measurement/listas/r6-block2.csv
python3 measurement/make_run_list.py ... --first-replica 7 --seed 2026111603 --first-position 109 \
    --output measurement/listas/r6-block3.csv
sha256sum measurement/listas/r6-block*.csv
```

| Lista | Réplicas | Semilla | Posiciones | SHA-256 |
|---|---|---|---|---|
| `r6-block1.csv` | 1–3 | 2026111601 | 1–54 | `2360f987cfdf9d17548f66e19b1318556e27a807c2d8ad4c11de247c57a15ecf` |
| `r6-block2.csv` | 4–6 | 2026111602 | 55–108 | `e3efd2bba8ae1046e90f4423b2020ad82d3c28b2e42ab608333344724c3b8ceb` |
| `r6-block3.csv` | 7–9 | 2026111603 | 109–162 | `5e02df9a9b31db16844076f8404372c1480f651e6b2f47e881e578b6ff17cd92` |

Comprobación de su estructura con un guion que usa `run_record` (`02-comprobacion-listas.txt`,
con el guion copiado al final). Pasa en los tres bloques:
- 54 filas; las 18 combinaciones, 3 veces cada una;
- las réplicas del bloque, cada combinación con cada réplica una vez;
- posiciones correlativas y continuas entre bloques;
- 140/60/10 s y captura `si` en todas las filas;
- la semilla en los metadatos; las dos versiones mezcladas, 27 corridas de cada una;
- `run_record.parse_run_list` las acepta para la serie `r6`;
- 162 ids de corrida distintos entre los tres bloques.

### 2.3 Reproducibilidad de las tres listas desde A1

Desde un directorio temporal (`03-reproducibilidad.txt`):

```
git archive 9cc3879 measurement | tar -x -C <temporal>
# en <temporal>, los tres comandos de la sección 2.2
sha256sum measurement/listas/r6-block*.csv
cmp <temporal>/measurement/listas/r6-blockN.csv measurement/listas/r6-blockN.csv
```

Resultado: las tres listas regeneradas tienen las sumas de la sección 2.2, y `cmp` las da
idénticas a las de A2.

### 2.4 Reproducibilidad de las listas de R5

El generador de A1 ya no reproduce `v531` ni `v532`, que se generaron con 55 s de calentamiento y
sin `--first-replica`; su reproducibilidad queda ligada a `f51cabd`, la última revisión de R5.
Comprobado el 16 nov 2026, desde un directorio temporal, con los parámetros de sus metadatos:

```
git archive f51cabd measurement | tar -x -C <temporal>
# en <temporal>:
python3 measurement/make_run_list.py --versions rest,grpc --concurrencies 1,50 \
    --payloads pequeno,mediano,grande --replicas-per-block 3 --blocks 1 \
    --seed 20261110 --first-position 1 --output out/v531.csv
python3 measurement/make_run_list.py --versions rest,grpc --concurrencies 1,50 \
    --payloads pequeno,mediano,grande --replicas-per-block 3 --blocks 1 \
    --seed 20261116 --first-position 1 --output out/v532.csv
cmp out/v531.csv measurement/listas/v531.csv
cmp out/v532.csv measurement/listas/v532.csv
```

Resultado: las dos son idénticas a las versionadas, con SHA-256
`04465e31752c6cb88ff3ce1eef271bce68eb9e6c95ddf60c357b41fc22a97232` (`v531`) y
`e311e6d953ced396d5e177eb251fb80bd3810d1b7740d185d17ba8b4c7067214` (`v532`). Las listas no cambiaron
entre `f51cabd` y A2 (`git diff --stat f51cabd 98d92ec -- measurement/listas/v531.csv
measurement/listas/v532.csv` no muestra nada).

`v533` y `v534` se escribieron a mano, con 175 s de calentamiento, como declaran sus metadatos: no
son regenerables por ningún generador.

---

## 3. Las imágenes de A2

```
python3 measurement/build_images.py
docker image inspect --format '{{.Id}} {{index .Config.Labels "pe.edu.pucp.scattergather.revision"}}' <imagen>
```

Construcción en `04-build-A2.txt`; ids al empezar la verificación en `05-ids-imagenes-inicio.txt`
y al terminarla en `26-ids-imagenes-fin.txt`. Las diez imágenes llevan la etiqueta de revisión
`98d92ec6c23409888323543ba6a607a01e472e75`.

| Imagen | Id |
|---|---|
| `scattergather-rest-orchestrator-service` | `sha256:b64d8eb2e1e26e146ceac169eb117371bd6ea80eb0b1068db8d20d756b42a58e` |
| `scattergather-rest-catalog-service` | `sha256:8ed776bb31d2c2d9d81c7d4a467e4fa016fba7141cd1ae0572702478d3f05501` |
| `scattergather-rest-inventory-service` | `sha256:2432e6ed761d64e33b2d1086f5ec8d4c13b5cd079df7f725cce6b8b7419bbe27` |
| `scattergather-rest-pricing-service` | `sha256:c3bdf805620ac4a1217a135398d162bb2bc1f1396280391ef1e3617fa40f3842` |
| `scattergather-rest-cgroup-reader` | `sha256:af97f4c5dc9b5d772baad33014ba6f04056778d9f334ff7d9217cddc9f44e0d3` |
| `scattergather-grpc-orchestrator-service` | `sha256:a03d46f6348170bf1ba3b2df5dcf799ff88f3178af64fa5627a1886f7f8f2f38` |
| `scattergather-grpc-catalog-service` | `sha256:3164a681e1409e37065bda343938a1a34a759b6314ff11641c8635ab24dfc257` |
| `scattergather-grpc-inventory-service` | `sha256:733f0f652671ec7080d3c4f905e33bfa62824e9759c824d17592903dd71058d8` |
| `scattergather-grpc-pricing-service` | `sha256:b1ae11234d3d802a0a0af2004fe409da764e070e3fba4cb3461db7ddd87a95be` |
| `scattergather-grpc-cgroup-reader` | `sha256:f4b3bab207e07856a9aed766162f52e9ec7e243e8f7e9f655929668b0d6f6086` |

- **Ids al terminar = ids al empezar:** la verificación no reconstruyó ninguna imagen.
- **Son las de la campaña.** En los 162 `metadatos_*.json` de la serie `r6`, los ids del bloque
  `procedencia`, servicios y lector, coinciden con los de esta tabla para su versión.

---

## 4. Equivalencia sobre A2: comprobaciones (i) a (v)

En el orden en que las ejecutó `run_verification.sh`, de 03:35:21 a 03:41:44
(`00-progreso.txt`), sobre `git log -1` = A2 y `git status --porcelain` vacío (`10-head.txt`,
`10-status.txt`).

### 4.1 (v) `domain` sin cambios desde `c688445`

```
git diff --stat c688445 98d92ec6c23409888323543ba6a607a01e472e75 -- domain
```

Resultado (`11-domain-diff.txt`): vacío. `domain` no cambió desde el mecanismo de payload de la
tarea 5.2.2.

### 4.2 (iii) Grafo de módulos y dependencias efectivas

```
./mvnw -B -q -Prest,grpc,e2e dependency:tree -Dincludes=pe.edu.pucp.scattergather \
    -DoutputFile=<salida> -DappendOutput=true
./mvnw -B -Prest,grpc package -DskipTests dependency:list -DincludeScope=runtime -Dsort=true
```

Grafo (`12-dependency-tree.out`):
- todas las flechas apuntan hacia `domain`, que no depende de ningún módulo;
- `orchestrator-metrics` depende de `domain`, y lo usan los dos orquestadores y ningún worker;
- los módulos gRPC dependen además de `proto-grpc`, y `e2e` depende de `domain` solo en `test`.

Dependencias de ejecución (`13-dependency-list.txt`), recontadas por módulo:

| Módulo | Artefactos | gRPC, Protobuf o Netty | Tomcat, Spring Web o Jackson |
|---|---|---|---|
| `domain` | 0 | 0 | 0 |
| `orchestrator-metrics` | 20 | 0 | 1 (`spring-web`) |
| `orchestrator-rest` | 50 | 0 | 13 |
| `catalog-rest`, `inventory-rest`, `pricing-rest` | 40 cada uno | 0 | 13 |
| `proto-grpc` | 15 | 5 | 0 |
| `orchestrator-grpc` | 88 | 23 | 13 |
| `catalog-grpc`, `inventory-grpc`, `pricing-grpc` | 62 cada uno | 25 | 0 |

La versión REST no tiene ningún artefacto de gRPC, Protobuf o Netty, y los workers gRPC no tienen
Tomcat, Spring Web ni Jackson. Los dos orquestadores tienen Tomcat porque la interfaz externa es
HTTP/REST en las dos versiones, y `spring-web` les llega también por `orchestrator-metrics`.

### 4.3 (ii) El jar de `domain` en las ocho imágenes

Para cada imagen de servicio, el comando de `verificacion-4.1.10.md`, §5.1, con la suma del
`app.jar` añadida:

```
docker create --name extraer <imagen>
docker cp extraer:/app/app.jar app.jar
docker rm extraer
unzip -q app.jar 'BOOT-INF/lib/domain-*.jar'
sha256sum BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar
unzip -q BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar -d contenido
(cd contenido && find . -type f | LC_ALL=C sort | xargs sha256sum) | sha256sum
sha256sum app.jar
```

Resultado (`14-domain-jar.txt`): **una sola suma del jar y una sola del contenido en las ocho
imágenes.**

```
jar        1cfd7398118166a85febba5046924b44f9aff145df198c2ab67edbc3753fef77
contenido  cc220afce77a56498880deb911479a6dd71a82b183738b295ceb266ccbb62aff
```

Son las sumas de R5: la del jar, registrada en `v531` a `v534`, y la del contenido, comprobada
sobre `ef64083` (entrada 17). La suma del jar es también la que registra `suma_domain` en las 162
filas de `runs/r6/corridas.csv`. Los ocho `app.jar` tienen sumas distintas entre sí, como se
espera: cada uno empaqueta un servicio distinto.

### 4.4 (i) La suite de R2 en las dos versiones y los tres niveles

Para cada versión y cada nivel, con un solo despliegue levantado cada vez y sin `--build`:

```
SCATTERGATHER_PAYLOAD=<nivel> docker compose -f deploy/docker-compose.<versión>.yml up -d
# (iv), sección 4.5
./mvnw -B -Pe2e verify -De2e.payload=<nivel>        # gRPC: -De2e.compose=../deploy/docker-compose.grpc.yml
docker compose -f deploy/docker-compose.<versión>.yml down
```

Resultado (`22-suite-*.txt`, `25-resumen-suites.txt`, informes de failsafe en `22-failsafe-*/`):

| | `pequeno` | `mediano` | `grande` |
|---|---|---|---|
| REST | **BUILD SUCCESS** | **BUILD SUCCESS** | **BUILD SUCCESS** |
| gRPC | **BUILD SUCCESS** | **BUILD SUCCESS** | **BUILD SUCCESS** |
| Pruebas unitarias de `domain` | 100, 0 fallos | 100, 0 fallos | 100, 0 fallos |
| Extremo a extremo | 12: 11 ejecutadas, 1 omitida, 0 fallos | 13: 12 ejecutadas, 1 omitida, 0 fallos | 13: 12 ejecutadas, 1 omitida, 0 fallos |

**Tasa de error funcional: 0 %**, en las seis ejecuciones. La única omitida es
`ReferenceResponsesGeneratorIT#regenerar`, desactivada a propósito, como en R2 y en la 4.1.10. El
número de pruebas de extremo a extremo depende del nivel: con `pequeno` corre
`ReferenceResponsesIT`, que compara con el conjunto de referencia de R2, y con `mediano` y `grande`
corren en su lugar las dos de `PayloadLevelResponsesIT`.

### 4.5 (iv) Respuestas idénticas entre versiones

Con cada despliegue levantado, antes de la suite, `fetch_responses.py` envía un POST a
`/api/products/summary` por cada id de 1 a 1000 y por cada uno de los 10 de referencia, y escribe
por id el código, la longitud y el SHA-256 del cuerpo:

```
python3 fetch_responses.py 21-respuestas-<versión>-<nivel>.tsv
cmp 21-respuestas-rest-<nivel>.tsv 21-respuestas-grpc-<nivel>.tsv
```

Resultado (`21-respuestas-*.txt`, `24-comparacion-respuestas.txt`):
- 1010 solicitudes por despliegue, todas con 200;
- en los tres niveles, `cmp` da idénticas las tablas de REST y gRPC: **la misma longitud y el mismo
  SHA-256 del cuerpo por id**;
- la respuesta al id 1 mide 231, 20 231 y 200 231 B con `pequeno`, `mediano` y `grande`: la
  diferencia con `pequeno` es exactamente 2·Δ, por los Δ caracteres que se añaden a `description` y
  a `warehouse`.

---

## 5. Comprobación 1.c: las dos imágenes del lector

Las dos versiones despliegan su propia imagen del lector de cgroups, con el mismo `Dockerfile` y
el mismo `reader.py`, y el registro de ejecución anota un id distinto en cada una. Comparación en
solo lectura, sin levantar contenedores:

```
docker image inspect scattergather-rest-cgroup-reader > reader-rest.json
docker image inspect scattergather-grpc-cgroup-reader > reader-grpc.json
# comparación campo por campo de los dos JSON
```

| | REST | gRPC |
|---|---|---|
| Id (digest del índice OCI) | `af97f4c5…` | `f4b3bab2…` |
| `RootFS.Layers` | 5 capas | las mismas 5, en el mismo orden |
| `Env`, `Entrypoint`, `Created`, tamaño, arquitectura | — | idénticos |
| Etiqueta `pe.edu.pucp.scattergather.revision` | `98d92ec…` | `98d92ec…` |
| Etiqueta `com.docker.compose.project` | `scattergather-rest` | `scattergather-grpc` |

**La diferencia de id sale de la etiqueta `com.docker.compose.project`.** Compose añade a cada
imagen que construye esa etiqueta, con el `name:` de su archivo de despliegue. La etiqueta forma
parte de la configuración de la imagen:
- las configuraciones difieren, `a5e90b62…` en REST y `4435b772…` en gRPC (`04-build-A2.txt`);
- por eso difieren también el manifiesto y el índice, cuyo digest es el id.

**Ninguna capa con contenido difiere**: las capas son las mismas cinco. Lo demás que no coincide
—`Identity.Build`, `Metadata.LastTagTime`, `RepoTags` y `RepoDigests`— son metadatos locales del
almacén de imágenes, no parte de la imagen.

---

## 6. Índice de las salidas

En `~/r6-verificacion-6.1.1/`:

| Archivo | Contenido |
|---|---|
| `00-build-A1.txt` | Construcción de las imágenes con `build_images.py` sobre A1 |
| `01-listas.txt` | Generación de las tres listas y sus SHA-256 |
| `02-comprobacion-listas.txt` | Comprobación de la estructura de las listas, con el guion |
| `03-reproducibilidad.txt` | Regeneración de las listas desde `git archive 9cc3879` y `cmp` |
| `04-build-A2.txt` | Construcción de las imágenes de la campaña sobre A2 |
| `05-ids-imagenes-inicio.txt`, `26-ids-imagenes-fin.txt` | Ids y etiqueta de revisión de las diez imágenes |
| `00-progreso.txt` | Hora y código de salida de cada paso de `run_verification.sh` |
| `10-head.txt`, `10-status.txt` | Revisión y estado del árbol |
| `11-domain-diff.txt` | (v) |
| `12-dependency-tree.txt`, `12-dependency-tree.out`, `13-dependency-list.txt` | (iii) |
| `14-domain-jar.txt` | (ii) |
| `20-up-*.txt`, `23-down-*.txt` | Levantamiento y bajada de cada despliegue |
| `21-respuestas-*.tsv`, `21-respuestas-*.txt`, `24-comparacion-respuestas.txt` | (iv) |
| `22-suite-*.txt`, `22-failsafe-*/`, `25-resumen-suites.txt` | (i) |
| `run_verification.sh`, `fetch_responses.py`, `script-comprobacion-listas.py` | Guiones |
| `REPORTE-bloque3.md` | Resumen de la verificación |
