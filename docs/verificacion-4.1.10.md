# Verificación de la tarea 4.1.10 — la suite de R2 sobre la instrumentación

Medio de verificación del cierre de la tarea 4.1.10. Sostiene tres afirmaciones sobre la
revisión **`b06037f`**, que contiene el punto de medición interno del fan-out en `domain`
(tarea 4.1.10, parte 1, `ef230be`) y su registro con Micrometer en los orquestadores (tarea
4.1.6):

1. La instrumentación no alteró el comportamiento funcional de ninguna de las dos versiones:
   la suite completa de R2, ampliada con `MetricsEndpointIT`, pasa contra las dos con tasa de
   error funcional del 0 %.
2. Cada versión clasifica los fallos de una rama con la causa que se documenta en la
   sección 4.
3. Las ocho imágenes contienen el mismo jar de `domain`, byte a byte, con una sola suma.

Es una **prueba de regresión** de la instrumentación, no la verificación de equivalencia que
respalde la campaña: esa se hace sobre la revisión que se congele después de la tarea 5.2.2
(entrada 17 de `decisiones-pendientes.md`).

Cada resultado va junto al comando que lo genera. Todas las salidas son de ejecuciones reales
del 14 oct 2026, sobre `b06037f` y con el árbol de trabajo limpio. Este documento se commitea
después, en una revisión que solo añade documentación.

---

## 1. Condiciones

| | |
|---|---|
| Revisión | `b06037f9d5dc85fa208ad86b4b6e7e1219589316` |
| Docker | Engine 29.8.1, Compose v5.5.1 |
| JDK del host | OpenJDK 21.0.12.1 |
| Maven del host | 3.9.16, por Maven Wrapper |
| Límites de recursos | Ninguno: los mismos archivos de Compose que en R2. Los parámetros de la tarea 4.1.5 se aplican después, para que un fallo aquí solo pueda atribuirse a la instrumentación |

---

## 2. Construcción

Las ocho imágenes, sin reutilizar ninguna capa:

```
docker compose -f deploy/docker-compose.rest.yml build --no-cache
docker compose -f deploy/docker-compose.grpc.yml build --no-cache
```

| | REST | gRPC |
|---|---|---|
| Construcción de las cuatro imágenes | 56 s | 73 s |
| Resultado | Las cuatro construidas | Las cuatro construidas |

La misma limitación que en V2.1 (`verificacion-v2.1.md`, §1.1): `--no-cache` no vacía la caché
de Maven que BuildKit monta dentro de las builds.

---

## 3. Suite completa

Pasos de `proceso-de-verificacion.md` y del `README.md`, primero con REST y después con gRPC,
con un solo despliegue levantado cada vez:

```
docker compose -f deploy/docker-compose.rest.yml up -d
./mvnw -B -Pe2e verify
docker compose -f deploy/docker-compose.rest.yml down
docker compose -f deploy/docker-compose.grpc.yml up -d
./mvnw -B -Pe2e verify -De2e.compose=../deploy/docker-compose.grpc.yml
docker compose -f deploy/docker-compose.grpc.yml down
```

| | REST | gRPC |
|---|---|---|
| Suite | **BUILD SUCCESS** | **BUILD SUCCESS** |
| Duración de la suite | 63 s | 44 s |
| Pruebas unitarias de `domain` | 54, 0 fallos | 54, 0 fallos |
| Extremo a extremo | 12: 11 ejecutadas, 1 omitida, 0 fallos | 12: 11 ejecutadas, 1 omitida, 0 fallos |
| Solicitudes emitidas / verificadas / inesperadas | 117 / 27 / 0 | 119 / 27 / 0 |
| Caso 4, corte por timeout | 10 011 ms | 10 022 ms |
| Paralelismo, tres workers congelados | 10 010 ms | 10 020 ms |
| Mediana del orquestador en el camino feliz | 5,273 ms | 4,475 ms |

**Tasa de error funcional: 0 %.** Ninguna prueba falló. La única omitida es
`ReferenceResponsesGeneratorIT#regenerar`, desactivada a propósito salvo petición expresa
(`inventario-de-pruebas.md`); es la misma omisión declarada de R2. Las 27 solicitudes
verificadas son las mismas en las dos versiones; la diferencia en las emitidas son sondeos de
disponibilidad, cuyo número depende de los tiempos de restauración.

Respecto de V2.1, la suite tiene 9 pruebas unitarias más (las del punto de medición, en
`ScatterGatherOrchestratorTest`) y 4 de extremo a extremo más (`MetricsEndpointIT`, tarea
4.1.6). Las 12 solicitudes verificadas de más son las de `MetricsEndpointIT`.

Duración de cada prueba de extremo a extremo, de los informes de failsafe
(`e2e/target/failsafe-reports/TEST-*.xml`):

| Prueba | REST | gRPC |
|---|---|---|
| `DegradedSystemIT#workerDetenido` | 12,58 s | 3,18 s |
| `DegradedSystemIT#workerCongelado` | 10,36 s | 10,44 s |
| `FanOutParallelismIT#elFanOutEsParalelo` | 10,84 s | 10,79 s |
| `FanOutParallelismIT#latenciaDelOrquestadorEnElCaminoFeliz` | 0,54 s | 0,83 s |
| `MetricsEndpointIT#unWorkerDetenidoCuentaUnFalloDeSuRama` | 12,46 s | 3,13 s |
| `MetricsEndpointIT#unWorkerCongeladoCuentaUnVencimiento` | 10,43 s | 10,40 s |
| `MetricsEndpointIT#lasSolicitudesCorrectasSumanEnLosRecuentos` | 0,35 s | 0,21 s |
| `MetricsEndpointIT#exponeExactamenteLasSeriesEsperadas` | 0,29 s | 0,23 s |
| `ReferenceResponsesIT#elSistemaReproduceElConjuntoDeReferencia` | 0,08 s | 0,10 s |
| `ProductSummaryEndpointIT`, los dos métodos | 0,04 s | 0,04 s |

---

## 4. Causa registrada para cada fallo provocado

`MetricsEndpointIT` congela `inventory-service` y detiene `pricing-service`, y comprueba qué
contador de `scattergather.failures` sube. Con el worker detenido imprime la causa:

```
REST:  Worker detenido: la rama pricing registró un vencimiento (timeout)
gRPC:  Worker detenido: la rama pricing registró un error (error)
```

| Fallo provocado | REST | gRPC |
|---|---|---|
| Worker congelado (`docker pause`) | `timeout` | `timeout` |
| Worker detenido (`docker compose stop`) | `timeout` | `error` |

- **Worker congelado.** Las dos versiones lo reconocen como vencimiento. En REST confirma la
  regla de `RestTimeoutDetector` (D-239) para el vencimiento antes de recibir la respuesta. El
  vencimiento durante la lectura del cuerpo sigue sin verificar (entrada 23).
- **Worker detenido.** REST espera el plazo de 10 s y lo cuenta como vencimiento; gRPC falla
  en unos 3 s de prueba completa, restauración incluida, sin esperar el plazo, y lo cuenta como
  error. Es la asimetría del escenario C de la entrada 30, ahora clasificada por el propio
  sistema. Su lectura está en las entradas 23 y 30.

---

## 5. El jar de `domain` en las ocho imágenes

### 5.1 Comando

Para una imagen, desde un directorio vacío; es el de `verificacion-v2.1.md`, §2.2, con la suma
del jar entero añadida:

```
docker create --name extraer scattergather-rest-catalog-service
docker cp extraer:/app/app.jar app.jar
docker rm extraer
unzip -q app.jar 'BOOT-INF/lib/domain-*.jar'
sha256sum BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar
unzip -q BOOT-INF/lib/domain-1.0.0-SNAPSHOT.jar -d contenido
(cd contenido && find . -type f | LC_ALL=C sort | xargs sha256sum) | sha256sum
```

### 5.2 Resultado

| Imagen | Suma del jar | Suma del contenido |
|---|---|---|
| `scattergather-rest-orchestrator-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-rest-catalog-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-rest-inventory-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-rest-pricing-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-grpc-orchestrator-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-grpc-catalog-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-grpc-inventory-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |
| `scattergather-grpc-pricing-service` | `be043c74…4ddbfb` | `76b7063c…0d5c2f` |

Sumas completas:

```
jar        be043c743de2cbd459491cf55bee51c03a4b356bf611939bfe2f476f4c4ddbfb
contenido  76b7063c804be261454f1505a109cdb6bdc8818bd8fc75a1a0f7ebce500d5c2f
```

**Las ocho imágenes contienen el mismo jar, byte a byte.** Es el efecto de
`project.build.outputTimestamp`, fijado en la parte 1 (D-241): en V2.1 los ocho jars tenían
sumas distintas y solo coincidía su contenido. Desde esta revisión basta una sola suma.

La suma del contenido difiere de la de V2.1 (`d6eee7fe…`) porque `domain` cambió: la parte 1
añadió `Branch`, `FailureCause`, `ScatterGatherRecorder` y modificó
`ScatterGatherOrchestrator`. Las 27 entradas del jar, con su suma:

```
2132c0d2b27e2eed7c6cbb5f2b98f53be1a69b1ea20c583f7347552c371af7f1  ./META-INF/MANIFEST.MF
39a115dc78d9b88c45d43fe5c0ea9b1bbe3b8877b7e0cabedb45a639de5c51fa  ./META-INF/maven/pe.edu.pucp.scattergather/domain/pom.properties
9b1f89e9a29cd6f040ae350601a6227dfa453bf3939a65e9ea6fe5a950e36c63  ./META-INF/maven/pe.edu.pucp.scattergather/domain/pom.xml
1e16bd5a33fdc8237ce2dea55c7b00a1b622db7de4c25f15bc26241de1582fca  ./pe/edu/pucp/scattergather/domain/client/CatalogClient.class
c15d68ac577bc24d2d4dd5dd667c1de4c36af12c3f2fb25dd62dd74f4a4791aa  ./pe/edu/pucp/scattergather/domain/client/InventoryClient.class
4eb34a5568fdf9d6bb7a7b641f14cd66e781519337e380ac7bfa43a34a01ee31  ./pe/edu/pucp/scattergather/domain/client/PricingClient.class
dea408529b2b24b7b802ef1244d05fac5d15d1f32ae4cb87ac0ce0f9587d60c8  ./pe/edu/pucp/scattergather/domain/client/package-info.class
d92ec5ebcd0e22b64299e683b06e5976851cd42839e4074755a811c00afb7190  ./pe/edu/pucp/scattergather/domain/dto/CatalogInfoDTO.class
995be745753949ede55f00f64f34199aba82c4eaa04172c47358fbbbc85fff5c  ./pe/edu/pucp/scattergather/domain/dto/InventoryInfoDTO.class
a848de612a6eba15d12e5ff2a15908afa136d51f83fd5bbdde87cf26f1fbdd64  ./pe/edu/pucp/scattergather/domain/dto/PricingInfoDTO.class
44942f2f4303aff72addd595536731c1915c67c4b3dad609f63661a5daea953c  ./pe/edu/pucp/scattergather/domain/dto/ProductRequestDTO.class
4e1a22e3ff64a971673c63c319c190ff43f24a5074c135cd6bfdf9815ae8de94  ./pe/edu/pucp/scattergather/domain/dto/ProductSummaryDTO.class
5cdef977d617558b7af309901bdf12517f2bceb021cdf6d53a6414fecdaed81a  ./pe/edu/pucp/scattergather/domain/dto/package-info.class
c1481677ef0a9c3805469c07f9788971d7cacce43aea60d503a109430cff867a  ./pe/edu/pucp/scattergather/domain/generator/CatalogInfoGenerator.class
774f860e58dd90b7c848b0695c0ffc177fbe019cb6823319102c94660929cabb  ./pe/edu/pucp/scattergather/domain/generator/InventoryInfoGenerator.class
3bfe6b6534959448ab72b431d74f4bdaa5898bbd61ffcaa5fc516e10864fb38b  ./pe/edu/pucp/scattergather/domain/generator/PayloadSizePolicy.class
91e5a1e5881961d0717c0d904317d152dda4eeb1214253525835a7ba22970336  ./pe/edu/pucp/scattergather/domain/generator/PricingInfoGenerator.class
e2b8f3ad6a5bb2672c6b7c14029919c016ef29a7430cdcadb5951098a233d114  ./pe/edu/pucp/scattergather/domain/generator/package-info.class
f7115eacaf073f6ec804a5962b10f73d5529c563c3aaf497f4cc06ea773f9cf9  ./pe/edu/pucp/scattergather/domain/orchestration/Branch.class
4da8a5070c6cb67b1df5a3ac5ffa56594842a2c873a326df798fc01ba9aeea21  ./pe/edu/pucp/scattergather/domain/orchestration/FailureCause.class
fba0792c2827e15ce68e437044cd93a8d590473784908d2105bfeb974ce8acf9  ./pe/edu/pucp/scattergather/domain/orchestration/OrchestrationException.class
ee310caa47536f7701813418c9c353a2750ada06f315dddb2af8fafa01a869fc  ./pe/edu/pucp/scattergather/domain/orchestration/ProductSummaryAssembler.class
ebb10ae1972ad5f0bbedefa79a05c871523d4920ed14f75e2b73c9a5749596f8  ./pe/edu/pucp/scattergather/domain/orchestration/ScatterGatherOrchestrator$Timed.class
b778b05ad1ba660475c3744c7e4ac5f2f647696f7c09c516559d49e62caf8288  ./pe/edu/pucp/scattergather/domain/orchestration/ScatterGatherOrchestrator.class
4998f91decb3e9cf073aaeb0141a527223061bc4b42b32f1eb2bc0ed267443d7  ./pe/edu/pucp/scattergather/domain/orchestration/ScatterGatherRecorder$1.class
c4b2c2cf3e3b5ac9a0ab85f464b288f3e229ca0de2f483236ee8552ea3e8fdb7  ./pe/edu/pucp/scattergather/domain/orchestration/ScatterGatherRecorder.class
994139a372eed1747866932b7d30b69cf9dfb7ebfcc3ff7a78d2b904b9c8e81d  ./pe/edu/pucp/scattergather/domain/orchestration/package-info.class
```

Las clases que no cambiaron conservan la suma de V2.1. También `orchestration/package-info.class`,
aunque la parte 1 amplió su Javadoc: el Javadoc no llega al bytecode.

### 5.3 Coincidencia con la construcción en el host

La suma del jar coincide también con la de la parte 1 (`be043c74…`), que se construyó en el host
con `./mvnw -B -pl domain clean package` sobre `ef230be`. `domain` no cambió entre `ef230be` y
`b06037f` (`git diff --stat ef230be b06037f -- domain` no muestra nada).

No era seguro que coincidiera. El host compila con OpenJDK 21.0.12.1 de la distribución del
sistema operativo, y las imágenes con Eclipse Temurin 21.0.12 (`javac -version` en
`maven:3.9.16-eclipse-temurin-21`). `outputTimestamp` fija las fechas, el orden y los permisos
de las entradas, pero no el bytecode: un compilador de otra versión o de otra distribución
podría generar clases distintas, y el manifiesto solo registra la versión mayor
(`Build-Jdk-Spec: 21`). Aquí los dos compiladores produjeron las mismas clases. La suma que
cuenta para la campaña es la de las imágenes, no la del host.
