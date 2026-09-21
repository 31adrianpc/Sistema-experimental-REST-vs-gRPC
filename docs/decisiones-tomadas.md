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

Las referencias de línea apuntan al estado actual del código, no al del cierre de cada
paquete: se actualizan cuando una edición posterior las desplaza.

---

# WP 2.1 — Versión REST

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
| `dependencyManagement` para el artefacto `domain`, versión única | `pom.xml:81-89` | Iniciativa | *pendiente* |
| Sin POM agregador intermedio en `rest/`; los módulos se listan por ruta | `pom.xml:48-52` | Iniciativa | *pendiente* |
| `domain` sin ninguna dependencia declarada | `domain/pom.xml`: ninguna dependencia de compilación; las de prueba se añadieron en WP 2.2 (§9) | CLAUDE.md §4 | *pendiente* |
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
| Executor de hilos virtuales para el fan-out | `OrchestratorConfiguration.java:54-56` | CLAUDE.md §6 + Prompt 2.1.2 | *pendiente* |
| Un solo executor compartido entre fan-out y cliente HTTP | `OrchestratorConfiguration.java:133` | Iniciativa | *pendiente* |
| `RestClient` construido a mano, sin autoconfiguración | `OrchestratorConfiguration.java:129-144` | Iniciativa | *pendiente* |
| Un `HttpClient` independiente por worker | `OrchestratorConfiguration.java:130-134` | Iniciativa | *pendiente* |
| HTTP/1.1 fijado explícitamente en el cliente | `OrchestratorConfiguration.java:131` | Iniciativa | *pendiente* |
| Timeout de 10 s, de conexión y de lectura, declarado en configuración | `application.yml:27`; aplicado en `OrchestratorConfiguration.java:132, 137` | Prompt 2.1.2 fija el valor; llevarlo al yml es Iniciativa | *pendiente* |
| Compresión del cliente desactivada explícitamente | `OrchestratorConfiguration.java:138` | CLAUDE.md §2 (detectado que venía activada) | *pendiente* |
| El orquestador se declara como bean desde la configuración | `OrchestratorConfiguration.java:82-89` | Iniciativa | *pendiente* |
| ⚠ `@Configuration(proxyBeanMethods = false)` | `OrchestratorConfiguration.java:38` | Iniciativa | *pendiente* |
| ⚠ Cabecera `Accept: application/json` en las llamadas a workers | `RestCatalogClient.java:35` y equivalentes | Iniciativa | *pendiente* |
| ⚠ `consumes` y `produces` explícitos en todos los mapeos | `ProductSummaryController.java:50-51`, `CatalogController.java:30-31` | Iniciativa | *pendiente* |
| ⚠ El cuerpo sale con `Transfer-Encoding: chunked` (comportamiento heredado, no modificado) | `OrchestratorConfiguration.java:136` | Iniciativa (decisión de no intervenir) | *pendiente* |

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

## Relación con las decisiones pendientes, tras WP 2.1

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

---

# WP 2.2 — Verificación funcional de la versión REST

Rutas abreviadas: las pruebas de `domain` están en
`domain/src/test/java/pe/edu/pucp/scattergather/domain/`, y las de extremo a extremo en
`e2e/src/test/java/pe/edu/pucp/scattergather/e2e/`.

## 9. Pruebas unitarias del módulo `domain` (tarea 2.2.1)

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| JUnit y Mockito declarados sueltos en scope test, sin `spring-boot-starter-test`, para no traer Spring a `domain` | `domain/pom.xml:24-45` | Prompt 2.2.1 | Ver entrada 6 |
| Versiones de JUnit (6.0.3) y Mockito (5.23.0) gestionadas por el BOM del padre, sin declarar versión | `domain/pom.xml:24-45` | Prompt 2.2.1 | Ver entrada 6 |
| ⚠ `@ExtendWith(MockitoExtension.class)` en lugar de crear los mocks directamente con `Mockito.mock()` | `ScatterGatherOrchestratorTest.java:41` | Iniciativa | *pendiente* |
| Executor de mismo hilo (`Runnable::run`) en las pruebas del orquestador | `ScatterGatherOrchestratorTest.java:58` | Iniciativa | *pendiente* |
| `times(1)` escrito de forma explícita, como aserción de que no hay reintentos | `ScatterGatherOrchestratorTest.java:95-97` | Prompt 2.2.1 + CLAUDE.md §2 | *pendiente* |
| `verifyNoMoreInteractions` además de `times(1)`: tampoco puede haber llamadas a otros métodos | `ScatterGatherOrchestratorTest.java:98` | Iniciativa | *pendiente* |
| Aserción de no-reintentos centralizada en un método documentado, compartido por las cuatro pruebas que invocan a los clientes | `ScatterGatherOrchestratorTest.java:94-99` | Iniciativa | *pendiente* |
| Cuarto caso de fallo, no pedido: solicitud sin `productId`, que falla sin emitir ninguna llamada | `ScatterGatherOrchestratorTest.java:203-209` | Iniciativa | *pendiente* |
| Pruebas del orquestador agrupadas con `@Nested` en camino feliz y casos de fallo | `ScatterGatherOrchestratorTest.java:101, 154` | Iniciativa | *pendiente* |
| Prueba deliberadamente frágil que fija la longitud de texto en 32 caracteres | `CatalogInfoGeneratorTest.java:62` | Iniciativa | Ver entrada 11 |
| Prueba de exactitud de `finalPrice`: valor binario exacto con escala ≤ 2 | `PricingInfoGeneratorTest.java:54-67` | Iniciativa | Ver entrada 11 |
| Identificadores y criterio de ASCII compartidos por las tres clases de prueba de generadores | `GeneratorTestSupport.java:22-25, 36` | Iniciativa | *pendiente* |
| Identificadores extremos (`Long.MIN_VALUE`, `Long.MAX_VALUE`) y negativos en las pruebas de generadores | `GeneratorTestSupport.java:22-25` | Iniciativa | *pendiente* |
| ASCII imprimible (0x20–0x7E), más estricto que «≤ 0x7F»: excluye también los caracteres de control | `GeneratorTestSupport.java:36` | Iniciativa | *pendiente* |
| Sin AssertJ: solo aserciones de JUnit | todas las pruebas de `domain` | Iniciativa, derivada del Prompt 2.2.1 («JUnit y Mockito») | *pendiente* |
| Aviso de autoadjunción del agente de Mockito dejado sin corregir | sin cambio en `domain/pom.xml` | Iniciativa (decisión de no intervenir) | Ver entrada 6 |

## 10. Pruebas de extremo a extremo y conjunto de referencia (tarea 2.2.2)

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
| Módulo nuevo `e2e`, fuera del árbol de módulos de `CLAUDE.md` | `e2e/` | Iniciativa; el Prompt 2.2.2 exige una ubicación neutral respecto al protocolo | *pendiente* |
| `e2e` activado por el perfil `-Pe2e`, fuera del reactor por defecto | `pom.xml:67-74` | Iniciativa | *pendiente* |
| Pruebas nombradas `*IT` y ejecutadas por failsafe en la fase `verify`, fuera del alcance de surefire | `e2e/pom.xml:59` | Iniciativa | *pendiente* |
| Sin Testcontainers: las pruebas asumen el sistema desplegado y fallan con instrucciones para levantarlo | `DeployedSystem.java:65` | Prompt 2.2.2 | *pendiente* |
| Control de los contenedores mediante `ProcessBuilder` sobre `docker compose` | `DockerCompose.java:61` | Iniciativa; el Prompt 2.2.2 exige detener y congelar contenedores | *pendiente* |
| Cliente HTTP de la JDK, sin dependencia adicional | `DeployedSystem.java:45-48` | Iniciativa | *pendiente* |
| Jackson en scope test para deserializar las respuestas | `e2e/pom.xml:45` | Iniciativa | *pendiente* |
| `e2e` depende de `domain` en scope test, para deserializar al record `ProductSummaryDTO` | `e2e/pom.xml:35` | Iniciativa | *pendiente* |
| URL base y archivo de Compose configurables por propiedad del sistema, para reutilizar la suite con la versión gRPC | `DeployedSystem.java:34`, `DockerCompose.java:23` | Iniciativa; el Prompt 2.2.2 exige que la suite sirva sin cambios para gRPC | *pendiente* |
| ⚠ Timeout del cliente de pruebas de 40 s, por encima de los 10 s del orquestador | `DeployedSystem.java:43` | Iniciativa | *pendiente* |
| ⚠ Cliente de pruebas fijado en HTTP/1.1 | `DeployedSystem.java:46` | Iniciativa | *pendiente* |
| ⚠ Espera de disponibilidad por sondeo cada 500 ms tras restaurar un servicio | `DeployedSystem.java:97-109` | Iniciativa | *pendiente* |
| Restauración del despliegue en `@AfterEach`, también cuando la prueba falla a mitad | `DegradedSystemIT.java:35`, `FanOutParallelismIT.java:69` | Iniciativa | *pendiente* |
| ⚠ `catalog-service` como worker degradado en los casos 3 y 4 | `DegradedSystemIT.java:25` | Iniciativa | *pendiente* |
| ⚠ Cotas del caso de timeout: entre 8 y 25 s | `DegradedSystemIT.java:67, 70` | Iniciativa | *pendiente* |
| Paralelismo demostrado congelando los tres workers —una espera frente a tres— en lugar de medir sobre el camino feliz | `FanOutParallelismIT.java:78` | Iniciativa; sustituye al método del Prompt 2.2.2, que no distinguía paralelo de secuencial | *pendiente* |
| ⚠ Umbrales de la prueba de paralelismo: cota superior 18 s, inferior 8 s | `FanOutParallelismIT.java:56-57` | Iniciativa | *pendiente* |
| Valor del timeout escrito como constante en la prueba de paralelismo | `FanOutParallelismIT.java:54` | Iniciativa | Ver entrada 26 |
| Medición del camino feliz conservada en la suite —mediana de 50 repeticiones—, sin aserción de paralelismo y con una cota de humo de 100 ms | `FanOutParallelismIT.java:137` | Iniciativa | Ver entrada 12 |
| ⚠ Calentamiento de 20 solicitudes antes de medir | `FanOutParallelismIT.java:61` | Iniciativa | *pendiente* |
| Diez identificadores del conjunto de referencia: de 1 a 19 dígitos, los tres descuentos y la rama de truncamiento | `ReferenceSet.java:42-53` | Prompt 2.2.2 fija diez y el rango de magnitudes; la cobertura de descuentos y del truncamiento es Iniciativa | *pendiente* |
| `Long.MAX_VALUE` conservado en el conjunto pese a no ser exacto en JavaScript | `ReferenceSet.java:52` | Iniciativa | Ver entrada 24 |
| Archivo de referencia en `e2e/src/test/resources/reference/` | `ReferenceSet.java:12` | Prompt 2.2.2 exige ubicación neutral; la ruta concreta es Iniciativa | *pendiente* |
| ⚠ Archivo de referencia sin marca de tiempo, para que regenerarlo sobre un sistema sin cambios no produzca diferencias | `ReferenceResponsesGeneratorIT.java:31` | Iniciativa | *pendiente* |
| Regeneración desactivada salvo `-De2e.regenerate=true`, y nunca desde la versión gRPC | `ReferenceResponsesGeneratorIT.java:46` | Iniciativa | *pendiente* |
| Comparación del conjunto de referencia campo por campo, no textual del JSON | `ReferenceResponsesIT.java:57` | Iniciativa | *pendiente* |
| Tasa de error calculada sobre las solicitudes con expectativa declarada, no sobre todas las emitidas | `RequestLedger.java:27` | Iniciativa | Ver entrada 25 |
| ⚠ Registro de solicitudes volcado al terminar la JVM, en modo anexado | `RequestLedger.java:33, 67` | Iniciativa | *pendiente* |
| Reporte de pruebas funcionales generado desde una ejecución real | `docs/reporte-pruebas-funcionales-rest.md` | Prompt 2.2.2 | *pendiente* |
| Regla de proceso: imágenes sin pruebas y suite completa después, contra el despliegue | `docs/proceso-de-verificacion.md` | Prompt 2.2.2 | *pendiente* |

---

# WP 2.3 — Versión gRPC

## 11. Implementación de la versión gRPC

Sin decisiones registradas todavía.

| Decisión | Dónde | Origen | Justificación |
|---|---|---|---|
