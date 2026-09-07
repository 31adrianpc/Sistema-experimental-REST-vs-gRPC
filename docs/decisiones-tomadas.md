# Decisiones tomadas — WP 2.1 (versión REST)

Registro de las decisiones de implementación ya cerradas. Complemento de
`decisiones-pendientes.md`, que recoge las que siguen abiertas.

**La columna «Justificación» está deliberadamente vacía.** La redacta el autor de la
tesis. Lo que este archivo aporta es el inventario y la trazabilidad del origen.

### Origen

| Código | Significado |
|---|---|
| **CLAUDE.md** | Regla ya escrita en las instrucciones del repositorio. |
| **Anexo D** | Fijado por el documento de diseño aprobado. |
| **Prompt 2.1.N** | Instrucción explícita en el enunciado de esa tarea. |
| **Iniciativa** | Decisión tomada por el asistente, no especificada en ninguna de las anteriores. |

Las decisiones marcadas **⚠** no fueron reportadas al cerrar su tarea; se detectaron al
recorrer el código para redactar este registro.

---

## 1. Estructura del proyecto

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Proyecto Maven multimódulo con cinco módulos | `pom.xml:48-52` | Prompt 2.1.1 + CLAUDE.md §4 | *pendiente* |
| Group id `pe.edu.pucp.scattergather` | `pom.xml:25` | CLAUDE.md §4 | *pendiente* |
| Spring Boot **4.1.1** (última 4.1.x estable) | `pom.xml:21` | Prompt 2.1.1 fija 4.1.x; la versión exacta es Iniciativa | *pendiente* |
| Java 21 | `pom.xml:37` | CLAUDE.md §6 | *pendiente* |
| Heredar de `spring-boot-starter-parent` en lugar de importar el BOM | `pom.xml:18-23` | Iniciativa | *pendiente* |
| ⚠ `<relativePath/>` vacío en el padre, para resolver desde el repositorio y no desde el disco | `pom.xml:22` | Iniciativa | *pendiente* |
| ⚠ Versión del proyecto `1.0.0-SNAPSHOT` | `pom.xml:27` | Iniciativa | *pendiente* |
| `dependencyManagement` para el artefacto `domain`, versión única | `pom.xml:62-67` | Iniciativa | *pendiente* |
| Sin POM agregador intermedio en `rest/`; los módulos se listan por ruta | `pom.xml:48-52` | Iniciativa | *pendiente* |
| `domain` sin ninguna dependencia declarada | `domain/pom.xml` (sin bloque `<dependencies>`) | CLAUDE.md §4 | *pendiente* |
| `package-info.java` en cada paquete, en lugar de `.gitkeep` | los seis paquetes de `domain` | Iniciativa | *pendiente* |
| Paquetes de los módulos REST: `pe.edu.pucp.scattergather.rest.<servicio>` | los cuatro módulos | Iniciativa | *pendiente* |
| Subpaquetes `config/`, `client/`, `web/` | `orchestrator-rest`; `web/` en los tres workers | Iniciativa | *pendiente* |
| `spring-boot-starter-web` como única dependencia externa de los cuatro módulos | `rest/*/pom.xml:27-34` | Iniciativa | *pendiente* |
| Sin `spring-boot-starter-test` en esta etapa | ausente en los cinco POM | Iniciativa | *pendiente* |
| `.gitignore` para Maven, Java e IDE | `.gitignore` | Prompt 2.1.1 | *pendiente* |

## 2. Contrato de datos

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Los cinco DTO como records de Java | `domain/dto/*.java` | Prompt 2.1.1 | *pendiente* |
| Nombres de clase y de campo exactos de la Tabla D.2 | `domain/dto/*.java` | Anexo D §D.5.2 | *pendiente* |
| `ProductSummaryDTO` plano, nueve componentes, orden de la Tabla D.3 | `ProductSummaryDTO.java:19-29` | Anexo D §D.5.2 | *pendiente* |
| `productId` del resumen se toma de la solicitud, no de una respuesta | `ProductSummaryAssembler.java:42` | Anexo D, Tabla D.3 | *pendiente* |
| Interfaces de cliente con una sola operación y sin nada del transporte | `domain/client/*.java` | CLAUDE.md §4 + Prompt 2.1.1 | *pendiente* |
| Nombres `fetchCatalogInfo` / `fetchInventoryInfo` / `fetchPricingInfo` | `domain/client/*.java:17` | Iniciativa | *pendiente* |

## 3. Orquestación

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| `ScatterGatherOrchestrator` en `domain`, sin Spring ni HTTP | `ScatterGatherOrchestrator.java:39` | CLAUDE.md §4 + Prompt 2.1.2 | *pendiente* |
| Tres clientes y un `Executor` por constructor | `ScatterGatherOrchestrator.java:46-58` | Prompt 2.1.2 | *pendiente* |
| Fan-out con `CompletableFuture.supplyAsync` sobre el executor recibido | `ScatterGatherOrchestrator.java:79-84` | CLAUDE.md §6 + Prompt 2.1.2 | *pendiente* |
| Llamadas bloqueantes, no reactivas ni stubs asíncronos | `RestCatalogClient.java:32-38` y equivalentes | CLAUDE.md §6 | *pendiente* |
| Fan-in con `allOf(...).join()`, que espera a las tres aunque una falle | `ScatterGatherOrchestrator.java:115` | Iniciativa | *pendiente* |
| Nombre del método público: `aggregate` | `ScatterGatherOrchestrator.java:74` | Iniciativa | *pendiente* |
| Verificación de correspondencia del `productId` en las tres respuestas | `ScatterGatherOrchestrator.java:98-100, 151-157` | Anexo D §D.5.3 + CLAUDE.md §5 | *pendiente* |
| Rechazo de solicitud sin `productId` | `ScatterGatherOrchestrator.java:131-136` | Iniciativa | *pendiente* |
| Rechazo de respuesta nula de un worker, sin valor por defecto | `ScatterGatherOrchestrator.java:141-146` | Iniciativa | *pendiente* |
| Tipo de excepción único `OrchestrationException` para todos los modos de fallo | `OrchestrationException.java` | Iniciativa | *pendiente* |
| Traducción de la excepción de la capa de protocolo, conservando la causa | `ScatterGatherOrchestrator.java:116-121` | Iniciativa | *pendiente* |
| Sin reintentos, sin respuestas parciales, sin valores por defecto | todo `aggregate` | CLAUDE.md §2 + Prompt 2.1.2 | *pendiente* |
| `ProductSummaryAssembler` como clase de utilidad con método estático | `ProductSummaryAssembler.java:21-23` | Iniciativa | *pendiente* |
| `finalPrice` se copia, no se recalcula | `ProductSummaryAssembler.java:50` | Anexo D §D.5.2 + CLAUDE.md §5 | *pendiente* |
| ⚠ `Objects.requireNonNull` sobre los cuatro argumentos del constructor | `ScatterGatherOrchestrator.java:54-57` | Iniciativa | *pendiente* |
| ⚠ `serialVersionUID` explícito en la excepción | `OrchestrationException.java:18` | Iniciativa | *pendiente* |

## 4. Generación determinista

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Toda la generación en `domain/generator`, función pura del `productId` | `domain/generator/*.java` | CLAUDE.md §6 + Prompt 2.1.3 | *pendiente* |
| Punto único de extensión del tamaño: `PayloadSizePolicy` | `PayloadSizePolicy.java:31` | `decisiones-pendientes.md` entrada 3 + Prompt 2.1.3 | *pendiente* |
| Sin implementar ninguna estrategia de variación de tamaño | `PayloadSizePolicy.java` | `decisiones-pendientes.md` entrada 3 + Prompt 2.1.3 | *pendiente* |
| `TEXT_LENGTH = 32` | `PayloadSizePolicy.java:41` | Iniciativa | *pendiente* |
| Longitud constante e independiente de la magnitud del `productId` (trunca) | `PayloadSizePolicy.java:58-66` | Iniciativa | *pendiente* |
| Datos generados solo en ASCII, sin acentos | `PayloadSizePolicy.java:44` y generadores | Iniciativa | *pendiente* |
| `category` y `warehouse` como códigos de ancho fijo, no nombres libres | `PayloadSizePolicy.java:82-96` | Iniciativa | *pendiente* |
| ⚠ 20 categorías y 10 almacenes | `CatalogInfoGenerator.java:21`, `InventoryInfoGenerator.java:17` | Iniciativa | *pendiente* |
| ⚠ Ancho del código derivado de `count - 1`: `Categoria-NN` (12) y `Almacen-N` (9) | `PayloadSizePolicy.java:83` | Iniciativa | *pendiente* |
| `availableQuantity` en `[100, 999]`, siempre tres dígitos | `InventoryInfoGenerator.java:27-28` | Iniciativa | *pendiente* |
| `basePrice` entero en `[10.0, 999.0]` | `PricingInfoGenerator.java:19-20` | Iniciativa | *pendiente* |
| Descuentos `{0.00, 0.25, 0.50}`, fracciones binarias exactas | `PricingInfoGenerator.java:34` | Iniciativa | *pendiente* |
| `finalPrice = basePrice × (1 − discount)` calculado en pricing | `PricingInfoGenerator.java:43` | Anexo D §D.5.2 + Prompt 2.1.3 | *pendiente* |
| Generadores como clases de utilidad estáticas, sin beans | `domain/generator/*.java` | Iniciativa | *pendiente* |
| `Math.floorMod` para que un `productId` negativo siga siendo determinista | los tres generadores | Iniciativa | *pendiente* |

## 5. Capa REST del orquestador

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Interfaz externa HTTP/REST | `ProductSummaryController.java:22-23` | Anexo D §D.3.4 + CLAUDE.md §3 | *pendiente* |
| Ruta externa `POST /api/products/summary` | `ProductSummaryController.java:23, 49` | Prompt 2.1.2 | *pendiente* |
| Rutas de worker `/api/<servicio>/info` | `RestCatalogClient.java:22` y equivalentes | Iniciativa | *pendiente* |
| 502 sin cuerpo ante cualquier fallo de orquestación | `ProductSummaryController.java:55-57` | Prompt 2.1.2 | *pendiente* |
| `try`/`catch` en el controlador en vez de `@ExceptionHandler` | `ProductSummaryController.java:53-57` | Iniciativa | *pendiente* |
| Executor de hilos virtuales para el fan-out | `OrchestratorConfiguration.java:50-52` | CLAUDE.md §6 + Prompt 2.1.2 | *pendiente* |
| Un solo executor compartido entre fan-out y cliente HTTP | `OrchestratorConfiguration.java:129` | Iniciativa | *pendiente* |
| `RestClient` construido a mano, sin autoconfiguración | `OrchestratorConfiguration.java:125-140` | Iniciativa | *pendiente* |
| Un `HttpClient` independiente por worker | `OrchestratorConfiguration.java:126-131` | Iniciativa | *pendiente* |
| HTTP/1.1 fijado explícitamente en el cliente | `OrchestratorConfiguration.java:127` | Iniciativa | *pendiente* |
| Timeout de 10 s, de conexión y de lectura, declarado en configuración | `application.yml:27`; aplicado en `OrchestratorConfiguration.java:128, 133` | Prompt 2.1.2 fija el valor; llevarlo al yml es Iniciativa | *pendiente* |
| Compresión del cliente desactivada explícitamente | `OrchestratorConfiguration.java:134` | CLAUDE.md §2 (detectado que venía activada) | *pendiente* |
| El orquestador se declara como bean desde la configuración | `OrchestratorConfiguration.java:78-85` | Iniciativa | *pendiente* |
| ⚠ `@Configuration(proxyBeanMethods = false)` | `OrchestratorConfiguration.java:34` | Iniciativa | *pendiente* |
| ⚠ Cabecera `Accept: application/json` en las llamadas a workers | `RestCatalogClient.java:35` y equivalentes | Iniciativa | *pendiente* |
| ⚠ `consumes` y `produces` explícitos en todos los mapeos | `ProductSummaryController.java:50-51`, `CatalogController.java:30-31` | Iniciativa | *pendiente* |
| ⚠ El cuerpo sale con `Transfer-Encoding: chunked` (comportamiento heredado, no modificado) | `OrchestratorConfiguration.java:132` | Iniciativa (decisión de no intervenir) | *pendiente* |

## 6. Workers REST

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Controladores como cascarón delgado que delega en el generador | `<X>Controller.java:32-34` | CLAUDE.md §4 + Prompt 2.1.3 | *pendiente* |
| Los tres controladores con forma idéntica | los tres `web/<X>Controller.java` | Prompt 2.1.3 | *pendiente* |
| Devolver el DTO directamente, sin `ResponseEntity` | `<X>Controller.java:32` | Iniciativa | *pendiente* |
| Sin validación de `productId` nulo en los workers | ausente en los tres controladores | Iniciativa | *pendiente* |
| Sin logging en la ruta de la solicitud | los cuatro servicios | CLAUDE.md §2 + Prompt 2.1.3 | *pendiente* |

## 7. Configuración de los servicios

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Puertos 8080 / 8081 / 8082 / 8083 | `rest/*/application.yml` | CLAUDE.md §6 | *pendiente* |
| `spring.threads.virtual.enabled: true` en los cuatro | `rest/*/application.yml:9-13` | Prompt 2.1.2 | *pendiente* |
| `server.compression.enabled: false` en los tres workers | `rest/{catalog,inventory,pricing}-rest/.../application.yml:19-20` | Prompt 2.1.3 | *pendiente* |
| Extender esa misma línea al orquestador | `orchestrator-rest/.../application.yml:19-20` | Iniciativa | *pendiente* |
| URL de worker en configuración, no en código | `orchestrator-rest/.../application.yml:32-37` | Prompt 2.1.2 | *pendiente* |
| Forma anidada `scattergather.<servicio>.url`, por la variable de entorno resultante | `OrchestratorProperties.java:26-36` | Iniciativa | *pendiente* |
| ⚠ `spring.application.name` por servicio | `rest/*/application.yml:7-8` | Iniciativa | *pendiente* |

## 8. Despliegue

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Sin límites de CPU ni de memoria, sin flags de JVM | `docker-compose.rest.yml`, `Dockerfile:41` | `decisiones-pendientes.md` entrada 5 + Prompt 2.1.4 | *pendiente* |
| Sin healthchecks de actuator y sin dependencias nuevas | `docker-compose.rest.yml` | Prompt 2.1.4 | *pendiente* |
| Nombres de servicio del Anexo D | `docker-compose.rest.yml:25, 32, 39, 46` | Anexo D, Tabla D.1 + Prompt 2.1.4 | *pendiente* |
| URL de worker inyectadas por variable de entorno, resueltas por nombre de servicio | `docker-compose.rest.yml:56-58` | Prompt 2.1.4 | *pendiente* |
| Un Dockerfile por servicio, misma imagen base y misma estructura | `rest/*/Dockerfile` | Prompt 2.1.4 + CLAUDE.md §6 | *pendiente* |
| Imagen de ejecución `eclipse-temurin:21.0.12_8-jre` | `Dockerfile:32` | Iniciativa | *pendiente* |
| Base glibc en lugar de Alpine/musl | `Dockerfile:32` | Iniciativa | *pendiente* |
| Etiquetas fijadas a versión exacta, no flotantes | `Dockerfile:13, 32` | Iniciativa | *pendiente* |
| Construcción multietapa desde el código fuente | `Dockerfile:13-29` | Consecuencia del Prompt 2.1.4 punto 5 | *pendiente* |
| Imagen de construcción `maven:3.9.16-eclipse-temurin-21` | `Dockerfile:13` | Iniciativa | *pendiente* |
| `mvn -pl <módulo> -am` para construir solo el módulo y `domain` | `Dockerfile:26` | Iniciativa | *pendiente* |
| Caché de BuildKit para el repositorio Maven, con `sharing=locked` | `Dockerfile:25` | Iniciativa | *pendiente* |
| ⚠ `-DskipTests` en la etapa de construcción de la imagen | `Dockerfile:26` | Iniciativa | *pendiente* |
| Dockerfiles junto a cada módulo, con contexto en la raíz | `rest/*/Dockerfile`, `docker-compose.rest.yml:27-28` | Iniciativa | *pendiente* |
| Nombre de proyecto explícito `scattergather-rest` | `docker-compose.rest.yml:19` | Iniciativa | *pendiente* |
| Publicar también los tres puertos de worker, no solo el 8080 | `docker-compose.rest.yml:29-30, 36-37, 43-44` | Iniciativa | *pendiente* |
| `depends_on` para ordenar el arranque, sin espera de disponibilidad | `docker-compose.rest.yml:59-63` | Iniciativa | *pendiente* |
| Sin política de `restart` | ausente en `docker-compose.rest.yml` | Iniciativa | *pendiente* |
| Sin usuario no-root ni otros endurecimientos | `Dockerfile` | Iniciativa | *pendiente* |
| `EXPOSE` como documentación del puerto | `Dockerfile:37` | Iniciativa | *pendiente* |
| `.dockerignore` excluye `target/` y `.git/` | `.dockerignore:8-12` | Prompt 2.1.4 | *pendiente* |
| ⚠ Excluye además `docs/`, `*.md`, `deploy/` y ficheros de IDE | `.dockerignore:15-27` | Iniciativa | *pendiente* |

---

## Relación con las decisiones pendientes

Estado de las trece entradas de `decisiones-pendientes.md` tras cerrar WP 2.1, y qué filas
de este documento toca cada una.

| Entrada | Estado tras WP 2.1 | Filas relacionadas |
|---|---|---|
| 1. Actualización de D.6.2 | Sin cambios. No depende de la implementación. | — |
| 2. Asimetría Tomcat / Netty | Sin cambios. La versión gRPC no existe todavía. | — |
| 3. Variación del tamaño de payload | Punto de extensión preparado, ninguna estrategia implementada. La restricción detectada en 2.1.3 quedó incorporada a la entrada. | §4, todas |
| 4. Conversión Protobuf ↔ DTO | Sin cambios. Corresponde a WP 2.3. | — |
| 5. Límites de recursos, imagen base y flags de JVM | Parcialmente acotada: la imagen base queda fijada en WP 2.1; los límites y los flags siguen abiertos para WP 4.1. | §8, filas 1, 6, 7, 8 |
| 6. Compatibilidad Mockito / JUnit | Sin cambios. No se añadió `spring-boot-starter-test`. | §1, fila 15 |
| 7. Versión de HTTP en la versión REST | Decidida en 2.1.2 e incorporada a la entrada; pendiente de redactar en R2. | §5, fila «HTTP/1.1 fijado explícitamente» |
| 8. Codificación por fragmentos del cuerpo | Registrada en 2.1.2, sin modificar el código. | §5, fila marcada ⚠ sobre `Transfer-Encoding: chunked` |
| 9. Tope de conexiones del cliente HTTP | Abierta. Depende de cómo dimensione el `HttpClient` sus conexiones por destino, con un cliente independiente por worker. | §5, filas «Un `HttpClient` independiente por worker» y «HTTP/1.1 fijado explícitamente» |
| 10. Calentamiento previo a la medición | Abierta. Observado en 2.1.2; no hay ninguna decisión de implementación asociada. | — |
| 11. Composición de los datos experimentales | Los valores quedaron fijados en 2.1.3 y la entrada los recoge para justificarlos en conjunto. | §4, filas de `TEXT_LENGTH`, códigos, cantidad, precio base y descuentos |
| 12. Expectativa con payloads pequeños | Anotación de análisis derivada de los tamaños medidos en 2.1.3. | §4, todas (determinan el tamaño) |
| 13. Ubicación del generador de carga | Abierta. El Compose actual no incluye k6. | §8, filas de puertos publicados |
