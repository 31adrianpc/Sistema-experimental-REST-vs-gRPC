# Guía de implementación — versión REST

Inventario factual de lo implementado en WP 2.1 (tareas 2.1.1 a 2.1.4). Describe qué hace
el código, sin explicar los mecanismos que emplea.

Estado del paquete: cerrado. Los cuatro servicios levantan con Docker Compose y el
orquestador responde. La versión gRPC no existe todavía.

---

## 1. Inventario de archivos

### 1.1 Raíz del proyecto

| Archivo | Qué contiene |
|---|---|
| `pom.xml` | POM padre. Hereda de `spring-boot-starter-parent` 4.1.1, fija `java.version` 21, declara los cinco módulos y gestiona la versión del artefacto `domain`. |
| `.gitignore` | Exclusiones de Maven, Java, IntelliJ, Eclipse, VS Code, NetBeans y sistema operativo. |
| `.dockerignore` | Excluye del contexto de construcción `target/`, `**/target/`, `.git/`, `docs/`, `*.md`, `deploy/` y ficheros de IDE. |

### 1.2 Módulo `domain`

Sin ninguna dependencia declarada. Se compila una sola vez y lo consumen los cuatro
módulos REST.

**`dto/`** — los cinco records de las Tablas D.2 y D.3.

| Archivo | Qué contiene |
|---|---|
| `ProductRequestDTO.java` | Record de un componente: `productId` (`Long`). |
| `CatalogInfoDTO.java` | Record: `productId`, `name`, `description`, `category`. |
| `InventoryInfoDTO.java` | Record: `productId`, `availableQuantity`, `warehouse`. |
| `PricingInfoDTO.java` | Record: `productId`, `basePrice`, `discount`, `finalPrice`. |
| `ProductSummaryDTO.java` | Record plano de nueve componentes; el orden y el origen de cada campo siguen la Tabla D.3. |
| `package-info.java` | Documenta la procedencia de los nombres y la planitud del resumen. |

**`client/`** — contratos de acceso a los workers. Ninguna implementación.

| Archivo | Qué contiene |
|---|---|
| `CatalogClient.java` | Interfaz con un método: `fetchCatalogInfo(ProductRequestDTO) → CatalogInfoDTO`. |
| `InventoryClient.java` | Interfaz con un método: `fetchInventoryInfo(ProductRequestDTO) → InventoryInfoDTO`. |
| `PricingClient.java` | Interfaz con un método: `fetchPricingInfo(ProductRequestDTO) → PricingInfoDTO`. |
| `package-info.java` | Señala este paquete como la frontera donde divergen las dos versiones. |

**`generator/`** — construcción de las respuestas de los workers.

| Archivo | Qué contiene |
|---|---|
| `PayloadSizePolicy.java` | Punto único donde se deciden las longitudes. `TEXT_LENGTH = 32` (l. 41), `FILLER` (l. 44), `text(label, productId)` que devuelve siempre 32 caracteres (l. 58-66) y `codes(prefix, count)` que construye códigos de ancho constante (l. 82-96). |
| `CatalogInfoGenerator.java` | `generate(long)` (l. 27). Construye `name` y `description` con `text()`, y toma `category` de `CATEGORIES`, 20 códigos creados con `codes("Categoria-", 20)` (l. 21). |
| `InventoryInfoGenerator.java` | `generate(long)` (l. 34). `availableQuantity` = `100 + floorMod(productId, 900)` (l. 27-28, 37); `warehouse` sale de `WAREHOUSES`, 10 códigos (l. 17). |
| `PricingInfoGenerator.java` | `generate(long)` (l. 40). `basePrice` = `10.0 + floorMod(productId, 990)`; `discount` de `DISCOUNTS = {0.00, 0.25, 0.50}` (l. 34); `finalPrice = basePrice * (1 - discount)` (l. 43). Único generador con cálculo. |
| `package-info.java` | Remite a la entrada 3 de `decisiones-pendientes.md`. |

**`orchestration/`** — algoritmo scatter-gather.

| Archivo | Qué contiene |
|---|---|
| `ScatterGatherOrchestrator.java` | Recibe por constructor los tres clientes y un `Executor` (l. 46-58). `aggregate(ProductRequestDTO)` (l. 74-103) es el flujo completo. Privados: `awaitAll` (l. 113), `requestedProductId` (l. 131), `requireResponse` (l. 141), `verifyCorrespondence` (l. 151). |
| `ProductSummaryAssembler.java` | `assemble(request, catalog, inventory, pricing)` (l. 35-51). Copia nueve campos a `ProductSummaryDTO`. Sin cálculo. |
| `OrchestrationException.java` | `RuntimeException` con constructores de mensaje y de mensaje más causa. Tipo único de fallo de la orquestación. |
| `package-info.java` | Describe el contenido del paquete. |

### 1.3 Módulo `orchestrator-rest`

| Archivo | Qué contiene |
|---|---|
| `OrchestratorRestApplication.java` | Clase `@SpringBootApplication` con `main`. |
| `config/OrchestratorProperties.java` | Record `@ConfigurationProperties(prefix = "scattergather")` (l. 25) con `catalog`, `inventory`, `pricing` (record anidado `Worker(String url)`, l. 35) y `timeout` (`Duration`). |
| `config/OrchestratorConfiguration.java` | `@Configuration(proxyBeanMethods = false)` (l. 34). Declara `scatterGatherExecutor` (l. 50), los tres beans de cliente (l. 55, 61, 67) y `scatterGatherOrchestrator` (l. 78). El método privado `workerRestClient` (l. 125-140) construye cada `RestClient`. |
| `client/RestCatalogClient.java` | Implementa `CatalogClient`. `PATH = "/api/catalog/info"` (l. 22). POST con cuerpo JSON y respuesta a `CatalogInfoDTO` (l. 32-38). |
| `client/RestInventoryClient.java` | Igual, con `PATH = "/api/inventory/info"`. |
| `client/RestPricingClient.java` | Igual, con `PATH = "/api/pricing/info"`. |
| `web/ProductSummaryController.java` | `@RestController` en `/api/products` (l. 22-23). `summarize` responde a `POST /summary` (l. 49-58): delega en `aggregate` y traduce `OrchestrationException` a 502 sin cuerpo. |
| `application.yml` | Puerto 8080, nombre de aplicación, hilos virtuales, compresión desactivada, `scattergather.timeout` y las tres URL base. |
| `Dockerfile` | Construcción multietapa. |
| `pom.xml` | Depende de `spring-boot-starter-web` y de `domain`; declara `spring-boot-maven-plugin`. |

### 1.4 Módulos `catalog-rest`, `inventory-rest`, `pricing-rest`

Los tres tienen exactamente los mismos archivos, con los mismos contenidos salvo nombre,
puerto, DTO y generador.

| Archivo | Qué contiene |
|---|---|
| `<X>RestApplication.java` | Clase `@SpringBootApplication` con `main`. |
| `web/<X>Controller.java` | `@RestController` en `/api/<servicio>` (l. 25-26). Método `info` en `POST /info` (l. 29-34): recibe `ProductRequestDTO`, invoca `<X>InfoGenerator.generate(request.productId())` y devuelve el DTO. |
| `application.yml` | Nombre de aplicación, hilos virtuales, compresión desactivada y puerto (8081, 8082, 8083). |
| `Dockerfile` | Construcción multietapa. |
| `pom.xml` | `spring-boot-starter-web`, `domain` y `spring-boot-maven-plugin`. |

### 1.5 `deploy/`

| Archivo | Qué contiene |
|---|---|
| `docker-compose.rest.yml` | Proyecto `scattergather-rest` (l. 19). Cuatro servicios con los nombres del Anexo D. Cada uno construye desde el contexto `..` con su propio Dockerfile y publica su puerto. `orchestrator-service` añade tres variables de entorno (l. 56-58) y `depends_on` de los tres workers (l. 59-63). Sin límites de recursos, sin healthchecks y sin política de reinicio. |

---

## 2. Recorrido de una solicitud

Punto de partida: `POST http://localhost:8080/api/products/summary` con cuerpo
`{"productId": 42}`.

**1. Entrada.** Tomcat acepta la conexión en el puerto 8080 y atiende la solicitud en un
hilo virtual (`spring.threads.virtual.enabled: true`).

**2. Enrutado y deserialización.** Spring MVC resuelve
`ProductSummaryController.summarize` (`ProductSummaryController:52`). Jackson deserializa
el cuerpo a `ProductRequestDTO`.

**3. Delegación.** `summarize` invoca `orchestrator.aggregate(request)` dentro de un
`try` (`ProductSummaryController:54`).

**4. Validación de entrada.** `aggregate` llama a `requestedProductId(request)`
(`ScatterGatherOrchestrator:75`, definido en l. 131). Si `request` o `request.productId()`
son nulos, lanza `OrchestrationException` y no se emite ninguna llamada.

**5. Fan-out.** Se crean tres `CompletableFuture` con `supplyAsync` sobre
`scatterGatherExecutor` (`ScatterGatherOrchestrator:79-84`), en este orden: catálogo,
inventario, precio. Cada uno invoca el método de su interfaz de cliente.

**6. Llamada HTTP.** En cada tarea, la implementación correspondiente ejecuta la llamada
bloqueante. Para catálogo: `RestCatalogClient.fetchCatalogInfo`
(`RestCatalogClient:31-38`) hace `post()`, `uri("/api/catalog/info")`, fija
`Content-Type` y `Accept` a `application/json`, envía el `ProductRequestDTO` como cuerpo,
llama a `retrieve()` y convierte la respuesta a `CatalogInfoDTO`. Los otros dos clientes
hacen lo mismo contra sus rutas y sus DTO.

**7. Atención en el worker.** Cada worker recibe la solicitud en su puerto,
`<X>Controller.info` la enruta (`CatalogController:32`), y llama a
`<X>InfoGenerator.generate(request.productId())`. El generador construye el DTO leyendo
las longitudes de `PayloadSizePolicy`. `PricingInfoGenerator` calcula además
`finalPrice`. El DTO se serializa como JSON y vuelve.

**8. Fan-in.** `awaitAll(catalogCall, inventoryCall, pricingCall)`
(`ScatterGatherOrchestrator:91`, definido en l. 113) llama a
`CompletableFuture.allOf(...).join()`. Devuelve el control cuando las tres tareas han
terminado. Si alguna terminó con excepción, la traduce a `OrchestrationException`
conservando la causa (l. 118).

**9. Recogida de resultados.** Se invoca `join()` sobre cada future y el resultado pasa
por `requireResponse` (`ScatterGatherOrchestrator:93-95`), que lanza
`OrchestrationException` si el cuerpo llegó nulo.

**10. Verificación de correspondencia.** `verifyCorrespondence` compara el `productId`
solicitado con el de cada una de las tres respuestas
(`ScatterGatherOrchestrator:98-100`). Cualquier discrepancia lanza
`OrchestrationException`.

**11. Ensamblado.** `ProductSummaryAssembler.assemble` (`ScatterGatherOrchestrator:102`)
construye el `ProductSummaryDTO` copiando `productId` de la solicitud original y los ocho
campos restantes de los tres DTO de worker (`ProductSummaryAssembler:41-51`).

**12. Salida.** `summarize` envuelve el resultado en `ResponseEntity.ok(...)`. Jackson lo
serializa y Tomcat lo escribe. k6 recibe 200 con el resumen plano.

**Camino de fallo.** Cualquier `OrchestrationException` lanzada en los pasos 4, 8, 9 o 10
sube hasta el `catch` de `ProductSummaryController:55`, que devuelve
`ResponseEntity.status(HttpStatus.BAD_GATEWAY).build()`: 502 sin cuerpo. La excepción no
sale del controlador, de modo que no se registra nada en el log. No hay reintentos ni
respuestas parciales.

---

## 3. Configuración

### 3.1 Qué es configurable y dónde

| Propiedad | Valor en `application.yml` | Variable de entorno equivalente | Fijada por Compose |
|---|---|---|---|
| `server.port` | 8080 / 8081 / 8082 / 8083 | `SERVER_PORT` | No |
| `spring.application.name` | `<servicio>-service` | `SPRING_APPLICATION_NAME` | No |
| `spring.threads.virtual.enabled` | `true` | `SPRING_THREADS_VIRTUAL_ENABLED` | No |
| `server.compression.enabled` | `false` | `SERVER_COMPRESSION_ENABLED` | No |
| `scattergather.timeout` | `10s` | `SCATTERGATHER_TIMEOUT` | No |
| `scattergather.catalog.url` | `http://localhost:8081` | `SCATTERGATHER_CATALOG_URL` | **Sí** → `http://catalog-service:8081` |
| `scattergather.inventory.url` | `http://localhost:8082` | `SCATTERGATHER_INVENTORY_URL` | **Sí** → `http://inventory-service:8082` |
| `scattergather.pricing.url` | `http://localhost:8083` | `SCATTERGATHER_PRICING_URL` | **Sí** → `http://pricing-service:8083` |

Las cuatro últimas solo existen en `orchestrator-rest`. Las tres URL se enlazan a
`OrchestratorProperties` mediante el enlace relajado de propiedades: la forma anidada
`scattergather.catalog.url` corresponde a `SCATTERGATHER_CATALOG_URL`.

### 3.2 Precedencia

De mayor a menor, para lo que aplica a este sistema:

1. **Variables de entorno del contenedor**, declaradas en `docker-compose.rest.yml:56-58`.
2. **`application.yml`** empaquetado dentro del jar, en `BOOT-INF/classes/`.

Fuera de contenedores no hay variables de entorno definidas, de modo que rigen los valores
de `application.yml`, que apuntan a `localhost`. Dentro de contenedores, las tres URL de
worker quedan sobrescritas por los nombres de servicio; el resto de propiedades no se
sobrescribe.

### 3.3 Qué no es configurable

Está construido en código y solo se cambia recompilando.

| Elemento | Dónde | Valor |
|---|---|---|
| Tipo de executor del fan-out | `OrchestratorConfiguration:51` | `Executors.newVirtualThreadPerTaskExecutor()` |
| Versión de HTTP del cliente | `OrchestratorConfiguration:127` | `HTTP_1_1` |
| Timeout de conexión | `OrchestratorConfiguration:128` | el valor de `scattergather.timeout` |
| Timeout de lectura | `OrchestratorConfiguration:133` | el mismo valor |
| Executor del cliente HTTP | `OrchestratorConfiguration:129` | el mismo `scatterGatherExecutor` |
| Compresión del cliente | `OrchestratorConfiguration:134` | `enableCompression(false)` |
| Ruta de cada worker | `RestCatalogClient:22` y equivalentes | `/api/<servicio>/info` |
| Ruta de la interfaz externa | `ProductSummaryController:23, 49` | `/api/products/summary` |
| Longitud de los textos generados | `PayloadSizePolicy:41` | `TEXT_LENGTH = 32` |
| Contenido de relleno | `PayloadSizePolicy:44` | `FILLER` |
| Número de categorías y almacenes | `CatalogInfoGenerator:21`, `InventoryInfoGenerator:17` | 20 y 10 |
| Rango de cantidad | `InventoryInfoGenerator:27-28` | `[100, 999]` |
| Rango de precio base | `PricingInfoGenerator:19-20` | `[10.0, 999.0]` |
| Descuentos posibles | `PricingInfoGenerator:34` | `{0.00, 0.25, 0.50}` |
| Imagen base de ejecución | `Dockerfile:32` de cada módulo | `eclipse-temurin:21.0.12_8-jre` |
| Imagen base de construcción | `Dockerfile:13` | `maven:3.9.16-eclipse-temurin-21` |
| Arranque de la JVM | `Dockerfile:41` | `["java", "-jar", "app.jar"]`, sin flags |

No hay límites de CPU ni de memoria declarados en ningún sitio. Es el alcance fijado por
la entrada 5 de `decisiones-pendientes.md`.

---

## 4. Simetría entre los cuatro servicios

### 4.1 Idéntico en los cuatro

- **Dependencias.** `spring-boot-starter-web` y `domain`, y nada más. Los cuatro resuelven
  el mismo conjunto de 40 artefactos.
- **Gestión de versiones.** Todas provienen del POM padre; ningún módulo declara una
  versión propia.
- **Estructura del `pom.xml`.** Idéntica salvo `artifactId`, `name` y `description`.
- **`application.yml`.** Idéntico salvo `spring.application.name` y `server.port`, con la
  excepción del bloque `scattergather` que solo existe en el orquestador.
- **Hilos virtuales.** `spring.threads.virtual.enabled: true` en los cuatro.
- **Compresión.** `server.compression.enabled: false` en los cuatro.
- **Dockerfile.** Idéntico salvo el módulo que construye, el puerto expuesto y una línea de
  comentario. Misma imagen base de construcción y de ejecución, mismo `ENTRYPOINT` sin
  flags de JVM.
- **Logging en la ruta de la solicitud.** Ninguno en los cuatro.
- **Recursos en Compose.** Sin límites, sin healthcheck y sin `restart` en los cuatro.

### 4.2 Diferencias legítimas

| Diferencia | Servicios afectados | Motivo |
|---|---|---|
| Puerto | 8080 / 8081 / 8082 / 8083 | Cuatro procesos en la misma máquina. |
| `spring.application.name` | los cuatro | Identifica el servicio en el log de arranque. |
| Bloque `scattergather` en `application.yml` | solo orquestador | Los workers no llaman a nadie. |
| Paquetes `config/` y `client/` | solo orquestador | Los workers no tienen clientes ni cableado de beans. |
| Variables de entorno en Compose | solo `orchestrator-service` | Mismo motivo. |
| `depends_on` | solo `orchestrator-service` | Es el único con dependencias de arranque. |
| DTO devuelto y generador invocado | cada worker el suyo | Es su responsabilidad según la Tabla D.1. |
| Ruta del controlador | `/api/catalog`, `/api/inventory`, `/api/pricing`, `/api/products` | Una por servicio. |
| Cálculo de `finalPrice` | solo `pricing-service` | Fijado por la sección D.5.3 del Anexo D. |
| Tamaño de la respuesta | catálogo ~133 B, inventario ~64 B, precio ~66 B | Los tres DTO tienen distinto número y tipo de campos. |

### 4.3 Asimetría estructural registrada

`PricingInfoDTO` no tiene ningún campo `String`. De los cuatro campos de texto del
sistema, `name` y `description` toman su longitud de `PayloadSizePolicy.text` y
`category` y `warehouse` de `PayloadSizePolicy.codes`. `TEXT_LENGTH` afecta hoy únicamente
a las respuestas de `catalog-service`. Registrada en la entrada 3 de
`decisiones-pendientes.md`.
