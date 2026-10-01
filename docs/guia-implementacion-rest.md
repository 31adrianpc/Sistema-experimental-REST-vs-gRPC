# Guía de implementación — versión REST

> **Instantánea de WP 2.1, redactada el 7 sep 2026 (`9d7ba91`).** Describe la versión REST tal
> como quedó al cerrar ese paquete. No se ha reescrito después; lo que cambió desde entonces
> está en la nota al final de esta cabecera.

Inventario factual de lo implementado en WP 2.1 (tareas 2.1.1 a 2.1.4). Describe qué hace
el código, sin explicar los mecanismos que emplea.

Estado del paquete al redactar la guía: cerrado. Los cuatro servicios levantan con Docker
Compose y el orquestador responde. La versión gRPC no existía todavía.

**Qué cambió después, hasta la actividad V2.1:**

- **La versión gRPC existe** (WP 2.3) y está verificada junto con la REST sobre la misma
  revisión (WP 2.4). No tiene una guía equivalente a esta; su implementación está en las §11 a
  §14 de `decisiones-tomadas.md`.
- **El reactor de Maven** tiene solo `domain` por defecto; los módulos de cada versión están en
  los perfiles `rest` y `grpc`, y la suite en `e2e` (entrada 28). El §1.1 lo recoge
  parcialmente.
- **`domain` no se compila «una sola vez»**, como dice el §1.2: cada imagen lo compila por su
  cuenta, y el contenido resultante es idéntico (`verificacion-v2.1.md`, §2).
- **Los `Dockerfile`** comparten desde la tarea 2.3.5 un encabezado común a los ocho del
  sistema, y **`deploy/`** contiene también `docker-compose.grpc.yml`.
- **El repositorio incluye Maven Wrapper** (`./mvnw`) y un `README.md` desde V2.1.

Las referencias al código son simbólicas y no por número de línea: `Clase#miembro` para
Java, la clave para la configuración y el `artifactId` para los POM. Así no se desplazan con
cada edición. El criterio completo está en `decisiones-tomadas.md`.

---

## 1. Inventario de archivos

### 1.1 Raíz del proyecto

| Archivo | Qué contiene |
|---|---|
| `pom.xml` | POM padre. Hereda de `spring-boot-starter-parent` 4.1.1, fija `java.version` 21, declara los cinco módulos y gestiona la versión del artefacto `domain`. Desde la tarea 2.3.2, `domain` está en el reactor por defecto y los cuatro módulos REST en el perfil `rest`. |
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
| `PayloadSizePolicy.java` | Punto único donde se deciden las longitudes. `TEXT_LENGTH = 32`, `FILLER`, `text(label, productId)` que devuelve siempre 32 caracteres y `codes(prefix, count)` que construye códigos de ancho constante. |
| `CatalogInfoGenerator.java` | `generate(long)`. Construye `name` y `description` con `text()`, y toma `category` de `CATEGORIES`, 20 códigos creados con `codes("Categoria-", 20)`. |
| `InventoryInfoGenerator.java` | `generate(long)`. `availableQuantity` = `100 + floorMod(productId, 900)`; `warehouse` sale de `WAREHOUSES`, 10 códigos. |
| `PricingInfoGenerator.java` | `generate(long)`. `basePrice` = `10.0 + floorMod(productId, 990)`; `discount` de `DISCOUNTS = {0.00, 0.25, 0.50}`; `finalPrice = basePrice * (1 - discount)`. Único generador con cálculo. |
| `package-info.java` | Remite a la entrada 3 de `decisiones-pendientes.md`. |

**`orchestration/`** — algoritmo scatter-gather.

| Archivo | Qué contiene |
|---|---|
| `ScatterGatherOrchestrator.java` | Recibe por constructor los tres clientes y un `Executor`. `aggregate(ProductRequestDTO)` es el flujo completo. Privados: `awaitAll`, `requestedProductId`, `requireResponse`, `verifyCorrespondence`. |
| `ProductSummaryAssembler.java` | `assemble(request, catalog, inventory, pricing)`. Copia nueve campos a `ProductSummaryDTO`. Sin cálculo. |
| `OrchestrationException.java` | `RuntimeException` con constructores de mensaje y de mensaje más causa. Tipo único de fallo de la orquestación. |
| `package-info.java` | Describe el contenido del paquete. |

### 1.3 Módulo `orchestrator-rest`

| Archivo | Qué contiene |
|---|---|
| `OrchestratorRestApplication.java` | Clase `@SpringBootApplication` con `main`. |
| `config/OrchestratorProperties.java` | Record `@ConfigurationProperties(prefix = "scattergather")` con `catalog`, `inventory`, `pricing` (record anidado `Worker(String url)`) y `timeout` (`Duration`). |
| `config/OrchestratorConfiguration.java` | `@Configuration(proxyBeanMethods = false)`. Declara `scatterGatherExecutor`, los tres beans de cliente y `scatterGatherOrchestrator`. El método privado `workerRestClient` construye cada `RestClient`. |
| `client/RestCatalogClient.java` | Implementa `CatalogClient`. `PATH = "/api/catalog/info"`. POST con cuerpo JSON y respuesta a `CatalogInfoDTO`. |
| `client/RestInventoryClient.java` | Igual, con `PATH = "/api/inventory/info"`. |
| `client/RestPricingClient.java` | Igual, con `PATH = "/api/pricing/info"`. |
| `web/ProductSummaryController.java` | `@RestController` en `/api/products`. `summarize` responde a `POST /summary`: delega en `aggregate` y traduce `OrchestrationException` a 502 sin cuerpo. |
| `application.yml` | Puerto 8080, nombre de aplicación, hilos virtuales, compresión desactivada, `scattergather.timeout` y las tres URL base. |
| `Dockerfile` | Construcción multietapa. |
| `pom.xml` | Depende de `spring-boot-starter-web` y de `domain`; declara `spring-boot-maven-plugin`. |

### 1.4 Módulos `catalog-rest`, `inventory-rest`, `pricing-rest`

Los tres tienen exactamente los mismos archivos, con los mismos contenidos salvo nombre,
puerto, DTO y generador.

| Archivo | Qué contiene |
|---|---|
| `<X>RestApplication.java` | Clase `@SpringBootApplication` con `main`. |
| `web/<X>Controller.java` | `@RestController` en `/api/<servicio>`. Método `info` en `POST /info`: recibe `ProductRequestDTO`, invoca `<X>InfoGenerator.generate(request.productId())` y devuelve el DTO. |
| `application.yml` | Nombre de aplicación, hilos virtuales, compresión desactivada y puerto (8081, 8082, 8083). |
| `Dockerfile` | Construcción multietapa. |
| `pom.xml` | `spring-boot-starter-web`, `domain` y `spring-boot-maven-plugin`. |

### 1.5 `deploy/`

| Archivo | Qué contiene |
|---|---|
| `docker-compose.rest.yml` | Proyecto `scattergather-rest`, clave `name`. Cuatro servicios con los nombres del Anexo D. Cada uno construye desde el contexto `..` con su propio Dockerfile y publica su puerto. `orchestrator-service` añade tres variables de entorno en `environment` y `depends_on` de los tres workers. Sin límites de recursos, sin healthchecks y sin política de reinicio. |

---

## 2. Recorrido de una solicitud

Punto de partida: `POST http://localhost:8080/api/products/summary` con cuerpo
`{"productId": 42}`.

**1. Entrada.** Tomcat acepta la conexión en el puerto 8080 y atiende la solicitud en un
hilo virtual (`spring.threads.virtual.enabled: true`).

**2. Enrutado y deserialización.** Spring MVC resuelve
`ProductSummaryController#summarize`. Jackson deserializa el cuerpo a `ProductRequestDTO`.

**3. Delegación.** `summarize` invoca `orchestrator.aggregate(request)` dentro de un
`try`.

**4. Validación de entrada.** `ScatterGatherOrchestrator#aggregate` llama a
`ScatterGatherOrchestrator#requestedProductId`. Si `request` o `request.productId()` son
nulos, lanza `OrchestrationException` y no se emite ninguna llamada.

**5. Fan-out.** Se crean tres `CompletableFuture` con `supplyAsync` sobre
`scatterGatherExecutor`, dentro de `ScatterGatherOrchestrator#aggregate`, en este orden:
catálogo, inventario, precio. Cada uno invoca el método de su interfaz de cliente.

**6. Llamada HTTP.** En cada tarea, la implementación correspondiente ejecuta la llamada
bloqueante. Para catálogo: `RestCatalogClient#fetchCatalogInfo` hace `post()`,
`uri("/api/catalog/info")`, fija
`Content-Type` y `Accept` a `application/json`, envía el `ProductRequestDTO` como cuerpo,
llama a `retrieve()` y convierte la respuesta a `CatalogInfoDTO`. Los otros dos clientes
hacen lo mismo contra sus rutas y sus DTO.

**7. Atención en el worker.** Cada worker recibe la solicitud en su puerto,
`<X>Controller#info` la enruta, y llama a
`<X>InfoGenerator.generate(request.productId())`. El generador construye el DTO leyendo
las longitudes de `PayloadSizePolicy`. `PricingInfoGenerator` calcula además
`finalPrice`. El DTO se serializa como JSON y vuelve.

**8. Fan-in.** `ScatterGatherOrchestrator#awaitAll` llama a
`CompletableFuture.allOf(...).join()`. Devuelve el control cuando las tres tareas han
terminado. Si alguna terminó con excepción, sus bloques `catch` la traducen a
`OrchestrationException` conservando la causa.

**9. Recogida de resultados.** Se invoca `join()` sobre cada future y el resultado pasa
por `ScatterGatherOrchestrator#requireResponse`, que lanza
`OrchestrationException` si el cuerpo llegó nulo.

**10. Verificación de correspondencia.** `ScatterGatherOrchestrator#verifyCorrespondence`
compara el `productId` solicitado con el de cada una de las tres respuestas. Cualquier
discrepancia lanza `OrchestrationException`.

**11. Ensamblado.** `ProductSummaryAssembler#assemble`, invocado al final de `aggregate`,
construye el `ProductSummaryDTO` copiando `productId` de la solicitud original y los ocho
campos restantes de los tres DTO de worker.

**12. Salida.** `summarize` envuelve el resultado en `ResponseEntity.ok(...)`. Jackson lo
serializa y Tomcat lo escribe. k6 recibe 200 con el resumen plano.

**Camino de fallo.** Cualquier `OrchestrationException` lanzada en los pasos 4, 8, 9 o 10
sube hasta el `catch` de `ProductSummaryController#summarize`, que devuelve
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

1. **Variables de entorno del contenedor**, declaradas en `docker-compose.rest.yml`, `services.orchestrator-service.environment`.
2. **`application.yml`** empaquetado dentro del jar, en `BOOT-INF/classes/`.

Fuera de contenedores no hay variables de entorno definidas, de modo que rigen los valores
de `application.yml`, que apuntan a `localhost`. Dentro de contenedores, las tres URL de
worker quedan sobrescritas por los nombres de servicio; el resto de propiedades no se
sobrescribe.

### 3.3 Qué no es configurable

Está construido en código y solo se cambia recompilando.

| Elemento | Dónde | Valor |
|---|---|---|
| Tipo de executor del fan-out | `OrchestratorConfiguration#scatterGatherExecutor` | `Executors.newVirtualThreadPerTaskExecutor()` |
| Versión de HTTP del cliente | `OrchestratorConfiguration#workerRestClient` | `HTTP_1_1` |
| Timeout de conexión | `OrchestratorConfiguration#workerRestClient` | el valor de `scattergather.timeout` |
| Timeout de lectura | `OrchestratorConfiguration#workerRestClient` | el mismo valor |
| Executor del cliente HTTP | `OrchestratorConfiguration#workerRestClient` | el mismo `scatterGatherExecutor` |
| Compresión del cliente | `OrchestratorConfiguration#workerRestClient` | `enableCompression(false)` |
| Ruta de cada worker | `RestCatalogClient#PATH` y equivalentes | `/api/<servicio>/info` |
| Ruta de la interfaz externa | `ProductSummaryController`, `@RequestMapping` y `#summarize` | `/api/products/summary` |
| Longitud de los textos generados | `PayloadSizePolicy#TEXT_LENGTH` | `TEXT_LENGTH = 32` |
| Contenido de relleno | `PayloadSizePolicy#FILLER` | `FILLER` |
| Número de categorías y almacenes | `CatalogInfoGenerator#CATEGORIES`, `InventoryInfoGenerator#WAREHOUSES` | 20 y 10 |
| Rango de cantidad | `InventoryInfoGenerator#MIN_QUANTITY`, `#QUANTITY_RANGE` | `[100, 999]` |
| Rango de precio base | `PricingInfoGenerator#MIN_BASE_PRICE`, `#BASE_PRICE_RANGE` | `[10.0, 999.0]` |
| Descuentos posibles | `PricingInfoGenerator#DISCOUNTS` | `{0.00, 0.25, 0.50}` |
| Imagen base de ejecución | `Dockerfile` de cada módulo, `FROM` de la etapa de ejecución | `eclipse-temurin:21.0.12_8-jre` |
| Imagen base de construcción | `Dockerfile`, `FROM … AS build` | `maven:3.9.16-eclipse-temurin-21` |
| Arranque de la JVM | `Dockerfile`, `ENTRYPOINT` | `["java", "-jar", "app.jar"]`, sin flags |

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
