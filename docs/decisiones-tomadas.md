# Decisiones tomadas

Registro de las decisiones de implementación ya cerradas, organizado por paquete de trabajo.
Complemento de `decisiones-pendientes.md`, que recoge las que siguen abiertas.

**La columna «Justificación» está deliberadamente vacía.** La redacta el autor de la
tesis. Lo que este archivo aporta es el inventario y la trazabilidad del origen. Cuando una
decisión ya tiene entrada propia en `decisiones-pendientes.md`, la columna remite a ella en
lugar de copiar su razonamiento.

### Origen

| Código | Significado |
|---|---|
| **CLAUDE.md** | Regla ya escrita en las instrucciones del repositorio. |
| **Anexo D** | Fijado por el documento de diseño aprobado. |
| **Prompt N.N.N** | Instrucción explícita en el enunciado de esa tarea. |
| **Iniciativa** | Decisión tomada por el asistente, no especificada en ninguna de las anteriores. |

Las decisiones marcadas **⚠** no fueron reportadas al cerrar su tarea; se detectaron al
recorrer el código para redactar este registro.

### Identificadores

Cada fila lleva un identificador estable en la primera columna: `D-001`, `D-002` y así
sucesivamente. Las remisiones entre filas de este documento usan ese identificador, nunca la
posición de la fila ni el texto de la decisión: la posición cambia en cuanto se inserta una
fila, y el texto puede reescribirse.

**Regla: los identificadores nunca se renumeran.** Una fila nueva recibe el siguiente número
libre, aunque se inserte en medio de una sección. Una fila eliminada deja su número sin
reutilizar. En consecuencia, los identificadores de una sección no tienen por qué ser
consecutivos ni estar ordenados, y no hay que corregirlos cuando dejen de estarlo.

**Último identificador asignado: `D-424`.** Se actualiza al añadir cada fila, y es
el que fija el siguiente número libre. No basta con tomar el mayor de los que aparecen en la
tabla más uno: si se eliminara la fila con el número más alto, ese cálculo reutilizaría su
identificador.

### Cómo se referencia la ubicación

La columna «Dónde» identifica cada decisión por un **nombre que existe en el código**, no
por su número de línea. Las referencias por línea se desplazan con cada edición del archivo,
y WP 2.3 va a tocar muchos; las simbólicas solo se rompen si se renombra aquello a lo que
apuntan, y en ese caso el fallo es evidente en lugar de silencioso. Para localizar una, basta
con buscar el nombre en el archivo.

| Tipo de archivo | Forma de la referencia | Ejemplo |
|---|---|---|
| Java | `Clase#miembro`; el archivo es `Clase.java`. Una clase anidada se escribe `Clase.Anidada` | `ScatterGatherOrchestrator#awaitAll` |
| Java, varias decisiones en un mismo miembro | Se añade la expresión que las distingue | `OrchestratorConfiguration#workerRestClient`, `.version(HttpClient.Version.HTTP_1_1)` |
| YAML de configuración | La clave | `scattergather.timeout` |
| Archivo de Compose | La ruta de claves | `services.orchestrator-service.environment` |
| POM | El `artifactId` de la dependencia o del plugin; si no es ninguna de las dos cosas, el elemento o la propiedad | `junit-jupiter`, `<modules>`, `java.version` |
| Dockerfile | La instrucción y su etapa | `FROM` de la etapa de ejecución |
| `.dockerignore` | El patrón | `**/target/` |
| `.proto` | El mensaje, el servicio o la opción; un campo se escribe `Mensaje.campo` y un método, `Servicio.Método` | `PricingInfo.discount`, `CatalogService.Info`, `option java_package` |

---

# WP 2.1 — Versión REST

## 1. Estructura del proyecto

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-001 | Proyecto Maven multimódulo con cinco módulos | `pom.xml`: `<modules>` para `domain` y perfil `rest` para los cuatro módulos REST, desde la tarea 2.3.2 (D-151) | Prompt 2.1.1 + CLAUDE.md §4 | *pendiente* |
| D-002 | Group id `pe.edu.pucp.scattergather` | `pom.xml`, `<groupId>` | CLAUDE.md §4 | *pendiente* |
| D-003 | Spring Boot **4.1.1** (última 4.1.x estable) | `pom.xml`, `<parent>` `spring-boot-starter-parent`, `<version>` | Prompt 2.1.1 fija 4.1.x; la versión exacta es Iniciativa | *pendiente* |
| D-004 | Java 21 | `pom.xml`, propiedad `java.version` | CLAUDE.md §6 | *pendiente* |
| D-005 | Heredar de `spring-boot-starter-parent` en lugar de importar el BOM | `pom.xml`, `<parent>` `spring-boot-starter-parent` | Iniciativa | *pendiente* |
| D-006 | ⚠ `<relativePath/>` vacío en el padre, para resolver desde el repositorio y no desde el disco | `pom.xml`, `<parent>`, `<relativePath/>` | Iniciativa | *pendiente* |
| D-007 | ⚠ Versión del proyecto `1.0.0-SNAPSHOT` | `pom.xml`, `<version>` del proyecto | Iniciativa | *pendiente* |
| D-008 | `dependencyManagement` para el artefacto `domain`, versión única | `pom.xml`, `<dependencyManagement>`, dependencia `domain` | Iniciativa | *pendiente* |
| D-009 | Sin POM agregador intermedio en `rest/`; los módulos se listan por ruta | `pom.xml`, perfil `rest`, desde la tarea 2.3.2 (D-151) | Iniciativa | *pendiente* |
| D-010 | `domain` sin ninguna dependencia declarada | `domain/pom.xml`: ninguna dependencia de compilación; las de prueba se añadieron en WP 2.2 (D-105, D-106) | CLAUDE.md §4 | *pendiente* |
| D-011 | `package-info.java` en cada paquete, en lugar de `.gitkeep` | los seis paquetes de `domain` | Iniciativa | *pendiente* |
| D-012 | Paquetes de los módulos REST: `pe.edu.pucp.scattergather.rest.<servicio>` | los cuatro módulos | Iniciativa | *pendiente* |
| D-013 | Subpaquetes `config/`, `client/`, `web/` | `orchestrator-rest`; `web/` en los tres workers | Iniciativa | *pendiente* |
| D-014 | `spring-boot-starter-web` como única dependencia externa de los cuatro módulos | `rest/*/pom.xml`, dependencia `spring-boot-starter-web` | Iniciativa | *pendiente* |
| D-015 | Sin `spring-boot-starter-test` en esta etapa | ausente en los cinco POM | Iniciativa | *pendiente* |
| D-016 | `.gitignore` para Maven, Java e IDE | `.gitignore` | Prompt 2.1.1 | *pendiente* |

## 2. Contrato de datos

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-017 | Los cinco DTO como records de Java | `domain/dto/*.java` | Prompt 2.1.1 | *pendiente* |
| D-018 | Nombres de clase y de campo exactos de la Tabla D.2 | `domain/dto/*.java` | Anexo D §D.5.2 | *pendiente* |
| D-019 | `ProductSummaryDTO` plano, nueve componentes, orden de la Tabla D.3 | `ProductSummaryDTO`, componentes del record | Anexo D §D.5.2 | *pendiente* |
| D-020 | `productId` del resumen se toma de la solicitud, no de una respuesta | `ProductSummaryAssembler#assemble`, `request.productId()` | Anexo D, Tabla D.3 | *pendiente* |
| D-021 | Interfaces de cliente con una sola operación y sin nada del transporte | `domain/client/*.java` | CLAUDE.md §4 + Prompt 2.1.1 | *pendiente* |
| D-022 | Nombres `fetchCatalogInfo` / `fetchInventoryInfo` / `fetchPricingInfo` | `CatalogClient#fetchCatalogInfo`, `InventoryClient#fetchInventoryInfo`, `PricingClient#fetchPricingInfo` | Iniciativa | *pendiente* |

## 3. Orquestación

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-023 | `ScatterGatherOrchestrator` en `domain`, sin Spring ni HTTP | `ScatterGatherOrchestrator` | CLAUDE.md §4 + Prompt 2.1.2 | *pendiente* |
| D-024 | Tres clientes y un `Executor` por constructor | `ScatterGatherOrchestrator`, constructor | Prompt 2.1.2 | *pendiente* |
| D-025 | Fan-out con `CompletableFuture.supplyAsync` sobre el executor recibido | `ScatterGatherOrchestrator#aggregate`, `CompletableFuture.supplyAsync` | CLAUDE.md §6 + Prompt 2.1.2 | *pendiente* |
| D-026 | Llamadas bloqueantes, no reactivas ni stubs asíncronos | `RestCatalogClient#fetchCatalogInfo` y equivalentes | CLAUDE.md §6 | *pendiente* |
| D-027 | Fan-in con `allOf(...).join()`, que espera a las tres aunque una falle | `ScatterGatherOrchestrator#awaitAll` | Iniciativa | *pendiente* |
| D-028 | Nombre del método público: `aggregate` | `ScatterGatherOrchestrator#aggregate` | Iniciativa | *pendiente* |
| D-029 | Verificación de correspondencia del `productId` en las tres respuestas | `ScatterGatherOrchestrator#verifyCorrespondence` | Anexo D §D.5.3 + CLAUDE.md §5 | *pendiente* |
| D-030 | Rechazo de solicitud sin `productId` | `ScatterGatherOrchestrator#requestedProductId` | Iniciativa | *pendiente* |
| D-031 | Rechazo de respuesta nula de un worker, sin valor por defecto | `ScatterGatherOrchestrator#requireResponse` | Iniciativa | *pendiente* |
| D-032 | Tipo de excepción único `OrchestrationException` para todos los modos de fallo | `OrchestrationException` | Iniciativa | *pendiente* |
| D-033 | Traducción de la excepción de la capa de protocolo, conservando la causa | `ScatterGatherOrchestrator#awaitAll`, bloques `catch` | Iniciativa | *pendiente* |
| D-034 | Sin reintentos, sin respuestas parciales, sin valores por defecto | `ScatterGatherOrchestrator#aggregate`, completo | CLAUDE.md §2 + Prompt 2.1.2 | *pendiente* |
| D-035 | `ProductSummaryAssembler` como clase de utilidad con método estático | `ProductSummaryAssembler`, constructor privado | Iniciativa | *pendiente* |
| D-036 | `finalPrice` se copia, no se recalcula | `ProductSummaryAssembler#assemble`, `pricing.finalPrice()` | Anexo D §D.5.2 + CLAUDE.md §5 | *pendiente* |
| D-037 | ⚠ `Objects.requireNonNull` sobre los cuatro argumentos del constructor | `ScatterGatherOrchestrator`, constructor | Iniciativa | *pendiente* |
| D-038 | ⚠ `serialVersionUID` explícito en la excepción | `OrchestrationException#serialVersionUID` | Iniciativa | *pendiente* |

## 4. Generación determinista

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-039 | Toda la generación en `domain/generator`, función pura del `productId` | `domain/generator/*.java` | CLAUDE.md §6 + Prompt 2.1.3 | *pendiente* |
| D-040 | Punto único de extensión del tamaño: `PayloadSizePolicy` | `PayloadSizePolicy` | `decisiones-pendientes.md` entrada 3 + Prompt 2.1.3 | *pendiente* |
| D-041 | Sin implementar ninguna estrategia de variación de tamaño | `PayloadSizePolicy` | `decisiones-pendientes.md` entrada 3 + Prompt 2.1.3 | *pendiente* |
| D-042 | `TEXT_LENGTH = 32` | `PayloadSizePolicy#TEXT_LENGTH` | Iniciativa | *pendiente* |
| D-043 | Longitud constante e independiente de la magnitud del `productId` (trunca) | `PayloadSizePolicy#text` | Iniciativa | *pendiente* |
| D-044 | Datos generados solo en ASCII, sin acentos | `PayloadSizePolicy#FILLER` y generadores | Iniciativa | *pendiente* |
| D-045 | `category` y `warehouse` como códigos de ancho fijo, no nombres libres | `PayloadSizePolicy#codes` | Iniciativa | *pendiente* |
| D-046 | ⚠ 20 categorías y 10 almacenes | `CatalogInfoGenerator#CATEGORIES`, `InventoryInfoGenerator#WAREHOUSES` | Iniciativa | *pendiente* |
| D-047 | ⚠ Ancho del código derivado de `count - 1`: `Categoria-NN` (12) y `Almacen-N` (9) | `PayloadSizePolicy#codes`, variable `width` | Iniciativa | *pendiente* |
| D-048 | `availableQuantity` en `[100, 999]`, siempre tres dígitos | `InventoryInfoGenerator#MIN_QUANTITY`, `InventoryInfoGenerator#QUANTITY_RANGE` | Iniciativa | *pendiente* |
| D-049 | `basePrice` entero en `[10.0, 999.0]` | `PricingInfoGenerator#MIN_BASE_PRICE`, `PricingInfoGenerator#BASE_PRICE_RANGE` | Iniciativa | *pendiente* |
| D-050 | Descuentos `{0.00, 0.25, 0.50}`, fracciones binarias exactas | `PricingInfoGenerator#DISCOUNTS` | Iniciativa | *pendiente* |
| D-051 | `finalPrice = basePrice × (1 − discount)` calculado en pricing | `PricingInfoGenerator#generate`, cálculo de `finalPrice` | Anexo D §D.5.2 + Prompt 2.1.3 | *pendiente* |
| D-052 | Generadores como clases de utilidad estáticas, sin beans | `domain/generator/*.java` | Iniciativa | *pendiente* |
| D-053 | `Math.floorMod` para que un `productId` negativo siga siendo determinista | los tres generadores | Iniciativa | *pendiente* |

## 5. Capa REST del orquestador

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-054 | Interfaz externa HTTP/REST | `ProductSummaryController`, `@RestController` | Anexo D §D.3.4 + CLAUDE.md §3 | *pendiente* |
| D-055 | Ruta externa `POST /api/products/summary` | `ProductSummaryController`: `@RequestMapping` de la clase y `@PostMapping` de `#summarize` | Prompt 2.1.2 | *pendiente* |
| D-056 | Rutas de worker `/api/<servicio>/info` | `RestCatalogClient#PATH` y equivalentes | Iniciativa | *pendiente* |
| D-057 | 502 sin cuerpo ante cualquier fallo de orquestación | `ProductSummaryController#summarize`, bloque `catch` | Prompt 2.1.2 | *pendiente* |
| D-058 | `try`/`catch` en el controlador en vez de `@ExceptionHandler` | `ProductSummaryController#summarize`, `try`/`catch` | Iniciativa | *pendiente* |
| D-059 | Executor de hilos virtuales para el fan-out | `OrchestratorConfiguration#scatterGatherExecutor` | CLAUDE.md §6 + Prompt 2.1.2 | *pendiente* |
| D-060 | Un solo executor compartido entre fan-out y cliente HTTP | `OrchestratorConfiguration#workerRestClient`, `.executor(executor)` | Iniciativa | *pendiente* |
| D-061 | `RestClient` construido a mano, sin autoconfiguración | `OrchestratorConfiguration#workerRestClient` | Iniciativa | *pendiente* |
| D-062 | Un `HttpClient` independiente por worker | `OrchestratorConfiguration#workerRestClient`, `HttpClient.newBuilder()` | Iniciativa | *pendiente* |
| D-063 | HTTP/1.1 fijado explícitamente en el cliente | `OrchestratorConfiguration#workerRestClient`, `.version(HttpClient.Version.HTTP_1_1)` | Iniciativa | *pendiente* |
| D-064 | Timeout de 10 s, de conexión y de lectura, declarado en configuración | `scattergather.timeout`; aplicado en `OrchestratorConfiguration#workerRestClient`, `.connectTimeout` y `setReadTimeout` | Prompt 2.1.2 fija el valor; llevarlo al yml es Iniciativa | *pendiente* |
| D-065 | Compresión del cliente desactivada explícitamente | `OrchestratorConfiguration#workerRestClient`, `enableCompression(false)` | CLAUDE.md §2 (detectado que venía activada) | *pendiente* |
| D-066 | El orquestador se declara como bean desde la configuración | `OrchestratorConfiguration#scatterGatherOrchestrator` | Iniciativa | *pendiente* |
| D-067 | ⚠ `@Configuration(proxyBeanMethods = false)` | `OrchestratorConfiguration`, `@Configuration(proxyBeanMethods = false)` | Iniciativa | *pendiente* |
| D-068 | ⚠ Cabecera `Accept: application/json` en las llamadas a workers | `RestCatalogClient#fetchCatalogInfo`, `.accept(...)`, y equivalentes | Iniciativa | *pendiente* |
| D-069 | ⚠ `consumes` y `produces` explícitos en todos los mapeos | `ProductSummaryController#summarize` y `<X>Controller#info`, atributos `consumes` y `produces` | Iniciativa | *pendiente* |
| D-070 | ⚠ El cuerpo sale con `Transfer-Encoding: chunked` (comportamiento heredado, no modificado) | `OrchestratorConfiguration#workerRestClient`, `new JdkClientHttpRequestFactory` | Iniciativa (decisión de no intervenir) | *pendiente* |

## 6. Workers REST

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-071 | Controladores como cascarón delgado que delega en el generador | `<X>Controller#info` | CLAUDE.md §4 + Prompt 2.1.3 | *pendiente* |
| D-072 | Los tres controladores con forma idéntica | los tres `web/<X>Controller.java` | Prompt 2.1.3 | *pendiente* |
| D-073 | Devolver el DTO directamente, sin `ResponseEntity` | `<X>Controller#info`, tipo de retorno | Iniciativa | *pendiente* |
| D-074 | Sin validación de `productId` nulo en los workers | ausente en los tres controladores | Iniciativa | *pendiente* |
| D-075 | Sin logging en la ruta de la solicitud | los cuatro servicios | CLAUDE.md §2 + Prompt 2.1.3 | *pendiente* |

## 7. Configuración de los servicios

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-076 | Puertos 8080 / 8081 / 8082 / 8083 | `server.port` (cuatro servicios) | CLAUDE.md §6 | *pendiente* |
| D-077 | `spring.threads.virtual.enabled: true` en los cuatro | `spring.threads.virtual.enabled` (cuatro servicios) | Prompt 2.1.2 | *pendiente* |
| D-078 | `server.compression.enabled: false` en los tres workers | `server.compression.enabled` (tres workers) | Prompt 2.1.3 | *pendiente* |
| D-079 | Extender esa misma línea al orquestador | `server.compression.enabled` (orquestador) | Iniciativa | *pendiente* |
| D-080 | URL de worker en configuración, no en código | `scattergather.catalog.url`, `scattergather.inventory.url`, `scattergather.pricing.url` (orquestador) | Prompt 2.1.2 | *pendiente* |
| D-081 | Forma anidada `scattergather.<servicio>.url`, por la variable de entorno resultante | `OrchestratorProperties`, record anidado `OrchestratorProperties.Worker` | Iniciativa | *pendiente* |
| D-082 | ⚠ `spring.application.name` por servicio | `spring.application.name` (cuatro servicios) | Iniciativa | *pendiente* |

## 8. Despliegue

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-083 | Sin límites de CPU ni de memoria, sin flags de JVM | `docker-compose.rest.yml`, sin `deploy.resources`; `Dockerfile`, `ENTRYPOINT` | `decisiones-pendientes.md` entrada 5 + Prompt 2.1.4 | *pendiente* |
| D-084 | Sin healthchecks de actuator y sin dependencias nuevas | `docker-compose.rest.yml` | Prompt 2.1.4 | *pendiente* |
| D-085 | Nombres de servicio del Anexo D | `docker-compose.rest.yml`, claves bajo `services` | Anexo D, Tabla D.1 + Prompt 2.1.4 | *pendiente* |
| D-086 | URL de worker inyectadas por variable de entorno, resueltas por nombre de servicio | `docker-compose.rest.yml`, `services.orchestrator-service.environment` | Prompt 2.1.4 | *pendiente* |
| D-087 | Un Dockerfile por servicio, misma imagen base y misma estructura | `rest/*/Dockerfile` | Prompt 2.1.4 + CLAUDE.md §6 | *pendiente* |
| D-088 | Imagen de ejecución `eclipse-temurin:21.0.12_8-jre` | `Dockerfile`, `FROM` de la etapa de ejecución | Iniciativa | *pendiente* |
| D-089 | Base glibc en lugar de Alpine/musl | `Dockerfile`, `FROM` de la etapa de ejecución | Iniciativa | *pendiente* |
| D-090 | Etiquetas fijadas a versión exacta, no flotantes | `Dockerfile`, las dos instrucciones `FROM` | Iniciativa | *pendiente* |
| D-091 | Construcción multietapa desde el código fuente | `Dockerfile`, etapa `build` | Consecuencia del Prompt 2.1.4 punto 5 | *pendiente* |
| D-092 | Imagen de construcción `maven:3.9.16-eclipse-temurin-21` | `Dockerfile`, `FROM … AS build` | Iniciativa | *pendiente* |
| D-093 | `mvn -pl <módulo> -am` para construir solo el módulo y `domain` | `Dockerfile`, `RUN` de la etapa `build`, `-pl … -am` | Iniciativa | *pendiente* |
| D-094 | Caché de BuildKit para el repositorio Maven, con `sharing=locked` | `Dockerfile`, `RUN --mount=type=cache` | Iniciativa | *pendiente* |
| D-095 | ⚠ `-DskipTests` en la etapa de construcción de la imagen | `Dockerfile`, `RUN` de la etapa `build`, `-DskipTests` | Iniciativa | *pendiente* |
| D-096 | Dockerfiles junto a cada módulo, con contexto en la raíz | `rest/*/Dockerfile`; `docker-compose.rest.yml`, `build.context` y `build.dockerfile` | Iniciativa | *pendiente* |
| D-097 | Nombre de proyecto explícito `scattergather-rest` | `docker-compose.rest.yml`, `name` | Iniciativa | *pendiente* |
| D-098 | Publicar también los tres puertos de worker, no solo el 8080 | `docker-compose.rest.yml`, `ports` de los tres workers | Iniciativa | *pendiente* |
| D-099 | `depends_on` para ordenar el arranque, sin espera de disponibilidad | `docker-compose.rest.yml`, `services.orchestrator-service.depends_on` | Iniciativa | *pendiente* |
| D-100 | Sin política de `restart` | ausente en `docker-compose.rest.yml` | Iniciativa | *pendiente* |
| D-101 | Sin usuario no-root ni otros endurecimientos | `Dockerfile` | Iniciativa | *pendiente* |
| D-102 | `EXPOSE` como documentación del puerto | `Dockerfile`, `EXPOSE` | Iniciativa | *pendiente* |
| D-103 | `.dockerignore` excluye `target/` y `.git/` | `.dockerignore`, patrones `target/`, `**/target/`, `.git/` | Prompt 2.1.4 | *pendiente* |
| D-104 | ⚠ Excluye además `docs/`, `*.md`, `deploy/` y ficheros de IDE | `.dockerignore`, patrones `docs/`, `*.md`, `deploy/` y de IDE | Iniciativa | *pendiente* |

---

## Relación con las decisiones pendientes, tras WP 2.1

Estado de las trece entradas de `decisiones-pendientes.md` tras cerrar WP 2.1, y qué decisiones
de este documento toca cada una.

| Entrada | Estado tras WP 2.1 | Decisiones relacionadas |
|---|---|---|
| 1. Actualización de D.6.2 | Sin cambios. No depende de la implementación. | — |
| 2. Asimetría Tomcat / Netty | Sin cambios. La versión gRPC no existe todavía. | — |
| 3. Variación del tamaño de payload | Punto de extensión preparado, ninguna estrategia implementada. La restricción detectada en 2.1.3 quedó incorporada a la entrada. | D-039 a D-053: la §4 completa al cierre de WP 2.1 |
| 4. Conversión Protobuf ↔ DTO | Sin cambios. Corresponde a WP 2.3. | — |
| 5. Límites de recursos, imagen base y flags de JVM | Parcialmente acotada: la imagen base queda fijada en WP 2.1; los límites y los flags siguen abiertos para WP 4.1. | D-083, D-088, D-089, D-090 |
| 6. Compatibilidad Mockito / JUnit | Sin cambios. No se añadió `spring-boot-starter-test`. | D-015 |
| 7. Versión de HTTP en la versión REST | Decidida en 2.1.2 e incorporada a la entrada; pendiente de redactar en R2. | D-063 |
| 8. Codificación por fragmentos del cuerpo | Registrada en 2.1.2, sin modificar el código. | D-070 |
| 9. Tope de conexiones del cliente HTTP | Abierta. Depende de cómo dimensione el `HttpClient` sus conexiones por destino, con un cliente independiente por worker. | D-062, D-063 |
| 10. Calentamiento previo a la medición | Abierta. Observado en 2.1.2; no hay ninguna decisión de implementación asociada. | — |
| 11. Composición de los datos experimentales | Los valores quedaron fijados en 2.1.3 y la entrada los recoge para justificarlos en conjunto. | D-042, D-045, D-046, D-047, D-048, D-049, D-050 |
| 12. Expectativa con payloads pequeños | Anotación de análisis derivada de los tamaños medidos en 2.1.3. | D-039 a D-053: la §4 completa al cierre de WP 2.1, porque determina el tamaño |
| 13. Ubicación del generador de carga | Abierta. El Compose actual no incluye k6. | D-098 |

---

# WP 2.2 — Verificación funcional de la versión REST

Rutas abreviadas: las pruebas de `domain` están en
`domain/src/test/java/pe/edu/pucp/scattergather/domain/`, y las de extremo a extremo en
`e2e/src/test/java/pe/edu/pucp/scattergather/e2e/`.

## 9. Pruebas unitarias del módulo `domain` (tarea 2.2.1)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-105 | JUnit y Mockito declarados sueltos en scope test, sin `spring-boot-starter-test`, para no traer Spring a `domain` | `domain/pom.xml`, dependencias `junit-jupiter`, `mockito-core`, `mockito-junit-jupiter` | Prompt 2.2.1 | Ver entrada 6 |
| D-106 | Versiones de JUnit (6.0.3) y Mockito (5.23.0) gestionadas por `spring-boot-dependencies`, el BOM que el POM raíz hereda a través de `spring-boot-starter-parent`, sin declarar versión | `domain/pom.xml`, dependencias `junit-jupiter`, `mockito-core`, `mockito-junit-jupiter` | Prompt 2.2.1 | Ver entrada 6 |
| D-107 | ⚠ `@ExtendWith(MockitoExtension.class)` en lugar de crear los mocks directamente con `Mockito.mock()` | `ScatterGatherOrchestratorTest`, `@ExtendWith(MockitoExtension.class)` | Iniciativa | *pendiente* |
| D-108 | Executor de mismo hilo (`Runnable::run`) en las pruebas del orquestador | `ScatterGatherOrchestratorTest#MISMO_HILO` | Iniciativa | *pendiente* |
| D-109 | `times(1)` escrito de forma explícita, como aserción de que no hay reintentos | `ScatterGatherOrchestratorTest#verificarUnaSolaInvocacionPorCliente`, `times(1)` | Prompt 2.2.1 + CLAUDE.md §2 | *pendiente* |
| D-110 | `verifyNoMoreInteractions` además de `times(1)`: tampoco puede haber llamadas a otros métodos | `ScatterGatherOrchestratorTest#verificarUnaSolaInvocacionPorCliente`, `verifyNoMoreInteractions` | Iniciativa | *pendiente* |
| D-111 | Aserción de no-reintentos centralizada en un método documentado, compartido por las cuatro pruebas que invocan a los clientes | `ScatterGatherOrchestratorTest#verificarUnaSolaInvocacionPorCliente` | Iniciativa | *pendiente* |
| D-112 | Cuarto caso de fallo, no pedido: solicitud sin `productId`, que falla sin emitir ninguna llamada | `ScatterGatherOrchestratorTest.CasosDeFallo#solicitudSinProductId` | Iniciativa | *pendiente* |
| D-113 | Pruebas del orquestador agrupadas con `@Nested` en camino feliz y casos de fallo | `ScatterGatherOrchestratorTest.CaminoFeliz` y `ScatterGatherOrchestratorTest.CasosDeFallo` | Iniciativa | *pendiente* |
| D-114 | Prueba deliberadamente frágil que fija la longitud de texto en 32 caracteres | `CatalogInfoGeneratorTest#respetaLaLongitudDeclarada` | Iniciativa | Ver entrada 11 |
| D-115 | Prueba de exactitud de `finalPrice`: valor binario exacto con escala ≤ 2 | `PricingInfoGeneratorTest#elPrecioFinalEsExacto` | Iniciativa | Ver entrada 11 |
| D-116 | Identificadores y criterio de ASCII compartidos por las tres clases de prueba de generadores | `GeneratorTestSupport#IDENTIFICADORES` y `GeneratorTestSupport#assertAsciiImprimible` | Iniciativa | *pendiente* |
| D-117 | Identificadores extremos (`Long.MIN_VALUE`, `Long.MAX_VALUE`) y negativos en las pruebas de generadores | `GeneratorTestSupport#IDENTIFICADORES` | Iniciativa | *pendiente* |
| D-118 | ASCII imprimible (0x20–0x7E), más estricto que «≤ 0x7F»: excluye también los caracteres de control | `GeneratorTestSupport#assertAsciiImprimible` | Iniciativa | *pendiente* |
| D-119 | Sin AssertJ: solo aserciones de JUnit | todas las pruebas de `domain` | Iniciativa, derivada del Prompt 2.2.1 («JUnit y Mockito») | *pendiente* |
| D-120 | Aviso de autoadjunción del agente de Mockito dejado sin corregir | sin cambio en `domain/pom.xml` | Iniciativa (decisión de no intervenir) | Ver entrada 6 |

## 10. Pruebas de extremo a extremo y conjunto de referencia (tarea 2.2.2)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-121 | Módulo nuevo `e2e`, fuera del árbol de módulos de `CLAUDE.md` | `e2e/` | Iniciativa; el Prompt 2.2.2 exige una ubicación neutral respecto al protocolo | *pendiente* |
| D-122 | `e2e` activado por el perfil `-Pe2e`, fuera del reactor por defecto | `pom.xml`, perfil `e2e` | Iniciativa | *pendiente* |
| D-123 | Pruebas nombradas `*IT` y ejecutadas por failsafe en la fase `verify`, fuera del alcance de surefire | `e2e/pom.xml`, plugin `maven-failsafe-plugin` | Iniciativa | *pendiente* |
| D-124 | Sin Testcontainers: las pruebas asumen el sistema desplegado y fallan con instrucciones para levantarlo | `DeployedSystem#exigirSistemaLevantado` | Prompt 2.2.2 | *pendiente* |
| D-125 | Control de los contenedores mediante `ProcessBuilder` sobre `docker compose` | `DockerCompose#ejecutar` | Iniciativa; el Prompt 2.2.2 exige detener y congelar contenedores | *pendiente* |
| D-126 | Cliente HTTP de la JDK, sin dependencia adicional | `DeployedSystem#CLIENTE` | Iniciativa | *pendiente* |
| D-127 | Jackson en scope test para deserializar las respuestas | `e2e/pom.xml`, dependencia `jackson-databind` | Iniciativa | *pendiente* |
| D-128 | `e2e` depende de `domain` en scope test, para deserializar al record `ProductSummaryDTO` | `e2e/pom.xml`, dependencia `domain` | Iniciativa | *pendiente* |
| D-129 | URL base y archivo de Compose configurables por propiedad del sistema, para reutilizar la suite con la versión gRPC. **Corrección (tarea 2.4.1):** la suite no servía sin cambios para gRPC. Se supuso al escribirla y no se comprobó: `latenciaDeReferenciaDelCaminoFeliz` llamaba a los workers por HTTP/JSON, y falló contra el despliegue gRPC. Es cierto desde el segundo commit de la tarea 2.4.1 (D-219), y lo comprobó la corrida de la suite contra gRPC sobre `1061a27`: BUILD SUCCESS con las mismas pruebas, sin cambios | `DeployedSystem#BASE_URL`, `DockerCompose#ARCHIVO` | Iniciativa; el Prompt 2.2.2 exige que la suite sirva sin cambios para gRPC | *pendiente* |
| D-130 | ⚠ Timeout del cliente de pruebas de 40 s, por encima de los 10 s del orquestador | `DeployedSystem#TIMEOUT_CLIENTE` | Iniciativa | *pendiente* |
| D-131 | ⚠ Cliente de pruebas fijado en HTTP/1.1 | `DeployedSystem#CLIENTE`, `.version(HttpClient.Version.HTTP_1_1)` | Iniciativa | *pendiente* |
| D-132 | ⚠ Espera de disponibilidad por sondeo cada 500 ms tras restaurar un servicio | `DeployedSystem#esperarDisponible` | Iniciativa | *pendiente* |
| D-133 | Restauración del despliegue en `@AfterEach`, también cuando la prueba falla a mitad | `DegradedSystemIT#restaurarElDespliegue`, `FanOutParallelismIT#restaurarElDespliegue` | Iniciativa | *pendiente* |
| D-134 | ⚠ `catalog-service` como worker degradado en los casos 3 y 4 | `DegradedSystemIT#WORKER` | Iniciativa | *pendiente* |
| D-135 | ⚠ Cotas del caso de timeout: entre 8 y 25 s | `DegradedSystemIT#workerCongelado` | Iniciativa | *pendiente* |
| D-136 | Paralelismo demostrado congelando los tres workers —una espera frente a tres— en lugar de medir sobre el camino feliz | `FanOutParallelismIT#elFanOutEsParalelo` | Iniciativa; sustituye al método del Prompt 2.2.2, que no distinguía paralelo de secuencial | *pendiente* |
| D-137 | ⚠ Umbrales de la prueba de paralelismo: cota superior 18 s, inferior 8 s | `FanOutParallelismIT#COTA_SUPERIOR_MS`, `FanOutParallelismIT#COTA_INFERIOR_MS` | Iniciativa | *pendiente* |
| D-138 | Valor del timeout escrito como constante en la prueba de paralelismo | `FanOutParallelismIT#TIMEOUT_POR_LLAMADA_MS` | Iniciativa | Ver entrada 26 |
| D-139 | Medición del camino feliz conservada en la suite —mediana de 50 repeticiones—, sin aserción de paralelismo y con una cota de humo de 100 ms. *Modificada en la tarea 2.4.1:* ya no mide los workers por separado (D-219), y el método se renombró (D-220) | `FanOutParallelismIT#latenciaDelOrquestadorEnElCaminoFeliz` | Iniciativa | Ver entrada 12 |
| D-140 | ⚠ Calentamiento de 20 solicitudes antes de medir | `FanOutParallelismIT#CALENTAMIENTO` | Iniciativa | *pendiente* |
| D-141 | Diez identificadores del conjunto de referencia: de 1 a 19 dígitos, los tres descuentos y la rama de truncamiento | `ReferenceSet#IDENTIFICADORES` | Prompt 2.2.2 fija diez y el rango de magnitudes; la cobertura de descuentos y del truncamiento es Iniciativa | *pendiente* |
| D-142 | `Long.MAX_VALUE` conservado en el conjunto pese a no ser exacto en JavaScript | `ReferenceSet#IDENTIFICADORES`, último elemento | Iniciativa | Ver entrada 24 |
| D-143 | Archivo de referencia en `e2e/src/test/resources/reference/` | `ReferenceSet#RECURSO` | Prompt 2.2.2 exige ubicación neutral; la ruta concreta es Iniciativa | *pendiente* |
| D-144 | ⚠ Archivo de referencia sin marca de tiempo, para que regenerarlo sobre un sistema sin cambios no produzca diferencias | `ReferenceResponsesGeneratorIT`, Javadoc de la clase | Iniciativa | *pendiente* |
| D-145 | Regeneración desactivada salvo `-De2e.regenerate=true`, y nunca desde la versión gRPC | `ReferenceResponsesGeneratorIT#regenerar`, `@EnabledIfSystemProperty` | Iniciativa | *pendiente* |
| D-146 | Comparación del conjunto de referencia campo por campo, no textual del JSON | `ReferenceResponsesIT#elSistemaReproduceElConjuntoDeReferencia` | Iniciativa | *pendiente* |
| D-147 | Tasa de error calculada sobre las solicitudes con expectativa declarada, no sobre todas las emitidas | `RequestLedger#VERIFICADAS` | Iniciativa | Ver entrada 25 |
| D-148 | ⚠ Registro de solicitudes volcado al terminar la JVM, en modo anexado | `RequestLedger`, inicializador estático, y `RequestLedger#volcar` | Iniciativa | *pendiente* |
| D-149 | Reporte de pruebas funcionales generado desde una ejecución real | `docs/reporte-pruebas-funcionales-rest.md` | Prompt 2.2.2 | *pendiente* |
| D-150 | Regla de proceso: imágenes sin pruebas y suite completa después, contra el despliegue | `docs/proceso-de-verificacion.md` | Prompt 2.2.2 | *pendiente* |

---

# WP 2.3 — Versión gRPC

**Criterio de entrada.** Este registro recoge decisiones **implementadas**, con su ubicación
en el código. Una decisión tomada pero todavía sin implementar no entra aquí: permanece en
`decisiones-pendientes.md` hasta que exista el código que la materializa.

Es el caso de las entradas 2, 4, 16, 27 y 28 de ese registro, decididas antes de empezar su
implementación y pendientes de aplicarse en él. Cada una entrará en esta sección cuando se
implemente, con su ubicación en el código y, en la columna «Justificación», la remisión a su
entrada. Las entradas 4 y 28 entraron con la tarea 2.3.2; la 16 y el lado cliente de la 27,
con la 2.3.3; la 2, la condición de los workers de la 16 y el lado servidor de la 27, con la
2.3.4.

## 11. Reactor, contrato y generación de código (tarea 2.3.2)

Rutas abreviadas: el contrato está en `grpc/proto/src/main/proto/scatter_gather.proto`, y la
conversión en `grpc/proto/src/main/java/pe/edu/pucp/scattergather/grpc/proto/conversion/`.

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-151 | Módulos de cada versión en un perfil propio: el `<modules>` por defecto queda solo con `domain`, los cuatro módulos REST pasan al perfil `rest` y los de gRPC al perfil `grpc`; el perfil `e2e` no cambia | `pom.xml`, `<modules>` y perfiles `rest` y `grpc` | Prompt 2.3.2 | Ver entrada 28 |
| D-152 | Cada `Dockerfile` activa el perfil de su versión | `rest/*/Dockerfile`, `RUN` de la etapa `build`, `-Prest` | Prompt 2.3.2 | Ver entrada 28 |
| D-153 | Módulo del contrato en `grpc/proto`, con `artifactId` `proto-grpc`: sigue la forma `<rol>-<protocolo>` de los módulos REST, aunque no coincide con el nombre del directorio | `grpc/proto/pom.xml`, `<artifactId>` | Prompt 2.3.2 fija el directorio y pide seguir la convención REST; leerla como `<rol>-<protocolo>` es Iniciativa | *pendiente* |
| D-154 | Dependencias del módulo: `domain`, `protobuf-java`, `grpc-protobuf` y `grpc-stub`, sin versión. `protobuf-java` llega también de forma transitiva por `grpc-protobuf`, pero se declara porque las clases de los mensajes la usan directamente. Sin `jakarta.annotation-api`: con la opción `@generated=omit` que fija `spring-boot-starter-parent` (D-159), el código generado no la necesita | `grpc/proto/pom.xml`, dependencias `domain`, `protobuf-java`, `grpc-protobuf`, `grpc-stub` | Prompt 2.3.2 fija la lista; declarar `protobuf-java` pese a ser transitiva es Iniciativa | *pendiente* |
| D-155 | Contrato en un único archivo proto3: un mensaje por cada DTO que viaja entre orquestador y workers, uno solo de solicitud compartido por los tres servicios, y ninguno para `ProductSummaryDTO`, porque la interfaz externa es REST en las dos versiones | `scatter_gather.proto` | Prompt 2.3.2 + Anexo D | *pendiente* |
| D-156 | Mensajes sin el sufijo `DTO`, para no colisionar en nombre simple con los records del dominio en la conversión; campos con los nombres de la Tabla D.2, en su orden y numerados 1..n. Los nombres de campo no viajan por la red: solo los números | `scatter_gather.proto`, mensajes `ProductRequest`, `CatalogInfo`, `InventoryInfo`, `PricingInfo` | Prompt 2.3.2 + CLAUDE.md §5 | *pendiente* |
| D-157 | Correspondencia de tipos: `Long` → `int64`, `Integer` → `int32`, `Double` → `double`, `String` → `string` | `scatter_gather.proto`, tipo de cada campo | Prompt 2.3.2 | Ver entrada 11 |
| D-158 | Presencia implícita: ningún campo lleva `optional`, el comportamiento normal de proto3 | `scatter_gather.proto`, todos los campos | Prompt 2.3.2 | Ver entrada 11 y el bloque «Consecuencias de D-158» bajo esta tabla |
| D-159 | Generación con `io.github.ascopes:protobuf-maven-plugin`, declarado sin versión ni configuración. **El POM raíz del proyecto no declara nada de Protobuf**: todo llega de los dos POM de Spring Boot 4.1.1 que hereda, en la cadena `proto-grpc` → POM raíz → `spring-boot-starter-parent` → `spring-boot-dependencies`. `spring-boot-dependencies` fija los números, como propiedades: `protobuf-maven-plugin.version` = 5.1.8, `protobuf-java.version` = 4.35.1 y `grpc-java.version` = 1.83.1; y en su `pluginManagement`, la versión del plugin. `spring-boot-starter-parent` configura el plugin en su `pluginManagement`: `<protoc>${protobuf-java.version}</protoc>`, el generador de stubs `protoc-gen-grpc-java` en `${grpc-java.version}`, la opción `@generated=omit` y la ejecución del goal `generate`. **Versión de protoc, comprobada:** Maven resuelve el artefacto `com.google.protobuf:protoc:4.35.1`, cuyo binario informa `libprotoc 35.1` —Protobuf numera 35.1 el compilador y 4.35.1 su biblioteca de Java—, y el código generado declara `Protobuf Java Version: 4.35.1`, la misma que la biblioteca `protobuf-java` con la que se ejecuta | `grpc/proto/pom.xml`, plugin `protobuf-maven-plugin`; `spring-boot-starter-parent` 4.1.1, `pluginManagement`; `spring-boot-dependencies` 4.1.1, propiedades `protobuf-maven-plugin.version`, `protobuf-java.version`, `grpc-java.version` | Prompt 2.3.2 | *pendiente* |
| D-160 | Conversión DTO ↔ Protobuf en `grpc/proto`, junto al código generado: una sola copia compilada para el orquestador y los tres workers. Copia directa campo a campo, sin librerías de mapeo ni capas intermedias | `ProtobufConverter` | Prompt 2.3.2 | Ver entrada 4 |
| D-161 | Conversión en una sola clase de utilidad con métodos estáticos sobrecargados, dos por tipo: `toMessage` hacia Protobuf y `toDto` hacia el dominio. Subpaquete `conversion`, separado del paquete del código generado | `ProtobufConverter#toMessage`, `ProtobufConverter#toDto` | Iniciativa | *pendiente* |
| D-162 | Sin tratamiento de nulos en la conversión: un campo nulo hacia Protobuf lanza `NullPointerException`, porque los setters generados no admiten nulos | `ProtobufConverter#toMessage` | Iniciativa | Ver «Consecuencias de D-158» |
| D-163 | `java_package` `pe.edu.pucp.scattergather.grpc.proto`: la convención de D-012 trasladada a la versión gRPC, `pe.edu.pucp.scattergather.grpc.<módulo>` | `scatter_gather.proto`, `option java_package` | Prompt 2.3.2 pide coherencia con D-012; el valor es Iniciativa | *pendiente* |
| D-164 | Paquete Protobuf `scattergather`, corto: el nombre completo del método, que incluye el paquete, forma parte de la cabecera `:path` de cada llamada | `scatter_gather.proto`, `package` | Iniciativa | *pendiente* |
| D-165 | Archivo `scatter_gather.proto`, del que protoc deriva la clase externa `ScatterGather`, sin la opción `java_outer_classname` | `scatter_gather.proto` | Iniciativa | *pendiente* |
| D-166 | Un servicio por worker, nombrados `CatalogService`, `InventoryService` y `PricingService` a partir de los nombres de servicio del Anexo D | `scatter_gather.proto`, servicios `CatalogService`, `InventoryService`, `PricingService` | Prompt 2.3.2 fija un servicio por worker; los nombres son Iniciativa | *pendiente* |
| D-167 | Un solo método por servicio, `Info`, por la operación `info` que exponen hoy los tres controladores REST | `CatalogService.Info`, `InventoryService.Info`, `PricingService.Info` | Prompt 2.3.2 | *pendiente* |
| D-168 | Sin pruebas del módulo en esta tarea: la verificación corresponde a WP 2.4 | `grpc/proto`, sin `src/test` | Prompt 2.3.2 | *pendiente* |

**Consecuencias de D-158.** Dentro de gRPC, «ausente» y «cero» dejan de distinguirse: un
campo que vale su valor cero no se transmite, y el receptor lee el valor cero.

- **Tamaño de los mensajes.** La elisión es una fuente de variación del tamaño que la versión
  REST no tiene. Ver la entrada 11 de `decisiones-pendientes.md`.
- **Nulos.** La conversión hacia el dominio nunca produce un nulo: un campo no transmitido se
  lee como 0 o como cadena vacía. La conversión hacia Protobuf no admite nulos (D-162). Un
  worker gRPC que produjera un DTO con un campo nulo fallaría, por tanto, al convertirlo, y
  el orquestador respondería 502 por la vía del fallo de la llamada. En la versión REST el
  mismo nulo viajaría como `null` en el JSON: en `productId` lo rechaza la verificación de
  correspondencia (D-029); en cualquier otro campo llega al resumen como `null`, con un 200.
  Los rechazos de D-030 y D-031 no intervienen en ninguna de las dos versiones. D-030
  examina la solicitud entrante, que es REST en ambas, antes de cualquier conversión.
  D-031 examina la respuesta completa y no sus campos, y en gRPC una llamada unaria nunca
  devuelve una respuesta nula.

Solo es alcanzable con un worker defectuoso: los generadores deterministas nunca producen un
campo nulo.

## 12. Orquestador gRPC (tarea 2.3.3)

Rutas abreviadas: el código está en
`grpc/orchestrator-grpc/src/main/java/pe/edu/pucp/scattergather/grpc/orchestrator/`, y la
configuración en `grpc/orchestrator-grpc/src/main/resources/application.yml`.

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-169 | Módulo `grpc/orchestrator-grpc`, con `artifactId` `orchestrator-grpc`, en el perfil `grpc` | `pom.xml`, perfil `grpc`; `grpc/orchestrator-grpc/pom.xml`, `<artifactId>` | Prompt 2.3.3 | *pendiente* |
| D-170 | Paquete `pe.edu.pucp.scattergather.grpc.orchestrator`, con los subpaquetes `config/`, `client/` y `web/` del orquestador REST y la clase de arranque `OrchestratorGrpcApplication` | los tres subpaquetes | Prompt 2.3.3 + D-013 | *pendiente* |
| D-171 | Dependencias `spring-boot-starter-web`, `spring-boot-starter-grpc-client`, `domain` y `proto-grpc`, sin versión, y el plugin `spring-boot-maven-plugin` | `grpc/orchestrator-grpc/pom.xml`, dependencias `spring-boot-starter-web`, `spring-boot-starter-grpc-client`, `domain`, `proto-grpc` | Prompt 2.3.3 | *pendiente* |
| D-172 | `proto-grpc` gestionado en el `dependencyManagement` del padre, como `domain` (D-008) | `pom.xml`, `<dependencyManagement>`, dependencia `proto-grpc` | Iniciativa, consecuencia de declarar todas las dependencias sin versión | *pendiente* |
| D-173 | Controlador externo copiado de la versión REST: misma ruta, mismo método, mismos `consumes` y `produces`, y el mismo 502 sin cuerpo ante `OrchestrationException`. La duplicación es forzada: la clase depende de Spring Web, y `domain` no puede depender de él. Cualquier cambio en una de las dos clases debe aplicarse a la otra, porque es la parte del camino que las dos versiones tienen que recorrer igual; las dos llevan la nota recíproca en su Javadoc | `ProductSummaryController` de las dos versiones, `@RequestMapping` de la clase y `#summarize` | Prompt 2.3.3 + D-054 a D-058 y D-069 | *pendiente* |
| D-174 | Tres clientes `Grpc<X>Client` con la forma de los `Rest<X>Client`: convierten la solicitud con `ProtobufConverter`, llaman con el stub bloqueante y convierten la respuesta | `GrpcCatalogClient#fetchCatalogInfo` y equivalentes | Prompt 2.3.3 + CLAUDE.md §6; el nombre de las clases es Iniciativa | *pendiente* |
| D-175 | Los clientes no capturan excepciones: la `StatusRuntimeException` del stub la traduce `ScatterGatherOrchestrator#awaitAll`, conservando la causa, sin cambios en `domain` | `GrpcCatalogClient#fetchCatalogInfo` y equivalentes | Prompt 2.3.3 + D-033 | *pendiente* |
| D-176 | Canales autoconfigurados por el soporte gRPC de Spring Boot, uno por worker, con los nombres `catalog`, `inventory` y `pricing`, creados con `GrpcChannelFactory#createChannel` | `OrchestratorConfiguration#catalogClient` y equivalentes, `OrchestratorConfiguration#CATALOG_CHANNEL` y equivalentes | Prompt 2.3.3 fija el canal autoconfigurado; los nombres son Iniciativa | *pendiente* |
| D-177 | Stubs bloqueantes creados a mano con `newBlockingStub` sobre cada canal, sin el registro automático de stubs del soporte | `OrchestratorConfiguration#catalogClient`, `CatalogServiceGrpc.newBlockingStub`, y equivalentes | CLAUDE.md §6 exige el stub bloqueante; crearlo a mano es Iniciativa | *pendiente* |
| D-178 | Dirección de cada worker en `spring.grpc.client.channel.<nombre>.target`, con la forma `dns:///host:puerto` y los puertos 8081 a 8083 de CLAUDE.md §6. Variables de entorno resultantes: `SPRING_GRPC_CLIENT_CHANNEL_CATALOG_TARGET`, `SPRING_GRPC_CLIENT_CHANNEL_INVENTORY_TARGET` y `SPRING_GRPC_CLIENT_CHANNEL_PRICING_TARGET` | `spring.grpc.client.channel.catalog.target` y equivalentes | Prompt 2.3.3 fija las propiedades del soporte; la forma `dns:///` es Iniciativa: la resolución es por DNS con cualquiera de las formas que admite el soporte, y esta lo hace explícito | *pendiente* |
| D-179 | Deadline por la propiedad `spring.grpc.client.channel.<nombre>.default.deadline`, que lee `${scattergather.timeout}`. El soporte lo aplica con un interceptor que calcula el deadline en cada llamada, no al crear el stub; comprobado en funcionamiento | `spring.grpc.client.channel.catalog.default.deadline` y equivalentes | Prompt 2.3.3 | Ver entrada 16 |
| D-180 | `scattergather.timeout` con la clave y el valor de la versión REST. En gRPC solo se consume por marcador de posición, sin clase de propiedades | `scattergather.timeout` | Prompt 2.3.3 fija la clave; prescindir de `OrchestratorProperties` es Iniciativa | Ver entrada 16 |
| D-181 | Sin reintentos: `disableRetry()` desactiva el subsistema de reintentos de grpc-java, que viene activado por defecto, y con él los reintentos transparentes, que solo existen dentro de ese subsistema | `OrchestratorConfiguration#workerChannelCustomizer`, `builder.disableRetry()` | Prompt 2.3.3 + CLAUDE.md §2 | *pendiente* |
| D-182 | Sin compresión: registro de compresores vacío y registro de descompresores con solo la identidad, sin anunciar. Desaparece la cabecera `grpc-accept-encoding: gzip`; comprobado en la red. La identidad tiene que seguir registrada porque el servidor declara siempre la codificación de su respuesta | `OrchestratorConfiguration#workerChannelCustomizer`, `builder.compressorRegistry` y `builder.decompressorRegistry` | Prompt 2.3.3 + D-065 | *pendiente* |
| D-183 | Texto plano, sin TLS: `ssl.enabled: false` en cada canal | `spring.grpc.client.channel.catalog.ssl.enabled` y equivalentes | Prompt 2.3.3 | *pendiente* |
| D-184 | Executor de los canales: el de hilos virtuales del fan-out. No existe propiedad para declararlo. Su alcance es menor que en REST: con stubs bloqueantes grpc-java no lo usa en la ruta de la llamada, que corre entera en el hilo que espera | `OrchestratorConfiguration#workerChannelCustomizer`, `builder.executor` | Prompt 2.3.3 + D-059 y D-060 | *pendiente* |
| D-185 | Un único `GrpcChannelBuilderCustomizer` reúne los tres ajustes sin propiedad —executor, reintentos y compresión— y se aplica a los tres canales | `OrchestratorConfiguration#workerChannelCustomizer` | Prompt 2.3.3 pide un personalizador para el executor; reunir ahí los tres es Iniciativa | *pendiente* |
| D-186 | Observación del cliente desactivada por propiedad, aunque hoy tampoco se activaría | `spring.grpc.client.observation.enabled` | Prompt 2.3.3 + entrada 27 | Ver entrada 27 |
| D-187 | Balanceo, inactividad y keepalive declarados explícitamente con los valores que el soporte aplicaría por defecto: `round_robin`, 20 s de inactividad, keepalive cada 5 min con 20 s de espera y sin llamadas en curso desactivado. Son valores de Spring, no de grpc-java, y un parche del framework podría cambiarlos entre campañas sin que nada lo indicara | `spring.grpc.client.channel.catalog.default.load-balancing-policy`, `spring.grpc.client.channel.catalog.idle.timeout`, `spring.grpc.client.channel.catalog.keepalive` y equivalentes | Prompt 2.3.3 | Ver entradas 10 y 17 |
| D-188 | `application.yml` con las claves comunes del orquestador REST y los mismos valores: puerto 8080, nombre `orchestrator-service`, hilos virtuales y compresión de Tomcat desactivada | `server.port`, `spring.application.name`, `spring.threads.virtual.enabled`, `server.compression.enabled` | Prompt 2.3.3 + D-076 a D-079 y D-082 | *pendiente* |
| D-189 | Siguen por defecto, sin revisar como parámetros del experimento, los tamaños máximos de 4 MB por mensaje y 8 KB de metadatos y el user-agent de grpc-java | ausentes en `application.yml`; los aplica el soporte al crear el canal | Iniciativa (decisión de no declarar) | *pendiente* |

**Interceptor de deadline duplicado.** El soporte gRPC de Spring Boot 4.1.1 aplica dos veces
su personalizador de propiedades a cada canal: una como bean y otra dentro de su lista de
personalizadores. Cada canal lleva, por tanto, dos interceptores de deadline; comprobado en
el heap, con seis instancias para tres canales. El segundo encuentra el deadline ya fijado y
no hace nada, pero añade una capa por llamada que la versión REST no tiene. El costo es de un
orden despreciable frente al de la llamada. **Aceptado**; la alternativa habría sido fijar el
deadline en cada cliente en lugar de por propiedad.

Es el único ajuste cuya duplicación no es inocua. Los demás que aplica ese personalizador
—user-agent, tamaños máximos, balanceo, inactividad y keepalive— son asignaciones en el
constructor del canal, y aplicarlas dos veces con el mismo valor no cambia nada; solo el
registro de interceptores acumula. Comprobado en el código de grpc-java 1.83.1. Los demás
personalizadores del soporte —registros de compresión, configuración de servicio— y el de
este módulo se aplican una sola vez.

**Comprobaciones en funcionamiento.** El orquestador gRPC se ejecutó fuera de contenedores
contra workers simulados: un servidor HTTP/2 que completa el saludo y no responde nunca, y un
puerto cerrado. Los resultados están en las entradas 16, 19, 27 y 30 de
`decisiones-pendientes.md`.

## 13. Workers gRPC (tarea 2.3.4)

Rutas abreviadas: el código está en
`grpc/<servicio>-grpc/src/main/java/pe/edu/pucp/scattergather/grpc/<servicio>/`, y la
configuración en `grpc/<servicio>-grpc/src/main/resources/application.yml`.

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-190 | Tres módulos `grpc/catalog-grpc`, `grpc/inventory-grpc` y `grpc/pricing-grpc`, con `artifactId` `<servicio>-grpc`, en el perfil `grpc` | `pom.xml`, perfil `grpc`; `grpc/<servicio>-grpc/pom.xml`, `<artifactId>` | Prompt 2.3.4 | *pendiente* |
| D-191 | Paquetes `pe.edu.pucp.scattergather.grpc.<servicio>`, con la clase de arranque `<X>GrpcApplication` y dos subpaquetes: `service/` para la implementación del servicio, que ocupa el lugar de `web/` en REST, y `config/` para el executor | los tres módulos | Prompt 2.3.4 fija el paquete; los subpaquetes y los nombres son Iniciativa | *pendiente* |
| D-192 | Dependencias `spring-boot-starter-grpc-server`, `domain` y `proto-grpc`, sin versión, y el plugin `spring-boot-maven-plugin`. **Sin `spring-boot-starter-web`**: comprobado al arrancar que no se levanta ningún Tomcat | `grpc/<servicio>-grpc/pom.xml`, dependencias `spring-boot-starter-grpc-server`, `domain`, `proto-grpc` | Prompt 2.3.4 + entrada 27 | Ver entrada 27 |
| D-193 | Los tres workers con la misma forma: los mismos archivos, con el mismo contenido salvo nombre, puerto, mensaje y generador | los tres módulos | Prompt 2.3.4 + D-072 | *pendiente* |
| D-194 | Puertos 8081, 8082 y 8083, los de la versión REST, fijados con `spring.grpc.server.port`; no con `server.port`, porque sin Spring Web no hay servidor web. Sin la propiedad, el servidor escucharía en el 9090 | `spring.grpc.server.port` (tres workers) | Prompt 2.3.4 + D-076 | *pendiente* |
| D-195 | Servicio como cascarón delgado: convierte la solicitud a DTO, delega en el generador de `domain` y convierte el resultado a mensaje. Clases `<X>GrpcService`, que extienden la base generada y se anotan con `@GrpcService` | `CatalogGrpcService#info` y equivalentes | Prompt 2.3.4 + D-071; la anotación y los nombres son Iniciativa | *pendiente* |
| D-196 | La solicitud se convierte a `ProductRequestDTO` antes de llamar al generador, aunque bastaría leer el `productId` del mensaje: así las dos versiones materializan el mismo DTO en cada frontera, como hace Jackson en REST | `CatalogGrpcService#info`, `ProtobufConverter.toDto`, y equivalentes | Iniciativa | Ver entrada 4 |
| D-197 | Sin validación del `productId` y sin logging en la ruta de la solicitud | `CatalogGrpcService#info` y equivalentes | Prompt 2.3.4 + D-074 y D-075 | *pendiente* |
| D-198 | **Sin comprobaciones de cancelación, deliberadamente.** Es una omisión, no un olvido: el worker completa su trabajo aunque el cliente se haya rendido, como en REST. grpc-java descarta en silencio la respuesta de una llamada unaria cancelada | `CatalogGrpcService` y equivalentes, Javadoc de la clase | Prompt 2.3.4 + entrada 16 | Ver entrada 16 |
| D-199 | Handlers en hilos virtuales, declarados con un `GrpcServerExecutorProvider`. `spring.threads.virtual.enabled` no alcanza al servidor gRPC: su autoconfiguración no consulta esa propiedad, y sin la declaración los handlers correrían en el executor de hilos de plataforma de grpc-java | `WorkerConfiguration#virtualThreadExecutorProvider` | Prompt 2.3.4 | *pendiente* |
| D-200 | `spring.threads.virtual.enabled: true` se conserva, con la clave de la versión REST, aunque no alcance al servidor gRPC | `spring.threads.virtual.enabled` (tres workers) | Iniciativa | *pendiente* |
| D-201 | Servidor gRPC sobre Netty, no sobre el contenedor de servlets que Spring Boot 4.1 también admite | `NettyGrpcServerConfiguration`, autoconfigurada; ausencia de `grpc-servlet-jakarta` | Entrada 2 | Ver entrada 2 |
| D-202 | Observación del servidor desactivada por propiedad, aunque hoy tampoco se activaría | `spring.grpc.server.observation.enabled` | Prompt 2.3.4 + entrada 27 | Ver entrada 27 |
| D-203 | Servicios de reflexión y de salud desactivados, y también la planificación de la salud, cuya autoconfiguración se activa aunque la salud esté desactivada e importa un planificador de tareas que el worker REST no tiene | `spring.grpc.server.reflection.enabled`, `spring.grpc.server.health.enabled`, `spring.grpc.server.health.schedule.enabled` | Prompt 2.3.4 + entrada 27; la planificación es Iniciativa | Ver entrada 27 |
| D-204 | Compresión del servidor sin tocar: no comprime por defecto, comprobado en la red —bandera de compresión a 0 y `grpc-encoding: identity`—. Sigue anunciando `grpc-accept-encoding: gzip` en sus respuestas, contraparte del troceado de REST; con la compresión de cabeceras de HTTP/2, el anuncio cuesta muy poco desde la segunda respuesta | ausente en `application.yml`; lo fijan los registros por defecto del soporte | Prompt 2.3.4 pide actuar solo si comprimiera | Ver entrada 8 |
| D-205 | Keepalive del servidor declarado con los valores que el soporte aplicaría por defecto: cada 2 h, 20 s de espera, tiempo permitido de 5 min y sin llamadas en curso desactivado. El tiempo permitido tiene que seguir siendo compatible con el keepalive del cliente (D-187); la igualdad a 5 min no produce cierres, ver «Margen del keepalive» | `spring.grpc.server.keepalive.time`, `spring.grpc.server.keepalive.timeout`, `spring.grpc.server.keepalive.permit` | Iniciativa, por el motivo de D-187 | Ver entrada 17 |
| D-206 | Siguen por defecto, sin revisar como parámetros del experimento: tamaños máximos de 4 MB por mensaje y 8 KB de metadatos, gracia de conexión de 30 s —inerte sin edad máxima—, gracia de apagado de 30 s y escucha en todas las interfaces | ausentes en `application.yml` | Iniciativa (decisión de no declarar) | *pendiente* |
| D-207 | Se conserva el interceptor global de manejo de excepciones que el soporte registra en cada llamada. No registra nada en el camino normal. Su contraparte en REST es el `try`/`catch` de `DispatcherServlet#doDispatch`, que entrega la excepción del handler a `DispatcherServlet#processHandlerException` y a la lista de `HandlerExceptionResolver`; allí no es un componente aparte, y su costo en el camino normal no se midió. **Tres objetos por llamada, medidos**: uno de `GrpcExceptionHandledServerCall`, uno de `ExceptionHandlerListener` y uno de `FallbackHandler` | `GrpcExceptionHandlerInterceptor`, autoconfigurado | Iniciativa (decisión de no intervenir) | *pendiente* |

**Comprobaciones en funcionamiento.** Los cuatro servicios gRPC se ejecutaron fuera de
contenedores, con los jar construidos en la imagen de Maven, en puertos desplazados para no
chocar con el despliegue REST en marcha. Tres solicitudes al orquestador, con los
identificadores 1, 42 y `Long.MAX_VALUE`, devolvieron las nueve componentes del conjunto de
referencia de WP 2.2 sin diferencias, y un JSON idéntico byte a byte al del orquestador REST.
Es una comprobación de humo; la verificación de equivalencia es WP 2.4. Los hilos medidos
están en la entrada 19 de `decisiones-pendientes.md`.

**Evidencia de equivalencia funcional.** Esa identidad byte a byte —231, 231 y 250 bytes,
incluido el caso de `productId` 42, cuyo `discount` 0,0 no viaja por la red gRPC y aun así
reaparece igual— adelanta la cláusula B del IOV, que el inventario de pruebas daba por
preparada y no demostrada. Ver `inventario-de-pruebas.md`.

**Medición de los objetos por llamada (D-207).** `catalog-grpc` se ejecutó con el recolector
Epsilon, que no libera memoria, y se contaron las instancias por clase antes y después de 200
llamadas, todas respondidas con éxito: exactamente una instancia por llamada de cada una de
las tres clases del interceptor.

**Margen del keepalive (D-187 y D-205).** El intervalo del cliente y el tiempo permitido del
servidor valen los dos 5 min, que es el límite exacto. Aun así la igualdad no puede producir
un cierre de conexión, por tres motivos comprobados en el código de grpc-java 1.83.1:

1. El cliente solo envía un ping con llamadas en curso —`keepalive.without-calls: false`— y
   tras 5 min sin recibir nada. Cada llamada termina, a lo sumo, al vencer su deadline de 10 s,
   de modo que en este sistema ese ping no llega a enviarse.
2. El servidor pone a cero su control de pings cada vez que envía cabeceras o datos, es decir,
   con cada respuesta (`KeepAliveEnforcer#resetCounters`).
3. Aun con un ping adelantado, el servidor solo cierra la conexión al tercer ping indebido
   seguido (`MAX_PING_STRIKES` = 2), sin ninguna respuesta enviada entre medio.

No se baja el tiempo permitido.

## 14. Despliegue gRPC (tarea 2.3.5)

Rutas abreviadas: los Dockerfile están en `grpc/<servicio>-grpc/Dockerfile`, y el despliegue
en `deploy/docker-compose.grpc.yml`.

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-208 | Cuatro Dockerfile con la estructura de los REST, replicando D-087 a D-096, D-101 y D-102: multietapa desde el código fuente, `maven:3.9.16-eclipse-temurin-21` y `eclipse-temurin:21.0.12_8-jre` con la etiqueta exacta, caché de BuildKit con `sharing=locked`, `-DskipTests`, `EXPOSE` como documentación, sin usuario no-root y `ENTRYPOINT` sin flags de JVM | `grpc/<servicio>-grpc/Dockerfile` | Prompt 2.3.5 | *pendiente* |
| D-209 | Dos diferencias con los Dockerfile REST, y ninguna más: copian `grpc` en lugar de `rest` y activan `-Pgrpc`. La ruta del módulo en `-pl` y en el `COPY --from` sigue de ellas | `COPY grpc ./grpc` de la etapa `build`; `RUN` de la etapa `build`, `-Pgrpc` | Prompt 2.3.5 | Ver entrada 28 |
| D-210 | Encabezado de comentario común a los ocho Dockerfile: declara las dos diferencias entre versiones y exige replicar cualquier cambio en los otros siete. En los cuatro REST cambian solo comentarios, ninguna instrucción | `rest/*/Dockerfile` y `grpc/*/Dockerfile`, comentario de cabecera y comentario sobre `-pl … -am` | Prompt 2.3.5 pide la coherencia; la redacción, y unificar también el comentario de `-pl … -am`, que ahora nombra el contrato de `grpc/proto`, son Iniciativa | *pendiente* |
| D-211 | Nombre de proyecto explícito `scattergather-grpc` | `docker-compose.grpc.yml`, `name` | Prompt 2.3.5 + D-097 | *pendiente* |
| D-212 | Los cuatro nombres de servicio del Anexo D, los mismos que en la versión REST. La suite de extremo a extremo detiene y congela servicios por nombre | `docker-compose.grpc.yml`, claves bajo `services` | Prompt 2.3.5 + D-085 | *pendiente* |
| D-213 | El resto, espejo del Compose REST: los cuatro puertos publicados (D-098), `depends_on` sin espera de disponibilidad (D-099), sin política de `restart` (D-100), sin healthchecks (D-084) y sin límites de recursos ni flags de JVM (D-083) | `docker-compose.grpc.yml`, `ports` y `services.orchestrator-service.depends_on`; ausencias | Prompt 2.3.5 | Ver entrada 5 |
| D-214 | Destinos de los tres canales inyectados por variable de entorno, `SPRING_GRPC_CLIENT_CHANNEL_CATALOG_TARGET` y equivalentes, con la forma `dns:///<servicio>:<puerto>` de D-178 | `docker-compose.grpc.yml`, `services.orchestrator-service.environment` | Prompt 2.3.5 + D-178 | *pendiente* |
| D-215 | Los dos despliegues publican los mismos puertos del host, 8080 a 8083, de modo que solo uno puede estar levantado a la vez. No se desplazan los del gRPC: los puertos los fija CLAUDE.md §6, y la suite y el generador de carga apuntan a `localhost:8080` en las dos versiones | `docker-compose.grpc.yml` y `docker-compose.rest.yml`, `ports` | Prompt 2.3.5 pide registrarlo + CLAUDE.md §6 | Ver entradas 10 y 21 |
| D-216 | `.dockerignore` sin cambios: sus patrones ya cubren el árbol `grpc/`, incluido `**/target/` | `.dockerignore` | Iniciativa (decisión de no modificar) | *pendiente* |
| D-217 | Comentarios del Compose REST precisados: las dos versiones conservan sus imágenes a la vez, pero no pueden estar en marcha a la vez, y el uso de cada archivo indica bajar el otro despliegue antes. El comentario anterior decía que los dos podían «coexistir» | `docker-compose.rest.yml`, comentarios de cabecera y de `name`; los mismos en `docker-compose.grpc.yml` | Iniciativa | *pendiente* |

**Imágenes.** Las cuatro imágenes gRPC se construyeron con `docker compose -f
deploy/docker-compose.grpc.yml build`. Las ocho imágenes del sistema comparten sus siete
primeras capas —la imagen `eclipse-temurin:21.0.12_8-jre` y el `WORKDIR`— y difieren solo en la
capa del jar; las ocho declaran `JAVA_VERSION=jdk-21.0.12+8` y el mismo `ENTRYPOINT`.

**Colisión de puertos, comprobada.** Con el despliegue REST en marcha, `up -d` del gRPC falló
al publicar el 8081 («port is already allocated»). No llegó a arrancar ningún contenedor gRPC,
y el REST siguió respondiendo 200. El fallo es inmediato y visible: no hay forma de medir por
error una versión creyendo que se mide la otra.

**Los canales no conectan al arrancar, comprobado.** Con el despliegue gRPC recién levantado y
ninguna solicitud atendida, el orquestador no tenía ninguna conexión abierta hacia los puertos
8081 a 8083; tras tres solicitudes, tenía una por worker. Por eso `depends_on` basta, como en
REST.

**Tiempo de arranque.** Desde el `up -d` hasta la primera respuesta correcta, sondeando cada
50 ms, en tres corridas alternadas de cada versión:

| | REST | gRPC |
|---|---|---|
| Primera respuesta 200 correcta | 3,10 – 3,17 s | 3,18 – 3,21 s |
| Solicitudes con 502 antes de ella | 0 | 0 |
| Orquestador listo | 2,81 – 2,89 s | 2,72 – 2,79 s |
| Último worker listo | 2,67 – 2,71 s | 2,31 – 2,37 s |

En los dos despliegues los workers quedan listos antes que el orquestador, de modo que
ninguna solicitud encuentra un worker ausente y la espera de reconexión de la entrada 30 no
interviene. Con el sistema caído a medias sí interviene; ver la entrada 30.

**Solicitud manual.** Los identificadores 1, 42 y `Long.MAX_VALUE` devolvieron las nueve
componentes del conjunto de referencia sin diferencias, y un JSON idéntico byte a byte al del
despliegue REST. Se cumple el criterio de cierre de WP 2.3. La suite de extremo a extremo no se
ejecutó: es la tarea 2.4.1.

---

# WP 2.4 — Verificación funcional de la versión gRPC

Rutas abreviadas: las pruebas de extremo a extremo están en
`e2e/src/test/java/pe/edu/pucp/scattergather/e2e/`.

## 15. Preparación de la suite para la versión gRPC (tarea 2.4.1)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-218 | Los mensajes que indican cómo arrancar el despliegue usan el archivo de Compose con el que se invocó la suite, con su ruta absoluta, y el comando para repetir la suite incluye `-De2e.compose` si se pasó. *Desde V2.1 ese comando usa `./mvnw` (D-233)* | `DockerCompose#rutaDelArchivo`, `DockerCompose#comandoDeLaSuite`, `DeployedSystem#exigirSistemaLevantado` | Prompt 2.4.1; la ruta absoluta es Iniciativa, porque la propiedad se resuelve desde el directorio del módulo `e2e` y el mensaje se lee desde la raíz | *pendiente* |
| D-219 | La suite deja de medir cada worker por separado. La medición llamaba a los workers por HTTP/JSON y no podía aplicarse a la versión gRPC. Las medianas ya obtenidas se conservan en el reporte REST y en la entrada 12, rotuladas con su fecha y revisión, y la necesidad de temporizar cada rama pasa al punto de medición interno de la entrada 23 | `FanOutParallelismIT#latenciaDelOrquestadorEnElCaminoFeliz`; `DeployedSystem`, sin el método `llamarWorker` | Decisión del autor en la tarea 2.4.1, entre tres opciones | Ver entradas 12 y 23 |
| D-220 | La prueba que queda mide solo la mediana del orquestador, con su calentamiento de 20 solicitudes (D-140) y su cota de humo de 100 ms, idéntica en las dos versiones, y se renombra a `latenciaDelOrquestadorEnElCaminoFeliz` | `FanOutParallelismIT#latenciaDelOrquestadorEnElCaminoFeliz` | Decisión del autor en la tarea 2.4.1; el nombre es Iniciativa | *pendiente* |
| D-221 | Antes de ejecutar ninguna prueba, la suite comprueba que el contenedor que publica el puerto del orquestador pertenece al despliegue del archivo de Compose con que se invocó, y si no, falla diciendo qué despliegue encontró y cuál esperaba. El despliegue se identifica por las etiquetas de Compose del contenedor —proyecto y servicio—, y el proyecto esperado por la clave `name` del archivo, leída con `docker compose config` | `DockerCompose#exigirQueElOrquestadorSeaDelDespliegue`, llamado desde `DeployedSystem#exigirSistemaLevantado` | Propuesta del asistente, aprobada por el autor en la tarea 2.4.1; el mecanismo de identificación es Iniciativa | *pendiente* |

**Comprobaciones de la preparación.** Los mensajes de D-218 se comprobaron con el sistema
bajado, invocando la suite con cada archivo de Compose. D-221 se comprobó con el despliegue
gRPC en marcha: invocada con el archivo gRPC, la prueba pasa; invocada con el REST, falla con
«Encontrado: scattergather-grpc/orchestrator-service» y «Esperado:
scattergather-rest/orchestrator-service».

## 16. Ejecución y equivalencia funcional (tareas 2.4.1 y 2.4.2)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-222 | Corrida oficial contra gRPC sobre un despliegue bajado, reconstruido y levantado de cero, con el REST bajado, y con el registro de solicitudes vaciado antes, para que su primera línea sea la de esa corrida. Las corridas exploratorias previas no se citan | `docs/reporte-pruebas-funcionales-grpc.md`, §1 y §3 | Prompt 2.4.1 fija el procedimiento; levantar de cero y vaciar el registro son Iniciativa | *pendiente* |
| D-223 | Verificación de la versión REST sobre la misma revisión, inmediatamente después de la gRPC, con las cuatro imágenes reconstruidas. Sustituye a la corrida del 28 sep sobre `f29dee0` | `docs/reporte-pruebas-funcionales-rest.md`, §1 | Prompt 2.4.1 | *pendiente* |
| D-224 | Equivalencia funcional con dos evidencias: la formal, el conjunto de referencia reproducido campo por campo y nunca regenerado desde gRPC; y la complementaria, el JSON de salida idéntico byte a byte entre versiones para los diez identificadores del conjunto, capturado de los dos despliegues sobre la misma revisión | `docs/reporte-pruebas-funcionales-grpc.md`, §5 | Prompt 2.4.2; extender la comparación byte a byte de tres identificadores (tarea 2.3.4) a los diez es Iniciativa | *pendiente* |
| D-225 | La tasa de error de los reportes de R2 se llama **tasa de error funcional**, con su definición y la remisión a la entrada 25, para distinguirla de la de R6 | `docs/reporte-pruebas-funcionales-rest.md` y `docs/reporte-pruebas-funcionales-grpc.md`, §3 | Prompt 2.4.1 pide un nombre distinguible; el nombre es Iniciativa | Ver entrada 25 |

**Resultado.** Las dos versiones pasaron la suite completa sobre `1061a27`: 45 pruebas
unitarias y 8 de extremo a extremo, 7 ejecutadas y 1 omitida, con 97 solicitudes, 15
verificadas y 0 inesperadas en cada corrida. La versión gRPC reprodujo el conjunto de
referencia. No apareció ningún defecto en la versión gRPC, de modo que la tarea 2.4.3 no tuvo
nada que corregir.

**Caso 3, medido en las dos versiones con el mismo método.** Ver la entrada 30 de
`decisiones-pendientes.md`, escenario C, y la corrección C4.

---

# V2.1 — Reproducibilidad y coherencia del repositorio

## 17. Actividad V2.1

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-226 | Maven Wrapper fijado a Maven 3.9.16, la versión de las imágenes de construcción, del tipo que no necesita jar (`distributionType=only-script`). La suite y la construcción en el host se hacen con `./mvnw` | `mvnw`, `mvnw.cmd`, `.mvn/wrapper/maven-wrapper.properties`, `distributionUrl` | Decisión del autor en V2.1, entre las tres opciones de la entrada 29 | Ver entrada 29 |
| D-227 | Suma SHA-256 de la distribución de Maven declarada en el wrapper, contrastada con la SHA-512 que publica Maven Central. El wrapper rechaza una distribución que no coincida | `.mvn/wrapper/maven-wrapper.properties`, `distributionSha256Sum` | Iniciativa | *pendiente* |
| D-228 | Evidencia del artefacto `domain` como suma de su contenido, no del jar: suma de cada entrada, ordenadas con `LC_ALL=C`, resumidas en una sola suma. La del jar no sirve porque cada imagen compila `domain` y el zip guarda la fecha. `project.build.outputTimestamp` se fija antes de R6 | `docs/verificacion-v2.1.md`, §2 | Decisión del autor en V2.1 (opción A); la forma del comando es Iniciativa | Ver entrada 17 |
| D-229 | Comprobación de reproducibilidad más estricta que el proceso: clon del remoto, imágenes con `--no-cache` y suite con un repositorio Maven local vacío | `docs/verificacion-v2.1.md`, §1 | Prompt V2.1 pide el clon limpio; `--no-cache` y el repositorio vacío son Iniciativa | *pendiente* |
| D-230 | `docs/verificacion-v2.1.md` como fuente citable de R2 para la reproducibilidad y la evidencia de equivalencia, con cada salida junto a su comando | `docs/verificacion-v2.1.md` | Propuesta del asistente, aprobada por el autor | *pendiente* |
| D-231 | `README.md` mínimo en la raíz: qué es, requisitos, cómo construir y verificar cada versión, y qué leer. Fuera del contexto de las imágenes, porque `.dockerignore` excluye `*.md` | `README.md` | Propuesta del asistente, aprobada por el autor | *pendiente* |
| D-232 | La guía de implementación REST se rotula como instantánea de WP 2.1, con fecha y una nota de lo que cambió después, en lugar de reescribirse; no se redacta una guía gRPC | `docs/guia-implementacion-rest.md`, cabecera | Decisión del autor en V2.1 | *pendiente* |
| D-233 | El mensaje de la suite que indica cómo repetirla propone `./mvnw -B -Pe2e verify`, no `mvn`: el README y el proceso afirman que basta con JDK 21 y Docker, y la instrucción tiene que poder ejecutarse con eso. Solo cambia el texto del mensaje; no se reconstruyeron imágenes ni se repitió la suite | `DockerCompose#comandoDeLaSuite` | Decisión del autor en V2.1 | *pendiente* |

---

# WP 4.1 — Infraestructura de medición

## 18. Punto de medición del fan-out (tarea 4.1.10)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-234 | Contrato de registro en `domain`, sin dependencias: `ScatterGatherRecorder`, con `recordSuccess`, `recordBranchFailure` y `recordRejectedRequest`, y la constante `NO_OP`, que no hace nada; `Branch` y `FailureCause` como enums. La interfaz es el destino de las medidas, no quien mide: el reloj se lee en el orquestador | `ScatterGatherRecorder`, `Branch`, `FailureCause` | Prompt 4.1.10 | Ver entrada 23 |
| D-235 | El orquestador recibe por constructor, al final, el registrador y un `Predicate<Throwable>` que reconoce un vencimiento, ambos con `requireNonNull` | `ScatterGatherOrchestrator`, constructor | Prompt 4.1.10 | Ver entrada 23 |
| D-236 | Lecturas del reloj con `System.nanoTime`. El fan-out, desde inmediatamente antes del primer `supplyAsync` hasta que retorna `awaitAll`. Cada rama, desde la primera instrucción de su tarea hasta que retorna el cliente, en un único auxiliar común a las tres; el valor viaja con su duración en el record privado `Timed` | `ScatterGatherOrchestrator#aggregate`, `fanOutStart` y `fanOutEnd`; `ScatterGatherOrchestrator#callBranch` | Prompt 4.1.10 | Ver entrada 23 |
| D-237 | Solo se registran los tiempos de las solicitudes servidas correctamente: una sola llamada a `recordSuccess`, después de ensamblar el resumen, con el fan-out y las tres ramas | `ScatterGatherOrchestrator#aggregate`, `recorder.recordSuccess` | Prompt 4.1.10 | Ver entrada 23 |
| D-238 | Fallos contados por rama y causa. La excepción de un cliente se registra en la tarea de su rama, `TIMEOUT` si el predicado la reconoce y `ERROR` si no, y se relanza la misma instancia, sin envolverla; solo `RuntimeException`, no `Error`. La respuesta nula o con otro `productId` se registra como `INVALID_RESPONSE` en la comprobación que falla, en el mismo orden de antes. La solicitud sin `productId` se registra aparte, con `recordRejectedRequest`, y no invoca a ningún cliente | `ScatterGatherOrchestrator#callBranch`, bloque `catch`; `#requireResponse`; `#verifyCorrespondence`; `#requestedProductId` | Prompt 4.1.10 | Ver entrada 23 |
| D-239 | Reconocimiento del vencimiento entregado por cada orquestador. REST: la excepción, o alguna de sus causas, es `java.net.http.HttpTimeoutException`, que incluye la de conexión. gRPC: `Status.fromThrowable(t).getCode() == DEADLINE_EXCEEDED`. La regla REST es una hipótesis hasta la tarea 4.1.6, que la comprueba con el worker congelado (entrada 15) | `RestTimeoutDetector#isTimeout`, `GrpcTimeoutDetector#isTimeout` | Prompt 4.1.10 | Ver entrada 23 |
| D-240 | Registrador vacío `NO_OP` cableado en los dos orquestadores, provisional hasta la tarea 4.1.6. Sin pruebas unitarias en los orquestadores: no tienen dependencias de prueba, y añadirlas sería una dependencia nueva | `OrchestratorConfiguration#scatterGatherOrchestrator`, en las dos versiones | Prompt 4.1.10 | Ver entrada 23 |
| D-241 | `project.build.outputTimestamp` fijado en el POM padre, `2026-10-13T00:00:00Z`: el jar de `domain` sale idéntico byte a byte en cada compilación. Cambia la forma de la evidencia prevista en D-228, que pasa de la suma del contenido a una sola suma del jar, y se fija en R4 y no antes de R6 | `pom.xml`, `project.build.outputTimestamp` | Prompt 4.1.10 | Ver entrada 17 |
| D-242 | El nombre del worker en los mensajes de error se deriva de la constante de `Branch`, en minúsculas y con `Locale.ROOT`, para que los mensajes no cambien al sustituir el `String` por `Branch` | `ScatterGatherOrchestrator#workerName` | Iniciativa | *pendiente* |
| D-243 | `requestedProductId`, `requireResponse` y `verifyCorrespondence` dejan de ser estáticos, porque ahora llaman al registrador | `ScatterGatherOrchestrator#requestedProductId`, `#requireResponse`, `#verifyCorrespondence` | Iniciativa | *pendiente* |
| D-244 | El contrato de `ScatterGatherRecorder` exige además admitir invocaciones concurrentes: `recordBranchFailure` llega desde el hilo de cada rama, y los otros dos métodos, desde el de cada solicitud | `ScatterGatherRecorder`, Javadoc de la interfaz | Iniciativa | *pendiente* |
| D-245 | Los detectores son clases de utilidad públicas, finales y con constructor privado. Públicas porque `OrchestratorConfiguration` está en otro paquete | `RestTimeoutDetector`, `GrpcTimeoutDetector` | Iniciativa | *pendiente* |
| D-246 | Protección contra cadenas de causas cíclicas con un conjunto de causas visitadas, comparadas por identidad. Solo existe en REST: en gRPC el recorrido lo hace `Status.fromThrowable`, que no la tiene | `RestTimeoutDetector#isTimeout`, `visited` | Prompt 4.1.10 pide la protección; el mecanismo es Iniciativa | *pendiente* |
| D-247 | Pruebas del punto de medición con un registrador escrito a mano y un orquestador aparte del de las pruebas existentes. El cliente lento espera contra `System.nanoTime` hasta cumplir los 20 ms, en lugar de confiar en una sola pausa | `ScatterGatherOrchestratorTest.PuntoDeMedicion`, `RegistradorDePrueba` y `#laDuracionDeLaRamaCubreLoQueTardaSuCliente` | Prompt 4.1.10 fija los casos; lo demás es Iniciativa | *pendiente* |

## 19. Medidas de P2 con Micrometer (tarea 4.1.6)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-248 | Única dependencia nueva: `micrometer-registry-prometheus`, con la versión que gestiona el padre (1.17.1). Sin `spring-boot-starter-actuator` ni módulos de autoconfiguración de métricas u observación de Spring Boot | `orchestrator-metrics/pom.xml`, `micrometer-registry-prometheus` | Decisión del autor (chat de R4) | Ver entrada 27 |
| D-249 | Módulo `orchestrator-metrics` en la raíz, compartido por los dos orquestadores: en los perfiles `rest` y `grpc` y en el `dependencyManagement` del padre. Los workers no dependen de él | `pom.xml`, `<modules>` de los perfiles `rest` y `grpc`, y `<dependencyManagement>`; `orchestrator-metrics` | Prompt 4.1.6 | Ver entrada 27 |
| D-250 | Exactamente seis medidores, registrados en el constructor del recorder, antes de la primera solicitud: `scattergather.fanout`, `scattergather.branch` por `branch`, `scattergather.failures` por `branch` y `cause`, `scattergather.rejected` y los dos indicadores del heap. 24 series, sin histogramas, percentiles ni etiquetas comunes | `MicrometerScatterGatherRecorder`, constructor | Prompt 4.1.6 | Ver entrada 23 |
| D-251 | Ningún bean `ObservationRegistry` | `MetricsConfiguration` | Prompt 4.1.6 | Ver entrada 27 |
| D-252 | El `PrometheusMeterRegistry` no es un bean: `MetricsConfiguration` lo crea y lo entrega al recorder y al controlador sin publicarlo en el contexto. Con un bean `MeterRegistry`, `TomcatMetricsAutoConfiguration` añadiría sus medidores de sesiones en las dos versiones | `MetricsConfiguration#registry` | Decisión del autor (14 oct 2026), a propuesta del asistente | Ver entrada 27 |
| D-253 | `GET /metrics` en el puerto del orquestador, 8080, con el texto de `PrometheusMeterRegistry` en el formato de texto de Prometheus | `MetricsController#metrics` | Prompt 4.1.6 | Ver entrada 27 |
| D-254 | `MetricsConfiguration` importada de forma explícita en las dos configuraciones de orquestador, sin escaneo de componentes; el bean `scatterGatherOrchestrator` recibe el recorder del contexto en lugar de `NO_OP` | `OrchestratorConfiguration`, `@Import`, y `OrchestratorConfiguration#scatterGatherOrchestrator`, en las dos versiones | Prompt 4.1.6 | Ver entrada 23 |
| D-255 | Los ocho Dockerfile copian `orchestrator-metrics` en la etapa de construcción. En los workers lo exige el reactor, aunque no dependan de él; su imagen de ejecución y sus dependencias efectivas no cambian | Dockerfile, `COPY orchestrator-metrics` de la etapa de compilación | Prompt 4.1.6, condicionado a que lo exija el reactor | Ver entrada 28 |
| D-256 | Dependencias de Spring del módulo: `spring-context` y `spring-web`, en scope de compilación. Las dos están ya en los orquestadores, de modo que no añaden nada a su classpath | `orchestrator-metrics/pom.xml`, `spring-context` y `spring-web` | Prompt 4.1.6 pide «lo mínimo»; la elección es Iniciativa | *pendiente* |
| D-257 | Formato de texto 0.0.4 de Prometheus: el mismo tipo de contenido se pasa a `scrape(String)` y se declara en `produces`, de modo que el formato escrito y el declarado coinciden por construcción. Se escribe como constante porque la clase que lo define llega solo en scope runtime | `MetricsController#CONTENT_TYPE` | Iniciativa | *pendiente* |
| D-258 | Nombres de Prometheus derivados por Micrometer: sufijo `_seconds` en los temporizadores, `_total` en los contadores y `_bytes` en los indicadores del heap, que declaran `BaseUnits.BYTES` | `MicrometerScatterGatherRecorder`, `.baseUnit(BaseUnits.BYTES)` | Iniciativa | *pendiente* |
| D-259 | Indicadores del heap con referencia fuerte al `MemoryMXBean`, en lugar de la débil que Micrometer usa por defecto | `MicrometerScatterGatherRecorder`, `.strongReference(true)` | Iniciativa | *pendiente* |
| D-260 | Temporizadores y contadores en tablas indexadas por ordinal, llenas en el constructor y sin cambios después; el valor de cada etiqueta es el nombre de la constante en minúsculas | `MicrometerScatterGatherRecorder#branchTimers`, `#failureCounters` y `#tagValue` | Iniciativa | *pendiente* |
| D-261 | Descripción en español en cada medidor, que aparece en las líneas `# HELP` de la exposición | `MicrometerScatterGatherRecorder`, `.description(...)` | Iniciativa | *pendiente* |
| D-262 | Pruebas de la exposición: comprueban diferencias entre dos lecturas, nunca valores absolutos; normalizan cada serie con sus etiquetas ordenadas; congelan `inventory-service` y detienen `pricing-service`, distintos del worker de `DegradedSystemIT`; no cuentan las lecturas de `/metrics` en `RequestLedger`; e imprimen la causa observada con el worker detenido | `MetricsEndpointIT` | Prompt 4.1.6 fija los casos; lo demás es Iniciativa | *pendiente* |

## 20. Parámetros del sistema (tarea 4.1.5)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-263 | Conjuntos de CPU sobre núcleos P completos, sin cuota: orquestador 8–11 (núcleos 4 y 5, a 4,9 GHz), catalog 0–1, inventory 2–3, pricing 4–5 | `deploy/compose.common.yml`, `cpuset` | Decisión del autor (chat de R4) | Ver entradas 5 y 20 |
| D-264 | Sin `cpus` ni `cpu_quota`: con cuota, los hilos alternarían entre núcleos P y E y la cuota agotada congelaría el contenedor | `deploy/compose.common.yml` | Decisión del autor (chat de R4) | Ver entrada 20 |
| D-265 | CPU reservadas, no aplicadas en esta tarea: Prometheus y lector de cgroups 6–7, k6 12–15, escritorio 16–19 | `deploy/compose.common.yml`, comentario | Decisión del autor (chat de R4) | Ver entradas 5 y 31 |
| D-266 | Memoria de 1 GiB por contenedor, sin swap, y `restart: "no"` explícito | `deploy/compose.common.yml`, `mem_limit`, `memswap_limit` y `restart` | Decisión del autor (chat de R4) | Ver entrada 5 |
| D-267 | Flags de la JVM en los cuatro servicios: `-XX:+UseG1GC -Xms512m -Xmx512m -XX:+ExitOnOutOfMemoryError`, por `JDK_JAVA_OPTIONS`. Valores tentativos, a confirmar en WP 4.2 | `deploy/compose.common.yml`, `environment.JDK_JAVA_OPTIONS` | Decisión del autor (chat de R4) | Ver entrada 5 |
| D-268 | Imagen de ejecución de solo JRE; las dos imágenes base fijadas por etiqueta y digest | Los ocho Dockerfile, `FROM` de las dos etapas | Decisión del autor (chat de R4) | Ver entrada 22 |
| D-269 | Digests tomados de los registros de construcción de la tarea 4.1.10, los que BuildKit resolvió en las ocho construcciones verificadas, y no de la imagen descargada | Los ocho Dockerfile, `FROM` | Decisión del autor (14 oct 2026), a propuesta del asistente | Ver entrada 22 |
| D-270 | k6 y Prometheus como contenedores en la red de Compose, sin puertos publicados ni `docker-proxy`. Se aplica en las tareas 4.1.7 y 4.1.9 | — | Decisión del autor (chat de R4) | Ver entrada 13 |
| D-271 | Configuración del equipo en cada sesión de medición: gobernador `performance`, `no_turbo` = 1 y `user.slice` confinado a los núcleos E; retenciones del kernel y de Docker. Se registra aquí y se aplica en la tarea 4.1.12 | — | Decisión del autor (chat de R4) | Ver entrada 31 |
| D-272 | Archivo común de parámetros, `deploy/compose.common.yml`, del que los dos despliegues heredan cada servicio con `extends`, sin repetir ningún valor | `deploy/compose.common.yml`; `services.*.extends` en los dos archivos de Compose | Prompt 4.1.5 | Ver entrada 5 |
| D-273 | Los valores comunes a los cuatro servicios se escriben una sola vez, en un fragmento YAML (`x-servicio-medido`) que cada servicio incorpora con `<<:`; cada servicio declara solo su `cpuset` | `deploy/compose.common.yml`, `x-servicio-medido` | Iniciativa | *pendiente* |
| D-274 | Orden de la verificación en cada despliegue: cgroups, 20 solicitudes, hilos y memoria, flags de la JVM y suite. Así ni la JVM auxiliar del paso de los flags ni los reinicios de workers que provoca la suite alteran las lecturas de hilos y memoria | Verificación de la tarea 4.1.5 | Iniciativa | *pendiente* |
| D-275 | Hilos contados desde el host en `/proc/<pid>/task/*/comm` y agrupados por prefijo, porque el kernel trunca los nombres a 15 caracteres y la imagen no tiene `jstack` | Verificación de la tarea 4.1.5 | Iniciativa | *pendiente* |
| D-337 | Corrección (19 oct 2026): `server.tomcat.max-keep-alive-requests` -1, `max-connections` 8192 y `accept-count` 100 en los dos orquestadores y en los tres workers REST; los dos últimos con su valor por defecto de Spring Boot 4.1.1, para que dejen de ser implícitos | `src/main/resources/application.yml` de `orchestrator-rest`, `orchestrator-grpc`, `catalog-rest`, `inventory-rest` y `pricing-rest`, `server.tomcat` | Decisión del autor (17 oct 2026), tras la verificación de la tarea 4.1.9 | Ver entrada 9 |
| D-338 | Tiempo de inactividad de las conexiones con su valor por defecto, en las dos versiones: 60 s en Tomcat y 30 s en el cliente HTTP del JDK; en gRPC, 20 s en el canal del cliente, declarados con el valor por defecto de Spring Boot 4.1.1 (el de grpc-java sería 30 min), y sin límite en el servidor Netty. Comprobados en el código de las versiones en uso. No actúa bajo carga continua; la reconexión al inicio de una corrida la absorbe el calentamiento | — | Decisión del autor (19 oct 2026) | Ver entrada 9 |
| D-339 | Verificación de la corrección: conexiones TCP de una corrida de 60 s con N = 10, de `ActiveOpens` y `PassiveOpens` en `/proc/<pid>/net/snmp`, antes (`f8c6cec`) y después (`d4640bd`); suite completa sobre `d4640bd`; guion fuera del repositorio | Verificación de la corrección de la tarea 4.1.5 | Decisión del autor (17 oct 2026) para `ActiveOpens` del orquestador y la suite; `PassiveOpens` de cada servicio es Iniciativa | Ver entrada 9 |

## 21. Lector de cgroups y validador de captura (tarea 4.1.11)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-276 | Lector en Python, solo con la biblioteca estándar, en su propio contenedor; imagen `python:3.14.8-slim-trixie` fijada por el digest del índice multiplataforma | `measurement/cgroup-reader/reader.py`; `measurement/cgroup-reader/Dockerfile`, `FROM` | Decisión del autor (chat de R4) | Ver entrada 32 |
| D-277 | Siete contenedores: los cuatro del sistema, k6, Prometheus y el propio lector. La lista llega al arrancar como pares `nombre=id`; el propio cgroup se localiza en `/proc/self/cgroup` y se escribe como `cgroup-reader` | `reader.py`, `build_targets`, `own_cgroup` y `SELF_NAME` | Decisión del autor (chat de R4) | Ver entrada 32 |
| D-278 | Horario fijo: la pasada *k* empieza en el instante inicial más *k* intervalos del reloj monotónico. Una sola marca por pasada, el reloj de pared al empezarla, en microsegundos. La pasada que no cabe en su segundo salta los instantes ya pasados y anota la incidencia | `reader.py`, `run`, `start`, `t_us` y `pasada_excedida` | Decisión del autor (chat de R4) | Ver entrada 32 |
| D-279 | `cpu.stat`, `memory.stat` y `memory.current` completos, sin filtrar campos, en formato largo; `memory.current` con el campo `current` | `reader.py`, `FILES`, `CURRENT_FIELD` y `parse` | Decisión del autor (chat de R4) | Ver entrada 32 |
| D-280 | Un contenedor que desaparece deja de leerse, con su incidencia, y el lector sigue con los demás | `reader.py`, `run`, `contenedor_desaparecido` | Decisión del autor (chat de R4) | Ver entrada 32 |
| D-281 | Escritura al final de cada pasada; ante SIGTERM termina la pasada en curso, cierra los archivos y sale con código 0 | `reader.py`, `run`, `data_file.flush()` y `sigtimedwait` | Prompt 4.1.11 | Ver entrada 32 |
| D-282 | Servicio `cgroup-reader` en el archivo común, heredado por los dos despliegues, en el perfil `medicion`: CPU 6–7, 128 MiB de memoria y de swap, `restart: "no"` y salida a `runs/`, ignorado por git | `deploy/compose.common.yml`, `services.cgroup-reader`; `services.cgroup-reader.extends` en los dos archivos de Compose; `.gitignore`, `runs/` | Prompt 4.1.11 | Ver entrada 32 |
| D-283 | Acceso a los cgroups con el espacio de nombres de cgroup del equipo y nada más: Docker monta la jerarquía completa en solo lectura. Sin socket, modo privilegiado, capacidades ni volumen adicional | `deploy/compose.common.yml`, `services.cgroup-reader.cgroup` | Prompt 4.1.11 pide la forma mínima; que basta con esta se comprobó en la tarea | Ver entrada 32 |
| D-284 | Validador de captura con las comprobaciones a) a e); sale con código distinto de cero si falla a), b), c) o d), y e) solo se informa | `measurement/validate_capture.py` | Prompt 4.1.11 | Ver entradas 18 y 32 |
| D-285 | Regla a) sin tolerancia: cada par de contenedor y campo, en todas las pasadas del archivo. La tolerancia de los bordes de H.5.4 se aplica en la tarea 4.1.12, frente a `corridas.csv` | `validate_capture.py`, comprobación a) | Decisión del autor (16 oct 2026), al revisar el diff | Ver entrada 32 |
| D-286 | La regla a) se comprueba por presencia en cada pasada, no solo por recuento, para que una fila repetida no compense una que falta; un campo ausente en un contenedor cuenta como ausente en todas las pasadas | `validate_capture.py`, `readings` y comprobación a) | Iniciativa | *pendiente* |
| D-287 | Python 3.14.8 y no 3.15.0, publicado dos semanas antes de la tarea | `measurement/cgroup-reader/Dockerfile`, `FROM` | Iniciativa | *pendiente* |
| D-288 | El lector corre como `1000:1000`, el dueño del repositorio en el equipo de medición, para que los archivos de `runs/` sean suyos | `deploy/compose.common.yml`, `services.cgroup-reader.user` | Iniciativa | *pendiente* |
| D-289 | Sin red: `network_mode: none` | `deploy/compose.common.yml`, `services.cgroup-reader.network_mode` | Iniciativa | *pendiente* |
| D-290 | La construcción del lector se declara en el archivo común, excepción a que allí solo haya parámetros, porque no difiere entre versiones | `deploy/compose.common.yml`, `services.cgroup-reader.build` y comentario de cabecera | Iniciativa | *pendiente* |
| D-291 | `runs/` debe existir antes de arrancar: volumen con `create_host_path: false`, para que Docker no la cree como root | `deploy/compose.common.yml`, `services.cgroup-reader.volumes` | Iniciativa | *pendiente* |
| D-292 | Arranque estricto: ids completos de 64 caracteres, ruta de cgroup del driver systemd, nombres e id de corrida validados, lectura previa de todos los contenedores y salida con código 2, sin crear archivos, ante cualquier error; los archivos de salida se crean en modo exclusivo, de modo que nunca se sobrescribe una corrida | `reader.py`, `build_targets`, `CONTAINER_CGROUP`, `check_readable` y `open(..., "x")` | Iniciativa | *pendiente* |
| D-293 | Cabecera en los dos CSV; el de incidencias se crea aunque quede vacío | `reader.py`, `CONTAINERS_HEADER` e `INCIDENTS_HEADER` | Iniciativa | *pendiente* |
| D-294 | Todo o nada por contenedor y pasada: si falla uno de sus tres archivos, no se escribe ninguna fila suya en esa pasada. Un valor que no es entero no negativo se anota como `formato_inesperado` | `reader.py`, `run` y `parse` | Iniciativa | *pendiente* |
| D-295 | Tipos de incidencia `contenedor_desaparecido`, `pasada_excedida` y `formato_inesperado`; la pasada excedida se anota con el contenedor `cgroup-reader` | `reader.py`, `run` | Iniciativa | *pendiente* |
| D-296 | SIGTERM y SIGINT bloqueadas durante todo el programa y atendidas solo entre pasadas, con `sigtimedwait` | `reader.py`, `STOP_SIGNALS`, `main` y `run` | Iniciativa | *pendiente* |
| D-297 | Vaciado al kernel al final de cada pasada, sin `fsync` | `reader.py`, `run`, `data_file.flush()` | Iniciativa | *pendiente* |
| D-298 | Orden de lectura: los contenedores en el orden recibido y el lector al final; en cada uno, `cpu.stat`, `memory.stat` y `memory.current`, con los dos de memoria seguidos | `reader.py`, `build_targets` y `FILES` | Iniciativa | *pendiente* |
| D-299 | El validador comprueba además el formato (cabecera, `t_us` y `valor` enteros) y sale con 1 si falla; con 2 si no puede leer el archivo | `validate_capture.py`, `main` | Iniciativa | *pendiente* |
| D-300 | Verificación: solicitudes lanzadas en segundo plano para mantener una por segundo con el worker caído, `productId` del 1 al 60, `inventory-service` detenido en el segundo 15, guion fuera del repositorio | Verificación de la tarea 4.1.11 | Iniciativa | *pendiente* |

## 22. Prometheus y exportación a CSV (tarea 4.1.7)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-301 | Prometheus en el archivo común, heredado por los dos despliegues, en el perfil `medicion`: CPU 6–7, `restart: "no"`, sin puertos publicados, almacenamiento en tmpfs; arranca vacío en cada corrida y se destruye después de exportar | `deploy/compose.common.yml`, `services.prometheus`; `services.prometheus.extends` en los dos archivos de Compose | Decisión del autor (chat de R4) | Ver entrada 33 |
| D-302 | Un único trabajo, el del orquestador: `scrape_interval` 1s, `scrape_timeout` 500ms, `metrics_path` /metrics; sin reglas, alertas ni almacenamiento remoto | `deploy/prometheus/prometheus.yml`, `scrape_configs` | Decisión del autor (chat de R4) | Ver entrada 33 |
| D-303 | Exportación de las lecturas crudas con un vector de rango en `/api/v1/query`, nunca `query_range`; se exportan `scattergather_*` y `up` | `export_prometheus.py`, `SELECTOR` y `query` | Decisión del autor (chat de R4) | Ver entrada 33 |
| D-304 | Exportador en Python, solo con la biblioteca estándar, como contenedor efímero en la red del despliegue y con la imagen base del lector; `t_us` de ms a µs, `valor` copiado, etiquetas sin `__name__`, `job` ni `instance`, ordenadas y unidas por `;`, o `-` | `measurement/export_prometheus.py`, `rows_from`; `deploy/compose.common.yml`, `services.prometheus-export` | Decisión del autor (chat de R4) | Ver entrada 33 |
| D-305 | Código de salida distinto de cero si Prometheus no responde o la respuesta no tiene la forma esperada, sin dejar archivo a medias: se escribe un temporal y se enlaza con su nombre definitivo, sin sobrescribir uno existente | `export_prometheus.py`, `write` y `main` | Prompt 4.1.7 | Ver entrada 33 |
| D-306 | Validador ampliado a `orquestador_<corrida>.csv`, reconocido por su cabecera, con la regla exacta del lector: comprobaciones a) a f) | `validate_capture.py`, `validate_orchestrator` y `main` | Prompt 4.1.7 | Ver entrada 33 |
| D-307 | `mem_limit` y `memswap_limit` de 256 MiB para Prometheus, con tmpfs de 64 MiB, justificados con lo medido en un ensayo | `deploy/compose.common.yml`, `services.prometheus.mem_limit` y `volumes` | Prompt 4.1.7 pide el valor justificado; la cifra es Iniciativa | Ver entrada 33 |
| D-308 | Prometheus 3.13.4, de la rama LTS vigente, y no 3.15.0, la última publicada | `deploy/compose.common.yml`, `services.prometheus.image` | Iniciativa | *pendiente* |
| D-309 | Modo 1777 en el tmpfs: Docker le copia el modo del directorio de la imagen pero no su dueño, y Prometheus corre como `nobody` | `deploy/compose.common.yml`, `services.prometheus.volumes`, `tmpfs.mode` | Iniciativa | *pendiente* |
| D-310 | Sistema de archivos en solo lectura en Prometheus y en el exportador, de modo que solo escriben en el tmpfs y en `runs/` | `deploy/compose.common.yml`, `read_only` de los dos servicios | Iniciativa | *pendiente* |
| D-311 | `scrape_protocols: [PrometheusText0.0.4]`, el único formato que sirve el orquestador, y `enable_compression: false` | `deploy/prometheus/prometheus.yml` | Iniciativa | *pendiente* |
| D-312 | Argumentos `command` de Prometheus escritos en el servicio, iguales a los que trae la imagen | `deploy/compose.common.yml`, `services.prometheus.command` | Iniciativa | *pendiente* |
| D-313 | El exportador usa la imagen de Python directamente y monta el programa en solo lectura, en lugar de construir una imagen; el digest se repite y un comentario exige cambiarlo junto con el del lector. Usuario, CPU, memoria y reinicio, los del lector | `deploy/compose.common.yml`, `services.prometheus-export` | Iniciativa | *pendiente* |
| D-314 | Argumentos del exportador: `fin_us` en µs, truncado a ms, y `duración_s` con hasta tres decimales; Prometheus en `http://prometheus:9090` y salida en `/runs`, fijos | `export_prometheus.py`, `parse_args`, `PROMETHEUS_URL` y `OUT_DIR` | Iniciativa | *pendiente* |
| D-315 | El exportador rechaza también una respuesta con `warnings` o `infos`, una serie repetida tras quitar `job` e `instance`, y una ventana sin lecturas; filas ordenadas por `t_us`, `metrica` y `etiquetas`; códigos 1 para Prometheus y 2 para argumentos o archivo | `export_prometheus.py`, `rows_from` y `main` | Iniciativa | *pendiente* |
| D-316 | Validador más estricto que lo pedido: f) falla también si sobra una serie, y `valor` debe ser decimal (NaN e Inf no pasan); informa en qué lecturas faltan series y en cuáles `up` ≠ 1 | `validate_capture.py`, `EXPECTED_SERIES`, `DECIMAL_PATTERN` y `validate_orchestrator` | Iniciativa | *pendiente* |
| D-317 | Verificación: guion fuera del repositorio; Prometheus arrancado 3 s antes de la primera solicitud; aumento del recuento comparado entre la primera y la última lectura exportadas; pausa del orquestador en el segundo 12 | Verificación de la tarea 4.1.7 | Iniciativa | *pendiente* |

## 23. Grafana (tarea 4.1.8)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-318 | Grafana solo visualiza las series del orquestador; no es fuente de datos del análisis. Se usa solo para exploración manual, sobre un despliegue levantado a mano y fuera del arnés de la tarea 4.1.12; nunca en la campaña de R6. Paneles básicos, por la contingencia del riesgo 1 del Anexo A | `deploy/compose.common.yml`, comentario de `services.grafana` | Decisión del autor (chat de R4) | Ver entrada 34 |
| D-319 | Servicio en el archivo común, heredado por los dos despliegues, en un perfil propio, `visualizacion`, distinto de `medicion` | `deploy/compose.common.yml`, `services.grafana.profiles`; `services.grafana.extends` en los dos archivos de Compose | Decisión del autor (chat de R4) | Ver entrada 34 |
| D-320 | Conjunto de CPU 16–19, los núcleos E, `restart: "no"` y límite de memoria justificado | `deploy/compose.common.yml`, `services.grafana.cpuset` y `restart` | Decisión del autor (chat de R4) | Ver entrada 34 |
| D-321 | Único puerto publicado fuera de los servicios medidos, `127.0.0.1:3000`; acceso anónimo con rol Viewer, sin formulario ni inicio de sesión ni autenticación básica | `deploy/compose.common.yml`, `services.grafana.ports` y `GF_AUTH_*` | Decisión del autor (chat de R4) | Ver entrada 34 |
| D-322 | Fuente de datos y tablero aprovisionados desde `deploy/grafana/`, sin edición en la interfaz: fuente con uid fijo `prometheus` y `editable: false`; proveedor con `allowUiUpdates: false` y `disableDeletion: true` | `deploy/grafana/provisioning/datasources/prometheus.yml`; `deploy/grafana/provisioning/dashboards/scattergather.yml` | Decisión del autor (chat de R4) | Ver entrada 34 |
| D-323 | Tablero único de cinco paneles: media del fan-out y de cada rama en ventanas de 10 s, como incremento de `_sum` entre incremento de `_count`; fallos por rama y causa y solicitudes rechazadas; `up`; heap usado y reservado | `deploy/grafana/dashboards/scattergather.json` | Decisión del autor (chat de R4) | Ver entrada 34 |
| D-324 | El `invalid_request` del prompt es `scattergather_rejected_total` | `scattergather.json`, panel 3, consulta B | Decisión del autor (16 oct 2026), al revisar el diff | Ver entrada 34 |
| D-325 | Grafana 13.2.4, la estable vigente, como `grafana/grafana`, la edición OSS desde la 13.0, fijada por el digest del índice multiplataforma | `deploy/compose.common.yml`, `services.grafana.image` | Prompt 4.1.8 pide la LTS o la estable vigente; la versión es Iniciativa | Ver entrada 34 |
| D-326 | `mem_limit` y `memswap_limit` de 512 MiB, justificados con lo medido en un ensayo | `deploy/compose.common.yml`, `services.grafana.mem_limit` | Prompt 4.1.8 pide el valor justificado; la cifra es Iniciativa | Ver entrada 34 |
| D-327 | Doce fuentes de datos empaquetadas en la imagen desactivadas; queda solo la de Prometheus, que corre como proceso aparte | `deploy/compose.common.yml`, `GF_PLUGINS_DISABLE_PLUGINS` | Iniciativa | *pendiente* |
| D-328 | Sin salidas a Internet: sin preinstalación de complementos, catálogo, comprobación de versiones, estadísticas de uso, noticias ni Gravatar | `deploy/compose.common.yml`, `GF_PLUGINS_*`, `GF_ANALYTICS_*`, `GF_NEWS_*` y `GF_SECURITY_DISABLE_GRAVATAR` | Prompt 4.1.8 pide sin complementos externos; lo demás es Iniciativa | Ver entrada 34 |
| D-329 | Alertas desactivadas | `deploy/compose.common.yml`, `GF_UNIFIED_ALERTING_ENABLED` | Iniciativa | *pendiente* |
| D-330 | Sistema de archivos en solo lectura, con tmpfs de 64 MiB y modo 1777 en el directorio de datos y en `/tmp`; registro solo en la salida estándar | `deploy/compose.common.yml`, `services.grafana.read_only`, `volumes` y `GF_LOG_MODE` | Iniciativa | *pendiente* |
| D-331 | Se montan solo los dos directorios de aprovisionamiento que se usan; los demás quedan vacíos, como en la imagen | `deploy/compose.common.yml`, `services.grafana.volumes` | Iniciativa | *pendiente* |
| D-332 | Fallos y rechazadas como incremento en ventanas de 10 s, en un mismo panel, y no como contador acumulado | `scattergather.json`, panel 3 | Iniciativa | *pendiente* |
| D-333 | Refresco cada 10 s, últimos 5 min, el tablero como página de inicio y `timeInterval` de 1 s en la fuente de datos | `scattergather.json`, `refresh` y `time`; `GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH`; `prometheus.yml`, `jsonData.timeInterval` | Iniciativa | *pendiente* |
| D-334 | El porqué de cada consulta, en la descripción del panel, en español, porque JSON no admite comentarios | `scattergather.json`, `description` | Iniciativa | *pendiente* |
| D-335 | La sobrecarga de la captura se mide en la tarea 4.2.1 sin Grafana levantado, porque la campaña no lo usa | — | Decisión del autor (16 oct 2026), a propuesta del asistente | Ver entrada 34 |
| D-336 | Verificación: guion fuera del repositorio; comprobaciones por la API como usuario anónimo, que incluyen el solo lectura, el inicio de sesión y las conexiones establecidas, leídas en `/proc/net/tcp`; vista del tablero en el navegador | Verificación de la tarea 4.1.8 | Prompt 4.1.8 fija lo básico; lo demás es Iniciativa | *pendiente* |

## 24. k6 y registro de solicitudes (tareas 4.1.1 y 4.1.9)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-340 | Modelo cerrado: `constant-vus` con N usuarios virtuales y duración fija, sin pausas; N y la duración, por variables de entorno | `measurement/k6/script.js`, `options.scenarios.load` | Decisión del autor (chat de R4) | Ver entrada 35 |
| D-341 | Plazo de 30 s por solicitud, por encima de los 10 s del orquestador | `script.js`, `PARAMS.timeout` | Decisión del autor (chat de R4) | Ver entrada 35 |
| D-342 | `productId` determinista entre 1 y 1000, `((i · VUS + v − 1) mod 1000) + 1`; regla provisional | `script.js`, función por defecto | Decisión del autor (chat de R4) para la regla; la fórmula es Iniciativa | Ver entradas 24 y 35 |
| D-343 | Conexión reutilizada por cada usuario virtual, como hace k6 por defecto; `discardResponseBodies`; solo se registra el código de estado, sin `check()` | `script.js`, `options` y función por defecto | Decisión del autor (chat de R4); sin `check()` es Iniciativa | Ver entrada 35 |
| D-344 | Contenedor efímero en el perfil `medicion`, CPU 12–15, imagen fijada por digest, en la red del despliegue, sin puertos publicados y con `restart: "no"` | `deploy/compose.common.yml`, `services.k6`; `services.k6.extends` en los dos archivos de Compose | Decisión del autor (chat de R4) | Ver entradas 13 y 35 |
| D-345 | k6 2.3.0, la estable vigente, y no 1.8.2, de la serie que solo recibe parches de seguridad | `deploy/compose.common.yml`, `services.k6.image` | Iniciativa, aprobada por el autor (16 oct 2026) | Ver entrada 35 |
| D-346 | Salida CSV nativa de k6 con `timeFormat=unix_nano` y `systemTags` `status` y `error_code`, comprimida con gzip | `measurement/k6/run.sh`, `--out`; `script.js`, `options.systemTags` | Decisión del autor (16 oct 2026), a propuesta del asistente | Ver entrada 35 |
| D-347 | `gracefulStop` de 35 s, por encima del plazo de 30 s | `script.js`, `options.scenarios.load.gracefulStop` | Decisión del autor (16 oct 2026), a propuesta del asistente | Ver entrada 35 |
| D-348 | El punto de entrada se niega a arrancar si ya existe la salida en bruto, porque k6 la truncaría | `run.sh` | Decisión del autor (16 oct 2026), a propuesta del asistente | Ver entrada 35 |
| D-349 | Usuario 1000:1000, para que los archivos de `runs/` sean del dueño del repositorio | `deploy/compose.common.yml`, `services.k6.user` | Decisión del autor (16 oct 2026), a propuesta del asistente | Ver entrada 35 |
| D-350 | `--no-usage-report`: sin el informe de uso que k6 envía a Grafana al arrancar | `run.sh` | Iniciativa | Ver entrada 35 |
| D-351 | `--summary-mode=disabled` y `--no-thresholds`, para que la memoria de k6 no crezca con cada solicitud; las solicitudes enviadas se cuentan en las filas `http_reqs` de la salida en bruto | `run.sh`; `measurement/convert_k6.py`, `rows_from` | Decisión del autor (17 oct 2026), a propuesta del asistente; `--no-thresholds`, que la opción exige, es Iniciativa | Ver entrada 35 |
| D-352 | `mem_limit` y `memswap_limit` de 1 GiB, justificados con la memoria anónima medida; para vigilar k6 se usa `anon`, no `memory.current` | `deploy/compose.common.yml`, `services.k6.mem_limit` | Prompt 4.1.9 pide el valor justificado; la cifra es Iniciativa; la justificación medida, Decisión del autor (17 oct 2026) | Ver entrada 35 |
| D-353 | Sistema de archivos de solo lectura, `--include-system-env-vars=false`, `--quiet`, el id de corrida solo en el punto de entrada y la duración en segundos enteros | `deploy/compose.common.yml`, `services.k6.read_only`; `run.sh` | Iniciativa | *pendiente* |
| D-354 | Conversor: `t_inicio_us = (fin_ns − duración_ns) // 1000`, con el fin tomado de la marca de la muestra; `duracion_ms` con sus seis decimales; `estado_http` de `status`. Lee en flujo, escribe completo o nada, no sobrescribe y conserva el orden de k6 | `convert_k6.py` | Prompt 4.1.9 para el formato y para no dejar archivos a medias ni sobrescribir; el cálculo, Decisión del autor (17 oct 2026); el flujo y el orden, Iniciativa | Ver entrada 35 |
| D-355 | `estado_http` = 0 es la convención de k6 para una solicitud sin respuesta, y cuenta como error en la tasa de error bajo carga | `convert_k6.py`, docstring | Decisión del autor (17 oct 2026) | Ver entrada 35 |
| D-356 | Validador ampliado a `solicitudes_<corrida>.csv`, con las solicitudes enviadas como argumento: filas = enviadas, sin campos vacíos, `estado_http` entero y `duracion_ms` no negativa | `measurement/validate_capture.py`, `validate_requests` y `main` | Prompt 4.1.9; `t_inicio_us` entero y el recuento por estado son Iniciativa | Ver entrada 35 |
| D-357 | La coincidencia entre filas y `http_reqs` comprueba la conversión; la captura de k6 se comprueba con el balance de flujo contra el orquestador | — | Decisión del autor (17 oct 2026) | Ver entrada 35 |
| D-358 | Balance de flujo sobre la corrida completa, con bordes sin carga y exacto; el registro no cierra la ventana tras un tiempo fijo, sino al haber una lectura de Prometheus posterior a la última respuesta, con un límite de espera que, si se supera, invalida la corrida | Requisito de la tarea 4.1.12 | Decisión del autor (17 y 19 oct 2026) | Ver entrada 35 |
| D-359 | Verificación: arnés fuera del repositorio, con la secuencia exacta registrada en la entrada 35; k6 con el punto de entrada sobrescrito en la invocación, para pasar su id al lector antes de la carga; ventana cerrada 2 s después del fin de k6 | Verificación de la tarea 4.1.9 | Decisión del autor (19 oct 2026) para los 2 s; lo demás es Iniciativa | Ver entrada 35 |

## 25. Registro de ejecución (tarea 4.1.12)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-360 | Dos niveles: el arnés ejecuta una corrida con parámetros explícitos, sin valores por defecto; la sesión recibe una lista y lo llama una vez por corrida, en el orden del archivo y en el mismo proceso | `measurement/harness.py`, `run`; `measurement/session.py` | Prompt 4.1.12; el mismo proceso es Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-361 | Despliegue nuevo por corrida, con la secuencia de 13 pasos y los pasos 11 a 13 —parada, bajada y registro— siempre; Grafana fuera del arnés | `harness.py`, `Attempt.execute`, `cleanup`, `process` | Prompt 4.1.12 y decisión del autor (19 oct 2026) | Ver entrada 36 |
| D-362 | k6 retenido por su entrada estándar antes y después de la carga, como hijo del punto de entrada y con las señales reenviadas; salida en `runs/<id>/` | `measurement/k6/run.sh`; `harness.py`, `K6Stage` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-363 | Servicios listos sin enviarles solicitudes: la línea `Started … in` y el puerto en escucha en `/proc/<pid>/net` | `harness.py`, `wait_services_ready` y `listening_ports` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-364 | `t_inicio_us` con el lector en su primera pasada; lectura de Prometheus previa a la carga antes de la orden; L0, la primera solicitud registrada por k6; marcas de medición recortadas a [`t_inicio_us`, `t_fin_us`]; fases semiabiertas, asignadas por el fin de cada solicitud | `harness.py`, `Attempt.execute`; `measurement/run_record.py`, `measurement_marks`; `measurement/run_checks.py`, `error_rate` | Prompt 4.1.12 y decisión del autor (19 y 20 oct 2026); el recorte por abajo, a `t_inicio_us`, es Iniciativa | Ver entrada 36 |
| D-365 | Límite de espera de 5 s para las lecturas previa y posterior a la carga, la posterior con 2 ms de margen sobre el fin de k6; límites operativos de los demás pasos | `harness.py`, constantes `*_TIMEOUT_S` y `K6_END_MARGIN_S` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-366 | Criterios de validez: tasa de error, vencimientos en toda la corrida, captura con la regla de H.5.4 y el balance de flujo exacto sobre la corrida completa, muerte de cualquier contenedor, `up`, límite de espera y estado del equipo al terminar; el estrangulamiento solo se registra | `run_checks.py`; `harness.py`, `Attempt.criteria` | Prompt 4.1.12 y decisión del autor (19 oct 2026) | Ver entrada 36 |
| D-367 | Ningún intento desaparece del registro: corridas completadas, interrumpidas y abortadas, con valores definidos para los campos no obtenidos; los fallos anteriores a la carga, incluida la falta de la lectura previa, abortan la corrida y detienen la sesión | `harness.py`, `interrupt`, `abort` y `Attempt.row` | Decisión del autor (19 y 20 oct 2026) | Ver entrada 36 |
| D-368 | Una señal posterior a `t_fin_us` se difiere: la corrida se registra con su resultado y la sesión se detiene después | `harness.py`, `SignalGuard` y `run` | Iniciativa | Ver entrada 36 |
| D-369 | Etiqueta de revisión con `build.labels` en `x-servicio-medido` y en el lector; construcción con `build_images.py`, que exige el árbol limpio, contando los archivos sin seguimiento | `deploy/compose.common.yml`; `measurement/build_images.py`; `measurement/provenance.py` | Decisión del autor (19 oct 2026), opción A de la propuesta del asistente | Ver entrada 36 |
| D-370 | `imagen`, leída de la atestación de procedencia de BuildKit con `docker save`; una imagen sin atestación, o con otra revisión en ella, es un fallo de procedencia; corroboración por las capas de la imagen base; lo leído, por id de imagen durante la sesión | `provenance.py`, `parse_oci_archive`, `check_version` y `ProvenanceCache` | Propuesta del asistente; el fallo por falta de atestación es decisión del autor (19 oct 2026) | Ver entrada 36 |
| D-371 | `suma_domain`, `limite_cpu` y `limite_memoria` leídos de las imágenes y de los cgroups de los contenedores en marcha, con los formatos de la entrada 36 | `provenance.py`, `domain_sum`; `harness.py`, `Attempt.execute` y `Attempt.row` | Prompt 4.1.12 | Ver entrada 36 |
| D-372 | `id_corrida` con la serie como prefijo y la posición con cuatro cifras; `valida` como `true` o `false`; `causa_invalidez` como `código: detalle` unidas por `; ` | `run_record.py`, `RunParams.run_id` y `make_row` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-373 | Lista de la sesión en CSV, con la cabecera `version,concurrencia,payload,replica,posicion,calentamiento_s,medicion_s,cierre_s`, validada entera antes de empezar | `run_record.py`, `parse_run_list` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-374 | Configuración del equipo con un ayudante lanzado una sola vez con sudo, que revierte ante una señal o la muerte de la sesión, detectada con un pidfd; orden `restore`; estado real leído al empezar y al terminar cada corrida; `writeback` como opción desactivada | `measurement/host_config.py`; `session.py`; `harness.py`, `preflight` y `Attempt.execute` | Prompt 4.1.12; el ayudante y el pidfd son propuesta del asistente, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-375 | sudo lanzado con la entrada estándar en `/dev/null`, para que no deje el terminal en modo crudo | `session.py`, `start_helper` | Iniciativa, aprobada por el autor (20 oct 2026) | Ver entrada 36 |
| D-376 | Comprobación previa: ningún contenedor ni red de los dos proyectos, ningún otro contenedor en marcha, el usuario 1000 y un cerrojo en `runs/.lock` | `harness.py`, `preflight`, `check_no_foreign_containers` y `runs_lock`; `session.py` | Los contenedores ajenos, decisión del autor (20 oct 2026); lo demás, Iniciativa | Ver entrada 36 |
| D-377 | Prometheus consultado desde el equipo por la IP de su contenedor, sin `docker exec` | `harness.py`, `PrometheusStage` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-378 | Metadatos en JSON y salida de cada orden en `registro_<id>.log` | `harness.py`, `Attempt.metadata` y `RunLog` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-379 | Observadores en etapas separadas, para añadir en WP 4.2 un modo sin el lector ni Prometheus | `harness.py`, `PrometheusStage`, `K6Stage` y `ReaderStage` | Decisión del autor (19 oct 2026) | Ver entrada 36 |
| D-380 | `__pycache__/` en `.gitignore`, para que importar los módulos no deje el árbol con archivos sin seguimiento | `.gitignore` | Iniciativa | Ver entrada 36 |
| D-381 | Pruebas unitarias con `unittest`, sin Docker ni privilegios, en `measurement/tests/` | `measurement/tests/` | Iniciativa, aprobada por el autor (19 oct 2026) | Ver entrada 36 |
| D-382 | Verificación: tres sesiones lanzadas por el autor con las listas de `runs/listas/`, un vigilante en una segunda terminal para el worker detenido y el regulador, y las negativas sin sudo ejecutadas por el asistente | Verificación de la tarea 4.1.12 | Prompt 4.1.12; el vigilante es Iniciativa | Ver entrada 36 |

## 26. Prueba preliminar de validación (WP 4.2)

| ID | Decisión | Dónde | Origen | Justificación |
|---|---|---|---|---|
| D-383 | Un registro por serie, `runs/<serie>/corridas.csv`, creado al escribir la primera fila de la serie; negativa en la comprobación previa, antes de pedir la contraseña, si existe el registro antiguo `runs/corridas.csv` o si `runs/<serie>/` existe sin `corridas.csv`; la serie se valida antes de construir ninguna ruta con ella | `measurement/run_record.py`, `series_registry` y `append_row`; `measurement/harness.py`, `series_registry` y `preflight`; `measurement/session.py` | Prompt 4.2.1 y decisión del autor (22 oct 2026) | Ver entrada 36 |
| D-384 | `writeback` fijo en las CPU 16–19 en cada sesión, como `no_turbo`; sin la máscara, la configuración del equipo falla sin lanzar ninguna corrida; se retira `--writeback-cpus` de la sesión, del arnés y del ayudante | `measurement/host_config.py`, `WRITEBACK_CPUS`, `requested_state` y `hold`; `session.py`; `harness.py` | Prompt 4.2.1 y decisión del autor (22 oct 2026) | Ver entrada 31 |
| D-385 | N es la concurrencia ofrecida; N_ef = X·R, Z = N/X − R y la utilización de k6 se calculan por corrida en la fase de medición y van al reporte, no a la validez; el déficit de N_ef de gRPC frente a REST se declara como amenaza a la validez; k6 no es el cuello de botella mientras su utilización sea menor que la del orquestador, ambas como fracción de su conjunto de CPU | Análisis de las corridas; reporte de la prueba preliminar | Decisión del autor (22 oct 2026) | Ver entrada 35 |
| D-386 | La sesión comprueba que existe la máscara del `writeback` antes de pedir la contraseña, como el modo de `intel_pstate`; el ayudante conserva su propia comprobación | `session.py`, `main` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 36 |
| D-387 | El ayudante comprueba la máscara antes de cambiar nada, de modo que sin ella no hay nada que revertir | `host_config.py`, `hold` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 31 |
| D-388 | Se elimina `format_cpu_list`, que solo normalizaba la lista de `--writeback-cpus` | `host_config.py` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 36 |
| D-389 | La sesión lee `harness.RUNS_DIR` al ejecutarse, en lugar de importarlo, para que las pruebas lo redirijan a un directorio temporal y ejecuten `session.main` y `harness.main` sin Docker | `session.py`; `measurement/tests/test_harness.py` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 36 |
| D-390 | Ensayo y retirada de `-XX:+AlwaysPreTouch` en los cuatro servicios de las dos versiones: añadido en `38ff7e3` y retirado en `b9be731`, que deja `deploy/` idéntico al de `9587e28`. Con n = 3 por condición, el flag redujo X un 20,5 % en REST y un 13,4 % en gRPC y aumentó la CPU del orquestador por solicitud, y cambió la proporción gRPC/REST de 2,62 a 2,85, por un mecanismo no explicado. Intervalos de Jain (1991, §13.4.2), con los cuantiles de D-394 | `deploy/compose.common.yml`, `JDK_JAVA_OPTIONS` | Prompt 4.2.4 y decisión del autor (26 oct 2026) | Ver entradas 5 y 18 |
| D-391 | Flags finales comprobados en un contenedor nuevo de cada servicio (`docker compose run --rm --no-deps -T --entrypoint java <servicio> -XX:+PrintFlagsFinal -version`), no en el contenedor en marcha, donde una segunda JVM tocaría otros 512 MiB de heap y superaría el límite de 1 GiB; junto con la línea `Picked up JDK_JAVA_OPTIONS` del proceso medido | Verificación de la tarea 4.2.4 | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 5 |
| D-392 | En la comparación del ensayo, p99 por rango más cercano, demanda de CPU del orquestador por solicitud como CPU usada por segundo entre X y memoria como máximo de `anon + kernel + sock` en todas las pasadas; fase de medición, X y utilizaciones como en la entrada 35 | Análisis de la tarea 4.2.4, con un guion no versionado | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 5 |
| D-393 | Intervalo de confianza también para la memoria máxima del orquestador, con el mismo método | Análisis de la tarea 4.2.4 | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 18 |
| D-394 | Cuantiles t con ν redondeado hacia abajo (Jain, 1991, p. 210, no indica cómo tratar un ν fraccionario) | Análisis de la tarea 4.2.4 y de la prueba preliminar | Decisión del autor (26 oct 2026) | Ver entrada 5 |
| D-395 | Modo sin captura: columna obligatoria `captura` (`si` o `no`) al final de la lista, sin valor por defecto, y rechazo de la lista entera con la cabecera anterior; `--capture` obligatorio en el arnés; sin Prometheus ni lector, con los pasos 3, 5 y 9 omitidos, la orden de carga sin lectura previa y la ventana cerrada al fin de k6; las corridas con captura no cambian | `measurement/run_record.py`, `RUN_LIST_HEADER`, `RunParams` y `parse_run_list`; `measurement/harness.py`, `Attempt.execute` y `release_load`; `measurement/session.py` | Prompt 4.2.1 y decisión del autor (26 oct 2026) | Ver entrada 37 |
| D-396 | Validez de una corrida sin captura: `tasa_error`, `muerte_contenedor` de los cuatro servicios y k6, `equipo`, `limite_espera` de k6 y, de `captura`, filas de solicitudes frente a `http_reqs`, validador de solicitudes y códigos de salida de k6 y del conversor; los metadatos registran `modo_captura` y los criterios no evaluados | `harness.py`, `Attempt.criteria`, `capture_criteria` y `NOT_EVALUATED_WITHOUT_CAPTURE` | Prompt 4.2.1 y decisión del autor (26 oct 2026) | Ver entrada 37 |
| D-397 | Sobrecarga de la captura como reducción del throughput de k6 entre corridas con captura y sin ella, con N = 10 y tres de cada modo por versión; intervalo de Jain (1991, §13.4.2) para observaciones no pareadas, con ν redondeado hacia abajo; resultado cumple, no cumple o no concluyente, con la acción de cada uno fijada antes de `v422` | `measurement/analyze_series.py`, `overhead`, `unpaired_ci` y `overhead_verdict` | Decisión del autor (26 oct 2026) | Ver entrada 37 |
| D-398 | Calentamiento: trayectorias por segundos desde L0 del tiempo medio de respuesta y de la memoria de cada servicio, promediadas entre réplicas; eliminación de datos iniciales con l_max = 60 o la longitud menos 10; codo en el 99 % de \|rc(l_max)\|, codo 0 sin transitorio (\|rc\| < 0,01) y sin codo por encima de l_max − 5; propuesto, el máximo de los codos redondeado a 5 s. Sustituye, antes del commit A, a la regla de la diferencia absoluta de 0,01 en cinco pasos | `analyze_series.py`, `warmup`, `deletion_curve`, `max_deleted`, `knee` y `proposed_warmup` | Prompt 4.2.1 y decisión del autor (26 oct 2026) | Ver entradas 10 y 37 |
| D-399 | Calentamiento indeterminado si alguna trayectoria no tiene codo, con el máximo de las demás informado aparte | `analyze_series.py`, `proposed_warmup` y `warmup` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-400 | Parámetros de la sesión preliminar `v422`: 24 corridas —con captura, REST y gRPC × N = 1, 10 y 50 × 3 réplicas; sin captura, REST y gRPC × N = 10 × 3 réplicas—, calentamiento de 30 s, medición de 60 s y cierre de 10 s, en un orden aleatorio único con la semilla 20261026 | `runs/listas/v422.csv`, no versionado | Prompt 4.2.1 y decisión del autor (26 oct 2026); el orden natural de las cadenas al ordenar antes de barajar es Iniciativa | Ver entrada 37 |
| D-401 | Memoria aceptada para los niveles de la sesión si `memory.events` da `max` = 0 y `oom_kill` = 0 en los cuatro servicios en todas las corridas, con el margen frente a 1 GiB informado | `analyze_series.py`, `resumen_corridas.csv` | Decisión del autor (26 oct 2026) | Ver entradas 5, 18 y 37 |
| D-402 | Hilos de los cuatro servicios en el paso 10 de cada corrida, desde `/proc/<pid>/task/*/comm` del proceso principal, con el total y el recuento por nombre en los metadatos; una lectura fallida se anota y no invalida | `harness.py`, `thread_names`, `Attempt.read_threads` y `read_final_states` | Prompt 4.2.1 y decisión del autor (26 oct 2026) | Ver entradas 19 y 37 |
| D-403 | Nombres de los hilos tal cual, sin agrupar; un hilo que termina entre el listado y la lectura no se cuenta y se informa aparte | `harness.py`, `thread_names` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-404 | Análisis de una serie en `analyze_series.py`, con sus cinco archivos y sus trayectorias en `runs/<serie>/analisis/`; X y las medidas de R solo con respuestas 200, y N_ef y Z con todas las solicitudes de la fase | `analyze_series.py` | Prompt 4.2.1; las dos bases, decisión del autor (26 oct 2026) | Ver entrada 37 |
| D-405 | Límites del cgroup de k6, Prometheus y el lector leídos al anotarlos y guardados en los metadatos, para su utilización como fracción de su conjunto de CPU | `harness.py`, `Attempt.note_observer` y `LIMIT_FILES` | Propuesta del asistente, elegida por el autor (26 oct 2026) | Ver entrada 37 |
| D-406 | Máximo de `sock`, de `memory.current − (anon + file + kernel + sock)` y rango del heap usado del orquestador sobre toda la corrida, no sobre la fase | `analyze_series.py`, `Run.compute_containers` y `compute_orchestrator` | Propuesta del asistente, elegida por el autor (26 oct 2026) | Ver entrada 37 |
| D-407 | `captura` no forma parte del id de corrida, y `corridas.csv` no cambia de campos | `run_record.py`, `RunParams.run_id` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-408 | En las corridas sin captura no se evalúa que la carga quepa en [`t_inicio_us`, `t_fin_us`]; los criterios no evaluados incluyen los códigos de salida del lector y del exportador y sus validadores; «sin campos vacíos» es el código del validador de solicitudes | `harness.py`, `Attempt.criteria` y `NOT_EVALUATED_WITHOUT_CAPTURE` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-409 | `modo_captura` y `criterios_no_evaluados` también en los metadatos de las corridas con captura, con la lista vacía | `harness.py`, `Attempt.metadata` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-410 | Detalles del análisis: opción `--runs-dir`; L0 como el menor `t_inicio_us`; trayectoria de R solo con respuestas 200; pasadas de un mismo segundo promediadas y segundos sin dato excluidos; ν > 30 se trata como 30, con nota, y ν se calcula con fracciones exactas; columna `l_max` en `calentamiento.csv` | `analyze_series.py` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-411 | Los agregados usan solo corridas válidas; la línea final del indicador de R4 mira solo las comprobaciones de captura; «mediana de R en los dos modos» es la media de las medianas por corrida; la utilización del lector y de Prometheus, la media de las corridas con captura con N = 10; las corridas sin el campo `captura`, anteriores a la tarea 4.2.1, se tratan como con captura | `analyze_series.py`, `overhead`, `variance`, `warmup` e `indicator` | Iniciativa, aprobada por el autor (26 oct 2026) | Ver entrada 37 |
| D-412 | Verificación con la serie `v421s`, lanzada por el autor, y contrastes del análisis sobre copias de `v424s`, `v421` y `v4112` en el directorio temporal del asistente, sin escribir en `runs/` | Verificación de la tarea 4.2.1 | Prompt 4.2.1; los contrastes con `v424s` y `v421` son Iniciativa | Ver entrada 37 |
| D-413 | Intervalo de muestreo de 1 s mantenido, por el resultado «cumple» de la sobrecarga en las dos versiones en `v422`: reducción del 0,94 % en REST y del 0,51 % en gRPC, con el extremo superior en el 2,71 % y el 2,35 % | Lector de cgroups y Prometheus, intervalo de muestreo | Regla de la entrada 37, decisión del autor (27 oct 2026) | Ver entrada 37 |
| D-414 | Calentamiento de 55 s para R5 y R6, por la regla de la entrada 37 tal como se fijó antes de `v422`, sin cambiarla a la vista de los datos; cierre de 10 s, sin cambios | Listas de las sesiones de R5 y R6 | Decisión del autor (27 oct 2026) | Ver entradas 10 y 37 |
| D-415 | Sin N = 50 en la comprobación de la sobrecarga: no hizo falta | Comprobación de la sobrecarga | Decisión del autor (27 oct 2026) | Ver entrada 37 |
| D-416 | Límites de memoria aceptados para N = 1, 10 y 50, y comprobación de `sock` cerrada para esos niveles | `deploy/compose.common.yml`, `mem_limit` | Decisión del autor (27 oct 2026), con el criterio de D-401 | Ver entradas 5, 18 y 37 |
| D-417 | N = 50 como techo de concurrencia con un k6 de 4 CPU, para WP 5.2 | Niveles de concurrencia de R5 | Decisión del autor (27 oct 2026) | Ver entrada 35 |
| D-418 | Retirada de `-XX:+AlwaysPreTouch` mantenida tras el reanálisis por tramos: efecto estable solo en REST (X −2,09 % en s32–s40, IC 95 % de −3,88 a −0,31 %), y ninguno en gRPC; por la razón original, limitada a REST, y porque sin el flag la memoria incluye las regiones del heap que cada protocolo induce a ocupar, es la configuración por defecto validada con `v422` y el flag alarga el calentamiento | `deploy/compose.common.yml`, `JDK_JAVA_OPTIONS` | Decisión del autor (27 oct 2026) | Ver entrada 5 |
| D-419 | Tareas 4.2.2 y 4.2.3 ejecutadas en una sola sesión, porque H.6.9 exige mezclar las versiones, y cerradas con un único commit, como excepción declarada a «ningún commit cruza la frontera entre dos tareas» | `plan-r4.md`, «Particularidades de R4» | Decisión del autor (27 oct 2026) | Ver `plan-r4.md` |
| D-420 | Reanálisis por tramos del ensayo: X y mediana de R por segundo desde L0 con respuestas 200, por el segundo de fin; tramos s10–s25 y s25–s40, y s32–s40 en REST; D del orquestador con las pasadas del lector dentro del tramo; intervalo con `unpaired_ci` | Análisis de las tareas 4.2.2 y 4.2.3, con un guion no versionado | Prompt 4.2.2 y 4.2.3; el tramo s32–s40, propuesta del asistente aceptada por el autor (27 oct 2026) | Ver entrada 5 y `reporte-prueba-preliminar-r4.md`, sección 12 |
| D-421 | Segundo de estabilización de R leído en la trayectoria como el primero de la meseta, con la caída brusca y la meseta por separado cuando no coinciden | Reanálisis del ensayo | Iniciativa | Ver `reporte-prueba-preliminar-r4.md`, sección 12 |
| D-422 | Agregados por versión y N como media y rango de las 3 réplicas; margen frente a 1 GiB con el mayor `memory.current` de las réplicas; portadores de hilos virtuales por el prefijo `ForkJoinPool-1-` | Reporte de la prueba preliminar, con un guion no versionado | Iniciativa | Ver `reporte-prueba-preliminar-r4.md`, sección 15 |
| D-423 | Cota del doble conteo de `sock` por servicio: el `sock` máximo de cada servicio y corrida entre su media de `anon + kernel + sock` en la fase; se informa también la cota de la entrada 18 | Reporte de la prueba preliminar | Iniciativa | Ver entrada 18 |
| D-424 | Subidas tardías de la memoria medidas como la media de s80–s89 menos el valor de s30 en la trayectoria promedio | Reporte de la prueba preliminar | Iniciativa | Ver entrada 37 |
