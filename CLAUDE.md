# CLAUDE.md — Sistema experimental REST vs gRPC

## 1. Qué es este repositorio

Este repositorio contiene el sistema experimental de un proyecto de fin de carrera
(PUCP, Ingeniería Informática) que compara empíricamente los protocolos REST y gRPC
en la orquestación de microservicios bajo el patrón **scatter-gather**, usando Spring Boot.

El sistema se implementa en **dos versiones funcionalmente equivalentes**: una que usa
REST para la comunicación interna entre el orquestador y los workers, y otra que usa gRPC.
Ambas versiones se someten después a los mismos escenarios de carga y se miden cuatro
métricas: tiempo de respuesta, throughput, uso de CPU y uso de memoria.

**Esto no es un producto. Es un instrumento de medición.** Las decisiones que en un
sistema de producción serían buenas prácticas aquí pueden invalidar el experimento.

---

## 2. Regla de oro

> **El protocolo de comunicación interna es la ÚNICA variable que puede diferir
> entre la versión REST y la versión gRPC.**

Toda decisión de implementación debe evaluarse contra esta regla. Si un cambio hace
que las dos versiones difieran en algo que no sea el transporte y la serialización,
el cambio está mal, por más que mejore el código.

### Prohibiciones explícitas

Nunca introducir, en ninguna de las dos versiones, sin autorización expresa:

- **Reintentos automáticos** ante fallos de red o de servicio. Enmascaran la tasa de
  error, que es un criterio de validez de las corridas.
- **Cachés** de cualquier tipo (respuestas, objetos, resultados de cómputo). Rompen el
  determinismo del costo por solicitud.
- **Capa de persistencia** o cualquier operación de E/S a disco en la ruta de la solicitud.
- **Circuit breakers, rate limiters, backpressure** o cualquier mecanismo de resiliencia.
- **Logging dentro de la ruta caliente** (por solicitud). El logging de arranque está bien.
- **Compresión** habilitada en una versión y no en la otra.
- **Lógica de negocio dentro de los módulos de protocolo.** Toda la lógica vive en `domain`.
- **Configuraciones asimétricas**: tamaños de pool, timeouts, límites de memoria,
  flags de JVM o imágenes base distintas entre versiones.

Si algo de lo anterior parece necesario para que el sistema funcione, **detente y
pregunta antes de implementarlo**. Es señal de que hay una decisión de diseño pendiente.

---

## 3. Arquitectura del sistema

Cuatro microservicios, todos sin estado y sin persistencia:

| Servicio | Rol | Responsabilidad |
|---|---|---|
| `orchestrator-service` | Orquestador | Recibe la solicitud, emite tres peticiones concurrentes a los workers, espera las tres respuestas, verifica correspondencia y agrega el resultado. |
| `catalog-service` | Worker | Retorna nombre, descripción y categoría del producto. |
| `inventory-service` | Worker | Retorna cantidad disponible y almacén. |
| `pricing-service` | Worker | Retorna precio base, descuento y precio final. |

Flujo scatter-gather: el generador de carga (k6) envía un `ProductRequestDTO` al
orquestador; el orquestador emite las tres peticiones **en paralelo**, no en secuencia;
espera a las tres; verifica que el `productId` de cada respuesta coincida con el de la
solicitud original; construye el `ProductSummaryDTO` copiando campos, sin recalcular nada;
lo retorna.

**La interfaz externa (k6 → orquestador) es HTTP/REST en ambas versiones.** Solo la
comunicación interna (orquestador → workers) cambia de protocolo. Esto está fijado en el
documento de diseño aprobado y no debe alterarse.

Ningún worker tiene base de datos. Cada uno **genera su respuesta de forma determinista a
partir del `productId` recibido**: el mismo `productId` siempre produce exactamente la
misma respuesta, en cualquier ejecución y en cualquiera de las dos versiones.

---

## 4. Estructura de módulos

Proyecto Maven multimódulo. Group id: `pe.edu.pucp.scattergather`.

```
tesis-rest-vs-grpc/
├── pom.xml                  POM padre: gestión de versiones y agregación de módulos
├── CLAUDE.md
├── docs/                    Anexo D (diseño aprobado), decisiones pendientes, diagramas
├── domain/                  Lógica compartida. NO depende de Spring Web ni de gRPC.
├── orchestrator-metrics/    Medidas del fan-out con Micrometer. Solo lo usan los orquestadores.
├── rest/
│   ├── orchestrator-rest/
│   ├── catalog-rest/
│   ├── inventory-rest/
│   └── pricing-rest/
├── grpc/
│   ├── proto/
│   ├── orchestrator-grpc/
│   ├── catalog-grpc/
│   ├── inventory-grpc/
│   └── pricing-grpc/
├── e2e/                     Suite de extremo a extremo, común a las dos versiones
├── measurement/             Observadores de la medición —lector de cgroups, exportador de
│                            Prometheus, k6, validador de captura— y el registro de ejecución
│                            de las corridas. No forma parte del sistema medido.
├── dataset/                 Dataset final de cada serie de medición, con su diccionario de
│                            columnas. Lo produce measurement/; no forma parte del sistema medido.
├── analysis/                Análisis estadístico de cada serie (WP 6.3; anexo H, H.6), en R base y
│                            MASS, con sus pruebas. Lee dataset/; no forma parte del sistema medido.
├── results/                 Resultados versionados del análisis de cada serie: tablas CSV y
│                            figuras PNG. Los produce analysis/.
└── deploy/
    ├── docker-compose.rest.yml
    └── docker-compose.grpc.yml
```

### Contenido de `domain`

Este módulo es el núcleo del argumento metodológico: contiene todo lo que debe ser
idéntico entre versiones. Cada imagen compila `domain` por su cuenta, y el contenido
resultante es idéntico en todas: las mismas clases, byte a byte, en las ocho imágenes de las
dos versiones. La evidencia, con el comando que la reproduce, está en
`docs/verificacion-v2.1.md`.

```
domain/src/main/java/pe/edu/pucp/scattergather/domain/
├── dto/            Los cinco DTOs (ver sección 5)
├── client/         CatalogClient, InventoryClient, PricingClient — INTERFACES
├── generator/      Generación determinista de respuestas por worker
└── orchestration/  ScatterGatherOrchestrator, ProductSummaryAssembler, ScatterGatherRecorder
```

Las tres interfaces de `client` declaran una sola operación cada una: reciben un
`ProductRequestDTO` y devuelven el DTO del worker correspondiente. **No declaran nada
sobre cómo se hace la llamada.**

`ScatterGatherOrchestrator` contiene el algoritmo completo de fan-out y fan-in, y depende
únicamente de esas tres interfaces, de `ScatterGatherRecorder`, a la que entrega las medidas del
punto de medición interno, y de una función que reconoce un vencimiento de plazo, que provee
cada orquestador. No sabe si por debajo hay HTTP o gRPC. Esta clase **no se duplica ni se
reimplementa** en los módulos de protocolo.

Los módulos bajo `rest/` y `grpc/` son cascarones delgados:
- `orchestrator-rest` provee implementaciones de las tres interfaces usando `RestClient`.
- `orchestrator-grpc` provee implementaciones de las tres interfaces usando stubs gRPC.
- Los seis módulos de worker exponen los generadores de `domain` por su protocolo.

Cada versión se compila **solo contra sus propias dependencias de comunicación**. El
módulo `rest/` no debe tener gRPC en su classpath ni viceversa. El motivo no es el costo de
cargar clases del otro protocolo, que sería pequeño porque la carga es perezosa: la
autoconfiguración de Spring Boot es condicional a lo que hay en el classpath. Un jar de
gRPC presente en la versión REST podría hacer que el framework levantara un servidor gRPC
que nadie pidió, con su propia biblioteca de red y sus hilos, corriendo dentro del proceso
medido. No es ruido en la medición de memoria: es un subsistema entero contaminando las
cuatro métricas.

---

## 5. Contrato de datos

Los nombres de clases y campos provienen de la Tabla D.2 del documento de diseño aprobado
y **deben reproducirse exactamente**. No renombrar, no agregar campos, no reordenar,
no "mejorar" los tipos.

**ProductRequestDTO** — enviado por k6 al orquestador y reenviado sin cambios a los tres workers.

| Campo | Tipo |
|---|---|
| `productId` | `Long` |

**CatalogInfoDTO**

| Campo | Tipo |
|---|---|
| `productId` | `Long` |
| `name` | `String` |
| `description` | `String` |
| `category` | `String` |

**InventoryInfoDTO**

| Campo | Tipo |
|---|---|
| `productId` | `Long` |
| `availableQuantity` | `Integer` |
| `warehouse` | `String` |

**PricingInfoDTO**

| Campo | Tipo |
|---|---|
| `productId` | `Long` |
| `basePrice` | `Double` |
| `discount` | `Double` (decimal: 0.10 = 10%) |
| `finalPrice` | `Double` |

`finalPrice = basePrice × (1 − discount)`, calculado por `pricing-service`.
El orquestador **no lo recalcula**.

**ProductSummaryDTO** — estructura plana, sin anidamiento. Copia directa de campos.

| Campo | Tipo | Origen |
|---|---|---|
| `productId` | `Long` | Solicitud entrante |
| `name` | `String` | CatalogInfoDTO |
| `description` | `String` | CatalogInfoDTO |
| `category` | `String` | CatalogInfoDTO |
| `availableQuantity` | `Integer` | InventoryInfoDTO |
| `warehouse` | `String` | InventoryInfoDTO |
| `basePrice` | `Double` | PricingInfoDTO |
| `discount` | `Double` | PricingInfoDTO |
| `finalPrice` | `Double` | PricingInfoDTO |

El `productId` aparece en los tres DTOs de worker para que el orquestador verifique la
correspondencia entre cada respuesta y la solicitud que la originó. Esa verificación es
obligatoria.

**La planitud del DTO es una decisión de control experimental, no un descuido.** Anidar
objetos o introducir campos `repeated` favorecería estructuralmente a Protobuf frente a
JSON e introduciría una variable fuera de control. No proponer anidamiento ni listas.

---

## 6. Reglas de implementación

### Concurrencia

El fan-out se implementa con `CompletableFuture` sobre un executor de **hilos virtuales**
(Java 21), usando **llamadas bloqueantes** en ambas versiones: `RestClient` en la versión
REST y *blocking stub* en la versión gRPC.

Razones, que no deben revertirse sin consultar:
- Los hilos virtuales evitan el techo artificial de un pool fijo, que con tres llamadas
  por solicitud se saturaría en los niveles altos de concurrencia y se convertiría él
  mismo en el cuello de botella medido.
- Usar el mismo modelo bloqueante en ambas versiones hace que la estructura del fan-out
  sea trivialmente idéntica; solo cambia la línea que ejecuta la llamada.

**No usar `WebClient` ni programación reactiva.** **No usar stubs asíncronos de gRPC.**
**No usar pools de hilos de plataforma de tamaño fijo.**

Las dos bibliotecas cliente —el `HttpClient` de la versión REST y el canal de la versión gRPC—
reciben el executor de hilos virtuales del fan-out. No dejarlas en su executor por defecto: la
variante que lo hacía se ensayó en la sesión `v531`, triplicó la demanda de CPU del orquestador
REST con 50 usuarios y se revirtió (entrada 14 de `docs/decisiones-pendientes.md`).

### Generación determinista

Toda la generación de respuestas pasa por `domain/generator`. Debe ser una función pura
del `productId`: sin aleatoriedad, sin reloj, sin estado entre invocaciones.

**El tamaño de la respuesta se decide en un único punto, `PayloadSizePolicy`,** y ningún cambio de
tamaño toca una capa de protocolo. El mecanismo está implementado (tarea 5.2.2; entrada 3 de
`docs/decisiones-pendientes.md`):
- tres niveles, `pequeno`, `mediano` y `grande`, que añaden Δ = 0, 10 000 y 100 000 caracteres
  ASCII al final de `description` y `warehouse`;
- la tabla de niveles y el texto de relleno viven solo en `PayloadSizePolicy`;
- con `pequeno`, las respuestas son las de R2, byte a byte.

El nivel llega a los workers por la variable de entorno `SCATTERGATHER_PAYLOAD`, **sin valor por
defecto**: sin ella, o con un valor que no sea un nivel, catalog e inventory no arrancan. Los
generadores de catálogo e inventario reciben la política en su constructor y siguen siendo
funciones puras del `productId` para un nivel dado.

### Manejo de errores

Sin reintentos. Si un worker falla o excede el timeout, la solicitud falla y el
orquestador retorna un error. Los timeouts deben ser **idénticos en ambas versiones** y
estar declarados explícitamente en configuración, nunca por defecto implícito.

### Configuración y despliegue

- Java 21, Spring Boot 4.1.x, Maven.
- Soporte gRPC: el que provee Spring Boot 4.1 de forma nativa (no `net.devh`, no LogNet).
- Todos los servicios corren en contenedores Docker con **la misma imagen base y los
  mismos flags de JVM**.
- `docker-compose` con límites explícitos de CPU y memoria por contenedor, **iguales
  entre las dos versiones**.
  Sus valores, junto con los flags de la JVM, están en `deploy/compose.common.yml`, y los
  dos despliegues los heredan de ahí con `extends`.
- Los parámetros de conexión de Tomcat (`server.tomcat.max-keep-alive-requests`,
  `max-connections` y `accept-count`) están declarados en el `application.yml` de los cinco
  servicios con Tomcat —los dos orquestadores y los tres workers REST— y deben ser iguales en
  todos. La entrada 9 de `docs/decisiones-pendientes.md` explica por qué.
- Puertos (decisión de implementación, no está en el documento de diseño):
  orchestrator 8080, catalog 8081, inventory 8082, pricing 8083.
- Las corridas de medición se ejecutan solo con el registro de ejecución
  (`measurement/session.py`, que llama a `measurement/harness.py` por cada corrida), nunca a
  mano: es el que aplica la configuración del equipo, comprueba la procedencia y decide la
  validez. Las imágenes se construyen con `measurement/build_images.py`, que les pone la
  etiqueta de la revisión; tras cualquier commit hay que reconstruirlas, o el registro se niega
  a correr. La entrada 36 de `docs/decisiones-pendientes.md` describe la secuencia.

---

## 7. Convenciones

- **Código en inglés**: paquetes, clases, métodos, variables, nombres de archivo y de
  directorio.
- **Comentarios y documentación en español.**
- **Mensajes de commit en español**, con el identificador de la tarea del cronograma
  cuando el commit cierre una tarea. Ejemplo: `2.1.2 Implementa fan-out concurrente en el orquestador REST`.
- Sin dependencias adicionales que no hayan sido acordadas. Si una tarea parece requerir
  una librería nueva, preguntar primero.

### Disciplina de commits

1. El commit es el último paso de una tarea y se hace después de que el autor apruebe el
   reporte de cierre. Las correcciones que salgan de esa revisión entran en ese mismo
   commit. Si aparece algo después de commitear, va en un commit nuevo con el mismo
   identificador de tarea.
2. Un commit por tarea como mínimo. Dentro de una tarea larga puede haber varios, pero
   ningún commit cruza la frontera entre dos tareas.
3. Al empezar una tarea, comprobar que el árbol de trabajo está limpio. Si hay cambios sin
   commitear, detenerse y reportarlo en lugar de construir encima.
4. Antes de commitear, listar los archivos tocados y qué cambió en cada uno.
5. Ninguna afirmación de verificación puede citar una revisión que no contenga aquello con
   lo que se verificó. Las pruebas y el código que prueban se commitean antes de ejecutar
   la suite, y el reporte cita la revisión resultante.
6. Forma del mensaje: asunto de una línea en español, en imperativo, de 72 caracteres o
   menos, con el identificador de tarea al inicio cuando el commit cierre una tarea. Cuerpo
   solo si hay que explicar un porqué que no se deduce del diff, y breve; no enumerar los
   archivos tocados. Sin líneas de atribución, coautoría, firma o enlace de sesión de
   ninguna herramienta: el uso de asistentes de IA se declara en el documento de tesis, no
   en el historial del repositorio.

---

## 8. Cómo trabajar en este repositorio

**Responde siempre en español.**

El autor de la tesis no escribe el código, pero **debe entender cada decisión**. Por eso:

1. Antes de implementar una tarea, explica brevemente qué vas a hacer y por qué.
2. Al terminar, explica qué hiciste y señala cualquier decisión que hayas tomado por
   tu cuenta.
3. Si una instrucción choca con las reglas de este documento, **no la ejecutes en
   silencio**: señala el conflicto.
4. Si algo no está especificado aquí ni en `docs/`, no lo inventes: pregunta.
   El anexo H y los demás capítulos de la tesis viven en el documento de tesis, fuera de este
   repositorio. No hay copia válida en el equipo: no leas copias locales; usa el texto que cite
   el prompt y lo registrado en `docs/`.

### Decisiones reservadas — no tomarlas por cuenta propia

- Estructura de los DTOs y del `ProductSummaryDTO`.
- Modelo de concurrencia del orquestador.
- Protocolo de la interfaz externa.
- Cualquier cambio que haga divergir las dos versiones.

El mecanismo de variación del tamaño de payload ya no es una decisión pendiente: está decidido e
implementado (§6). Cambiarlo sigue exigiendo consultar, como cualquier parámetro del experimento.

---

## 9. Estado

Las dos versiones están implementadas y verificadas funcionalmente sobre la misma revisión,
`1061a27`: WP 2.1 a WP 2.4 cerrados. La verificación consta en
`docs/reporte-pruebas-funcionales-rest.md` y `docs/reporte-pruebas-funcionales-grpc.md`, y la
equivalencia funcional entre ellas, en el segundo. La actividad V2.1 comprobó que las dos se
reconstruyen y verifican desde un clon limpio, y publicó la evidencia de equivalencia en
`docs/verificacion-v2.1.md`. R2 está completo.

Maven se ejecuta con el wrapper, `./mvnw`, fijado a 3.9.16.

Cada versión se despliega con su archivo de `deploy/`. Solo uno de los dos despliegues puede
estar levantado a la vez, porque publican los mismos puertos.

Una sesión de medición se lanza desde la raíz del repositorio, con el árbol limpio, las imágenes
construidas con `python3 measurement/build_images.py` y ningún otro contenedor en marcha:
`python3 measurement/session.py <serie> <lista.csv>`. La lista es un CSV con la cabecera
`version,concurrencia,payload,replica,posicion,calentamiento_s,medicion_s,cierre_s,captura`;
`captura` es `si` o `no`, sin valor por defecto, y una corrida `no` no levanta ni el lector de
cgroups ni Prometheus (entrada 37 de `docs/decisiones-pendientes.md`). `payload` es el nivel,
`pequeno`, `mediano` o `grande`: el registro de ejecución lo pasa a los workers en
`SCATTERGATHER_PAYLOAD` y aborta la corrida si catalog o inventory no declaran ese nivel al
arrancar. Antes de la cabecera, la lista admite líneas de metadatos `# clave: valor`. Las listas se
generan con `python3 measurement/make_run_list.py` (con semilla y bloques), y las corridas
restantes de una sesión abortada se derivan con `python3 measurement/remaining_runs.py`. La sesión
pide la contraseña de sudo una vez, para configurar el equipo —regulador `performance`,
`no_turbo` = 1, y `user.slice` y el workqueue `writeback` del kernel confinados a las CPU 16-19—, y
la revierte al terminar, también ante un fallo o Ctrl-C. El asistente no puede escribir esa
contraseña: las sesiones las lanza el autor desde su terminal. Cada corrida deja sus archivos en
`runs/<id_corrida>/` y una fila en el registro de su serie, `runs/<serie>/corridas.csv`, que no se
versionan. Una serie se analiza con `python3 measurement/analyze_series.py <serie>`, que escribe
en `runs/<serie>/analisis/` y no modifica nada de lo leído; el diagnóstico extendido del
calentamiento, `python3 measurement/diagnostics/warmup_extended.py <serie>`, escribe en
`runs/<serie>/diagnostico_calentamiento/`. Las pruebas del registro:
`python3 -m unittest discover -s measurement/tests -t measurement`.

El dataset final de una serie se genera en tres pasos, desde la raíz del repositorio:
`python3 measurement/analyze_series.py <serie> --bloques <tabla>`, que escribe, entre sus salidas,
`runs/<serie>/analisis/dataset_corridas.csv`; `python3 measurement/screen_outliers.py <serie>`,
que aplica la regla de cribado de H.6.8 y escribe `cribado.csv` junto a él; y
`python3 measurement/consolidate_dataset.py <serie> --sha256-dataset <hex> --sha256-cribado <hex>
--salida <archivo>`, que une los dos, comprueba sus SHA-256 y no sobrescribe. Los tres aceptan
`--runs-dir`, para no reescribir `runs/<serie>/analisis/`. El de `r6` está versionado en
`dataset/r6-dataset.csv`, con su diccionario de columnas en `dataset/r6-diccionario.csv`; su tabla
de bloques es `measurement/listas/r6-bloques.csv`, y el comando completo, con las dos SHA-256 y la
del resultado, está en `docs/verificacion-6.2.3.md`.

La suite e2e se ejecuta contra un despliegue levantado con un nivel de payload, y exige ese nivel:
`SCATTERGATHER_PAYLOAD=<nivel> docker compose -f deploy/docker-compose.<versión>.yml up -d` y
`./mvnw -B -Pe2e verify -De2e.payload=<nivel>`, con
`-De2e.compose=../deploy/docker-compose.grpc.yml` para la versión gRPC. Los tamaños de los mensajes
internos en los dos formatos los calcula
`./mvnw -B -Ptamanos -pl measurement/message-sizes -am test`.
El desglose de tareas, su estado y los criterios de cierre están en `docs/plan-r2.md`.

R3, la especificación del esquema de medición, está cerrado (6 oct 2026). Su producto es el
anexo H del documento de tesis, que la sección 5.2.1 resume, y no código; el estado de sus
tareas y las comprobaciones que traslada a R4 están en `docs/plan-r3.md`.

R4, la infraestructura de medición, está cerrado (4 nov 2026). Su producto son las herramientas de
medición de este repositorio y el reporte de la prueba preliminar de validación, la sesión `v422`,
que cumplió el indicador de R4: `docs/reporte-prueba-preliminar-r4.md`. El estado de sus tareas
está en `docs/plan-r4.md`, y lo que traslada a la etapa siguiente, en ese plan y en
`docs/decisiones-pendientes.md`. El capítulo 5 de la tesis cubre R3 y R4.

R5, los escenarios de carga, está cerrado (16 nov 2026): en el repositorio, el 15 nov, y en el
documento de tesis, con la tarea 5.3.2 y la actividad V5.1, el 16 nov. Su producto es el
anexo J del documento de tesis; en el repositorio, el mecanismo de payload (tarea 5.2.2) y las
sesiones de verificación `v531` a `v534` (tarea 5.3.1). Parámetros de la campaña de R6:
- diseño de 2 versiones × 3 niveles de concurrencia (N = 1, 10 y 50) × 3 niveles de payload;
- r = 9, es decir, 162 corridas, en 3 bloques de 54, cada uno aleatorizado por dentro y ejecutado
  en una sesión;
- 140 s de calentamiento, 60 s de medición y 10 s de cierre.

El estado de sus tareas, la evidencia y lo que traslada a R6 están en `docs/plan-r5.md`. El
siguiente resultado es R6.

R6, la campaña de medición y su análisis, está cerrado (20 nov 2026).
WP 6.1 está cerrado (17 nov 2026): la
campaña es la serie `r6`, 162 corridas válidas en tres bloques sobre la revisión congelada A2 =
`98d92ec`, con 9 réplicas válidas por escenario y sin corridas que repetir. La congelación y su
verificación están en `docs/verificacion-6.1.1.md`, y el estado de las tareas y el registro de la
ejecución, en `docs/plan-r6.md`. WP 6.2 está cerrado (19 nov 2026): las tareas 6.2.1 y 6.2.2
(18 nov 2026), y la 6.2.3 (19 nov 2026), con su verificación en `docs/verificacion-6.2.1.md`,
`docs/verificacion-6.2.2.md` y `docs/verificacion-6.2.3.md`, y el dataset final de la campaña es
`dataset/r6-dataset.csv`. La copia en Google Drive de la 6.2.1 está verificada (19 nov 2026), y la
actividad V6.1, la autorrevisión del dataset, está cerrada (19 nov 2026), con su guion en
`docs/verificacion-v6.1/`. WP 6.3 está cerrado (20 nov 2026): las tareas 6.3.1 a 6.3.3 (19 nov
2026), con su verificación en `docs/verificacion-6.3.md` y sus resultados en `results/r6/`, y la
6.3.4, la redacción de los resultados en el capítulo 6 y los anexos K y L del documento de tesis
(20 nov 2026). La actividad V6.2, la autorrevisión de esos resultados, está cerrada (20 nov 2026),
con su verificación en `docs/verificacion-v6.2.md`. El análisis estadístico se ejecuta desde la raíz
con `Rscript analysis/run_all.R`, que lee `dataset/r6-dataset.csv`, comprueba su SHA-256 y escribe
en `results/r6/`, que no debe existir o debe estar vacío; sus pruebas, con datos sintéticos, con
`Rscript analysis/tests/run_tests.R`. Solo usa R base y MASS.
