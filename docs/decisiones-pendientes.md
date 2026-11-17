# Decisiones pendientes y deuda documental

Registro de asuntos abiertos que deben resolverse antes del cierre del proyecto. Cada
entrada indica en qué momento corresponde atenderla.

---

## 1. Comunicar al asesor la actualización de la sección D.6.2

**Estado:** cerrada en la tarea 2.3.3
**Momento:** WP 2.3.

La sección D.6.2 del Anexo D fue reescrita: la implementación usa el soporte oficial de
gRPC incorporado a Spring Boot y no la librería de terceros originalmente documentada. El
cambio ya está reflejado en `anexo-d-diseno-arquitectonico.md` y en el documento de tesis.

Dado que el Anexo D cuenta con aprobación formal del asesor, corresponde informarle de la
modificación. La justificación es más sólida que la original: con ambos protocolos
soportados por autoconfiguración de primera parte del mismo framework, la equivalencia
estructural afirmada en D.6.1 deja de depender de una librería externa.

**Comunicación realizada.** Se informó al asesor en la reunión semanal de la semana del 7
al 13 de septiembre de 2026. Esta parte de la entrada queda cerrada.

**Artefactos identificados.** Los starters del soporte oficial son
`spring-boot-starter-grpc-server` y `spring-boot-starter-grpc-client`, con versión gestionada
por el BOM de Spring Boot 4.1. Comprobado sobre el BOM en uso: `spring-boot-dependencies`
4.1.1 declara ambos, en la versión 4.1.1. La redacción de D.6.2 es correcta y no requiere
ajuste.

**Confirmación empírica, tarea 2.3.3.** `spring-boot-starter-grpc-client` compila con Spring
Boot 4.1.1, en la versión 4.1.1 que gestiona el BOM, y trae `spring-boot-grpc-client` 4.1.1 y
`spring-grpc-core` 1.1.1. Con esto se cierra la entrada. El starter de servidor,
`spring-boot-starter-grpc-server`, compila en la tarea 2.3.4 con el mismo BOM, en la versión
4.1.1, y trae `spring-boot-grpc-server` 4.1.1 y `grpc-services` 1.83.1.

---

## 2. Asimetría Tomcat / Netty, mantenida por decisión

**Estado:** decidida; confirmada empíricamente en la tarea 2.3.4; redacción pendiente
**Momento:** redacción del capítulo R2 (CA2.1, 14 – 20 sep 2026) para la justificación.

Los *workers* de la versión REST se ejecutan sobre un contenedor de servlets (Tomcat) y
los de la versión gRPC sobre Netty.

**La diferencia ya no es inherente.** Spring Boot 4.1 permite servir gRPC desde el
contenedor de servlets, de modo que las dos versiones podrían compartir servidor. La
afirmación con la que se abrió esta entrada —que la diferencia no podía eliminarse
manteniendo implementaciones idiomáticas de ambos protocolos— ya no se sostiene.

**Fuente:** la guía de migración oficial de Spring gRPC 1.1. Confirmada sobre la versión en
uso en la tarea 2.3.4; ver el bloque siguiente.

**Confirmación empírica (tarea 2.3.4).** Spring Boot 4.1.1 incluye
`ServletGrpcServerConfiguration`, que sirve gRPC desde el contenedor de servlets cuando la
aplicación es web de servlets, está en el classpath `io.grpc:grpc-servlet-jakarta` —la clase
`GrpcServlet`— y `spring.grpc.server.servlet.enabled` vale true, su valor por defecto. Exige
además `server.http2.enabled`. En los workers gRPC no se activa: el informe de condiciones de
Spring Boot indica que falta `GrpcServlet`, y no hay servidor web. Mantener Netty (D-201) fue,
por tanto, una decisión, no la única opción disponible.

**Decisión: se mantiene Netty.** gRPC sobre servlet es un camino poco habitual y menos
optimizado. Ganar simetría de servidor costaría representatividad y sesgaría la
comparación en contra de gRPC.

**A documentar:** la asimetría se declara como decisión deliberada, no como limitación
inevitable. **La justificación debe mencionar la alternativa considerada**, servir gRPC
desde el contenedor de servlets, y el motivo por el que se descartó.

**Consecuencia en los hilos, entrada 19:** con N = 50, cada worker REST tiene entre 36 y 38 portadores
de hilos virtuales más que uno gRPC (38–40 frente a 2), por la compensación de la lectura bloqueante del cuerpo en Tomcat
(diagnóstico de fijación, sobre `bc893a5`); se declara junto con esta asimetría.

---

## 3. Mecanismo de variación del tamaño de payload

**Estado:** cerrada. Decidido en el anexo J e implementado en la tarea 5.2.2, en `c688445`
(15 nov 2026); verificado sobre `ef64083`
**Momento:** tarea 5.2.2.

El experimento requiere al menos tres tamaños de payload. El Anexo D fija DTOs planos y un
`ProductRequestDTO` que contiene únicamente el `productId`, por lo que el tamaño debe
derivarse de forma determinista del identificador recibido, sin alterar el contrato de datos.

Queda por decidir **cómo** crece el payload:

- **Relleno de campos escalares** (alargar `description`): conserva la planitud del DTO,
  pero aproxima el escenario al de Pava Díaz et al. (2025), donde la ventaja de la
  codificación binaria se atenúa porque no hay serialización de datos estructurados.
- **Repetición de campos estructurados**: se aproxima a Kamiński et al. (2023) y
  Niswar et al. (2024), pero reintroduce precisamente la ventaja estructural para Protobuf
  que la decisión de DTOs planos buscaba controlar.
- **Opción intermedia**: listas de valores escalares, menos asimétricas que las listas de
  mensajes.

La elección condiciona los resultados y requiere justificación metodológica explícita.

**Consecuencia para R2:** la generación de respuestas debe concentrarse en un único punto
de extensión dentro de `domain/generator`, de modo que este cambio no toque ninguna capa
de protocolo. No implementar ninguna estrategia todavía.

**Restricción detectada en 2.1.3.** `PricingInfoDTO` no contiene ningún campo de texto, y
de los cuatro campos de texto del sistema solo `name` y `description` tienen longitud
variable; `category` y `warehouse` son códigos de ancho fijo. Un mecanismo de crecimiento
basado en relleno de texto, por tanto, solo puede inflar la respuesta de catalog.

Dado que en *scatter-gather* el tiempo total lo determina la llamada más lenta, esto
significa que la variación de tamaño actuaría sobre una sola de las tres ramas del
fan-out. Debe decidirse explícitamente si eso es aceptable o si el mecanismo debe hacer
crecer las tres respuestas de forma proporcional.


**Decisión (anexo J; implementada en la tarea 5.2.2, `c688445`, 15 nov 2026): relleno de campos
escalares.** Cada nivel de payload añade un mismo número Δ de caracteres ASCII deterministas al
final de dos campos, `description` (`CatalogInfoDTO`) y `warehouse` (`InventoryInfoDTO`), sin
truncar el valor de partida. `name`, `category` y la respuesta de pricing no cambian.

| Nivel | Δ (caracteres) |
|---|---|
| `pequeno` | 0 |
| `mediano` | 10 000 |
| `grande` | 100 000 |

- **Con Δ = 0 las respuestas son idénticas byte a byte a las anteriores.** La prueba de huella de
  `domain` compara la salida de catálogo e inventario con la de `8023451` para los identificadores
  de −1000 a 1000 y seis extremos.
- **El tamaño no depende del `productId` ni del almacén:** las longitudes de partida son fijas,
  32 y 9 caracteres, y Δ es constante en cada nivel.
- **Punto único de cambio (CLAUDE.md, §6):** `PayloadSizePolicy`. Contiene la tabla de niveles y
  el texto de relleno, y añade el relleno con `grow()`, un método distinto de `text()`, para que
  `name` no crezca. El relleno se construye una vez, al crear la política: es una constante del
  nivel y no una caché, porque el costo por solicitud es constante y no depende de las solicitudes
  anteriores. Catálogo e inventario concatenan el relleno en cada solicitud, de modo que las dos
  ramas que crecen hacen el mismo trabajo. Sus generadores reciben la política en el constructor;
  el de precios sigue siendo estático.
- **Señal del nivel:** la variable de entorno `SCATTERGATHER_PAYLOAD`, declarada sin valor en
  `deploy/compose.common.yml` para los tres workers de las dos versiones. Sin ella, o con un valor
  que no sea un nivel, catalog e inventory no arrancan, y escriben al arrancar
  `Nivel de payload: etiqueta=<nivel> delta=<Δ>`. pricing la recibe y no la lee. El registro de
  ejecución pasa la etiqueta de la columna `payload` y aborta la corrida si la línea no coincide
  (entrada 37).
- **Respuesta a la restricción de la tarea 2.1.3:** el mecanismo hace crecer dos de las tres ramas
  del fan-out, catalog e inventory. `warehouse` crece aunque sea un código de ancho fijo, porque el
  relleno va detrás del código. pricing no crece, porque no tiene ningún campo de texto. Se declara
  como característica del diseño.

**Evidencia.**
- Pruebas unitarias de `domain` y suite e2e de R2 en las dos versiones y los tres niveles, sobre
  `ef64083`. En mediano y grande, la suite compara las respuestas con la referencia de R2 más el
  relleno, y campo por campo con los generadores de `domain`.
- Contenido de `domain` idéntico en las ocho imágenes, `cc220afce77a5649…`, con la misma suma del
  jar, `1cfd7398118166a8…` (entrada 17).
- Tamaños de los mensajes internos en la entrada 11.

---

## 4. Conversión entre mensajes Protobuf y DTOs del dominio

**Estado:** decidida; restricción aplicada en la tarea 2.3.2 (D-160); declaración en
limitaciones pendiente
**Momento:** WP 2.3 (7 – 13 sep 2026) para la restricción de implementación; R3 para la
cuantificación, si se hace.

Protobuf genera sus propias clases de mensaje, por lo que la versión gRPC necesitará una
conversión entre mensaje y DTO del dominio que la versión REST no tiene, dado que Jackson
convierte directamente. Es una asimetría acotada pero real. Debe decidirse si se acepta y
se documenta, o si se reestructura el flujo de datos para igualar el número de
conversiones por frontera en ambas versiones.

**Ampliación: la asimetría cae sobre la métrica en disputa.** Falta explicitar **dónde**
cae. Una conversión objeto a objeto es trabajo de CPU puro, y ocurre en las dos fronteras:
en el orquestador y en cada worker. El consumo de CPU es precisamente la métrica sobre la
que el corpus presenta la contradicción entre Kumar et al. y Niswar et al., que es el pilar
de la justificación del estudio.

Es decir: la única asimetría estructural conocida del diseño consume recursos del tipo
exacto que el estudio pretende caracterizar, y lo hace en contra de gRPC. Esto no invalida
el trabajo —la magnitud puede ser despreciable frente al costo de serialización— pero
impide tratar la conversión como un detalle de implementación.

**A hacer:** declarar la relación explícitamente en limitaciones, antes de que la observe
un tercero. Si se decide medir la magnitud del efecto, hacerlo en WP 2.3 y no después.

**Decisión: se acepta la conversión.** Existe porque existe el módulo `domain` compartido,
que es lo que garantiza la equivalencia de la lógica de negocio entre las dos versiones;
eliminarla exigiría acoplar el dominio a Protobuf. Es además un costo real de adoptar gRPC
con un dominio independiente del protocolo.

**Restricción de implementación:** conversión directa campo a campo en cada frontera, sin
capas intermedias ni librerías de mapeo.

**Cuantificación:** opcional, y pertenece a R3. Sustituye la indicación del bloque
anterior, que situaba la medición en WP 2.3.

---

## 5. Límites de recursos, imagen base y flags de JVM

**Estado:** decidido en R4 (14 oct 2026) y aplicado en la tarea 4.1.5. Corregido el 19 oct 2026
con los parámetros de conexión de Tomcat, verificados sobre `d4640bd` (entrada 9). En la tarea
4.2.4 se ensayó `-XX:+AlwaysPreTouch` y se retiró (26 oct 2026); la memoria y el heap quedan
confirmados a N = 10, y con N = 1, 10 y 50 en la sesión preliminar `v422`. Corregido el 27 oct 2026
el efecto del flag, con un reanálisis por tramos que separa el transitorio del régimen estable
**Momento:** WP 4.1 (21 sep – 11 oct 2026); confirmación de la memoria en WP 4.2.

Los límites de CPU y memoria por contenedor no son detalles de despliegue: condicionan
directamente dos de las cuatro métricas del experimento y deben justificarse en el
documento de tesis. Se definen en R4, en relación con los escenarios de carga de R5 y el
hardware disponible.

Nota técnica: sin límite de memoria declarado, la JVM dimensiona el heap en función de la
memoria total del host, lo que invalida cualquier lectura comparativa del consumo. Ocurre
lo mismo con la CPU: sin límite declarado, cada contenedor detecta todos los procesadores
del host y dimensiona en consecuencia sus pools internos y los hilos del recolector de
basura. Con cuatro servicios en la misma máquina, las cuatro JVM se dimensionan cada una
como si dispusieran del equipo completo.

**Para la tarea 2.1.4:** el `docker-compose` de la versión REST se construye sin límites de
recursos ni flags de tuning, usando la misma imagen base para todos los servicios. El
objetivo de esta etapa es que el sistema levante y responda, no que mida.

**El límite de CPU no es un parámetro neutral del despliegue (tarea 2.3.3).** Mueve la
estructura interna de las dos versiones, de forma distinta. En la versión gRPC fija cuántos hilos
de E/S tiene el cliente —el grupo de event loops de Netty tiene uno por procesador visible,
entrada 19— y cuántas arenas usa su asignador de buffers, entrada 18. En la versión REST no
cambia los hilos de E/S, que son tres de selector, uno por cliente HTTP (D-062), con cualquier
límite; pero sí otros. Medido en la tarea 4.1.5 (entrada 19), el orquestador REST tiene hilos
del `commonPool`, que se dimensiona con las CPU visibles, más el planificador de retardos de
`CompletableFuture`. Que provengan del manejo del plazo del cliente HTTP es una inferencia, no
comprobada. Las dos versiones dependen del límite de CPU, de forma distinta.
Elegir el límite de CPU en WP 4.1 es, por tanto, elegir también cuántos hilos de E/S tiene
gRPC, y así debe declararse.

**Precisión (tarea 2.3.4): el efecto se concentra en el orquestador.** En los workers gRPC el
límite no fija los hilos de E/S, que siguen a las conexiones: dos por worker con la conexión
única del orquestador (entrada 19). El límite de CPU sí sigue fijando, en los cuatro procesos,
cuántas arenas tiene disponibles el asignador de buffers (entrada 18).

**Para la tarea 2.3.5:** el `docker-compose` de la versión gRPC replica el mismo alcance: sin
límites de recursos ni flags de tuning (D-213), con la misma imagen base que la versión REST
(entrada 22).

**Decisión (R4, tarea 4.1.5, 14 oct 2026).** Validada en el chat de R4 e igual en las dos
versiones. Los valores están en `deploy/compose.common.yml`, del que los dos despliegues heredan
cada servicio con `extends`, de modo que no pueden divergir.

- **CPU: conjuntos de CPU sobre núcleos P completos, sin cuota** (ni `cpus` ni `cpu_quota`). El
  i7-12700F tiene las CPU lógicas 0–15 en sus ocho núcleos P, en pares por núcleo, y las 16–19 en
  sus cuatro núcleos E. Con cuota, el planificador alternaría los hilos entre núcleos P y E, de
  velocidad distinta, y la cuota agotada congelaría el contenedor (entrada 20); con núcleos
  enteros, ningún contenedor comparte unidades de ejecución con otro.

  | Componente | CPU | Núcleos P |
  |---|---|---|
  | `orchestrator-service` | 8–11 | 4 y 5, los que llegan a 4,9 GHz |
  | `catalog-service` | 0–1 | 0 |
  | `inventory-service` | 2–3 | 1 |
  | `pricing-service` | 4–5 | 2 |
  | Prometheus y lector de cgroups (reservado, tareas 4.1.7 y 4.1.11) | 6–7 | 3 |
  | k6 (reservado, tarea 4.1.9; entrada 13) | 12–15 | 6 y 7 |
  | Escritorio (reservado, entrada 31) | 16–19 | los cuatro núcleos E |

- **Memoria: 1 GiB por contenedor y sin swap** (`mem_limit` y `memswap_limit` iguales), con
  `restart: "no"` explícito. Un contenedor que exceda el límite muere, en lugar de ralentizarse
  paginando, y no se reinicia.
- **JVM: `JDK_JAVA_OPTIONS="-XX:+UseG1GC -Xms512m -Xmx512m -XX:+ExitOnOutOfMemoryError"`** en los
  cuatro servicios. Sin flags, la ergonomía de la JVM elegiría el recolector y el heap según el
  límite: con 1 GiB pasaría a Serial. Heap inicial y máximo iguales, para que no crezca ni se
  contraiga durante una corrida.

**Comprobado en la tarea 4.1.5 sobre `fa808ee`**, la revisión que introduce esta configuración,
con el árbol limpio y las ocho imágenes construidas con `--no-cache`, en las dos versiones:

- En el cgroup de cada contenedor, leído desde el host: `cpuset.cpus.effective` con el conjunto
  de la tabla, `memory.max` = 1073741824, `memory.swap.max` = 0 y `cpu.max` = `max 100000`, es
  decir, sin cuota.
- Dentro de cada contenedor, con su entorno: G1 activo (`UseG1GC` = true, `UseSerialGC` = false),
  `InitialHeapSize` y `MaxHeapSize` = 536870912 y 4 CPU efectivas en el orquestador y 2 en cada
  worker (`-XshowSettings:system`). `ParallelGCThreads` vale 4 y 2, y `ConcGCThreads`, 1.
- La suite completa pasa contra las dos versiones con los límites aplicados, con tasa de error
  funcional del 0 %.

**Consecuencia declarada (entradas 18 y 19).** Elegir 4 CPU para el orquestador fija en 4 los
hilos de E/S del cliente gRPC y las arenas del asignador de buffers que escalan con ellas.

**Corrección de la tarea 4.1.5 (19 oct 2026, verificada sobre `d4640bd`).** Los parámetros de esta
entrada no incluían los de conexión de Tomcat, que seguían con su valor por defecto implícito.
`max-keep-alive-requests`, `max-connections` y `accept-count` quedan declarados en los dos
orquestadores y en los tres workers REST; el motivo, los valores y la medición antes y después
están en la entrada 9.

**Ensayo de `-XX:+AlwaysPreTouch` y su retirada (tarea 4.2.4, 26 oct 2026).** Sin el flag, el
heap reservado se ocupa a medida que se usa, y la memoria del contenedor sube durante la carga a
un ritmo que depende de la concurrencia (entrada 18). Con el flag, la JVM toca el heap entero al
arrancar, y esa parte de la memoria quedaría fija e igual en las dos versiones. Se añadió en
`38ff7e3` y se retiró en `b9be731`, cuyo árbol es idéntico al de `9587e28`, la revisión anterior
al ensayo. Los flags vuelven a ser los de la tarea 4.1.5.

*Verificación de los flags, sobre `38ff7e3`.*

- Los ocho servicios heredan `JDK_JAVA_OPTIONS` de `deploy/compose.common.yml`, según
  `docker compose config`: ninguno la redefine ni declara `entrypoint` o `command`. Las imágenes
  no traen `JAVA_TOOL_OPTIONS` ni `_JAVA_OPTIONS`, y su entrada es `java -jar app.jar`.
- En el registro de cada contenedor en marcha, la línea del lanzador
  `NOTE: Picked up JDK_JAVA_OPTIONS: …` muestra los cinco flags, `-XX:+AlwaysPreTouch` incluido.
- En un contenedor nuevo de cada servicio, con
  `docker compose -f deploy/docker-compose.<versión>.yml run --rm --no-deps -T --entrypoint java <servicio> -XX:+PrintFlagsFinal -version`:
  `AlwaysPreTouch` = true, `UseG1GC` = true e `InitialHeapSize` = `MaxHeapSize` = 536870912, en
  los ocho. No se ejecuta en el contenedor en marcha porque esa segunda JVM también recogería
  `JDK_JAVA_OPTIONS` y tocaría otros 512 MiB de heap en el mismo cgroup. Ese cgroup ya tenía entre
  604 y 648 MiB, y superaría el límite de 1 GiB sin swap. La imagen es un JRE sin `jcmd` (entrada
  22), de modo que tampoco se pueden leer los flags del proceso en marcha. Junto con la línea del
  lanzador, que muestra que el proceso medido recibió esas mismas opciones, la comprobación es
  completa.
- Memoria en reposo con el flag, con el servicio listo y sin ninguna solicitud: `anon` entre 601
  y 645 MiB en los ocho servicios, unos 380 MiB por debajo del límite de 1 GiB.
- La suite de R2 pasa en las dos versiones (método de `verificacion-4.1.10.md`, §3): 54 pruebas
  unitarias y 12 de extremo a extremo, con 11 ejecutadas, 1 omitida y 0 fallos.

*Efecto sobre el rendimiento.* En la serie `v424`, con el flag, el ritmo bajó en las dos
versiones por debajo de todas las corridas válidas anteriores con N = 10. Para separar el efecto
del flag del de la sesión se lanzaron cuatro sesiones cortas alternadas, sin y con el flag: S1
sobre `9587e28` (serie `v424s`), S2 sobre `38ff7e3` (`v424c`), S3 sobre `9587e28` y S4 sobre
`38ff7e3`, con el orden de las versiones invertido en S3 y S4. Todas las corridas tienen N = 10,
payload base y 10, 30 y 5 s de calentamiento, medición y cierre. `v421` se ejecutó sobre
`b85bb6d`, que solo difiere de `9587e28` en documentación. Las 12 corridas son válidas.

| Hora | Corrida | Revisión | Flag | Sesión | Orden | Versión | X (sol/s) | Mediana (ms) | p99 (ms) | U orquestador | D orquestador (ms/sol) | U k6 | Máx. memoria orquestador (MiB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 15:13 | `v421-p0001` | `b85bb6d` | no | `v421` | 1 | REST | 4 679 | 1,628 | 7,245 | 96,9 % | 0,829 | 26,2 % | 582,2 |
| 15:14 | `v421-p0002` | `b85bb6d` | no | `v421` | 2 | gRPC | 12 599 | 0,586 | 2,320 | 88,2 % | 0,280 | 65,3 % | 564,2 |
| 16:45 | `v424-p0001` | `38ff7e3` | sí | `v424` | 1 | REST | 3 661 | 2,237 | 6,793 | 98,1 % | 1,072 | 20,8 % | 694,3 |
| 16:46 | `v424-p0002` | `38ff7e3` | sí | `v424` | 2 | gRPC | 10 829 | 0,632 | 2,733 | 90,8 % | 0,335 | 56,6 % | 727,0 |
| 16:58 | `v424s-p0001` | `9587e28` | no | S1 | 1 | REST | 4 711 | 1,626 | 7,441 | 97,2 % | 0,825 | 26,5 % | 551,7 |
| 16:59 | `v424s-p0002` | `9587e28` | no | S1 | 2 | gRPC | 12 418 | 0,593 | 2,433 | 88,0 % | 0,284 | 64,5 % | 574,1 |
| 17:03 | `v424c-p0001` | `38ff7e3` | sí | S2 | 1 | REST | 3 893 | 2,010 | 6,744 | 97,9 % | 1,006 | 22,0 % | 696,2 |
| 17:04 | `v424c-p0002` | `38ff7e3` | sí | S2 | 2 | gRPC | 10 591 | 0,637 | 2,895 | 90,7 % | 0,343 | 55,4 % | 721,5 |
| 17:08 | `v424s-p0003` | `9587e28` | no | S3 | 1 | gRPC | 12 193 | 0,590 | 2,693 | 88,2 % | 0,289 | 63,4 % | 580,6 |
| 17:09 | `v424s-p0004` | `9587e28` | no | S3 | 2 | REST | 4 825 | 1,649 | 6,873 | 97,0 % | 0,804 | 27,0 % | 567,0 |
| 17:11 | `v424c-p0003` | `38ff7e3` | sí | S4 | 1 | gRPC | 10 808 | 0,636 | 2,782 | 90,8 % | 0,336 | 56,7 % | 721,2 |
| 17:13 | `v424c-p0004` | `38ff7e3` | sí | S4 | 2 | REST | 3 742 | 2,093 | 7,108 | 98,0 % | 1,048 | 21,2 % | 698,7 |

Medias por versión y condición, con n = 3 en cada una (sin flag: `v421` y `v424s`; con flag:
`v424` y `v424c`):

| Versión | Flag | X (sol/s) | Mediana (ms) | p99 (ms) | U orquestador | D orquestador (ms/sol) | U k6 | Máx. memoria orquestador (MiB) |
|---|---|---|---|---|---|---|---|---|
| REST | no | 4 738 | 1,635 | 7,187 | 97,0 % | 0,819 | 26,6 % | 567,0 |
| REST | sí | 3 765 | 2,113 | 6,881 | 98,0 % | 1,042 | 21,3 % | 696,4 |
| gRPC | no | 12 403 | 0,590 | 2,482 | 88,1 % | 0,284 | 64,4 % | 573,0 |
| gRPC | sí | 10 742 | 0,635 | 2,803 | 90,8 % | 0,338 | 56,2 % | 723,2 |

Método, con un guion que no se versiona. La fase de medición, X y la utilización (U) se calculan
como en la entrada 35. La utilización es la diferencia de `usage_usec` entre la primera y la
última pasada del lector dentro de la fase, entre el tiempo transcurrido y las 4 CPU de cada
conjunto. El p99 se toma por rango más cercano. La demanda de CPU del orquestador por solicitud
(D) es la CPU que usa por segundo dividida entre X. La memoria es el máximo de
`anon + kernel + sock` del orquestador en todas las pasadas de la corrida. El método reproduce los
datos de la sesión A de la entrada 35: orquestador al 97,2 % y 88,4 %, y k6 al 27,2 % y 64,0 %.

*Comparación.* Intervalos de confianza del 95 % para la diferencia de medias con observaciones
no pareadas, según Jain (1991, §13.4.2, p. 210): s = √(s_a²/n_a + s_b²/n_b), con los grados de
libertad efectivos ν de la misma sección. Jain (1991, p. 210) usa el cuantil t[1−α/2; ν] sin
indicar cómo tratar un ν fraccionario; se redondea hacia abajo, como exige una tabla de t por
grados enteros. Es la opción conservadora (D-394). Con el ν fraccionario, los intervalos salen hasta 0,3
puntos más estrechos, sin cambiar ninguna conclusión. Cuantiles de la tabla: t[0,975; 3] = 3,182,
t[0,975; 4] = 2,776 y t[0,975; 5] = 2,571.

| Efecto del flag | REST | gRPC |
|---|---|---|
| X | −20,5 % (IC 95 %: −25,3 a −15,8 %), ν = 4,87 → 4 | −13,4 % (−16,5 a −10,3 %), ν = 4,86 → 4 |
| D del orquestador | +0,223 ms (0,157 a 0,289), ν = 3,23 → 3 | +0,054 ms (0,044 a 0,063), ν = 5,83 → 5 |

Los porcentajes de X son relativos a la media sin flag. El flag reduce X y aumenta la CPU del
orquestador por solicitud en las dos versiones, en distinta medida, y cambia la proporción de X
entre gRPC y REST de 2,62 a 2,85. Interactúa, por tanto, con la variable en estudio. No se ha
explicado el mecanismo.

**Retirada (decisión del autor, 26 oct 2026).** Se retira `-XX:+AlwaysPreTouch` en `b9be731`.
Un flag que cambia el costo por solicitud de forma distinta en cada versión, por un mecanismo no
explicado, no puede formar parte de la configuración común, porque interactúa con la variable en
estudio: la proporción del throughput gRPC/REST pasa de 2,62 a 2,85. La consecuencia para la
métrica de memoria está en la entrada 18.

**Corrección (27 oct 2026).** Las comparaciones anteriores usan la fase de medición del ensayo,
que empezaba en L0 + 10 s e incluía el transitorio: la sesión `v422` muestra que R tarda hasta
13–27 s en estabilizarse (entrada 37). Un reanálisis de las mismas 12 corridas por tramos desde L0
(`reporte-prueba-preliminar-r4.md`, sección 12, con el método y las tablas completas) da:

- **El flag alarga el transitorio.** R se estabiliza hacia s19 sin el flag (s19, s19 y s17–s21) y
  hacia s30 con él (s31, s29 y s31) en REST; hacia s15 (s13–s16, s13–s17 y s14–s16) y en s23 en
  gRPC.
- **En régimen estable, gRPC no cambia.** En s25–s40: X +0,18 % (IC 95 %: −1,19 a +1,55 %), mediana
  de R +0,16 % (−1,62 a +1,94 %) y D del orquestador +0,20 % (−0,90 a +1,30 %), con ν → 2 en los
  tres.
- **En REST queda un efecto estable menor.** En s25–s40, REST con el flag aún contiene de 4 a 6 s
  del transitorio, y por eso se calculó también s32–s40: X −2,09 % (IC 95 %: −3,88 a −0,31 %;
  ν = 4,98 → 4), mediana de R +2,13 % (+0,62 a +3,63 %) y D del orquestador +2,23 % (+0,29 a
  +4,17 %). El intervalo de X no contiene el 0.
- **La proporción de X gRPC/REST en régimen estable** pasa de 2,35 a 2,41 con el flag, calculada
  con s32–s40 en las dos versiones, frente a 2,62 y 2,85 con la fase completa.

Lo que esto cambia: el −20,5 % y el −13,4 % de X de la tabla anterior son sobre todo del
transitorio, y en gRPC el efecto es solo del transitorio. **El efecto estable existe solo en
REST,** de alrededor del −2 % en X.

**La retirada se mantiene (decisión del autor, 27 oct 2026)** por la razón original, limitada a
REST —en régimen estable el flag cambia el costo por solicitud de una versión y no el de la otra,
de modo que sigue interactuando con la variable en estudio—, y por tres más:

- sin el flag, la memoria residente incluye las regiones del heap que cada protocolo induce a
  ocupar, un efecto real que el flag ocultaría al ocupar el heap entero en el arranque (entrada 18);
- es la configuración por defecto de la JVM, y está validada con la sesión `v422`;
- el flag alarga el calentamiento: unos 10 s en REST y unos 7 s en gRPC.

*Observación del ensayo.* En la suite, el reinicio de un worker detenido en gRPC varía entre
ejecuciones de la suite, de 3,1 a 5,8 s, con y sin el flag; no se atribuye al flag. Hipótesis no
verificada: la espera creciente de reconexión de los canales gRPC (entrada 30). No afecta a la
validez: las pruebas pasan y ninguna corrida reinicia un worker.

*Verificación sobre `b9be731`.* `git diff 9587e28 b9be731` está vacío, y `deploy/` con él.
`docker compose config` da `-XX:+UseG1GC -Xms512m -Xmx512m -XX:+ExitOnOutOfMemoryError` en los
ocho servicios. La suite de R2 pasa en las dos versiones, en 63 s en REST y 46 s en gRPC, con 54
pruebas unitarias y 12 de extremo a extremo (11 ejecutadas, 1 omitida, 0 fallos). Las imágenes
quedan construidas con `measurement/build_images.py`.

**Memoria y heap, confirmados a N = 10 sin el flag.** La configuración bajo carga es la de la
serie `v424s`, ejecutada sobre `9587e28`, que tiene el mismo `deploy/` que `b9be731`. En sus
cuatro corridas, `memory.events` dio `max` = 0 y `oom_kill` = 0 en los cuatro servicios. El
margen mínimo frente a 1 GiB fue de 443,4 MiB por `anon + kernel + sock` y de 440,9 MiB por
`memory.current`, los dos en el orquestador gRPC de `v424s-p0003`. Los workers quedaron por
encima de 561 MiB de margen. Los niveles de R5 se vuelven a comprobar en la sesión preliminar,
con N = 1, 10 y 50. *Comprobado en `v422`:* `max` = 0 y `oom_kill` = 0 en las 24 corridas, con un
margen mínimo de 439,8 MiB por `memory.current` en el orquestador gRPC con N = 50 (entrada 37).

**Datos.** Las corridas están en `runs/v424-p*/`, `runs/v424s-p*/` y `runs/v424c-p*/`, con sus
registros en `runs/<serie>/corridas.csv`, y sus listas en `runs/listas/v424-humo.csv`,
`v424s-1.csv`, `v424s-2.csv`, `v424c-1.csv` y `v424c-2.csv`. No se versionan.

---

## 6. Compatibilidad Mockito / JUnit

**Estado:** confirmada en la tarea 2.2.1.
**Momento:** tarea 2.2.1.

Spring Boot 4 adopta JUnit 6. Las versiones de JUnit y Mockito vienen gestionadas por el
BOM, por lo que la compatibilidad la cura Spring. Confirmar al escribir las primeras
pruebas.

**Resultado.** Conviven sin conflicto: JUnit Jupiter 6.0.3 y Mockito 5.23.0, junto con
`mockito-junit-jupiter` 5.23.0. Las versiones provienen de `junit-bom` y `mockito-bom`, que
importa `spring-boot-dependencies` a través del POM padre, y no de
`spring-boot-starter-test`: `domain` no lo usa, porque traería Spring a su classpath de
pruebas.

El riesgo concreto era que `mockito-junit-jupiter` arrastrase un `junit-jupiter-api` de la
generación 5.x y quedaran dos generaciones de JUnit en el mismo classpath. Se verificó que
no ocurre: se resuelve una única versión de `junit-jupiter-api`, la 6.0.3, y todo el árbol
de JUnit queda alineado en esa versión. Funcionan `MockitoExtension`, `@Mock`, los *strict
stubs* y la combinación de `@Nested` con `@ParameterizedTest`.

**Residuo, sin efecto sobre la medición.** Mockito se autoadjunta como agente para habilitar
el *inline mock maker* y advierte que eso dejará de funcionar en versiones futuras de la
JDK, que exigirán declarar el agente de forma explícita. Con Java 21 funciona. Si el entorno
cambiara de versión de JDK, habría que declarar el agente en la configuración de Surefire.
No alcanza a las corridas: Surefire solo ejecuta las pruebas, nunca los servicios medidos.

---

## 7. Versión de HTTP en la versión REST

**Estado:** decidido, pendiente de documentar
**Momento:** redacción del capítulo R2 (CA2.1).

La versión REST fija HTTP/1.1 de forma explícita en el cliente, en lugar de dejar que el
`HttpClient` de la JDK negocie HTTP/2 con caída a 1.1. Dejarlo implícito habría hecho que
la versión REST midiera una negociación variable entre corridas.

La comparación resultante es REST sobre HTTP/1.1 frente a gRPC sobre HTTP/2, coherente con
el marco conceptual del propio documento de tesis y con el corpus: Niswar et al. (2024)
atribuyen la ventaja de gRPC al uso de HTTP/2 frente a HTTP/1 en REST, y Vairam et al.
(2026) señalan la multiplexación de HTTP/2 frente al bloqueo de cabecera de línea de
HTTP/1.1.

**A declarar explícitamente en R2:** la variable "protocolo" agrupa versión de transporte,
formato de serialización y framework. El estudio no aísla la serialización.

---

## 8. Codificación por fragmentos del cuerpo de la solicitud

**Estado:** registrado, sin modificar
**Momento:** limitaciones del capítulo R2.

Spring transmite el cuerpo en *streaming*, por lo que la versión REST usa
`Transfer-Encoding: chunked` en lugar de `Content-Length`. Frente a los DATA frames de
gRPC, el troceado añade *framing* adicional, proporcionalmente relevante solo en cuerpos
muy pequeños.

No se modifica: forzar el buffering añadiría una capa a la ruta medida. Se documenta como
característica de la implementación.

**Contraparte en gRPC (tarea 2.3.4).** Los workers gRPC anuncian
`grpc-accept-encoding: gzip` en la cabecera de cada respuesta: declaran que podrían
descomprimir solicitudes, aunque no comprimen nada (D-204). Se registra con el mismo criterio
que el troceado de REST, como característica de la implementación, y no se modifica. Es
además cuantitativamente irrelevante: HTTP/2 comprime las cabeceras, de modo que a partir de
la segunda respuesta sobre la misma conexión el anuncio cuesta muy poco. En la captura de la
tarea 2.3.4, la cabecera completa de la primera respuesta ocupó 70 bytes y la de las
siguientes, 4.

**Efecto en los workers REST, entrada 19:** el cuerpo troceado es el eslabón inferido —sin captura
de paquetes— de la compensación que hace crecer sus portadores de hilos virtuales con N
(diagnóstico de fijación, sobre `bc893a5`).

---

## 9. Verificar el tope de conexiones del cliente HTTP

**Estado:** parcialmente cerrada: los parámetros de conexión de Tomcat quedan declarados en la
corrección de la tarea 4.1.5, verificada sobre `d4640bd`. Siguen abiertos los otros tres topes
—conexiones del cliente HTTP del JDK, descriptores de archivo y puertos efímeros—, que se
comprueban contra el nivel máximo de concurrencia de WP 5.2; lo que hace falta para cerrarla está
al final de la entrada
**Momento:** antes de las corridas de R6. El plan de R4 (13 oct 2026) no la incluye en la
validación de R4.

HTTP/1.1 no multiplexa, por lo que la concurrencia exige abrir varias conexiones
simultáneas. Esa es una propiedad legítima del protocolo y debe reflejarse en los
resultados. Pero si el `HttpClient` de la JDK impone un límite de conexiones por destino,
ese límite sería un techo artificial equivalente al pool fijo de hilos ya descartado, y
saturaría antes de que el protocolo mostrara su comportamiento real.

Confirmar que no existe tal límite, o que está configurado por encima del nivel máximo de
concurrencia del experimento.

**Ampliación: son cuatro topes, no uno, y están en los dos extremos.** La entrada estaba
escrita únicamente desde el cliente HTTP. Un techo artificial de conexiones puede aparecer
en cuatro lugares distintos:

| Tope | Dónde | Estado |
|---|---|---|
| Conexiones concurrentes del cliente de la JDK | Orquestador | Sin verificar |
| Descriptores de archivo | Contenedor del orquestador | Sin verificar |
| Puertos efímeros | Kernel del host | Sin verificar |
| `max-connections` y `accept-count` de Tomcat | Los tres workers REST y los dos orquestadores | **Declarados** en la corrección de la tarea 4.1.5 (`d4640bd`), con su valor por defecto |
| Flujos concurrentes por conexión, versión gRPC | Los tres workers gRPC | **Sin tope**: verificado en la tarea 2.3.4 |

El cuarto merece atención especial: los `application.yml` de los workers no lo declaran, de
modo que hoy operan con valores por defecto —históricamente 8 192 y 100— justo lo que el
resto del sistema evita de forma deliberada. Aunque los niveles de concurrencia previstos
queden holgadamente por debajo, conviene declararlos para que dejen de ser implícitos.

Los descriptores de archivo son lo primero que conviene comprobar: cada conexión consume
uno, y un límite bajo del contenedor saturaría antes que cualquier otro de los cuatro.

**Lado gRPC (tarea 2.3.4): una conexión por worker, sin tope de flujos.** El mecanismo medido
en la entrada 19 implica que la versión gRPC abre una sola conexión por worker y multiplexa
sobre ella todas las llamadas, mientras que HTTP/1.1 obliga a REST a abrir varias. Esa
diferencia es legítima y el experimento debe capturarla. El techo artificial posible sería
otro: un tope de flujos concurrentes por conexión en el servidor, que, si fuera bajo, haría de
pool fijo y saturaría antes de que el protocolo mostrara su comportamiento. No existe:
grpc-java 1.83.1 fija por defecto `maxConcurrentCallsPerConnection` en `Integer.MAX_VALUE`, el
soporte de Spring no ofrece propiedad para cambiarlo, y los workers lo anuncian así en la red
—`SETTINGS_MAX_CONCURRENT_STREAMS` = 2 147 483 647, capturado en la tarea 2.3.4—. El cliente
gRPC no tiene tope propio: respeta el que anuncia el servidor.

**Corrección de la tarea 4.1.5 (19 oct 2026, verificada sobre `d4640bd`): conexiones de Tomcat
declaradas.** La verificación de k6 (tarea 4.1.9, sobre `1cb6887`) encontró que k6 abría una
conexión nueva cada 100 solicitudes, cuando se esperaba una por usuario virtual. La causa es
`server.tomcat.max-keep-alive-requests`, que ningún servicio declaraba: con su valor por defecto,
100, Tomcat cierra la conexión después de atender 100 solicitudes en ella. Afectaba a los dos
tramos con Tomcat: el de k6 al orquestador, en las dos versiones, y el del orquestador a los
workers, solo en REST, porque en gRPC el orquestador mantiene una conexión HTTP/2 por worker. En
el tramo interno, solo REST pagaba ese costo, y no venía del protocolo, sino de un valor por
defecto de Tomcat.

Se declaran tres valores en `server.tomcat`, en el `src/main/resources/application.yml` de los
cinco servicios con Tomcat: `rest/orchestrator-rest`, `grpc/orchestrator-grpc`,
`rest/catalog-rest`, `rest/inventory-rest` y `rest/pricing-rest`. Los workers gRPC no usan
Tomcat: su servidor gRPC corre sobre Netty.

| Propiedad | Valor declarado | Valor por defecto |
|---|---|---|
| `max-keep-alive-requests` | -1, sin límite de solicitudes por conexión | 100 |
| `max-connections` | 8192 | 8192 |
| `accept-count` | 100 | 100 |

Los valores por defecto se comprobaron en el código de la versión en uso: `TomcatServerProperties`,
de Spring Boot 4.1.1, que los aplica sobre Tomcat 11.0.24. El -1 llega a Tomcat tal cual:
`TomcatWebServerFactoryCustomizer` lo traslada sin la condición de valor positivo que pone a los
otros dos. `max-connections` y `accept-count` conservan su valor; se declaran para que dejen de
ser implícitos.

**Conexiones antes y después.** Conexiones TCP de una corrida de k6 de 60 s con 10 usuarios
virtuales, como diferencia de `ActiveOpens` y `PassiveOpens` en `/proc/<pid>/net/snmp` —los
contadores del espacio de red del contenedor— leídos desde el equipo antes y después de la
corrida. Antes, sobre `f8c6cec`; después, sobre `d4640bd`, con las imágenes reconstruidas:

| | REST antes | REST después | gRPC antes | gRPC después |
|---|---|---|---|---|
| Orquestador → workers (`ActiveOpens` del orquestador) | 19 023 | 30 | 3 | 3 |
| Cada worker (`PassiveOpens`) | 6 340 – 6 342 | 10 | 1 | 1 |
| k6 → orquestador (`PassiveOpens` del orquestador) | 6 341 | 10 | 15 288 | 10 |
| Solicitudes, todas 200 | 633 704 | 660 582 | 1 528 312 | 1 565 624 |

El cálculo lo explica. Con el valor por defecto, cada tramo con Tomcat abre una conexión nueva
cada 100 solicitudes, más las iniciales: 633 704 / 100 ≈ 6 337 en cada worker REST y en el
orquestador desde k6, y tres veces eso, ≈ 19 011, del orquestador REST hacia los workers; en
gRPC, 1 528 312 / 100 ≈ 15 283 desde k6, y 3 hacia los workers, porque gRPC no pasa por Tomcat
en ese tramo. Con -1, cada conexión dura toda la corrida: k6 abre una por usuario virtual, y el
orquestador REST, una por cada llamada simultánea a cada worker, 10 con 10 usuarios virtuales.
Las diferencias de solicitudes entre corridas no se atribuyen al cambio: es una sola corrida
de cada caso.

Secuencia de cada medición, con un guion fuera del repositorio: `docker compose -f
deploy/docker-compose.<versión>.yml up -d --build`; 10 s de espera; lectura de los contadores
de los cuatro servicios; `docker compose -f ... run --rm -e RUN_ID=<id> -e VUS=10 -e
DURATION_S=60 k6`; segunda lectura; `measurement/convert_k6.py` para el recuento de solicitudes;
`down` con los perfiles `medicion` y `visualizacion`.

**Suite completa sobre `d4640bd`.** `./mvnw -B -Pe2e verify` contra cada despliegue, como en la
tarea 4.1.10: BUILD SUCCESS en las dos versiones; 54 pruebas unitarias y 12 de extremo a
extremo —11 ejecutadas y 1 omitida a propósito, la misma de R2—, sin fallos. Corte del caso 4:
10 007 ms en REST y 10 012 ms en gRPC; tres workers congelados: 10 012 y 10 019 ms; mediana del
camino feliz: 4,538 y 3,869 ms. Tasa de error funcional: 0 %.

**El tiempo de inactividad de las conexiones queda con su valor por defecto, en las dos
versiones, por decisión** (autor, 19 oct 2026), no por omisión. Comprobado en el código de las
versiones en uso:

| Extremo | Versión | Tiempo de inactividad |
|---|---|---|
| Tomcat, en los dos orquestadores y en los workers REST | las dos | 60 s: `keep-alive-timeout` sin declarar toma el valor de `connection-timeout`, que Spring Boot no fija y Tomcat 11.0.24 pone en 60 s (`AbstractHttp11Protocol`) |
| Cliente HTTP del JDK, en el orquestador REST | REST | 30 s: `jdk.httpclient.keepalive.timeout` (`HttpClientImpl`, OpenJDK 21) |
| Canal gRPC del orquestador | gRPC | 20 s, declarado en `spring.grpc.client.channel.*.idle.timeout` con el valor por defecto de Spring Boot 4.1.1 (`GrpcClientProperties.Channel.Idle`); el de grpc-java 1.83.1 sería 30 min |
| Servidor gRPC de los workers, Netty | gRPC | sin límite: `spring.grpc.server.keepalive.connection.max-idle-time` no tiene valor en Spring Boot 4.1.1, y grpc-java 1.83.1 deja `maxConnectionIdle` desactivado (`NettyServerBuilder`) |

Bajo carga continua ninguno actúa, porque las conexiones nunca quedan inactivas; a lo sumo
obligan a reconectar al inicio de cada corrida, y el calentamiento lo absorbe (entrada 10).

**Qué queda abierto y qué hace falta para cerrarla.** Siguen sin verificar los otros tres topes
de la tabla. Los tres dependen del nivel máximo de concurrencia de la campaña, que se fija en
WP 5.2, y se comprueban antes de la campaña de R6:

- **Conexiones concurrentes del cliente HTTP del JDK.** Comprobar en el código de OpenJDK 21 que
  el cliente no limita las conexiones activas por destino, y medir, con k6 al nivel máximo, que
  el orquestador REST abre hacia cada worker tantas conexiones como llamadas simultáneas: en la
  medición de esta corrección, 10 con 10 usuarios virtuales.
- **Descriptores de archivo del contenedor del orquestador.** Leer `Max open files` en
  `/proc/<pid>/limits` del orquestador y comprobar que supera con holgura las conexiones abiertas
  al nivel máximo: las de k6, más, en REST, las que abre hacia los workers.
- **Puertos efímeros.** Leer `net.ipv4.ip_local_port_range` en el espacio de red de k6 y en el del
  orquestador, y comprobar que el rango supera las conexiones salientes al nivel máximo. Con las
  conexiones persistentes, ese consumo queda acotado por la concurrencia y no por el número de
  solicitudes.

La entrada se cierra cuando los tres estén comprobados por encima del nivel máximo, con su
resultado registrado aquí.

---

## 10. Calentamiento previo a la medición

**Estado:** cerrada (15 nov 2026). Método decidido en R3 (5 oct 2026) y concretado en la tarea
4.2.1 (entrada 37); duración fijada en 55 s con `v422` (27 oct 2026) y sustituida por **140 s para
R6** (D7, 15 nov 2026), con el piso absoluto y el diagnóstico extendido de la tarea 5.3.1
(entrada 37); la inactividad de los canales gRPC entre escenarios no se da
**Momento:** R4, réplicas preliminares, para medir la duración del calentamiento; WP 5.2 para
fijarla en los escenarios.

El `DispatcherServlet` se inicializa de forma perezosa en la primera solicitud. Es un costo
único, pero contamina las primeras observaciones de cada corrida. Definir una fase de
calentamiento cuyas observaciones se excluyan del análisis, idéntica en ambas versiones.

**Respaldo empírico (entrada 12).** Las 20 solicitudes de calentamiento de D-140 no bastaron
para que la mediana del camino feliz fuera reproducible: varió un 72 % entre dos corridas del
mismo sistema, sin cambios de código.

**Costos únicos también en el cliente gRPC.** La primera llamada de cada canal paga además la
resolución de la dirección, la conexión y el saludo HTTP/2, y la primera del proceso arranca
el grupo de hilos de Netty. En la tarea 2.3.3, esa primera llamada consumió unos 0,15 s del
deadline antes de salir. Es un motivo más para que la fase de calentamiento sea la misma en
las dos versiones y suficiente para las dos.

**Inactividad de los canales gRPC, para R5.** Tras 20 s sin llamadas, cada canal gRPC cierra
su conexión (D-187). Una pausa mayor entre dos escenarios dejaría los tres canales en reposo,
y la primera solicitud del escenario siguiente pagaría una reconexión. La fase de
calentamiento de cada escenario tiene que cubrirlo.

En REST, el caché de conexiones ociosas y la vida de las conexiones persistentes siguen
siendo valores por defecto, como ya registra C2. La asimetría es, por tanto, de
documentación y no de comportamiento —en gRPC el valor está declarado y en REST no—, y hay
que declararla al redactar R2.

**Arranque en frío en cada cambio de versión (tarea 2.3.5).** Los dos despliegues publican los
mismos puertos del host y no pueden estar levantados a la vez (D-215). Alternar el orden de las
corridas entre versiones, como pide la entrada 21, obliga a bajar un despliegue y levantar el
otro, y cada cambio arranca las cuatro JVM en frío. Los costos únicos de esta entrada se pagan
entonces en cada corrida y no una vez por campaña, y la fase de calentamiento tiene que
dimensionarse para ese caso.

El arranque en sí no difiere de forma apreciable entre versiones. Desde el `up -d` hasta la
primera respuesta correcta: 3,10 – 3,17 s en REST y 3,18 – 3,21 s en gRPC, tres corridas
alternadas de cada una (tabla en la §14 de `decisiones-tomadas.md`). La primera solicitud sí
cuesta algo más en gRPC: llegó unos 0,45 s después de quedar listo el orquestador, frente a unos
0,3 s en REST, con la resolución de unos 60 ms que da el sondeo. Es el costo de la primera
llamada de cada canal que ya describe esta entrada.

**Arranque en frío bajo carga (tarea 4.1.9).** En `v419-grpc-2` (entrada 35), con el orquestador
recién arrancado y k6 con 10 usuarios virtuales, hubo 806 respuestas en el primer segundo y 12 554
por segundo de media en los primeros 10 s, frente a unas 27 700 por segundo al final de la corrida.
Es un dato de partida para la duración del calentamiento, que se fija con las réplicas
preliminares de WP 4.2.

**Decisión (R3, 5 oct 2026).** Las observaciones se guardan completas, calentamiento incluido,
y la fase de cada una se determina en el análisis. La duración del calentamiento se fija con el
método de eliminación de datos iniciales de Jain (1991, pp. 424–426) sobre las réplicas
preliminares de R4, y se aplica igual en las dos versiones a partir de R5. Se descarta también
el tramo final de cada corrida (p. 429). Jain presenta estos métodos para simulación; su uso
sobre corridas medidas se declara como adaptación.

**Método concretado en la tarea 4.2.1 (decisión del autor, 26 oct 2026).** Trayectorias por
segundos desde L0 del tiempo medio de respuesta y de la memoria de cada servicio, promediadas
entre réplicas; regla del codo proporcional al transitorio, con el 99 % de |rc(l_max)|; y el
máximo de los codos de todas las combinaciones, redondeado a un múltiplo de 5 s. Está en la
entrada 37, decisión 5, y lo calcula `measurement/analyze_series.py`.

**Duración fijada: 55 s, para R5 y R6 (decisión del autor, 27 oct 2026).** La sesión `v422`, con
N = 1, 10 y 50, tres réplicas y trayectorias de 90 s, dio codos de R de 13 a 27 s y de la memoria
de 16 a 54 s; el máximo, 54 s, da 55 s por la regla tal como se fijó antes de la sesión, sin
cambiarla a la vista de los datos. El cierre se mantiene en 10 s. Los codos y lo que los produce
están en la entrada 37. Se aplica igual en las dos versiones; si R5 elige niveles fuera de 1–50,
se vuelve a comprobar (entrada 37, limitación de la decisión 6).


**Duración para R6: 140 s (D7, 15 nov 2026).** Sustituye a los 55 s de `v422`. La fijan la regla
del codo con el piso absoluto de la tarea 5.3.1 y el diagnóstico extendido de las sesiones `v533` y
`v534`: el codo más tardío es el de la memoria de pricing en gRPC con N = 1 y payload grande, 138 s.
El procedimiento y los datos están en la entrada 37. El cierre se mantiene en 10 s.

**Inactividad de los canales gRPC entre escenarios: no se da.** Cada corrida levanta los servicios
desde cero y los baja al terminar (anexo H, H.5.2; registro de ejecución, pasos 1 y 12), de modo que
ningún canal queda en reposo entre dos escenarios. Los costos de la primera llamada de cada canal
caen siempre dentro del calentamiento de su propia corrida.

---

## 11. Composición de los datos experimentales

**Estado:** cerrada en la tarea 5.2.2 (15 nov 2026): niveles definidos por contenido lógico
(entrada 3); criterio enunciado; tamaños de cada nivel medidos con su margen, con la herramienta
de `ef64083`. El tipo Protobuf de `productId` quedó fijado en la tarea 2.3.2
**Momento:** tarea 5.2.2, junto con la definición de los tamaños de payload.

Durante la tarea 2.1.3 quedaron fijados los valores que determinan el tamaño y la forma de
las respuestas: longitud de texto en 32 caracteres, códigos de ancho constante para
`category` y `warehouse`, `availableQuantity` siempre de tres dígitos, `basePrice` entero y
`discount` restringido a {0,00 · 0,25 · 0,50}.

Cada valor está justificado individualmente, pero en conjunto constituyen un parámetro del
experimento y no un detalle de implementación. Deben consolidarse y justificarse
explícitamente en el documento, en lugar de heredarse por defecto de la implementación.

**Caso que requiere mención en limitaciones.** La restricción de `discount` a fracciones
binarias exactas evita que `finalPrice` arrastre residuo de coma flotante. Sin ella, JSON
serializaría valores como `123.30000000000001` —texto de longitud variable— mientras
Protobuf codifica todo `double` en ocho bytes fijos, de modo que la diferencia de tamaño
entre formatos dependería de los valores elegidos como datos de prueba.

La decisión es correcta como control experimental, pero elimina una fuente real de
verbosidad de JSON que sí aparece en sistemas productivos. El estudio no captura ese
componente de la diferencia entre formatos.

**El tamaño de la respuesta no es hoy completamente independiente del `productId`.** El
diseño de la generación fija la longitud de los cuatro campos de texto, y
`availableQuantity` tiene siempre tres dígitos, pero quedan dos fuentes de variación
acotada:

- **El propio `productId`**, que viaja en la respuesta y ocupa tantos caracteres como
  dígitos tenga.
- **`basePrice`, `discount` y `finalPrice`**, cuya representación decimal varía en longitud
  según el rango del precio base y según el descuento que corresponda al identificador.

**Magnitud medida.** Tamaño en bytes del cuerpo de la respuesta del orquestador para los
diez identificadores del conjunto de respuestas de referencia, medido sobre el sistema
desplegado. Los cuerpos son ASCII puro, de modo que el número de caracteres coincide con el
número de bytes:

| `productId` | Dígitos | `basePrice` | `discount` | `finalPrice` | Total |
|---|---|---|---|---|---|
| 1 | 1 | 4 | 4 | 4 | **231** |
| 8 | 1 | 4 | 3 | 3 | **229** |
| 42 | 2 | 4 | 3 | 4 | **231** |
| 999 | 3 | 4 | 3 | 4 | **232** |
| 1 001 | 4 | 4 | 3 | 4 | **233** |
| 65 536 | 5 | 5 | 4 | 5 | **237** |
| 1 000 000 | 7 | 5 | 4 | 4 | **238** |
| 123 456 789 | 9 | 5 | 3 | 5 | **240** |
| 123 456 789 012 | 12 | 5 | 3 | 5 | **243** |
| 9 223 372 036 854 775 807 | 19 | 4 | 4 | 5 | **250** |

Descomposición: la parte invariante del cuerpo mide **exactamente 215 bytes** en las diez
respuestas. Sobre ella, el `productId` aporta entre 1 y 19 bytes —18 de amplitud— y el trío
`basePrice` + `discount` + `finalPrice` entre 10 y 14 bytes, 4 de amplitud.
`availableQuantity` aporta 3 bytes invariables, lo que confirma que la restricción al rango
[100, 999] cumple su función.

El resultado es un cuerpo de **229 a 250 bytes** en este conjunto, una variación de 21 bytes
sobre unos 240, cerca del 9 %. Con identificadores de magnitud comparable la variación cae a
unos pocos bytes: entre `productId` 1 y 1 001 la diferencia es de 2 bytes.

**Dos salvedades sobre estas cifras.** Corresponden a los diez identificadores del conjunto
de referencia, elegidos precisamente para abarcar todo el rango de magnitudes, de modo que
la amplitud de 21 bytes es la del caso más desfavorable y no la de un escenario de carga
realista. Y miden el cuerpo de la respuesta: el orquestador la transmite con
`Transfer-Encoding: chunked`, según lo registrado en la entrada 8, por lo que los bytes que
realmente circulan por la red superan estas cifras en el troceado.

**Consecuencia para la tarea 5.2.2.** Al definir los tamaños de payload:

1. **Los identificadores de cada nivel deben acotarse a magnitudes similares.** Si un nivel
   mezclara identificadores de uno y de diecinueve dígitos, el tamaño de payload dejaría de
   ser constante dentro del propio nivel y la variable que el nivel pretende fijar quedaría
   sin fijar.
2. **El tamaño en bytes de cada nivel, en cada versión, debe reportarse como un valor con su
   margen, no como una cifra exacta.** Decir «230 bytes» sería falso para cualquier nivel;
   decir «230 ± 3 bytes en la versión REST» es comprobable y sostiene la afirmación. Es un
   resultado medido, no la definición del nivel: ver el bloque siguiente.

**El criterio que decidió qué campos tienen tamaño fijo nunca se enunció: se aplicó de
hecho.** Consistió en eliminar la variación no acotada —textos de longitud arbitraria,
residuos de coma flotante capaces de alargar un número hasta diecisiete dígitos— y aceptar la
acotada.

La medición anterior lo respalda. Sobre 215 bytes invariantes, el `productId` aporta hasta 18
bytes de amplitud y el trío `basePrice` + `discount` + `finalPrice` solo 4. Fijar el ancho de
`basePrice` o de `discount` tendría, por tanto, un efecto marginal, mientras que el término
dominante no puede fijarse sin romper el contrato de datos del Anexo D: `productId` es un
`Long` en la Tabla D.2.

**A hacer:** enunciar este criterio explícitamente al redactar la tarea 5.2.2, en lugar de
dejar que se infiera de los valores elegidos.

**Los niveles de tamaño de payload se definen por contenido lógico, no por bytes en el
cable.** El mismo `productId` aporta un número distinto de bytes en cada versión. JSON lo
escribe como texto decimal, un byte por dígito; Protobuf lo codifica como entero de longitud
variable, un byte por cada siete bits. Las dos curvas crecen de forma distinta con la
magnitud del identificador:

| Valor de `productId` | JSON, texto decimal | Protobuf, entero de longitud variable |
|---|---|---|
| 42 | 2 bytes | 1 byte |
| 1 000 000 | 7 bytes | 3 bytes |
| 9 223 372 036 854 775 807 | 19 bytes | 9 bytes |

Las cifras corresponden al valor del campo, sin la clave de JSON ni la etiqueta de campo de
Protobuf.

De ahí que **los bytes reales de cada versión sean un resultado a reportar, no un parámetro a
igualar.** Igualarlos —ajustando el contenido de una versión hasta que ocupe lo mismo que la
otra— anularía parte de la diferencia que el experimento pretende medir: la eficiencia de
codificación es precisamente una de las cosas que distinguen a los dos formatos. Un nivel de
tamaño fija qué datos se transportan; cuánto ocupan en cada versión es lo que se observa.

*Tipo en el `.proto`:* `productId` se declara como `int64`, la correspondencia habitual de
`Long` (D-157 en `decisiones-tomadas.md`). Declarado como `fixed64` ocuparía ocho bytes
constantes y la segunda curva sería plana. El punto quedó cerrado en la tarea 2.3.2: la tabla
describe el sistema tal como está.

**Elisión de los valores cero: otra fuente de variación del tamaño, solo en gRPC.** Con
presencia implícita (D-158), Protobuf no transmite un campo que vale su valor cero. En este
sistema eso afecta a `discount` cuando vale 0,00: el campo desaparece del mensaje, y con él su
etiqueta de un byte y sus ocho bytes de valor. Medido sobre el código generado, el mensaje
serializado de pricing, sin el encuadre de gRPC ni de HTTP/2, ocupa 29 bytes con `productId` 1
y descuento 0,25, y 20 bytes con `productId` 42 y descuento 0,00. La diferencia, 9 bytes, es
exactamente ese campo. Cuatro de los diez identificadores del conjunto de referencia tienen
descuento 0,00.

La versión REST no tiene equivalente: Jackson escribe `"discount":0.0` como cualquier otro
valor, y la variación de ese campo en JSON es solo la de la longitud del número, ya recogida en
la tabla de tamaños medidos. Con los generadores actuales ningún otro campo alcanza su valor
cero: cantidades y precios nunca son cero y los textos nunca están vacíos. La excepción sería
`productId` si se solicitara el identificador 0, que no está en el conjunto de referencia: la
solicitud quedaría vacía, cero bytes.

**Consecuencia para la tarea 5.2.2:** el margen con que se reporte el tamaño de cada nivel en
la versión gRPC debe incluir esta elisión, que depende del descuento que corresponda a cada
identificador.


**Cierre (tarea 5.2.2, 15 nov 2026).**

- **Criterio, enunciado.** Se elimina la variación no acotada —textos de longitud arbitraria,
  residuos de coma flotante— y se acepta la acotada, que no puede fijarse sin romper el contrato de
  datos del Anexo D: el `productId` y la representación de los precios.
- **Los niveles se definen por contenido lógico**, el Δ de la entrada 3, y no por bytes en el
  cable. Los bytes de cada versión son un resultado que se informa con su margen.
- **Identificadores de magnitud acotada:** de 1 a 1000 en la campaña (entrada 24). Dentro de cada
  nivel, el `productId` aporta como mucho 4 bytes en JSON.
- **Tamaños medidos.** `measurement/message-sizes` (`ef64083`) serializa los tres DTO de los workers
  con Jackson, como los workers REST, y con Protobuf, como los gRPC. Lo hace para los diez
  identificadores del conjunto de referencia, que abarcan de 1 a 19 dígitos, de modo que el margen
  es el del caso más desfavorable. Cuerpo del mensaje, en bytes (mínimo / media / máximo):

| DTO | Formato | pequeno | mediano | grande |
|---|---|---|---|---|
| Catalog | JSON | 132 / 137,3 / 150 | 10 132 / 10 137,3 / 10 150 | 100 132 / 100 137,3 / 100 150 |
| Catalog | Protobuf | 84 / 86,2 / 92 | 10 085 / 10 087,2 / 10 093 | 100 086 / 100 088,2 / 100 094 |
| Inventory | JSON | 63 / 68,3 / 81 | 10 063 / 10 068,3 / 10 081 | 100 063 / 100 068,3 / 100 081 |
| Inventory | Protobuf | 15 / 17,8 / 23 | 10 016 / 10 018,8 / 10 024 | 100 017 / 100 019,8 / 100 025 |
| Pricing | JSON | 64 / 71,4 / 85 | igual | igual |
| Pricing | Protobuf | 20 / 27,6 / 37 | igual | igual |

- **Qué incluyen y qué no.** El margen de pricing en Protobuf incluye la elisión de `discount`
  cuando vale 0,00. Los tamaños son del cuerpo, sin el troceado de REST (entrada 8) ni el prefijo
  de 5 bytes y los marcos de gRPC.
- **Comprobación contra el sistema.** Los 90 cuerpos de los workers REST desplegados, tres niveles
  por diez identificadores por tres workers, midieron exactamente lo que da la herramienta (sobre
  `ef64083`).
- **Tramo del orquestador a k6.** Lo mide `data_received` de k6, y es HTTP/REST en las dos
  versiones (`bytes_k6.csv` de la serie `v532`). Bytes por respuesta, mínimo / media / máximo,
  iguales en las dos versiones:
  - pequeno: 354 / 359,14 / 361;
  - mediano: 20 371 / 20 376,14 / 20 378;
  - grande: 200 547 / 200 552,14 / 200 554.

---

## 12. Expectativa de resultados con payloads pequeños

**Estado:** anotación para la discusión de resultados
**Momento:** capítulo de análisis (R6).

Las respuestas actuales miden entre 64 y 133 bytes. A ese tamaño, Kamiński et al. (2023)
reportan que gRPC transfiere más bytes que REST debido al overhead de cabeceras de control
de HTTP/2, y Pava Díaz et al. (2025) indican que la ventaja de Protobuf se materializa
solo cuando el volumen de datos justifica el costo fijo del protocolo.

Es previsible, por tanto, que en el escenario de payload pequeño gRPC no muestre ventaja o
resulte desfavorable. Sería un resultado consistente con la literatura y no un defecto de
implementación.

**Ampliación con las mediciones de la suite.** Medianas de 50 repeticiones sobre el sistema
desplegado, en milisegundos, en las dos corridas de la suite sobre la versión REST: la de WP
2.2 y la que cerró la tarea 2.3.2. Entre las dos no cambió el código de los servicios: solo la
línea de Maven de los cuatro `Dockerfile`, que pasó a activar el perfil `rest`.

| Medida | 14 sep 2026 | 28 sep 2026 |
|---|---|---|
| `catalog-service` | 1,333 | 1,012 |
| `inventory-service` | 0,670 | 0,984 |
| `pricing-service` | 0,724 | 0,937 |
| Suma de las tres en secuencia | 2,726 | 2,933 |
| Orquestador, una solicitud completa | 3,720 | 6,383 |
| Sobrecoste propio del orquestador | 2,387 | 5,371 |

El sobrecoste propio es la mediana del orquestador menos la de la llamada más lenta.

**Procedencia de las medianas por worker.** Las filas de `catalog-service`, `inventory-service`
y `pricing-service`, y las dos que se derivan de ellas, las produjo una medición de diagnóstico
que la suite ya no realiza: llamaba a cada worker directamente por HTTP/JSON, y se retiró en la
tarea 2.4.1 porque no podía aplicarse a la versión gRPC (entrada 23). **No se pueden reproducir
con la suite actual**, y que no aparezcan en una corrida posterior no indica que algo se haya
roto. La mediana del orquestador sí se sigue midiendo, en las dos versiones.

El dato que importa para la discusión: **el sobrecoste fijo del orquestador es del mismo
orden que la latencia de las tres llamadas internas juntas, o mayor.** Recepción en Tomcat,
dos conversiones de Jackson y la propia pila de cliente HTTP cuestan tanto como todo el
scatter-gather que envuelven. **El hallazgo es esa magnitud, no el valor absoluto**, que
cambió de una corrida a otra.

Con payloads de este tamaño, por tanto, no solo cabe esperar que gRPC no muestre ventaja:
buena parte del tiempo de respuesta medido desde k6 no será atribuible al protocolo en
ninguna de las dos versiones. Ver la entrada 23, que trata de cómo aislarlo.

**La medida no fue reproducible entre corridas.** La mediana del orquestador varió un 72 %
entre las dos, de 3,720 a 6,383 ms, sobre el mismo sistema y sin cambios de código. Una
variación de ese tamaño entre dos corridas del mismo sistema es mayor que varias de las
diferencias entre REST y gRPC que el corpus reporta para payloads pequeños. **Pendiente de
cita:** esta comparación con el corpus se afirmó de memoria, y los artículos no están en el
repositorio; hay que respaldarla con las cifras y las referencias antes de usarla en el
documento. Dos consecuencias:

- Respalda empíricamente la entrada 10: las 20 solicitudes de calentamiento de D-140 no
  bastaron para que la medida fuera reproducible.
- Respalda la entrada 21: una deriva de esa magnitud, alineada con la variable en estudio,
  sería indistinguible de un efecto del protocolo.

**Salvedad sobre estas cifras.** Se tomaron desde el host, atravesando los puertos
publicados, no desde dentro de la red de Compose. Sirven para establecer el orden de
magnitud del fenómeno, no como valor definitivo del sobrecoste.

**Mediana del orquestador en las corridas de la tarea 2.4.1, sobre `1061a27`.** 5,170 ms en REST
y 4,633 ms en gRPC, una corrida de cada versión, con el mismo método y el mismo día. No son una
comparación entre protocolos: una sola corrida por versión, tomada desde el host, con la
variación del 72 % entre corridas que registra esta misma entrada. Se anotan como puntos
adicionales de la serie, no como resultado.

---

## 13. Ubicación del generador de carga

**Estado:** decidido en R4 (14 oct 2026) y aplicado en la tarea 4.1.9, verificado sobre `d4640bd`
(entrada 35)
**Momento:** WP 4.1, junto con los límites de recursos.

Debe decidirse si k6 se ejecuta en el host o como un contenedor más dentro de la red de
Compose. La decisión afecta dos cosas: el camino de red que recorre la solicitud externa, y
la contención de CPU con los servicios medidos.

Ejecutar k6 en el host implica que compite por la misma CPU que los contenedores cuyo
consumo se está midiendo. Todo el experimento corre en una sola máquina, condición que
Vairam et al. (2026) declaran explícitamente como amenaza a la validez de su propio
estudio, de modo que corresponde documentar cómo se mitiga.

Cualquiera sea la elección, debe ser idéntica en ambas versiones y quedar declarada.

**Decisión (R4, 14 oct 2026).** k6 corre como un contenedor más en la red de Compose, con las
CPU 12–15 (núcleos P 6 y 7; entrada 5), y llega al orquestador por su nombre de servicio, sin
puertos publicados ni `docker-proxy`. Así la solicitud externa recorre el mismo tipo de camino
que las internas —de un contenedor a otro por la red de Compose—, y la CPU del generador queda
en su propio cgroup, medida y separada de la de los servicios. Lo mismo vale para Prometheus,
con las CPU 6–7 (tarea 4.1.7). Se aplica en la tarea 4.1.9.

La amenaza que declaran Vairam et al. (2026), un único equipo para todo el experimento, **se
acota, no se elimina**: los conjuntos de CPU reparten los núcleos, pero no la caché compartida,
ni el ancho de banda de memoria, ni la pila de red del kernel (entrada 21).

**Aplicación (tarea 4.1.9).** El servicio `k6` de `deploy/compose.common.yml`, heredado por los
dos despliegues, corre en el perfil `medicion` con las CPU 12–15, en la red del despliegue y sin
puertos publicados, y alcanza a `orchestrator-service:8080` por su nombre. En la verificación, el
lector leyó su CPU en su propio cgroup, junto con la de los servicios: entre 1,0 y 2,6 CPU con 10
usuarios virtuales. Esa cifra plantea su propio riesgo de saturación, registrado en la entrada 35.
Hay una vía de contención que los conjuntos de CPU no cubren: la escritura a disco de k6, que el
kernel vacía en hilos no atados a ningún núcleo (entrada 35).

---

## 14. Fijación de hilos virtuales en la ruta caliente

**Estado:** cerrada (15 nov 2026). Diagnóstico del 9 nov 2026, sobre `bc893a5` y con el análisis
de `da68b1e`: no hay fijación por *park* en ninguna versión, y la compensación de los workers REST
queda explicada (entrada 19). La variante (b2) se aplicó en `8eb5696`, se ensayó en `v531`, triplicó
la demanda de CPU del orquestador REST con N = 50 y se revirtió en `29a3534`; `v532` reproduce
`v422`. La contención de monitores del orquestador REST queda como limitación
**Momento:** antes de las corridas de R6. El plan de R4 (13 oct 2026) no la incluye en la
validación de R4. Diagnóstico ejecutado el 9 nov 2026; la variante (b2), en la tarea que implementa el mecanismo de variación del tamaño de payload (entrada 3),
y su comprobación, en la sesión de verificación previa a la campaña.

Un hilo virtual que se bloquea dentro de un bloque `synchronized` no puede desmontarse de su
portador. El portador queda inutilizado durante toda la espera, y el conjunto de portadores
—dimensionado según los procesadores disponibles— vuelve a comportarse como un pool fijo
pequeño: exactamente el techo que el diseño de concurrencia busca evitar, pero invisible.

Este comportamiento está presente en Java 21 y fue corregido en versiones posteriores de la
JDK. El entorno experimental usa Java 21.

El riesgo es menor de lo que parecía inicialmente: el hilo virtual del fan-out no se bloquea
dentro del código de red, sino esperando el `CompletableFuture` que devuelve `sendAsync`, que
es un punto de bloqueo que la JVM gestiona correctamente. La superficie expuesta es pequeña,
pero no nula.

**Agravante para la comparación:** la versión gRPC usa otra biblioteca de red, de modo que
podría fijar en distinta medida. No sería un techo simétrico sino una diferencia entre
versiones atribuible a la biblioteca y no al protocolo.

**Cómo verificar:** la JVM puede registrar eventos de fijación durante la ejecución. Basta
una corrida de alta concurrencia con ese registro activo, en ambas versiones.

**Lado gRPC (tarea 2.3.3).** Con el stub bloqueante, la llamada entera corre en el hilo
virtual del fan-out, y es ahí donde espera: grpc-java crea para cada llamada un executor sin
hilos propios, y el hilo que llama lo drena mientras espera la respuesta. El punto de bloqueo
concreto a examinar es, por tanto, esa espera del stub (`ThreadlessExecutor#waitAndDrain` en
`ClientCalls`). En el código de grpc-java 1.83.1 es un `LockSupport.park`, sin ningún bloque
`synchronized` en ese camino, que un hilo virtual resuelve desmontándose; la corrida de
verificación sigue siendo necesaria.

Refuerza la equivalencia estructural: en las dos versiones es el hilo virtual del fan-out el
que espera la respuesta. En REST espera el `CompletableFuture` de `sendAsync`; en gRPC, la
espera del stub.

**Pista, no conclusión (tarea 4.1.5).** Tras 20 solicitudes, con los límites definitivos, el
orquestador REST tiene 5 portadores de hilos virtuales y el gRPC 4 (entrada 19). El conjunto de
portadores se dimensiona con las CPU visibles, que son 4 en los dos. Un portador adicional
podría indicar que algún hilo virtual se bloquea en una operación por la que el planificador
compensa creando otro portador. Se verifica en la corrida de diagnóstico de fijación que
describe esta entrada. *No reproducido en el diagnóstico de fijación: con N = 50 el orquestador
REST tuvo 4 portadores, todos creados por demanda. Queda sin explicar; ver la entrada 19.*

**Diagnóstico de fijación (9 nov 2026, sobre `bc893a5`; análisis con `da68b1e`).** Es una corrida
de diagnóstico, no de medición: no pasa por el registro de ejecución ni entra en ninguna serie, y
no aplica la configuración del equipo de las sesiones. Sus tiempos no son medidas: la grabación
JFR, con umbral 0 ms en eventos frecuentes, añade sobrecarga, y mucho mayor en REST (4,9 millones
de eventos) que en gRPC (0,26 millones).

- **Herramientas, en `bc893a5`.** `deploy/diagnostics/compose.pinning.yml` añade a
  `JDK_JAVA_OPTIONS`, sin quitar ningún flag, una grabación JFR por servicio con los ajustes de
  `deploy/diagnostics/pinning.jfc`: `jdk.VirtualThreadPinned`, `jdk.JavaMonitorWait` y
  `jdk.JavaMonitorEnter` con umbral 0 ms y pila; `jdk.ThreadStart` con pila; `jdk.ThreadEnd` y
  `jdk.VirtualThreadSubmitFailed`. `measurement/diagnostics/pinning_run.py` se niega a correr con
  el árbol sucio, con imágenes que no lleven la etiqueta de HEAD o si el override cambia algo más
  que lo previsto; ejecuta las dos versiones y baja el despliegue también ante un fallo o una
  señal. Se descartó `-Djdk.tracePinnedThreads`: imprime cada pila distinta una sola vez y
  escribe en `System.out` dentro de la ruta caliente.
- **Análisis, en `da68b1e`.** `measurement/diagnostics/analyze_pinning.py` lee los eventos de
  bloqueo con la salida de texto de `jfr print`, en flujo; la salida JSON ocupa unos 390 KB por
  evento con 64 marcos, porque repite en cada marco la cadena de cargadores de clases. Comprueba
  que los eventos leídos de cada tipo coinciden con los de `jfr summary`. En `f6f80f2` añade dos
  desgloses de la fase de carga: por nombre de hilo y marco superior, y la presencia en la pila de
  `ChunkedInputFilter` y de `jdk.internal.net.http`. Los resúmenes actuales salen de `f6f80f2`;
  las cifras que ya daba `da68b1e` no cambiaron.
- **Comandos**, desde la raíz del repositorio:

  ```
  python3 measurement/build_images.py
  python3 measurement/diagnostics/pinning_run.py --concurrency 50 --payload base --warmup-s 30 --load-s 60
  python3 measurement/diagnostics/analyze_pinning.py 20261109T060158Z-rest-c50 20261109T060158Z-grpc-c50
  ```

- **Salida**, no versionada: `runs/diag-fijacion/20261109T060158Z-rest-c50/` y
  `runs/diag-fijacion/20261109T060158Z-grpc-c50/`. En cada una, la grabación y la salida de cada
  servicio, la de k6, `hilos.json`, `diagnostico.json`, `registro.log` y el resumen del análisis,
  `resumen.json` y `resumen.md`. Las dos corridas terminaron completas, sin incidencias y sin
  solicitudes fallidas en k6.

**Resultado.**

1. **No hay fijación por *park* en ninguna versión.** Ningún `jdk.VirtualThreadPinned` en los
   ocho servicios, con umbral 0 ms; tampoco `jdk.VirtualThreadSubmitFailed`.
2. **La compensación de los workers REST queda explicada:** es la lectura bloqueante del cuerpo
   en Tomcat, con `Object.wait`. Clasificación (i), en la entrada 19.
3. **La contención de monitores del orquestador REST queda registrada**, con la decisión del
   apartado siguiente.
4. **La pila de `jdk.ThreadStart` de un portador de compensación incluye los marcos del hilo
   virtual que se bloqueó**, comprobado en Temurin 21.0.12 con los portadores de los workers REST:
   `ForkJoinPool.tryCompensate` ← `Blocker.begin` ← `Object.wait` ← el código que esperaba. Su
   `parentThread` es el portador, no el hilo virtual. `jfr print` muestra solo 5 marcos si no se
   le pide más, y con 5 la pila se corta en `beginCompensatedBlock`: el análisis lee 64, la
   profundidad que registra JFR por defecto.

**Contención de monitores en el orquestador REST (hallazgo nuevo).** En la JDK 21, un hilo virtual
que espera un monitor en disputa bloquea su portador, sin compensación y sin generar
`jdk.VirtualThreadPinned`: es una fijación que ese evento no registra, y que sí registra
`jdk.JavaMonitorEnter`. Cifras de la fase de carga, de `resumen.json` (`da68b1e`), frente a la
capacidad de los 4 portadores durante la carga (4 CPU × 60,117 s = 240,5 CPU·s en REST y
4 × 60,252 s = 241,0 CPU·s en gRPC). **Están infladas por la grabación: no son medidas.**

| Esperas en la fase de carga | Orquestador REST | Orquestador gRPC |
|---|---|---|
| En hilos virtuales | 290 333; mediana 0,007 ms, p99 1,69 ms, máx. 6,39 ms; total 16,73 s, el 7,0 % de la capacidad de los portadores | 1 867; mediana 0,0004 ms, p99 1,0 ms, máx. 4,23 ms; total 0,090 s, el 0,04 % |
| En hilos de plataforma | 758 630; total 11,46 s | 180 957; total 1,70 s |

En hilos de plataforma la espera no ocupa portadores: el total se da solo como escala.

- **Mecanismo, observado.** El monitor es un `java.lang.Object`, y casi todas las esperas ocurren
  en `sun.nio.ch.EPollSelectorImpl`: `wakeup` en hilos virtuales (392 590 en toda la corrida) y
  `clearInterrupt` en hilos de plataforma (980 387), con pilas formadas solo por marcos del JDK,
  de `jdk.internal.net.http`. Desglose por nombre de hilo en la fase de carga, de `resumen.json`
  (`f6f80f2`, `por_hilo_y_marco_superior`): `wakeup` en los hilos virtuales
  sin nombre del executor compartido, 289 715 esperas y 16,70 s; `clearInterrupt` en
  `HttpClient-N-SelectorManager`, 686 725 y 10,74 s; en el Poller de Tomcat, que atiende a k6,
  71 897 y 0,72 s; y desde el propio fan-out (`RestXxxClient` → Spring → `sendAsync` → `wakeup`),
  579 y 30 ms.
- **Inferencia.** En el código de la JDK 21 (Corretto 21.0.9, `src.zip`), `wakeup` y
  `clearInterrupt` sincronizan sobre el mismo campo, `interruptLock`; que sea igual en Temurin
  21.0.12 es inferencia. Los hilos virtuales que esperan son, sobre todo, las tareas internas del
  `HttpClient`, que corren en hilos virtuales porque `OrchestratorConfiguration` le pasa el
  executor de hilos virtuales, y disputan el cerrojo con el hilo del selector.
- **No creó portadores:** los 4 del orquestador REST se crearon por demanda. No explica el
  crecimiento de la entrada 19; es un efecto aparte.
- **gRPC.** Las esperas en hilos virtuales son de Netty
  (`PooledByteBufAllocator$PoolThreadLocalCache.initialValue`: 1 754 y 85 ms en la carga), con los
  stubs generados debajo; las de plataforma, del Poller de Tomcat.
- **Clasificación.** REST: (i), asimetría de la pila de red —el cliente de la JDK frente a
  grpc-java/Netty— sin código propio que tome el monitor, con dos salvedades: es fijación sin
  compensación, no compensación, y cae en hilos virtuales por la configuración del executor del
  orquestador. gRPC: (i), despreciable. El límite de 64 marcos no impide decidir: hay 17 pilas
  truncadas en REST y 40 en gRPC, de 1,48 millones y 258 000, y el marco que toma el monitor
  está siempre.

**Decisión (9 nov 2026): variante (b2).** Las dos bibliotecas cliente pasan a su executor por
defecto: el `HttpClient` del orquestador REST deja de recibir el executor de hilos virtuales, y
el canal gRPC deja de recibirlo con `builder.executor`. El executor de hilos virtuales queda solo
para el fan-out, en las dos versiones. La regla:

> **Cada biblioteca cliente con sus hilos internos por defecto, y el fan-out en hilos virtuales,
> igual en REST y en gRPC.**

Se implementa en la tarea que implementa el mecanismo de variación del tamaño de payload (entrada 3), no en esta, y en esa misma tarea se actualizan los Javadoc
de las dos `OrchestratorConfiguration`.

- **Executor por defecto del `HttpClient`, verificado en el código de la JDK 21** (Corretto
  21.0.9, `jdk/internal/net/http/HttpClientImpl.java`, líneas 467–473):

  ```java
  Executor ex = builder.executor;
  if (ex == null) {
      ex = Executors.newCachedThreadPool(new DefaultThreadFactory(id));
      isDefaultExecutor = true;
  } else {
      isDefaultExecutor = false;
  }
  ```

  `DefaultThreadFactory` crea hilos de plataforma *daemon* con el nombre
  `HttpClient-<id>-Worker-<n>`, y `Executors.newCachedThreadPool` es un `ThreadPoolExecutor` de 0
  a `Integer.MAX_VALUE` hilos, retirados a los 60 s sin uso: un pool en caché sin techo, no un
  pool de tamaño fijo. Esta verificación contradice la premisa con la que el Javadoc de
  `OrchestratorConfiguration` justificaba el executor de hilos virtuales, y que ahora se revierte:
  corrección documental C5.
- **En gRPC el cambio no debería alterar el comportamiento:** con stubs bloqueantes, grpc-java da
  a cada llamada su propio executor, y el del canal no se usa (Javadoc del orquestador gRPC).
  *Inferencia*; lo comprobará la sesión de verificación previa a la campaña.
- **La sesión de verificación previa a la campaña añade las dos versiones con el nivel de payload
  pequeño, idéntico a las respuestas actuales, en N = 1 y N = 50, con 3 réplicas,** porque `v422` ya no
  describe exactamente la configuración de ninguna de las dos.


*La variante (b2) se revirtió el 15 nov 2026: ver el bloque siguiente.*

**Resultado de la variante (b2) y reversión (tarea 5.3.1, 15 nov 2026).**

- **Aplicada en `8eb5696`** y ensayada en la sesión `v531`, sobre `ef64083`.
- **Triplicó la demanda de CPU del orquestador REST con N = 50 y payload pequeño:** de 0,627 ms por
  solicitud en `v422` a 1,856 en `v531`. El throughput cayó de 6 287 a 1 930 respuestas por
  segundo. gRPC no cambió: 16 775 y 16 882 respuestas por segundo, y 0,215 y 0,214 ms por solicitud.
- **El mecanismo, en el paso 10 de los metadatos: los hilos `HttpClient-*-Worker` del orquestador
  REST.** Hay 0 en `v422`, y en `v531` 9–11 con N = 1 y 143–154 con N = 50, unos 50 por cliente. Es
  el pool en caché que el `HttpClient` usa cuando no recibe executor (corrección C5): no tiene
  techo, y con N = 50 llega a unos 50 hilos de plataforma por cliente, tantos como usuarios
  virtuales.
- **Revertida en `29a3534`.** Las dos bibliotecas cliente vuelven a recibir el executor de hilos
  virtuales del fan-out, la configuración de `8023451`. El diff de las dos
  `OrchestratorConfiguration` contra `8023451` es vacío fuera de los comentarios.
- **`v532`, sobre `3cb3f3a`, reproduce `v422`** con payload pequeño, y vuelve a haber 0 hilos
  Worker en las 18 corridas REST.

| Celda REST, payload pequeño | `v422`, respuestas/s | `v532`, respuestas/s | `v422`, ms/sol. | `v532`, ms/sol. |
|---|---|---|---|---|
| N = 1 | 2 142 | 2 169 | 0,938 | 0,914 |
| N = 50 | 6 287 | 6 332 | 0,627 | 0,623 |

- **La contención de monitores del orquestador REST queda como limitación.** Es la del hallazgo del
  diagnóstico de fijación: esperas de un monitor del selector del `HttpClient` en hilos virtuales,
  que en la JDK 21 bloquean su portador. Su cota superior es la cifra del JFR: 16,73 s de espera en
  hilos virtuales durante la fase de carga, el 7,0 % de la capacidad de los portadores. Es una cota
  superior porque la grabación, con umbral de 0 ms, infla las esperas. Se declara junto con las
  asimetrías de la pila de red (entradas 2 y 19).
- **La corrección C5 se mantiene.** El executor por defecto del `HttpClient` es un pool en caché y
  no un techo fijo. El Javadoc restituido conserva esa corrección. Lo que cambia es el motivo de pasar
  el executor del fan-out: ya no es evitar un techo, sino que sin él aparecen los hilos Worker.

---

## 15. Semántica exacta del timeout de lectura

**Estado:** pendiente de verificación
**Momento:** redacción del capítulo R2.

`JdkClientHttpRequestFactory` recibe un timeout de lectura, pero no está confirmado si lo
aplica como plazo total desde el envío de la petición o como inactividad entre lecturas
sucesivas. La diferencia importa para describir el mecanismo correctamente en el documento y
para argumentar su equivalencia con el de la versión gRPC.

**Cómo verificar:** revisar el código fuente de la clase en la versión de Spring en uso.

**Segunda verificación, sobre el mismo cliente: qué ocurre con la conexión tras un timeout.**
Confirmar si el cliente HTTP de la JDK cierra la conexión cuando abandona una solicitud por
timeout. De ello depende la diferencia residual que registra la entrada 16: con HTTP/1.1 es
probable que el cliente deba cerrar la conexión y abrir una nueva para las solicitudes
siguientes, mientras que HTTP/2 solo cancela el flujo y conserva la conexión.

**Relación con la entrada 9.** Cada conexión cerrada y reabierta consume un puerto efímero
nuevo, y el lado que cierra retiene el puerto anterior durante un tiempo antes de liberarlo.
Con timeouts frecuentes bajo carga, ese consumo acercaría el sistema al tope de puertos
efímeros, uno de los cuatro que la entrada 9 deja sin verificar.

**Cómo verificar:** provocar un timeout con `docker pause`, como hace ya la suite de extremo a
extremo, y observar si la conexión del orquestador con el worker congelado se cierra y se
abre una nueva al restaurarlo.

---

## 16. No equivalencia entre el timeout REST y el deadline gRPC

**Estado:** decidida con una condición; deadline aplicado en la tarea 2.3.3 y condición de los
workers en la 2.3.4; mitigación decidida en R3 (5 oct 2026) y documentada en el anexo H;
verificación del cliente REST pendiente (entrada 15)
**Momento:** R3 para la mitigación, ya decidida; antes de las corridas de R6 para la
verificación del cliente REST (entrada 15).

`CLAUDE.md` exige timeouts idénticos en ambas versiones. Fijar el mismo número **no cumple
ese requisito**, porque los mecanismos no son equivalentes.

La versión REST usa dos plazos independientes —conexión y lectura— que operan solo en el
cliente. gRPC usa un *deadline*: un plazo único, total, que además se propaga al servidor, de
modo que el worker puede enterarse de que el plazo venció y abandonar el trabajo.

La consecuencia es asimétrica bajo condiciones de fallo. En la versión REST, un worker que
excede el timeout sigue procesando y consumiendo CPU para producir una respuesta que nadie
leerá. En la versión gRPC ese trabajo podría cancelarse. Las dos versiones consumirían
recursos de forma distinta por la semántica del mecanismo de plazos, no por el rendimiento
del protocolo.

**Decisión: se acepta la no equivalencia, con una condición.**

- **Deadline de 10 s en gRPC**, igual al timeout de lectura de la versión REST.
- **Sin comprobaciones de cancelación en los workers**, de modo que en ambas versiones el
  worker completa su trabajo aunque el cliente ya se haya rendido. Ese trabajo es de
  microsegundos en las dos.

**La asimetría no queda restringida a corridas inválidas**, contra lo que esta entrada
afirmaba en su redacción anterior. Una corrida con timeouts por debajo del umbral de tasa de
error es válida. La diferencia residual relevante está en el manejo de conexiones: con
HTTP/1.1 es probable que el cliente deba cerrar la conexión tras abandonar una solicitud,
obligando a abrir una nueva para las siguientes, mientras que HTTP/2 solo cancela el flujo.

**Verificación pendiente:** confirmar ese comportamiento en el cliente de la JDK. Registrada
en la entrada 15, junto con la semántica del timeout de lectura del mismo cliente.

**Mitigación, a definir en R3 o R5:** contar los timeouts de cada corrida por separado del
resto de errores, y tratar como no válida —o reportar aparte— toda corrida que contenga
alguno. Con un timeout de 10 s frente a latencias de milisegundos, un timeout indica
saturación patológica, de modo que la exclusión tiene un costo prácticamente nulo.

**Argumento adicional para la mitigación (tarea 2.4.1).** Con un worker detenido dentro de la
red de Compose, una solicitud le cuesta a REST el timeout completo —unos 10 s durante los que
retiene un hilo virtual y una conexión— y a gRPC unos 30 ms (entrada 30, escenario C). Es lo
contrario de lo que este registro afirmaba hasta la tarea 2.3.3, cuya medición se tomó en otro
escenario. Refuerza la mitigación: una corrida con timeouts no solo mide otra cosa que el
régimen normal, sino que mide otra cosa **distinta en cada versión**, porque el mismo fallo
retiene recursos durante 10 s en una y durante milisegundos en la otra. Es un motivo más para
contar los timeouts aparte y excluir, o reportar por separado, las corridas que los contengan.

**Nota adicional:** el timeout de conexión solo se paga al abrir conexiones nuevas, es decir,
durante la rampa inicial de cada escenario. Es una razón más a favor de la fase de
calentamiento de la entrada 10.

**Deadline aplicado y comprobado (tarea 2.3.3).** El orquestador gRPC toma el deadline de la
propiedad de cada canal, que lee `scattergather.timeout` (D-179), y el soporte lo calcula en
cada llamada. Comprobado con workers simulados que completan el saludo HTTP/2 y no responden
nunca: tres solicitudes, iniciadas más de 10 s después de crear los stubs, fallaron con 502 a
los 10,06 s cada una, y en la red cada llamada llevó su propia cabecera `grpc-timeout` de unos
10 s. Dos hechos más de esa misma prueba:

- **El deadline cubre también la conexión.** La primera llamada de cada canal salió con 9,85 s
  de plazo: los 0,15 s restantes se consumieron en abrir la conexión. En REST el timeout de
  conexión y el de lectura son plazos separados de 10 s cada uno, de modo que, en el peor
  caso, una llamada que tenga que abrir conexión puede tardar hasta 20 s en fallar.
- **Al vencer el deadline, HTTP/2 solo cancela el flujo.** El cliente envió RST_STREAM y siguió
  usando la misma conexión para las llamadas siguientes: una conexión por worker en toda la
  prueba. Confirma, del lado gRPC, la diferencia residual descrita arriba; el lado REST sigue
  pendiente en la entrada 15.

**Condición de los workers aplicada (tarea 2.3.4).** Los workers gRPC no consultan si la
llamada fue cancelada: es una omisión deliberada, registrada como tal (D-198). Cuando el
deadline del cliente vence, el worker termina igualmente su trabajo, y grpc-java descarta en
silencio la respuesta de una llamada unaria cancelada, sin lanzar ningún error. El
comportamiento es el mismo que en REST, donde el worker no tiene forma de enterarse.

**Mitigación decidida (R3, 5 oct 2026).** Toda corrida con al menos un timeout se invalida, se
repite y queda registrada en el reporte de ejecución con su causa. Los timeouts se cuentan
aparte del resto de fallos dentro del orquestador (entrada 23): el 502 sin cuerpo (D-057) no
permite distinguirlos desde k6. La regla se fija antes de la campaña para que repetir corridas
no introduzca un sesgo de selección; si una versión invalida más corridas que la otra, esa
diferencia se reporta como resultado.

---

## 17. Deriva temporal del artefacto `domain`

**Estado:** resuelta en la tarea 6.1.1 (16 nov 2026): `domain` congelado en A2 = `98d92ec` y
equivalencia verificada sobre esa revisión; `outputTimestamp` fijado en R4 (13 oct 2026) y
comprobado en la tarea 4.1.10 sobre `b06037f`
**Momento:** antes del inicio de la campaña de medición (R6), para congelar `domain` y verificar
la equivalencia sobre la revisión congelada.

La afirmación de equivalencia no es «existe un módulo compartido» sino «ambas versiones
ejecutaron el mismo artefacto compilado». Como las corridas REST y las corridas gRPC ocurren
en fechas distintas, cualquier modificación de `domain` entre unas y otras rompe esa
afirmación.

El riesgo es concreto y está en el cronograma: el mecanismo de variación de payload de la
entrada 3 vive en `domain/generator` y se decide en la tarea 5.2.2.

**Regla a adoptar:** fijar la versión de `domain` antes de la campaña, y aceptar que
cualquier cambio posterior invalida las corridas de **ambas** versiones, no de una.

**Evidencia a publicar:** suma de verificación del jar de `domain` usado en cada campaña,
en el anexo. Convierte la afirmación en un hecho comprobable por un tercero. En la misma
línea, el grafo de dependencias entre módulos y la lista de dependencias efectivas de cada
versión —ambos generables con Maven— demuestran que las flechas apuntan hacia `domain` y que
el otro protocolo no está en el classpath.

**Evidencia de R2 publicada (actividad V2.1).** Las tres piezas están en
`verificacion-v2.1.md`, cada una con el comando que la reproduce: el grafo de módulos, las
dependencias efectivas de cada versión y la del artefacto `domain`. Esta última no es la suma
del jar sino la de su contenido. Cada imagen compila `domain` por su cuenta (D-093), y como
ningún POM fija `project.build.outputTimestamp`, los ocho jars tienen sumas distintas, porque
el zip guarda la fecha de cada compilación. Su contenido es idéntico: la misma suma en las
dieciséis copias examinadas, las de las corridas oficiales sobre `1061a27` y las de un clon
limpio.

**`project.build.outputTimestamp` se fija antes de la campaña de R6,** junto con la regla de
congelar `domain`. Con la fecha fijada, el jar sale idéntico byte a byte en cada compilación,
y una sola suma basta para que un tercero verifique el artefacto de la campaña. No se fijó en
V2.1 porque cambia la build: habría obligado a repetir la verificación de las dos versiones y
a dejar de citar `1061a27`. Las dos formas de la evidencia sirven a momentos distintos: la del
contenido, a R2; la del jar, a la campaña. *Sustituido en R4: ver la decisión al final de esta
entrada.*

**Consecuencia de R3 (5 oct 2026).** El punto de medición interno de la entrada 23 se
implementa en `domain`. Ese cambio se hace en R4, antes de congelar `domain`, y obliga a
ejecutar de nuevo la suite de R2 en las dos versiones sobre la revisión resultante: la
verificación de equivalencia que cita R2 corresponde a `1061a27`, que no contiene la
instrumentación.

**Decisión (R4, 13 oct 2026).** `project.build.outputTimestamp` se fija en R4, en la tarea
4.1.10, y no antes de la campaña: la suite de R2 se ejecuta de todos modos sobre la revisión
instrumentada, y así la prueba preliminar valida `suma_domain` con la misma forma que usará la
campaña. Antes de usarla se verifica que el jar de `domain` sale idéntico byte a byte en las
ocho imágenes. La ejecución de la suite en R4 es una prueba de regresión de la instrumentación;
la verificación de equivalencia que respalde la campaña se hace sobre la revisión que se congele
después de la tarea 5.2.2, porque el mecanismo de variación del payload también modifica
`domain`.

**Comprobado en la tarea 4.1.10 (14 oct 2026).** Sobre `b06037f`, con las ocho imágenes
construidas con `--no-cache`, el jar de `domain` es idéntico byte a byte en todas: una sola suma,
`be043c743de2cbd459491cf55bee51c03a4b356bf611939bfe2f476f4c4ddbfb`, y la misma suma de contenido,
`76b7063c804be261454f1505a109cdb6bdc8818bd8fc75a1a0f7ebce500d5c2f`. Coincide además con la del
jar construido en el host en la parte 1 de la tarea, con otro compilador de la misma versión
mayor; no era seguro, porque `outputTimestamp` fija las fechas pero no el bytecode. La forma de
la evidencia que usará la campaña queda así validada; su valor será el de la revisión congelada.
Comandos y salidas en `verificacion-4.1.10.md`, §5.


**Estado al cerrar R5 (15 nov 2026).** El mecanismo de payload modificó `domain` en `c688445`, como
preveía esta entrada; después de él, `domain` no ha vuelto a cambiar. Las corridas de R5, de `v531`
a `v534`, registran la misma suma del jar, `1cfd7398118166a8…`, en las cuatro series y en las ocho
imágenes, y sobre `ef64083` el contenido del jar es idéntico en las ocho: `cc220afce77a5649…`. La
regla de congelar `domain` y la verificación de equivalencia sobre la revisión congelada se
trasladan a R6 (`plan-r5.md`).

**Congelación y verificación (tarea 6.1.1, 16 nov 2026).** La revisión congelada de la campaña es
A2 = `98d92ec`, y la campaña, la serie `r6`, corrió entera sobre ella. Sobre A2 y con las imágenes
de la campaña pasan las cinco comprobaciones de `verificacion-6.1.1.md`:
- la suite de R2 en las dos versiones y los tres niveles de payload, con tasa de error funcional
  del 0 %;
- el jar de `domain`, idéntico byte a byte en las ocho imágenes, con una sola suma,
  `1cfd7398118166a85febba5046924b44f9aff145df198c2ab67edbc3753fef77`, y una sola suma de contenido,
  `cc220afce77a56498880deb911479a6dd71a82b183738b295ceb266ccbb62aff`;
- el grafo de módulos y las dependencias de ejecución de cada versión;
- la misma longitud y el mismo SHA-256 del cuerpo por id entre versiones, para los ids 1–1000 y los
  10 de referencia, en los tres niveles;
- `domain` sin cambios desde `c688445`.

Es la suma que registra `suma_domain` en las 162 corridas de `r6`. La regla de esta entrada queda
aplicada: cualquier cambio de `domain` posterior a A2 invalidaría las corridas de las dos
versiones.

---

## 18. Qué se mide como «uso de memoria»

**Estado:** decidido en R3 (5 oct 2026) y documentado en el anexo H y en la sección 5.2.1;
interpretación del nivel precisada en la tarea 4.2.4 (26 oct 2026); comprobación de `sock` bajo
carga cerrada para N = 1, 10 y 50 con la sesión `v422` (27 oct 2026); criterio de la comprobación
e) del validador, sin fijar
**Momento:** R3, definición de métricas. **No es corregible después de las corridas.**

El consumo de una JVM tiene dos componentes: el heap, y la memoria nativa fuera del heap
—buffers de red, metadatos de clases, pilas de hilos de plataforma.

Las dos versiones no reparten esos componentes de la misma forma. Las bibliotecas de red
basadas en Netty, que es lo que previsiblemente sostiene la versión gRPC, usan intensivamente
buffers directos, que viven fuera del heap. Si la métrica fuera el heap, una versión colocaría
fuera de la medición una parte de su consumo y **parecería usar menos memoria sin usar menos
memoria**.

La métrica debe ser el consumo total del contenedor, o bien heap y memoria nativa por
separado y declaradas como tales.

**Efecto secundario del modelo de concurrencia:** con hilos de plataforma las pilas viven
fuera del heap; con hilos virtuales viven dentro. El modelo de concurrencia cambia dónde
aparece la memoria de los hilos, no solo cuánta es. Como ambas versiones usan hilos
virtuales, la comparación es válida en cualquier caso, pero la interpretación del número
depende de la métrica elegida.

**Riesgo operativo asociado:** un límite de memoria calibrado con la versión REST puede
resultar insuficiente para la versión gRPC y matar contenedores en plena campaña.

**Memoria que escala con los núcleos, solo en gRPC (tarea 2.3.3).** Dos componentes de la
versión gRPC crecen con el número de procesadores visibles, y los dos viven fuera del heap:

- **Pilas de los hilos de Netty.** Son hilos de plataforma, uno por procesador visible (entrada
  19): 20 en el host de desarrollo, frente a los tres hilos de selector de la versión REST.
- **Arenas del asignador de buffers.** grpc-java crea su propio asignador agrupado de Netty, y
  este dimensiona sus arenas por número de núcleos: dos por procesador, con un tope que
  depende de la memoria disponible (Netty 4.2.17). La memoria nativa de buffers directos
  escala, por tanto, con lo mismo que los hilos.

Con el heap como métrica, esta diferencia quedaría entera fuera de la medición. Es un motivo
más para medir el consumo total del contenedor, o heap y memoria nativa por separado.

**Precisión con los cuatro procesos (tarea 2.3.4).** Las pilas escalan con los procesadores
solo en el orquestador: cada worker gRPC tiene dos hilos de E/S con la topología actual
(entrada 19). Las arenas, en cambio, se dimensionan por núcleos en los cuatro procesos, pero
cada una reserva memoria —en fragmentos de 2 MiB, en el asignador que crea grpc-java— solo
cuando algún hilo asigna en ella. Qué hilos asignan —los de E/S, y también los hilos virtuales
que serializan los mensajes— no se ha medido. Cuánto suma en cada proceso es una medición de
memoria nativa, a hacer en R4.

**Decisión (R3, 5 oct 2026).** El uso de memoria de cada contenedor es la suma de `anon`,
`kernel` y `sock` de `memory.stat`, tomados en una misma lectura: la memoria del proceso dentro
y fuera del heap, las pilas y estructuras del kernel por sus hilos y los buffers de red del
kernel. Se excluye `file`, la caché de archivos, porque no es una propiedad del protocolo
(`verificacion-cgroups-r3.md`, §6). Se reporta por contenedor y como total de los cuatro, con la
media temporal y el máximo muestreado de la fase de medición. El heap del orquestador es un dato
auxiliar.

Se descarta medir heap y memoria nativa por separado: separar la nativa exige Native Memory
Tracking, un flag de JVM activo durante la medición, y leerlo requiere `jcmd`, que la imagen no
incluye (entrada 22).

**Pendiente para R4:** comprobar bajo carga que `anon + file + kernel + sock` sigue igualando a
`memory.current`. Si la supera, `sock` está contenido en `kernel` y se contaría dos veces.

**Primera lectura continua (tarea 4.1.11, sobre `a85a94d`).** El validador de captura informa,
en cada pasada del lector de cgroups, `memory.current − (anon + file + kernel + sock)` (entrada
32). En 60 s con una solicitud por segundo, la diferencia máxima por contenedor fue de 1264 a
2616 KiB en REST y de 468 a 1884 KiB en gRPC, siempre con `memory.current` por encima de la
suma, salvo un −8 KiB aislado en el orquestador REST. Es mayor que los 320 KiB de la lectura
única de R3. `sock` valió cero en todas las lecturas REST y en todas las gRPC salvo cuatro, con
4 KiB como máximo, de modo que esta carga no permite saber si `kernel` lo incluye: la
comprobación sigue pendiente para WP 4.2, bajo carga.

*Hipótesis, no verificada:* `memory.current` se mantiene exacto en todo momento, mientras que
los contadores de `memory.stat` se acumulan por partes y se consolidan periódicamente, de modo
que con actividad la suma puede ir por detrás. Explicaría que la diferencia sea mayor que en R3,
que se leyó sin carga, y casi siempre positiva. **El criterio de aceptación se fija en WP 4.2.**

**El heap se ocupa al usarse (tarea 4.2.4, 26 oct 2026).** Con `-Xms512m -Xmx512m` (entrada 5),
la JVM reserva el heap entero al arrancar, pero Linux asigna cada página la primera vez que se
usa. Lo dice la documentación de Java 21, en la del comando `java`, sobre
`-XX:+AlwaysPreTouch`: «By default, this option is disabled and all pages are committed as the
application uses the heap space». Por eso `anon` sube durante la carga hasta una meseta. En la
sesión A de la tarea 4.1.12 (`v4112-p0007-rest-c10-base-r1` y `v4112-p0008-grpc-c10-base-r1`,
N = 10):

| Servicio | `anon` antes de la carga | Meseta | 99 % desde L0 |
|---|---|---|---|
| Orquestador REST | 243,5 MiB | 537,6 MiB | +16,2 s |
| Orquestador gRPC | 301,0 MiB | 576,7 MiB | +19,2 s |
| Workers REST | 170,3–176,7 MiB | 456,2–459,5 MiB | +19,2 a +21,2 s |
| Workers gRPC | 175,8–185,7 MiB | 432,3–444,3 MiB | +17,2 a +19,2 s |

El heap usado del orquestador osciló entre 19,5 y 324,0 MiB en REST y entre 40,0 y 325,4 MiB en
gRPC, con el reservado fijo en 512 MiB. La meseta la fijan sobre todo la configuración del heap y
las regiones que G1 llega a estrenar, no la ocupación del heap.

Método, con un guion que no se versiona: `anon` de `memory.stat` en cada pasada del lector; «antes
de la carga» es la primera pasada, 0,8 s antes de L0; la meseta, la última pasada; «99 %», la
primera pasada con `anon` ≥ 0,99 × meseta, medida desde L0, la primera solicitud de
`solicitudes_<id>.csv`; el heap, `scattergather_heap_used_bytes` y
`scattergather_heap_committed_bytes` de `orquestador_<id>.csv`.

**Por qué se ensayó `-XX:+AlwaysPreTouch` y por qué se retiró.** La subida depende del ritmo de
asignación, es decir, de N. Con el flag, la JVM toca el heap entero al arrancar: la parte del heap
quedaba fija e igual en las dos versiones desde el arranque, y la diferencia entre versiones sería
la memoria fuera del heap. Se retiró porque reduce X y aumenta la CPU del orquestador por
solicitud en distinta medida en cada versión, por un mecanismo no explicado (entrada 5).

*Datos del ensayo, con el heap idéntico.* Con el flag y N = 10, la media de los máximos de
`anon + kernel + sock` fue de 723,2 MiB en el orquestador gRPC y 696,4 MiB en el REST: unos
+26,8 MiB fuera del heap en gRPC. En los workers, REST usó entre +15,5 y +18,7 MiB más que gRPC:
+17,5 en catalog, +18,7 en inventory y +15,5 en pricing (n = 3 por servicio, series `v424` y
`v424c`). Frente a la condición sin flag, la memoria máxima del orquestador subió +129,5 MiB en
REST (IC 95 %: 91,1 a 167,8 MiB; ν = 2,17 → 2, t[0,975; 2] = 4,303) y +150,3 MiB en gRPC (134,0 a
166,5 MiB; ν = 3,22 → 3), con el método de la entrada 5. Es la parte del heap que, sin el flag,
G1 no llega a estrenar con N = 10 en 45 s de carga.

**Interpretación vigente, sin el flag.** El nivel de la métrica refleja la configuración del
heap, y la diferencia entre versiones mezcla la memoria fuera del heap y las regiones que estrena
G1, sin poder separarlas. La ocupación del heap del orquestador queda como dato auxiliar. El
calentamiento debe cubrir la subida de `anon` (entrada 10). La sesión preliminar la mide con N = 1,
10 y 50; se espera que N = 1 sea el caso más lento, porque asigna menos memoria por segundo, y la
sesión lo comprobará.

**`sock` con N = 10.** `sock` valió como máximo 0,098 MiB en todas las corridas con N = 10 (sesión
A, `v421`, `v424`, `v424s` y `v424c`). Si `kernel` lo incluyera, se contaría dos veces; frente a la
meseta de memoria más baja de un servicio durante la medición, unos 432 MiB, el error sería menor
que el 0,03 %. La comprobación sigue abierta para los niveles de la sesión preliminar.

**`sock` con N = 1, 10 y 50 (sesión `v422`, 27 oct 2026).** El máximo de `sock` en todas las
pasadas de cada corrida crece con N: 0,004–0,012 MiB con N = 1; con N = 10, 0,078 MiB en el
orquestador REST, 0,039 en sus workers, 0,047 en el orquestador gRPC y como mucho 0,012 en sus
workers; y con N = 50, **0,316 MiB** en el orquestador REST, 0,195 en sus workers y en el
orquestador gRPC y como mucho 0,027 en los workers gRPC. Dividido entre la media
de `anon + kernel + sock` del mismo servicio en la fase, el peor caso es el orquestador REST de
`v422-p0022` (N = 50): 0,316 entre 558,1 MiB, de modo que el error sería **menor que el 0,06 %**.
Con la cota anterior —el mayor `sock` de la sesión entre la menor media de un servicio, 432,4 MiB
en el inventory gRPC de `v422-p0023`, con N = 1—, menor que el 0,08 %. **La comprobación de `sock`
queda cerrada para los niveles ensayados;** si R5 elige niveles fuera de 1–50, se repite (entrada
37, limitación de la decisión 6).

**Residuo en `v422`.** El máximo de `memory.current − (anon + file + kernel + sock)` en todas las
pasadas fue de 1,09 a 2,40 MiB en los workers y de 2,86 a 4,69 MiB en los orquestadores, salvo en
el orquestador REST de `v422-p0004` (N = 10, r2), con **11,69 MiB**. No se ha explicado, y el
criterio de aceptación de la comprobación e) sigue sin fijar.

**Margen con N = 1, 10 y 50.** `max` = 0 y `oom_kill` = 0 en los cuatro servicios de las 24
corridas, y margen mínimo de 439,8 MiB por `memory.current`, en el orquestador gRPC con N = 50
(entrada 37). Se confirma que N = 1 es el caso más lento de la subida: en s30, la memoria de los
workers todavía estaba entre 11,6 y 70,3 MiB por debajo de su meseta (entrada 37, «Qué producen
los codos tardíos de la memoria»).


**Lecturas inconsistentes en R5 (tarea 5.3.1).** En cuatro pasadas de las sesiones de R5, `sock`
superó en decenas o centenares de MiB lo que reflejaba `memory.current` en la misma pasada. El
análisis las excluye desde `3cb3f3a`; datos y alcance en la entrada 38. La comprobación e) del
validador de captura sigue siendo informativa: muestra esas pasadas como una diferencia negativa en
el rango de `memory.current − (anon + file + kernel + sock)`.

---

## 19. Hilos de plataforma internos de la biblioteca de red

**Estado:** a registrar como limitación; número del lado gRPC medido en la tarea 2.3.3 y
medido de nuevo en contenedores, con los límites definitivos, en la tarea 4.1.5; contado bajo
carga, en el paso 10 de cada corrida, desde la tarea 4.2.1, y por N con la sesión `v422`
(27 oct 2026); crecimiento de los portadores de los workers REST explicado en el diagnóstico de
fijación (9 nov 2026, sobre `bc893a5`, análisis con `da68b1e`): compensación por la lectura
bloqueante del cuerpo en Tomcat, clasificación (i); quinto portador del orquestador REST sin
explicar
**Momento:** capítulo R2, junto a la asimetría Tomcat/Netty de la entrada 2; validación de
R4 para el número definitivo.

La versión REST crea un cliente HTTP por worker, y cada cliente mantiene su propio hilo de
plataforma interno: tres hilos que no aparecen en el código y sí en las métricas de recursos.

La versión gRPC tendrá su equivalente en los hilos de Netty, y el número no será
necesariamente tres. Es una asimetría acotada, del mismo tipo que la ya registrada en la
entrada 2, y conviene declararla junto con ella en lugar de por separado.

**Justificación de un cliente por worker, a documentar:** cada cliente tiene su propio pool
de conexiones, de modo que la carga hacia un worker no compite por conexiones con la de otro;
y la estructura resultante —tres clientes frente a tres canales gRPC— hace que ambas
versiones tengan la misma forma.

**Lado gRPC, medido en la tarea 2.3.3.** Fuera de contenedores, sobre el orquestador gRPC con
tres workers simulados:

- Los tres canales no tienen hilos propios. Comparten el grupo de event loops de Netty que
  grpc-java crea para todo el proceso, con capacidad para un hilo por procesador visible para
  la JVM. Los hilos arrancan a medida que el grupo reparte trabajo, y el cliente le reparte
  mucho: cada llamada programa su deadline en el grupo, rotando entre sus bucles. Tras unas
  pocas llamadas están todos en marcha aunque solo haya tres conexiones: 20 en esta prueba y
  18 tras tres solicitudes en la de la tarea 2.3.4, en el host de desarrollo, que tiene 20
  procesadores lógicos. *Corrección de la tarea 2.3.4:* la primera redacción decía que el
  grupo arrancaba completo con la primera llamada; lo que arranca los hilos es ese reparto
  de temporizadores.
- Se suman los hilos del executor por defecto de grpc-java, que entre otras cosas resuelve las
  direcciones de los canales: 3 en la medición. Es un pool en caché, de modo que esos hilos se
  retiran tras un minuto sin uso.

**Números medidos en el orquestador: 20 hilos de E/S en gRPC frente a 3 en REST.** La
asimetría no es, por tanto, de tres hilos frente a unos pocos, sino de tres frente al número
de procesadores visibles. Y solo la versión gRPC depende del límite de CPU (entrada 5): la JVM ve los
procesadores que el límite le asigna, y el grupo de Netty se dimensiona con ellos, mientras
que los tres hilos de REST son uno por cliente HTTP (D-062) con cualquier límite. *Matizado en
R4: ver la medición en contenedores de esta misma entrada y la entrada 5.* Las pilas de esos
hilos, y las arenas del asignador de buffers que escalan con lo mismo, viven fuera del
heap (entrada 18).

**Workers, medido en la tarea 2.3.4.** Cada worker gRPC levanta su propio grupo de Netty,
también con capacidad para un hilo por procesador. Pero en el servidor grpc-java programa los
temporizadores de cada llamada en el bucle de la propia conexión, no en el grupo, de modo que
los hilos de E/S crecen con las conexiones y no con los procesadores. Medido fuera de
contenedores, con los cuatro servicios en marcha:

| Proceso | Hilos de red en reposo | Tras las primeras llamadas |
|---|---|---|
| Cada worker gRPC | 1 de aceptación y 1 de E/S de Netty | 1 de aceptación y 2 de E/S |
| Worker REST | 2 de Tomcat: aceptación y sondeo | los mismos 2 |

Con la topología del sistema —una conexión por canal, y por tanto una por worker—, cada worker
gRPC tiene dos hilos de E/S, comparables a los dos de Tomcat, y el número no depende del límite
de CPU. En los dos casos los handlers corren en hilos virtuales: ningún worker gRPC creó hilos
del executor por defecto de grpc-java, y los tres tienen los mismos hilos portadores de hilos
virtuales que el worker REST. Contando los de la JVM, tras las llamadas cada worker gRPC tenía
42 o 43 hilos de plataforma y el worker REST, 45.

**El efecto no se multiplica por los cuatro procesos.** La dependencia del número de
procesadores se concentra en el orquestador, el único cliente gRPC. En los workers queda solo
como capacidad: la alcanzarían si recibieran tantas conexiones como procesadores, y el sistema
les da una.

**El número de hilos no se fija, deliberadamente.** Fijarlo —con la propiedad del sistema
`io.netty.eventLoopThreads` o con un grupo propio en cada canal— apartaría a gRPC de su
configuración idiomática, que es el argumento con el que la entrada 2 mantuvo Netty. Se
acepta y se declara.

**Señalado para R4:** medir los números dentro de los contenedores, con los límites
definitivos, en el orquestador y en los workers. *Medidos en la tarea 4.1.5 y, bajo carga, desde
la tarea 4.2.1 (más abajo; entrada 37).*

**Medido en la tarea 4.1.5 sobre `fa808ee` (16 oct 2026), en contenedores y con los límites
definitivos** (entrada 5): 4 CPU para el orquestador y 2 para cada worker. Hilos de plataforma de cada
proceso tras 20 solicitudes correctas, leídos desde el host en `/proc/<pid>/task/*/comm`. El
kernel trunca esos nombres a 15 caracteres, de modo que los grupos se identifican por prefijo,
y la imagen, de solo JRE, no tiene `jstack` para ver los nombres completos (entrada 22).

| Grupo de hilos | Orquestador REST | Orquestador gRPC | Worker REST | Worker gRPC |
|---|---|---|---|---|
| E/S del cliente: selectores del `HttpClient` / event loops de Netty | 3 | 4 | — | — |
| Executor por defecto de grpc-java (`grpc-default-executor`) | — | 3 | — | — |
| Servidor: Tomcat, aceptación y sondeo | 2 | 2 | 2 | — |
| Servidor: Netty, aceptación (*boss*) y E/S (*worker*) | — | — | — | 1 y 1 |
| Tomcat, auxiliares (`container-0`, `Catalina-utility`) | 3 | 3 | 3 | — |
| Ciclo de vida del servidor gRPC de Spring (`grpc-server-con…`) | — | — | — | 1 |
| Portadores de hilos virtuales (`ForkJoinPool-1-…`) | 5 | 4 | 2 | 2 |
| `commonPool` (`ForkJoinPool.co…`) y planificador de retardos de `CompletableFuture` | 3 y 1 | — | — | — |
| Recolector: `GC Thread` / otros de G1 | 4 / 4 | 4 / 4 | 2 / 4 | 2 / 4 |
| Resto de la JVM: compiladores, referencias, señales, `main`… | 15 | 15 | 14 | 14 |
| **Total** | **40** | **39** | **27** | **25** |

Los tres workers de cada versión dieron el mismo recuento.

- **Lo confirmado.** El grupo de Netty del orquestador gRPC tiene un hilo por CPU visible: 4
  con el conjunto de CPU elegido, frente a los 20 del host de desarrollo. Los 3 selectores del
  cliente REST, uno por `HttpClient` (D-062), no dependen del límite.
- **Lo que cambia respecto de la tarea 2.3.4.** Cada worker gRPC tiene un solo hilo de E/S de
  Netty tras 20 solicitudes, no dos. Con la conexión única del orquestador, uno basta.
- **Lo nuevo, en el orquestador REST.** Tiene 3 hilos del `commonPool` y el planificador de
  retardos de `CompletableFuture`, que el gRPC no tiene. *Inferencia, no comprobada:* los crea
  la gestión del timeout de lectura de `JdkClientHttpRequest`, que programa el vencimiento con
  `CompletableFuture.completeOnTimeout` y ejecuta su continuación en el `commonPool`. El
  `commonPool` se dimensiona con las CPU visibles menos una, de modo que **la versión REST
  también tiene hilos que dependen del límite de CPU**, aunque menos que la gRPC.
- **Sin explicar.** El orquestador REST tiene 5 portadores de hilos virtuales y el gRPC 4, con
  el mismo paralelismo de 4. El quinto puede ser un portador de compensación, que el
  planificador crea cuando un hilo virtual bloquea su portador, pero no se ha trazado.

**Recuento bajo carga en el paso 10 (tarea 4.2.1, sobre `0859702`).** Desde la tarea 4.2.1, el
registro de ejecución lee en cada corrida, con la carga ya terminada, `/proc/<pid>/task/*/comm`
del proceso principal de cada servicio y guarda el total y el recuento por nombre en los
metadatos (entrada 37, decisión 9). En las cuatro corridas de la serie `v421s`, con N = 10 y 45 s
de carga, frente a la tabla anterior, medida tras 20 solicitudes (anterior / bajo carga):

| Grupo de hilos | Orquestador REST | Orquestador gRPC | Worker REST | Worker gRPC |
|---|---|---|---|---|
| E/S del cliente: selectores del `HttpClient` / event loops de Netty | 3 / 3 | 4 / 4 | — | — |
| `grpc-default-executor` | — | 3 / 3 | — | — |
| Servidor: Tomcat, aceptación y sondeo | 2 / 2 | 2 / 2 | 2 / 2 | — |
| Servidor: Netty, aceptación y E/S | — | — | — | 1 y 1 / 1 y 1 |
| Tomcat, auxiliares | 3 / 3 | 3 / 3 | 3 / 3 | — |
| Ciclo de vida del servidor gRPC de Spring | — | — | — | 1 / 1 |
| Portadores de hilos virtuales (`ForkJoinPool-1-…`) | 5 / 5 | 4 / 4 | **2 / 10–11** | 2 / 2 |
| `commonPool` y planificador de retardos de `CompletableFuture` | 3 y 1 / 3 y 1 | — | — | — |
| Recolector: `GC Thread` / otros de G1 | 4/4 / 4/4 | 4/4 / 4/4 | 2/4 / 2/4 | 2/4 / 2/4 |
| Resto de la JVM | **15 / 14** | **15 / 14** | 14 / 14 | 14 / 14 |
| **Total** | 40 / **39** | 39 / **38** | 27 / **35–36** | 25 / 25 |

Los recuentos fueron iguales en las corridas con captura y sin ella, salvo en el worker REST, y
ninguna lectura falló ni encontró hilos que terminaran al leerlos.

- **Workers REST: 10 u 11 portadores de hilos virtuales, frente a 2.** El número varía entre
  corridas: catalog tuvo 11 en `v421s-p0001` y 10 en `v421s-p0002`; inventory y pricing, 10 en
  las dos. En los workers gRPC no ocurre: siguen con 2. *Hipótesis, no verificada:* son portadores
  de compensación, que el planificador crea cuando un hilo virtual bloquea su portador; remite a
  la entrada 14 (fijación de hilos virtuales), que sigue abierta. *Confirmada en el diagnóstico
  de fijación; ver el final de esta entrada.*
- **Orquestadores: un hilo menos en el resto de la JVM,** 14 frente a 15, en las dos versiones.
  *Hipótesis, no verificada:* el número dinámico de hilos compiladores de la JVM.
- **Lo que se confirma bajo carga:** los 3 selectores del cliente REST, los 4 event loops y los 3
  hilos del executor por defecto del orquestador gRPC, y el único hilo de E/S de Netty de cada
  worker gRPC.

**Recuento por N (sesión `v422`, sobre `8958dd5`, 27 oct 2026).** En las 24 corridas, con 100 s de
carga, N = 1, 10 y 50 y tres réplicas por combinación; las corridas sin captura, con N = 10, dieron
los mismos recuentos que las de su versión con captura. Total de hilos de cada proceso, rango de
las réplicas:

| Proceso | N = 1 | N = 10 | N = 50 |
|---|---|---|---|
| Orquestador REST | 38–39 | 38–39 | 38 |
| Orquestador gRPC | 35 | 35 | 35 |
| Cada worker REST | 27 | 35–36 | 63–66 |
| Cada worker gRPC | 25 | 25–26 | 25 |

- **Workers REST: la diferencia está entera en los portadores de hilos virtuales,** 2 con N = 1,
  10–11 con N = 10 y 38–41 con N = 50: crecen con la concurrencia. En los workers gRPC quedan en 2,
  con un 3 aislado en un catalog con N = 10. La hipótesis de los portadores de compensación sigue
  sin verificar y remite a la **entrada 14**, que sigue abierta para antes de la campaña.
  *Confirmada y cerrada en el diagnóstico de fijación; ver el final de esta entrada.*
- **Orquestador gRPC: 35, tres menos que en `v421s`.** No aparecen los 3 hilos de
  `grpc-default-executor`. *Inferencia, no comprobada:* es un pool en caché, cuyos hilos se
  retiran tras un minuto sin uso, y en `v422` el paso 10 llega tras 100 s de carga, frente a 45 s
  en `v421s`.
- **Orquestador REST:** 4 o 5 portadores, frente a los 5 de `v421s` y de la tabla de la tarea
  4.1.5.

**Causa del crecimiento de los portadores en los workers REST (diagnóstico de fijación, 9 nov
2026, sobre `bc893a5`; análisis con `da68b1e`).** El método, los comandos y los archivos de salida
están en la entrada 14. Corrida con N = 50, 30 s de calentamiento y 60 s de carga, con una
grabación JFR por servicio; sus tiempos no son medidas.

Hilos al terminar la carga, sin los dos de la propia grabación, frente a `v422` con N = 50:

| Proceso | Diagnóstico | `v422` |
|---|---|---|
| Orquestador REST | 38 (4 portadores) | 38 (4) |
| Workers REST: catalog, inventory, pricing | 63, 65 y 64 (38, 40 y 39 portadores) | 63–66 (38–41) |
| Orquestador gRPC | 35 (4) | 35 (4) |
| Cada worker gRPC | 25 (2) | 25 (2) |

La grabación reproduce `v422`: el crecimiento no es un efecto de la captura.

- **Causa, observada.** De los 38–40 portadores de cada worker REST, 36–38 se crearon por
  compensación —111 en los tres workers, 108 en el calentamiento y 3 en la carga— y 2 por demanda.
  En las 111 pilas de creación (`jdk.ThreadStart`), la operación que compensó es la misma:
  `Object.wait` dentro de `synchronized`, en
  `NioEndpoint$NioSocketWrapper.fillReadBuffer:1552` de Tomcat 11.0.24, al leer el cuerpo troceado
  de la solicitud (`ChunkedInputFilter.parseChunkHeader`), durante la resolución del argumento
  `@RequestBody` (`InvocableHandlerMethod.getMethodArgumentValues`), antes de invocar el
  controlador. Ninguna contiene código propio. En la JDK 21, `Object.wait` en un hilo virtual pasa
  por `jdk.internal.misc.Blocker.begin`, que compensa el portador bloqueado con otro; no es
  fijación por *park*, y no hubo ningún `jdk.VirtualThreadPinned`. En la fase de carga, cada
  worker REST registró unas 660 000 de esas esperas (`jdk.JavaMonitorWait`), todas en hilos
  virtuales: mediana 0,37 ms, p99 1,6 ms, máximo 5,8–6,8 ms y entre 296 y 298 s acumulados en 60,1 s,
  es decir, unos 4,9 hilos virtuales esperando a la vez en promedio, cada uno con su portador
  compensado. En toda la corrida, 0,87 esperas por solicitud y por worker (895 740 en catalog
  frente a 1 030 983 solicitudes de k6). En la fase de carga, el 100 % de esas esperas
  pasa por `ChunkedInputFilter` en los tres workers (`resumen.json` de `f6f80f2`,
  `con_marca_en_pila`). Los workers gRPC
  no compensaron por leer del socket: Netty lee en su bucle de eventos y entrega al handler el
  mensaje completo.
- **Cadena inferida, sin captura de paquetes.** Spring transmite el cuerpo de la solicitud del
  orquestador con `Transfer-Encoding: chunked` (entrada 8). Tomcat despacha la solicitud al
  recibir las cabeceras, y el hilo virtual espera el fragmento del cuerpo cuando este llega
  después, en otro segmento. No se ha capturado el tráfico que lo confirme.
- **No depende del nivel de payload:** la espera es al leer el cuerpo de la solicitud, y la
  solicitud solo lleva `productId`; el tamaño de payload varía las respuestas.
- **El límite de 64 marcos no impide decidir.** Los marcos que deciden, de `Object.wait` a
  `AbstractProcessorLight.process`, caben en los 64. Los que faltan abajo son, por inferencia, la
  cadena de conexión de Tomcat hasta `VirtualThread.run`, como en las pilas más cortas de los
  mismos hilos.
- **Clasificación: (i).** Compensación por una operación bloqueante de Tomcat, sin fijación en
  código propio: una asimetría de la pila de red del mismo tipo que la entrada 2. Atender en hilos
  virtuales es condición necesaria —con hilos de plataforma no habría portadores que compensar—,
  pero esa configuración es la misma en las dos versiones (los workers gRPC atienden en hilos
  virtuales con `GrpcServerExecutorProvider`). Lo que difiere es cómo lee el socket cada servidor.
  **Se declara junto a la asimetría Tomcat/Netty, con las entradas 2 y 8.** La hipótesis de esta
  entrada queda cerrada.

**Quinto portador del orquestador REST: (iv), sin explicar.** No se reprodujo: con N = 50, el
orquestador REST tuvo 4 portadores, todos creados por demanda, como en `v422` con N = 50; el quinto
solo apareció allí con N = 1 y N = 10. Tampoco es la causa de los workers: el orquestador REST no
registró ninguna espera en `fillReadBuffer`. *Candidata, inferida:* una compensación al cargar
clases del jar anidado (`FileChannelImpl.readInternal` → `Blocker`) en las primeras solicitudes,
que el diagnóstico sí observó en el catalog gRPC, en el calentamiento; ocurrida con el pool ya en
su paralelismo, añadiría un portador. Explicaría también el 3 aislado de un catalog gRPC con
N = 10. Su efecto es menor: un portador, que no crece con N.


**Variante (b2) del executor (tarea 5.3.1).** Con el `HttpClient` en su executor por defecto
(`v531`, sobre `ef64083`), el orquestador REST tuvo de 9 a 11 hilos `HttpClient-*-Worker` con N = 1
y de 143 a 154 con N = 50, frente a 0 en `v422`. Su total de hilos pasó de 38–39 a 47–49 y a
183–192. Tras la reversión (`29a3534`), `v532` vuelve a 0 hilos Worker y a 38–40 hilos en total.
Detalle en la entrada 14.

---

## 20. Recolección de los contadores de estrangulamiento de CPU

**Estado:** captura decidida en R3 (5 oct 2026); límite de CPU decidido en R4 (14 oct 2026):
conjuntos de CPU sin cuota (entrada 5), aplicado en la tarea 4.1.5
**Momento:** R3 para la captura; WP 4.1 para el límite de CPU.

El límite de CPU de un contenedor no es un tope de velocidad sino una cuota por ventana de
tiempo: agotada la cuota, el contenedor queda congelado hasta el siguiente periodo. El
estrangulamiento no se manifiesta como lentitud uniforme sino como **picos de latencia en la
cola de la distribución**, que es indistinguible a simple vista de un comportamiento de
protocolo.

Los cgroups exponen contadores de cuántas veces y cuánto tiempo estrangularon.

**A decidir:** recogerlos junto con las cuatro métricas principales. Son la evidencia que
permite atribuir o descartar un percentil alto anómalo, y sin ellos esa duda no se puede
zanjar a posteriori.

**Decisión (R3, 5 oct 2026).** Se captura `cpu.stat` completo de cada contenedor, incluidos
`nr_periods`, `nr_throttled` y `throttled_usec`, con la misma frecuencia que el resto de
contadores del cgroup. Se leen desde el host sin privilegios (`verificacion-cgroups-r3.md`).
Sin cuota de CPU los tres valen cero; tendrán valores cuando WP 4.1 la fije.

**Uso en el análisis (R3, 5 oct 2026).** Ninguna corrida atípica se excluye de forma
automática: se investiga con estos contadores y con los registros de validez. Si se encuentra un
error experimental, la corrida se invalida y se repite; si no, se conserva y el análisis se
reporta con ella y sin ella (Jain, 1991, p. 265).

**Decisión de R4 (14 oct 2026): sin cuota.** El límite de CPU es un conjunto de CPU sobre
núcleos P completos, sin `cpus` ni `cpu_quota` (entrada 5). Con cuota, el planificador
alternaría los hilos entre núcleos P y E, de velocidad distinta, y la cuota agotada congelaría el
contenedor, que es justo el pico de latencia que describe esta entrada. Comprobado en la tarea 4.1.5 sobre `fa808ee`: `cpu.max` vale `max 100000` en los ocho
contenedores.

**Consecuencia para la captura.** Sin cuota, `nr_throttled` y `throttled_usec` valdrán cero en
todas las corridas, y `nr_periods` también. Se siguen capturando como confirmación (anexo H,
H.2.5): un valor distinto de cero indicaría que el despliegue no es el declarado.

**Captura implementada (tarea 4.1.11).** El lector de cgroups copia cada segundo `cpu.stat`
completo de cada contenedor, sin filtrar campos (entrada 32). Verificado sobre `a85a94d` en las
dos versiones.

---

## 21. Orden de las corridas y deriva de frecuencia

**Estado:** decidido en R3 (5 oct 2026) y modificado por la decisión D10 (8 nov 2026): campaña en
tres bloques aleatorizados; herramientas de la tarea 5.3.1 en `ef64083`; aplicado en R6, con una
lista y una semilla por bloque (tarea 6.1.1, A2 = `98d92ec`)
**Momento:** WP 5.2, definición de escenarios de carga.

Un procesador de escritorio ajusta su frecuencia según carga y temperatura. En una campaña
larga, las corridas tardías pueden ejecutarse a menor frecuencia que las tempranas.

Si por comodidad se ejecutaran primero todas las corridas REST y después todas las gRPC, esa
deriva quedaría **alineada con la variable en estudio** y sería indistinguible de un efecto
del protocolo.

**Mitigación:** aleatorizar o alternar el orden de las corridas entre versiones, de modo que
cualquier deriva sistemática se reparta entre ambas en lugar de acumularse en una. Es una
decisión de diseño experimental, no de configuración.

**Respaldo empírico (entrada 12).** Entre dos corridas de la suite sobre el mismo sistema,
sin cambios de código, la mediana del orquestador varió un 72 %. Una deriva de esa magnitud,
alineada con la variable en estudio, sería indistinguible de un efecto del protocolo.

**Alcance de los límites de recursos, a declarar en limitaciones:** los cgroups reparten
tiempo de CPU, pero no la caché del procesador, ni el ancho de banda de memoria, ni la pila
de red del kernel, que es única y compartida por los cuatro contenedores y por el generador
de carga. Es la misma amenaza que Vairam et al. (2026) declaran sobre su propio estudio.

**Consecuencia operativa de alternar (tarea 2.3.5).** Los dos archivos de Compose publican los
mismos puertos del host, de modo que solo un despliegue puede estar levantado a la vez (D-215).
Alternar o aleatorizar el orden obliga a bajar un despliegue y levantar el otro entre corridas,
y cada cambio tiene un costo de arranque en frío que se suma a lo que trata la entrada 10 sobre
el calentamiento. Lo pagan las dos versiones por igual, en cada cambio. Las imágenes sí se
conservan a la vez, de modo que alternar no obliga a reconstruir.

**Decisión (R3, 5 oct 2026).** El orden de las corridas es completamente aleatorio sobre el
total del diseño, con las dos versiones mezcladas. Cada corrida registra su posición en el
orden de ejecución, y el análisis comprueba la deriva con un gráfico de residuos frente a esa
posición (Jain, 1991, p. 302). Como cada corrida arranca con contenedores nuevos, aleatorizar no
añade arranques en frío a los que ya habría. Una corrida inválida se repite en una posición
aleatoria nueva, de modo que todas las combinaciones conserven el mismo número de réplicas.


**Modificación: decisión D10 (8 nov 2026).**

- **Tres bloques de 54 corridas.** Cada bloque contiene tres réplicas de las 18 celdas y se
  aleatoriza por dentro, con las dos versiones mezcladas. Cada bloque se ejecuta en una sesión.
- **Justificación.** La de H.6.9 para la deriva en el tiempo, extendida a la variación entre
  sesiones. El bloque cambia el orden, no el modelo: el ANOVA de H.6 conserva sus factores, la
  variación entre sesiones queda en el término de error, una opción conservadora, y una prueba
  visual de residuos frente a la sesión la vigila (H.6.7).
- **Corridas inválidas: se sustituye la regla «se repite en una posición aleatoria nueva».** Las
  inválidas pasan a una lista final barajada con su propia semilla, que es la tarea 6.1.4 de R6. Se
  declara que esas corridas caen fuera de su bloque.
- **Sesión abortada a mitad de bloque.** Las corridas restantes del bloque se ejecutan en una sesión
  nueva, con las posiciones restantes de la misma lista y sin volver a barajar. La corrida abortada
  pasa a la lista de la tarea 6.1.4. *Corregido en la tarea 6.1.1:* decía «las corridas de la
  sesión abortada», en plural; J.7 lo dice en singular.

**Herramientas (tarea 5.3.1, `ef64083`).**
- `measurement/make_run_list.py` genera la lista de un conjunto de bloques: cada bloque, con k
  réplicas de todas las combinaciones, se baraja con un único `random.Random(semilla)`, y las
  posiciones continúan entre bloques. La semilla queda en las líneas de metadatos de la lista.
- `measurement/remaining_runs.py` deriva la lista de las corridas no registradas de una sesión
  abortada, con su posición y su orden.
- `session.py` admite varias sesiones con listas distintas en una misma serie (prueba
  `test_session`).

**Aplicación en R6 (tarea 6.1.1).**
- **Una semilla por bloque.** Cada bloque tiene su propia lista, generada por separado con su
  semilla —2026111601, 2026111602 y 2026111603— y con `--first-replica` y `--first-position` para
  continuar la numeración de réplicas y posiciones (A1 = `9cc3879`). Sustituye a la generación de
  los tres bloques en una sola lista con un único `random.Random(semilla)`. Las tres listas están
  en A2 = `98d92ec` y se reproducen byte a byte desde A1 (`verificacion-6.1.1.md`, §2).
- **Documentación después de la campaña.** La campaña corrió entera sobre A2, y su documentación
  se escribe después, para que ninguna sesión cambiara de revisión.
- **Listas creadas durante la campaña.** Una lista que hubiera que crear durante la campaña —la de
  las corridas restantes de una sesión abortada o la final de la tarea 6.1.4— va a `runs/listas/`,
  que no se versiona, y no a `measurement/listas/`, para no cambiar de revisión. No se creó
  ninguna.

---

## 22. Etiqueta exacta de la imagen base, y JRE frente a JDK

**Estado:** decidido en R4 (14 oct 2026) y aplicado en la tarea 4.1.5: imagen de ejecución de
solo JRE; las dos imágenes fijadas por etiqueta y por digest
**Momento:** WP 4.1.

Tres criterios, en orden de importancia: la misma imagen en ambas versiones, fijada con la
etiqueta de versión de parche exacta y no con una etiqueta móvil, y declarada en el documento.

El segundo criterio es la misma amenaza de deriva temporal de la entrada 17 aplicada al
entorno de ejecución: una etiqueta móvil puede resolverse a una imagen distinta entre la
campaña REST y la campaña gRPC, cambiando la JVM sin que nada lo indique.

**Punto abierto:** la imagen actual es de solo JRE, que no incluye las herramientas de
diagnóstico de la JDK. Si se va a comprobar la fijación de hilos virtuales (entrada 14) o
inspeccionar memoria nativa dentro del contenedor (entrada 18), puede hacer falta una imagen
con JDK completo. Cuál se use no afecta la comparación mientras sea la misma en ambas
versiones, pero conviene decidirlo antes de la campaña y no a mitad de camino.

**Herramientas ausentes, verificado sobre la imagen actual:** no incluye `jcmd`, `jstack`,
`jmap` ni `jhsdb`; `jfr` está presente, pero solo lee grabaciones ya producidas y no puede
iniciarlas sobre un proceso en marcha.

**Consecuencia para la entrada 14:** si el registro de eventos de fijación se activa
mediante flags de JVM, debe hacerse en una corrida de diagnóstico separada de las corridas
de medición. Cualquier flag que quedara activo durante la medición tendría que estarlo de
forma idéntica en ambas versiones.

**La misma imagen en las dos versiones, comprobado (tarea 2.3.5).** Los cuatro Dockerfile gRPC
usan las mismas dos etiquetas exactas que los REST (D-208). Las ocho imágenes comparten sus
siete primeras capas —la imagen de ejecución y el `WORKDIR`— y difieren solo en la capa del
jar; las ocho declaran `JAVA_VERSION=jdk-21.0.12+8` y el mismo `ENTRYPOINT`.

La ausencia de `jcmd` afecta por igual a la versión gRPC. Los hilos de sus procesos se midieron
en la tarea 2.3.4 fuera de contenedores (entrada 19); medirlos dentro de los contenedores, que
es lo que la entrada 19 deja abierto, requiere resolver antes este punto.

La imagen fija también la configuración de seguridad de la JVM, `conf/security/java.security`,
y con ella la caché negativa de DNS de 10 s que interviene en la recuperación de la entrada 30.

**Decisión (R4, tarea 4.1.5, 14 oct 2026).** La imagen de ejecución es de **solo JRE**. Las
herramientas de diagnóstico que no incluye se suplen desde fuera: los hilos se cuentan desde el
host en `/proc` (entrada 19) y la memoria se lee del cgroup (entrada 18). Las dos imágenes de
los ocho Dockerfile se fijan por **etiqueta y digest**, porque una etiqueta exacta todavía puede
volver a publicarse con otro contenido y un digest no:

```
maven:3.9.16-eclipse-temurin-21@sha256:c2a2c58516d160f43b50f12baa427ca86989e0bc942609e04aff61da5d9a7d74
eclipse-temurin:21.0.12_8-jre@sha256:49e21e16e3c86eb7816a44a67549910ed090fbeb40c29c525d58bf5e02e91b0f
```

- **De dónde sale cada digest.** De los registros de construcción de la tarea 4.1.10: son los
  que BuildKit resolvió en las ocho construcciones verificadas sobre `b06037f`. Las ocho imágenes construidas con ellos en la tarea 4.1.5, sobre `fa808ee`, conservan el jar
de `domain` con la suma
  `be043c74…` (entrada 17).
- **JDK de la imagen de construcción:** Eclipse Temurin 21.0.12+8 (`21.0.12+8-LTS`), la misma
  versión que el JRE de ejecución.
- **Por qué la imagen base no tenía digest en el almacén de Docker.** BuildKit resuelve las
  imágenes base de un `FROM` y guarda sus capas en su propia caché, no en el almacén de imágenes
  de Docker. La imagen de construcción sí estaba etiquetada en el almacén, de un uso anterior;
  la de ejecución, no.
- **Descarga accidental.** Al leer la versión del JRE con `docker run` sobre su etiqueta, el 14
  oct 2026, Docker descargó la imagen de ejecución de Docker Hub. Su digest es el de las
  construcciones verificadas, y sus seis capas son idénticas a las primeras de esas imágenes.
  Se conserva en el equipo.

---

## 23. Punto de medición interno del fan-out

**Estado:** decidido en R3 (5 oct 2026); diseño fijado en R4 (13 oct 2026); parte de `domain`
aplicada en la tarea 4.1.10; registro con Micrometer en la 4.1.6; suite de R2 pasada sobre la
revisión instrumentada, `b06037f`, en la 4.1.10
**Momento:** R3, definición de métricas.

Lo que k6 cronometra es la solicitud completa: entrada por la interfaz REST, deserialización,
fan-out a los tres workers, agregación y serialización del resumen. De esa secuencia, **solo
el fan-out cambia entre las dos versiones del sistema**. Todo lo demás es idéntico por
diseño, porque la interfaz externa es HTTP/REST en ambas y la lógica vive en `domain`.

La consecuencia es que la diferencia atribuible al protocolo llega al número final diluida en
un sobrecoste común a las dos versiones. Cuanto mayor sea ese sobrecoste respecto del tiempo
de las llamadas internas, menor será la diferencia observable entre REST y gRPC, y más
fácilmente quedará confundida con el ruido de medición.

**A decidir:** definir un punto de medición dentro del orquestador que temporice el fan-out
por separado del resto de la solicitud, e idéntico en ambas versiones. Medir solo desde k6
deja la variable en estudio mezclada con un costo constante que no depende de ella.

**Restricción de implementación:** el mecanismo no puede introducir logging por solicitud en
la ruta caliente, que CLAUDE.md prohíbe, ni diferir entre versiones.

**Magnitud todavía no establecida.** Las mediciones de WP 2.2, recogidas en la entrada 12,
sitúan el sobrecoste del orquestador en el mismo orden que las tres llamadas internas juntas,
pero se tomaron desde el host y atraviesan el salto host-contenedor, que no forma parte del
camino interno. Sirven para afirmar que el fenómeno es relevante, no para cuantificarlo. La
cuantificación depende precisamente del punto de medición que esta entrada deja por definir.

**Necesidad sin cubrir desde la tarea 2.4.1: temporizar cada rama del fan-out.** Hasta esa tarea,
una prueba de la suite medía cada worker por separado, llamándolo desde el host por HTTP/JSON,
y esas medianas alimentaban la entrada 12. Se retiró porque no podía ser neutral: en la versión
gRPC los workers no hablan HTTP/JSON. La medición no desaparece, cambia de sitio: temporizar
cada una de las tres ramas del fan-out por separado es una necesidad que ahora queda sin cubrir,
y debe satisfacerla el punto de medición interno que esta entrada deja por definir, idéntico
en ambas versiones. Es su lugar correcto: un punto de medición dentro del orquestador, que ve
cada rama como la ve el sistema, y no un cliente externo apuntando a un worker, que atraviesa
el salto host-contenedor y solo existe en una de las dos versiones.

**Decisión (R3, 5 oct 2026).** Se mide, dentro del orquestador e idéntico en ambas versiones,
el tiempo del fan-out completo y el de cada una de sus tres ramas. No es una quinta métrica: es
el tiempo de respuesta medido en un segundo punto.

- **Fan-out:** en `ScatterGatherOrchestrator#aggregate`, desde antes de emitir la primera
  llamada hasta que vuelve `awaitAll`.
- **Cada rama:** dentro de su tarea, desde que empieza a ejecutarse hasta que termina. Excluye
  la espera hasta que el executor la pone en marcha, que depende del executor —el mismo en
  ambas versiones— y no del protocolo; el tiempo del fan-out sí la incluye.
- **Mecanismo:** el reloj se lee en `domain`, de modo que la lectura es idéntica por
  construcción en las dos versiones. El valor se entrega a una interfaz que `domain` define sin
  dependencias nuevas, y cada orquestador lo registra con Micrometer. Sin dependencias nuevas
  en `domain`, el classpath de los workers no cambia (C1).
- **Fallos por causa:** se clasifican donde `awaitAll` traduce las excepciones (D-033), y
  alimentan el recuento de timeouts de la entrada 16. *Sustituido en R4: ver «Diseño (R4)» al
  final de esta entrada.*

La restricción de esta entrada se mantiene: el registro acumula en memoria, sin escritura por
solicitud en la ruta caliente. El cambio afecta a `domain`: ver la entrada 17.

**Diseño (R4, 13 oct 2026).**

- Solo se registran los tiempos de las solicitudes servidas correctamente: el del fan-out y los
  de sus tres ramas, en una sola llamada al final de `aggregate`. El recuento del temporizador
  del fan-out es así el número de solicitudes completadas que el balance de flujo de H.5.4
  compara con las respuestas 200 de k6, y una solicitud fallida por vencimiento, de unos 10 s,
  no entra en la media.
- Los fallos se cuentan por rama y causa: `timeout`, `error` e `invalid_response`; la solicitud
  sin `productId`, aparte. Los fallos se clasifican en la tarea de cada rama y en las
  comprobaciones de la respuesta, no en `awaitAll`, que solo recibe una excepción y no sabe de
  qué rama viene. Los fallos de llamada se cuentan todos, uno por rama; `invalid_response`,
  como mucho uno por solicitud, porque las comprobaciones se detienen en la primera que falla,
  como antes. La tasa de error bajo carga sigue saliendo de k6.
- `domain` decide cuándo se clasifica y en qué categorías. Solo reconocer un vencimiento
  depende del protocolo, porque exige conocer los tipos de excepción de Spring o de gRPC, que
  `domain` no tiene en su classpath: cada orquestador entrega al construirlo una función que
  responde si una excepción es un vencimiento. Los clientes no cambian.
- Las medidas se entregan a `ScatterGatherRecorder`, una interfaz de `domain` sin dependencias,
  que cada orquestador implementa con Micrometer en la tarea 4.1.6. Micrometer no entra en
  `domain` porque `domain` está también en los workers (C1).
- La implementación de la 4.1.6 registra en cero, al arrancar, todas las series: un contador
  creado con el primer fallo tendría menos lecturas que las esperadas por H.5.4, y uno que
  nunca se incrementa no tendría ninguna.
- Sin histogramas: la media del fan-out sale de la suma y el recuento acumulados, y los
  percentiles, de k6.

Queda por verificar en la tarea 4.1.6 qué excepción produce el cliente REST si el plazo vence
mientras ya se lee el cuerpo de la respuesta; el caso del worker congelado solo cubre el
vencimiento antes de recibirla.

**Causa observada en cada versión (tarea 4.1.10, 14 oct 2026).** En la suite sobre `b06037f`,
`MetricsEndpointIT` registró:

| Fallo provocado | REST | gRPC |
|---|---|---|
| Worker congelado | `timeout` | `timeout` |
| Worker detenido | `timeout` | `error` |

El worker congelado confirma, en las dos versiones, el reconocimiento del vencimiento antes de
recibir la respuesta; en REST es la comprobación que D-239 dejaba para después. El caso del
cuerpo, del párrafo anterior, sigue sin verificar.

**El worker detenido produce una causa distinta en cada versión, y no es un defecto.** Es la
consecuencia de cómo falla cada protocolo ante un destino que desaparece (entrada 30, escenario
C): en REST el intento de conexión queda colgado y la llamada termina al vencer el plazo; en
gRPC la llamada falla sin esperarlo, por un mecanismo que la entrada 30 deja como hipótesis.
Las dos clasificaciones son correctas para lo que ocurrió en cada una.

**Efecto sobre la campaña.** Si durante una corrida el kernel mata un worker por exceder su
límite de memoria, el mismo suceso recibe tratamiento distinto en cada versión: en REST aparece
como vencimiento e invalida la corrida por la regla de la entrada 16; en gRPC aparece como error
y cuenta en la tasa de error bajo carga.

**Worker detenido bajo carga (tarea 4.1.12):** ver la observación de la entrada 36.

---

## 24. Rango de identificadores utilizable por k6

**Estado:** cerrada (15 nov 2026): la regla provisional de la tarea 4.1.9 pasa a definitiva
(anexo J), sin cambios de código. Corregida el 19 oct 2026: un identificador por encima de 2^53
no produce un 502
**Momento:** WP 5.2, definición de escenarios de carga, para la decisión definitiva; tarea
4.1.9, para una regla provisional que necesita el script de R4.

k6 se programa en JavaScript, y en JavaScript los enteros por encima de 2^53 no se
representan de forma exacta. Un `productId` que supere ese umbral puede alterarse al
construir el cuerpo de la solicitud, antes incluso de salir del generador de carga.

El efecto sería particularmente engañoso. El orquestador verifica que el `productId` de cada
respuesta coincida con el de la solicitud, verificación obligatoria según la sección D.5.3 del
Anexo D. Un identificador alterado en tránsito dispararía esa verificación y produciría un
502 por cada solicitud afectada. Esos errores parecerían defectos del sistema medido cuando
en realidad serían defectos del generador de carga, y contaminarían la tasa de error, que es
criterio de validez de las corridas. *El párrafo es incorrecto: ver la corrección más abajo.*

**A decidir:** o bien acotar los identificadores de los escenarios por debajo de 2^53, o bien
tratarlos como texto en el generador. Cualquiera de las dos opciones debe ser idéntica en
ambas versiones y quedar declarada.

**Alcance limitado al generador de carga.** El conjunto de respuestas de referencia de WP 2.2
sí incluye `Long.MAX_VALUE`, porque lo consume JUnit y no k6. Esa elección no cambia: cubre la
rama de truncamiento de `PayloadSizePolicy` y no interviene en las corridas de carga.

**Corrección (19 oct 2026): un `productId` mayor que 2^53 no produce un 502.** JavaScript lo
altera antes de enviarlo: el número que k6 escribe en el cuerpo ya es el redondeado al `double` más
cercano. El orquestador recibe un identificador ya alterado, pero coherente: lo reenvía a los tres
workers, que lo devuelven igual, y la verificación de correspondencia pasa. El efecto es una
sustitución silenciosa con 200, porque se mide otro producto que el previsto, o un 400 si el valor
redondeado supera el máximo de `Long`. Es peor de lo que decía esta entrada, porque no aparece en
la tasa de error.

**Regla provisional (tarea 4.1.9).** El script de k6 envía identificadores de 1 a 1000, muy por
debajo de 2^53: el usuario virtual v (desde 1), en su iteración i (desde 0), envía
`((i · VUS + v − 1) mod 1000) + 1`. En cada ronda, los VUS usuarios cubren identificadores
consecutivos, y la secuencia recorre de 1 a 1000 y vuelve a empezar. Es determinista e igual en
las dos versiones (`measurement/k6/script.js`; entrada 35). La regla definitiva se decide en
WP 5.2, con los escenarios de carga.


**Regla definitiva (anexo J; cerrada el 15 nov 2026).** Identificadores de 1 a 1000, en el ciclo
determinista de la regla provisional, sin cambios en `measurement/k6/script.js`. Están muy por
debajo de 2^53 y acotan el tamaño de la respuesta dentro de cada nivel (entrada 11). Es la regla
con que se ejecutaron las sesiones de R5, de `v531` a `v534`.

---

## 25. Las dos tasas de error no son la misma

**Estado:** decidido (R3, 5 oct 2026); aplicado en el capítulo 4 y en el indicador de R6 del
documento de tesis; se aplica de nuevo al redactar el capítulo de R6
**Momento:** R3, definición de métricas. Se aplica al redactar R2 y R6.

El documento va a contener dos cantidades llamadas «tasa de error» que se calculan sobre
poblaciones distintas y con umbrales distintos:

| | Pruebas funcionales (R2) | Corridas de carga (R6) |
|---|---|---|
| Qué cuenta el denominador | Solicitudes con un resultado esperado declarado | Todas las solicitudes del escenario |
| Qué cuenta el numerador | Resultados distintos del declarado | Respuestas no satisfactorias |
| Los 502 provocados a propósito | No son errores: son el resultado esperado | No aplica; no se provocan fallos |
| Umbral de validez | 0 % | < 1 % |

La diferencia no es de matiz. En WP 2.2, dos de los siete casos de extremo a extremo esperan
un 502 y lo obtienen: cuentan como aciertos. Bajo la definición de R6, un 502 sería siempre un
error. Las dos definiciones son correctas en su contexto y darían resultados incompatibles si
se aplicaran cruzadas.

**A decidir:** nombrarlas de forma distinguible en el documento, de modo que no puedan
confundirse ni compararse entre sí. Un lector que vea «tasa de error 0 %» en R2 y «tasa de
error 0,4 %» en R6 no debe concluir que el sistema empeoró.

**Aplicado en los reportes de R2 (tarea 2.4.1).** Los dos reportes de pruebas funcionales la
llaman **tasa de error funcional** y remiten a esta entrada. El nombre de la de R6 sigue sin
fijar; «tasa de error bajo carga» mantendría la simetría. La decisión de nomenclatura sigue
correspondiendo a R3, y los reportes se ajustarán si cambia.

**Decisión (R3, 5 oct 2026).** La tasa de las corridas de carga se llama **tasa de error bajo
carga**. El indicador de R6 del capítulo 1, que la llamaba «tasa de error del sistema bajo
prueba», se corrige en el documento de tesis. Los reportes de R2 no cambian: usan «tasa de error
funcional».

---

## 26. La prueba de paralelismo lleva escrito el valor del timeout

**Estado:** pendiente menor
**Momento:** al resolver las entradas 15 o 16, y en todo caso antes de las corridas de R6.

La prueba que demuestra el fan-out paralelo congela los tres workers y comprueba que la
solicitud completa cuesta una vez el timeout y no tres. Sus cotas están calculadas sobre el
valor de 10 s, escrito como constante en el código de la prueba, mientras que el valor real
lo declara `scattergather.timeout` en la configuración del orquestador.

Si ese timeout cambiara —las entradas 15 y 16 pueden obligar a revisarlo— la prueba seguiría
pasando o fallando por motivos ajenos a lo que pretende demostrar, sin que nada avise. Un
timeout menor la haría fallar por la cota inferior aunque el fan-out siguiera siendo paralelo;
uno mayor la haría fallar por la superior.

**A hacer:** que la prueba lea el timeout de la configuración del despliegue en lugar de
llevarlo escrito, y derive sus cotas de ese valor.

Es menor porque el fallo sería ruidoso y no silencioso: la prueba se pondría en rojo y
obligaría a mirar. Se registra para que, cuando eso ocurra, la causa esté ya documentada.

---

## 27. Valores por defecto del soporte gRPC a neutralizar en WP 2.3

**Estado:** decidida; aplicada y comprobada en WP 2.3, el lado cliente en la tarea 2.3.3 y el
servidor en la 2.3.4; revisada al montar la infraestructura de medición, aplicada y comprobada
en la tarea 4.1.6 (14 oct 2026)
**Momento:** WP 2.3; de nuevo al montar la infraestructura de medición de R4.

El soporte gRPC de Spring Boot trae activados por defecto componentes sin equivalente en la
versión REST:

- **Observación del servidor.** Viene activada e instrumenta cada llamada con un
  interceptor que la versión REST no tiene. Desactivarla, y verificar lo mismo en el
  cliente.
- **Servicios de reflexión y de salud.** Se registran por defecto. Desactivarlos, por
  coherencia con la versión REST.
- **Spring Web en los workers.** Los workers gRPC no deben incluirlo, para que no arranque
  un Tomcat sin uso dentro del proceso medido. El orquestador gRPC sí lo necesita, por su
  interfaz externa.

**Verificado al preparar esta entrada, sobre la versión REST.** La premisa de que REST no
tiene un interceptor equivalente se sostiene. El filtro de observación de Spring MVC,
`WebMvcObservationAutoConfiguration`, está en el classpath del orquestador REST pero no se
activa: exige una clase del módulo `spring-boot-micrometer-observation` y un bean
`ObservationRegistry`, y ninguno de los dos está presente.

**Consecuencia, a comprobar en WP 2.3.** Que la versión REST carezca de observación depende,
por tanto, de que ese módulo no esté en su classpath. Si el starter de gRPC lo trae de forma
transitiva, el mismo filtro se activaría también en la **interfaz externa del orquestador
gRPC**, que usa el mismo Spring MVC: la instrumentación aparecería en la parte del camino
que debe ser idéntica en las dos versiones, y desactivar la observación de gRPC no
bastaría. Comprobar que el orquestador gRPC tampoco registra ese filtro.

**Ampliación: la ausencia de observación en la versión REST no es un estado estable.**
Depende de que `spring-boot-micrometer-observation` no esté en el classpath, y la
infraestructura de medición de R4, basada en Micrometer, puede traerlo en ambas versiones.
Bastaría con agregar esa dependencia para que la instrumentación por solicitud apareciera
sin que nadie la hubiera pedido.

**Regla:** toda instrumentación por solicitud debe ser deliberada e idéntica en ambas
versiones, nunca activada como efecto secundario de agregar una dependencia.

**Fuera de la regla:** las métricas de proceso, como la CPU y la memoria de la JVM, no actúan
por solicitud.

**Comprobado en la tarea 2.3.3, lado cliente.**

- **Interceptor de observación del cliente.** El soporte lo registraría en cada canal solo si
  estuvieran `micrometer-core`, donde vive la clase del interceptor, y un bean
  `ObservationRegistry`. No hay ninguno de los dos, y el informe de condiciones de Spring Boot
  lo confirma en funcionamiento. Aun así se desactiva por propiedad (D-186), para que deje de
  depender del classpath.
- **Consecuencia crítica: descartada.** El starter de cliente gRPC no arrastra
  `spring-boot-micrometer-observation` ni `micrometer-core`. Comparadas las dependencias
  efectivas de los dos orquestadores, los 39 artefactos del REST están en el gRPC con las
  mismas versiones, y los 37 que añade el gRPC son gRPC, Netty, Protobuf, Guava y el propio
  soporte gRPC de Spring. `micrometer-observation` está en los dos, y en los dos lo trae
  `spring-web`. `WebMvcObservationAutoConfiguration` no se activa en el orquestador gRPC por el
  mismo motivo que en el REST, la falta de `ObservationProperties`, según el informe de
  condiciones.
- **Sin servidor gRPC en el orquestador.** El starter de cliente no incluye el módulo de
  servidor, y ninguna autoconfiguración de servidor aparece en el informe.

**Comprobado en la tarea 2.3.4, lado servidor.**

- **Observación del servidor.** Exige, como la del cliente, `micrometer-core` y un bean
  `ObservationRegistry`; no hay ninguno de los dos. Se desactiva además por propiedad (D-202).
- **Reflexión y salud.** Se activan por defecto en cuanto hay un servicio gRPC, y en los
  workers lo hay. Desactivadas por propiedad (D-203), junto con la planificación de la salud,
  cuya autoconfiguración se activa aunque la salud esté desactivada e importa un planificador
  de tareas que el worker REST no tiene. El informe de condiciones confirma las tres.
- **Sin Spring Web en los workers.** No se declara `spring-boot-starter-web`, y al arrancar
  solo se levanta el servidor gRPC: ni Tomcat ni sus autoconfiguraciones aparecen.
- **Consecuencia crítica: descartada también en el servidor.** El starter de servidor no
  arrastra `spring-boot-micrometer-observation` ni `micrometer-core`. Comparadas las
  dependencias efectivas de un worker de cada versión: el REST tiene 39 artefactos, de los que
  18 son solo suyos —Tomcat, Spring Web y MVC, Jackson—; el gRPC tiene 60, de los que 39 son
  solo suyos —gRPC, Netty, Protobuf, Guava, el soporte gRPC de Spring y `grpc-services`—.
  `micrometer-observation` está en los dos, y en los dos lo trae `spring-context`.
- **Interceptor que sí queda en cada llamada.** El soporte registra un interceptor global de
  manejo de excepciones. No es instrumentación y no registra nada en el camino normal; es el
  equivalente del manejo de excepciones de Spring MVC en REST. Se conserva (D-207).

**Aplicación (R4, tarea 4.1.6).** Decisiones validadas en el chat de R4 (14 oct 2026):

- **Sin `spring-boot-starter-actuator`.** La única dependencia nueva, acordada por el autor, es
  `micrometer-registry-prometheus`, con la versión que gestiona el padre (1.17.1). La
  autoconfiguración de métricas y de observación de Spring Boot crearía un registro de
  observación que activa la instrumentación por solicitud que esta entrada prohíbe, y decenas
  de medidores automáticos que la regla de registros esperados de H.5.4 tendría que verificar
  uno por uno.
- **Ningún bean `ObservationRegistry`.** Su ausencia, junto con la propiedad de D-186, mantiene
  apagado el interceptor de observación del cliente gRPC.
- **Un módulo compartido, `orchestrator-metrics`,** que usan los dos orquestadores, de modo que
  la instrumentación es el mismo código compilado en ambas versiones. Los workers no dependen
  de él. Expone las medidas en `GET /metrics`, en el mismo puerto del orquestador.
- **Exactamente seis medidores, registrados al arrancar:** el temporizador del fan-out, el de
  las ramas por `branch`, el contador de fallos por `branch` y `cause`, el de rechazos y los
  indicadores del heap en uso y reservado. Son 24 series en Prometheus, sin histogramas, sin
  percentiles, sin etiquetas comunes y sin ningún medidor de la JVM, de Tomcat ni del proceso.
- **El registro de medidores no es un bean** (decisión del autor, 14 oct 2026, sobre un hallazgo
  de la tarea). `TomcatMetricsAutoConfiguration`, que viene en `spring-boot-tomcat` y no en
  actuator, está en el classpath de los dos orquestadores y añade sus medidores de sesiones a
  cualquier bean `MeterRegistry` en cuanto llega `micrometer-core`. El registro se crea dentro
  de la configuración y se entrega al recorder y al controlador sin publicarlo en el contexto:
  sin ese bean no se activa ninguna autoconfiguración que dependa de él, tampoco una que llegue
  con una versión futura de Spring Boot.

Resultado de las comprobaciones:

- **Dependencias efectivas.** Los dos orquestadores ganan exactamente los mismos diez
  artefactos: `orchestrator-metrics`, `micrometer-registry-prometheus`, `micrometer-core`,
  `HdrHistogram` y seis módulos del cliente de Prometheus 1.7.0 (`core`, `model`, `config`,
  `tracer-common`, `exposition-formats` y `exposition-textformats`). Ninguno es actuator ni un
  módulo de autoconfiguración de métricas o de observación. Las de los seis workers no
  cambian.
- **Informe de condiciones** de los dos orquestadores. `WebMvcObservationAutoConfiguration` no
  se activa en ninguno, porque falta la clase `ObservationProperties`.
  `TomcatMetricsAutoConfiguration` cumple su condición de clase en los dos, pero su único bean,
  `tomcatMetricsBinder`, no se crea, porque no hay ningún bean `MeterRegistry`. En gRPC,
  `GrpcClientObservationAutoConfiguration` **cumple ya su condición de clase**, porque
  `micrometer-core` trae el interceptor de observación, y solo la apaga la propiedad
  `spring.grpc.client.observation.enabled=false`. La propiedad de D-186 deja de ser redundante:
  desde esta tarea es la que sostiene la regla de esta entrada en el cliente gRPC.
- **Búsqueda exhaustiva en el informe de condiciones.** En el de los dos orquestadores se
  buscaron todas las autoconfiguraciones condicionadas a `MeterRegistry` o a
  `ObservationRegistry`, o que mencionan Micrometer u observación. Solo aparecen las tres
  anteriores, y ninguna crea beans. La única otra línea que menciona Micrometer,
  `TaskExecutorConfigurations.TaskExecutorContextPropagationConfiguration`, no depende de
  ningún registro: no se activa porque falta la clase `io.micrometer.context.ContextSnapshot`.

Desde esta tarea, la propiedad de D-186 y la ausencia de un bean `ObservationRegistry` son las
dos barreras que mantienen apagada la observación del cliente gRPC. El informe de condiciones
de los dos orquestadores se revisa de nuevo cada vez que cambien sus dependencias.
- **Series expuestas.** Con cada despliegue recién levantado y antes de ninguna solicitud,
  `/metrics` expone las 24 series, con los contadores y los recuentos en 0; solo los dos
  indicadores del heap tienen valor. Las listas de nombres y etiquetas de las dos versiones
  son idénticas.

---

## 28. Módulos de cada versión en un perfil de Maven propio

**Estado:** resuelta. Aplicada en la tarea 2.3.2 (D-151 y D-152); la suite completa pasó sobre
las imágenes REST reconstruidas desde `f29dee0`, según `reporte-pruebas-funcionales-rest.md`
**Momento:** tarea 2.3.2.

**Decisión.** Los módulos de cada versión pasan a un perfil de Maven propio. El `<modules>`
por defecto del POM raíz queda solo con `domain`; los cuatro módulos REST se listan en un
perfil `rest` y los de gRPC en un perfil `grpc`. Cada `Dockerfile` activa el perfil de su
versión.

**Motivo.** Los `Dockerfile` copian al contenedor de construcción solo `pom.xml`, `domain` y
el árbol de su propia versión, y Maven lee el índice de módulos completo antes de aplicar
`-pl`. Un módulo listado cuyo directorio no se copió aborta la construcción de la imagen. Es
el mismo problema que llevó al módulo `e2e` a un perfil (D-121 y D-122 en
`decisiones-tomadas.md`).

**Alternativas descartadas:**

1. **Que los ocho `Dockerfile` copien los dos árboles.** Acopla las construcciones de ambas
   versiones y mete el código fuente del otro protocolo en el contenedor de construcción,
   contra el principio de separación de la sección 4 de `CLAUDE.md`.
2. **Dejar REST en el índice por defecto y poner solo gRPC en un perfil.** No toca REST, pero
   rompe la simetría entre los ocho `Dockerfile` que exige el encabezado de los propios
   `Dockerfile`: los REST construirían sin activar ningún perfil y los gRPC activando uno.

**Consecuencia registrada.** Aplicarla modifica los cuatro `Dockerfile` REST, de modo que hay
que reconstruir las imágenes REST y volver a pasar la suite completa según
`docs/proceso-de-verificacion.md`. Ese pase forma parte del cierre de la tarea 2.3.2 y sirve
además como evidencia de que WP 2.3 no alteró la versión verificada.

**Textos que quedan desactualizados.** Aplicarla deja obsoletos los textos que describen el
reactor actual, y hay que actualizarlos en la misma tarea 2.3.2: la sección sobre el perfil
`e2e` de `docs/proceso-de-verificacion.md` y los comentarios del POM raíz, tanto el que
precede a `<modules>` como el que precede al perfil `e2e`.

---

## 29. Versión de Maven para construir la versión gRPC fuera de Docker

**Estado:** resuelta en la actividad V2.1: Maven Wrapper fijado a 3.9.16
**Momento:** WP 2.3, antes de las tareas 2.3.3 y 2.3.4, que añaden los módulos gRPC que
habrá que compilar.

`protobuf-maven-plugin` 5.1.8, la versión que fija `spring-boot-dependencies` 4.1.1 (D-159),
exige Maven 3.9.6 o posterior. El host de desarrollo tiene Maven 3.8.7, de modo que
`mvn -Pgrpc` falla en él antes de generar código. Las imágenes no están afectadas: construyen con
`maven:3.9.16-eclipse-temurin-21` (D-092). La compilación de la tarea 2.3.2 se verificó en esa
misma imagen, ejecutada sobre el directorio del repositorio.

La versión REST, `domain` y la suite de `e2e` siguen construyendo con Maven 3.8.7, porque
ninguno activa el perfil `grpc`.

**A decidir:** cómo se construye la versión gRPC fuera de Docker. Opciones: actualizar Maven
en el host; añadir Maven Wrapper fijado a 3.9.16, la misma versión que las imágenes; o
declarar que la versión gRPC solo se construye en contenedor. La elección afecta a la
reproducibilidad que verifica la actividad V2.1.

**Decisión (actividad V2.1): Maven Wrapper fijado a Maven 3.9.16**, la misma versión de las
imágenes de construcción. El repositorio incluye `mvnw`, `mvnw.cmd` y
`.mvn/wrapper/maven-wrapper.properties`, del tipo que no necesita jar
(`distributionType=only-script`), con la suma SHA-256 de la distribución declarada. Un tercero
necesita solo JDK 21 y Docker, y la suite se ejecuta con la misma versión de Maven que las
imágenes, en lugar de con la que tenga el host. Comprobado en un clon limpio, con un directorio
de usuario de Maven vacío: `./mvnw -Pgrpc clean install` compila en el host, incluida la
generación de código, y una suma alterada hace que el wrapper se niegue a ejecutarse
(`verificacion-v2.1.md`, §1.3).

---

## 30. Reconexión con espera creciente en los canales gRPC

**Estado:** no decidido
**Momento:** R5, junto con la mitigación de la entrada 16. WP 2.4 comprobó el caso 3, que es
el escenario C.

Cuando la conexión con un worker falla, el canal gRPC no vuelve a intentarla en cada llamada.
Queda en fallo transitorio, las llamadas fallan de inmediato sin tocar la red, y la conexión
se reintenta con una espera exponencial: 1 s la primera vez, multiplicada por 1,6 en cada
fallo, hasta 2 min, con una variación aleatoria del 20 %. Son los valores por defecto de
grpc-java, y el soporte de Spring Boot no ofrece propiedades para cambiarlos.

Comprobado en la tarea 2.3.3, fuera de contenedores y con los tres workers inaccesibles por
conexión rechazada: la primera solicitud falló en 0,16 s, intentando conectar, y las siguientes
en 0,003 s, sin intentarlo.

La versión REST no tiene equivalente: el cliente de la JDK intenta abrir una conexión en cada
solicitud que no encuentra una disponible. (Escenario de la tarea 2.3.3; en contenedores, con el
worker detenido, ver el escenario C más abajo.)

**No es un mecanismo de resiliencia de los que prohíbe CLAUDE.md §2.** No repite ninguna
llamada, no enmascara ningún error y, mientras el worker está caído, no cambia el desenlace de
ninguna solicitud: falla en las dos versiones. Lo que cambia es el costo de fallar, y ahí la
asimetría es medible: 0,16 s la primera vez y 0,003 s las siguientes en gRPC, frente a REST,
que paga un intento de conexión en cada llamada. Viene con el canal de grpc-java; no se
introdujo en el sistema.

**Se parece a un cortacircuitos, y no lo es.** Como un cortacircuitos, deja de intentar y
falla de inmediato durante una espera. Pero un cortacircuitos abre por la tasa de errores de
las llamadas y rechaza llamadas por política, aunque el destino esté disponible. Aquí el
estado lo fija el último intento de conexión: mientras la conexión existe, el canal no rechaza
ninguna llamada.

La única ventana en que el desenlace puede diferir es la recuperación: tras restaurar un
worker, la versión gRPC sigue fallando hasta el siguiente intento de conexión, y esa espera
crece con la duración del corte. Cuánto tarda REST en el mismo trance depende del escenario;
ver las mediciones por escenario más abajo. Afecta a los casos de la suite que
detienen un worker (D-134), cuya espera de disponibilidad (D-132) admite hasta 90 s: holgado
para un corte de segundos, no para uno de minutos.

Ninguna corrida válida lo activa: solo aparece con un worker inaccesible.

**Cada medición vale para su escenario.** Las cifras que siguen no describen un
comportamiento general de gRPC: cada una declara el escenario del que salió, y extenderla a
otro es una inferencia que hay que marcar como tal (ver «Aprendizajes de método»). Hay tres
escenarios medidos en contenedores, además del de la tarea 2.3.3, que fue fuera de ellos y con
la conexión rechazada. Método común: el orquestador sondeado cada 50 ms desde el host, y la
disponibilidad de cada servicio tomada de la línea de arranque de su log.

**Escenario A — arranque normal con `up -d` (tarea 2.3.5): no interviene.** En las dos
versiones los workers quedan listos antes que el orquestador, ninguna solicitud encuentra un
worker ausente, y la primera respuesta correcta llega a los 3,10 – 3,17 s en REST y a los
3,18 – 3,21 s en gRPC. Tres corridas alternadas de cada versión.

**Escenario B — arranque en frío con los workers ausentes: el canal nunca resolvió el nombre
(tarea 2.3.5).** Se arrancó solo el orquestador, se le enviaron solicitudes durante 5 s con los
workers sin arrancar, y después se arrancaron. Tres corridas alternadas de cada versión:

- Desde el primer fallo hasta la primera respuesta correcta: 10,11 – 10,16 s en REST y
  16,27 – 16,76 s en gRPC.
- Desde que el último worker quedó listo: unos 2,9 s en REST y 9,3 – 9,9 s en gRPC, con 36 o
  37 solicitudes fallidas en ese intervalo en REST y de 106 a 114 en gRPC.

En este escenario manda la resolución del nombre. Mientras el contenedor de un worker no
corre, su nombre no resuelve en la red de Compose (comprobado con `getent`), y la JVM guarda
las resoluciones fallidas durante 10 s (`networkaddress.cache.negative.ttl=10`, en la
configuración de seguridad de la imagen, entrada 22). Las dos versiones resuelven a través de
ella:

- REST vuelve a consultar en la primera solicitud posterior al vencimiento de la caché, y se
  recupera a los 10 s del primer fallo aunque el worker haya vuelto antes.
- En gRPC, la resolución fallida deja el canal en espera con la política de esta entrada. Los
  reintentos que caen dentro de los 10 s de la caché fallan sin consultar, y el primero
  posterior llega hacia los 16 s. Hay un canal por worker, cada uno con su propia secuencia, y
  la solicitud solo se completa cuando se han recuperado los tres. Es la explicación
  consistente con las cifras; los intentos no se trazaron uno a uno.

En este escenario tampoco aparece la asimetría en el costo de fallar de la tarea 2.3.3: las dos
versiones fallan desde la caché de la JVM sin tocar la red. El primer fallo costó de 133 a
138 ms en las dos, y los siguientes lo que tarda el propio sondeo.

**Escenario C — worker reiniciado que vuelve con la misma IP, como en el caso 3 de la suite
(tarea 2.4.1).** Con el sistema en marcha y la conexión con los workers ya establecida, se
detuvo `catalog-service` con `docker compose stop`, se enviaron solicitudes secuenciales
durante el corte y se volvió a arrancar. En todas las corridas el contenedor volvió con la misma
dirección IP. Las corridas gRPC son cinco sobre `5ebdd01` y seis sobre `1061a27`, con las mismas
imágenes; las REST, seis sobre `1061a27`.

| | gRPC | REST |
|---|---|---|
| Solicitud enviada durante el corte | 502 en 23 – 33 ms | 502 tras el timeout: 10 021 – 10 025 ms |
| Primer 200 tras quedar listo el worker, corte corto | 0,13 – 0,59 s (6 corridas) | 0,00 – 0,04 s (3 corridas) |
| Primer 200 tras quedar listo el worker, corte de 12 s | 2,15 – 6,83 s (5 corridas) | 0,02 – 6,98 s (3 corridas) |

**Los rangos son rangos, no valores.** En gRPC, cuatro de las cinco corridas de 12 s cayeron
entre 6,66 y 6,83 s y una en 2,15 s; en REST, dos en 6,91 y 6,98 s y una en 0,02 s. La dispersión
es coherente con que la recuperación dependa de cuándo caiga el regreso del worker respecto de
un calendario que el sistema no controla. Pocas corridas no fijan un valor: es el mismo
aprendizaje de la entrada 12.

**Limitación del método, que afecta a REST.** El corte dura hasta que vuelve la solicitud en
curso. En REST esa solicitud tarda 10 s, de modo que el corte «corto» fue en realidad de unos
10 s, no de 1 s como en gRPC. Las dos columnas no son comparables fila a fila en la duración del
corte, sino solo en lo que ocurre a partir de que el worker vuelve.

**Qué está medido y qué es inferencia:**

- *Medido:* en REST no hay conexión rechazada. Con el worker detenido su nombre no resuelve
  (`getent`), y un intento de conexión TCP desde el orquestador a la dirección que tenía se
  queda colgado; un segundo intento falla con «No route to host». La solicitud REST espera
  por eso el timeout completo. En el corte de 12 s, tras esa primera espera, las siguientes
  solicitudes REST fallaron deprisa.
- *Inferencia:* que el cliente REST intente conectar a la dirección anterior, pese a que el
  nombre ya no resuelve, apunta a que usa una resolución guardada.
- *Inferencia:* que gRPC reconecte a la dirección que ya tenía resuelta, sin volver a consultar
  el DNS, se deduce de las cifras. Durante el corte el nombre no resuelve, de modo que con la
  caché negativa de 10 s ninguna resolución nueva habría podido tener éxito antes de 10 s
  desde el corte, y tras un corte corto la primera respuesta correcta llegó entre 2,5 y 2,9 s
  después de detener el worker.
- *No establecido:* por qué gRPC falla en unos 30 ms, sin esperar el deadline, mientras REST
  espera el timeout. **Hipótesis a comprobar:** en grpc-java las llamadas son por defecto
  *fail-fast*, es decir, sin *wait-for-ready* (`CallOptions.withWaitForReady()` no está
  activado). Una llamada sobre un canal en fallo transitorio (`TRANSIENT_FAILURE`) falla de
  inmediato con estado `UNAVAILABLE` en lugar de encolarse hasta que el canal esté listo o
  venza el deadline. Si es eso, es una decisión de diseño del framework, no del transporte ni
  de la serialización, y cae en la parte «framework» de la variable agrupada de la entrada 7.
  Comprobación corta: registrar, en una corrida de diagnóstico, el estado gRPC con que falla
  la llamada durante el corte —`UNAVAILABLE` frente a `DEADLINE_EXCEEDED`—, o repetir el
  escenario con *wait-for-ready* activado y ver si la solicitud pasa a esperar el deadline.
- *No establecido:* a qué se debe la espera de unos 7 s tras el corte de 12 s. En ese corte,
  las dos versiones dieron la primera respuesta correcta a unos 20 s de detener el worker
  —19,98 a 20,04 s en gRPC, en las tres corridas de `1061a27`; 20,44 y 20,45 s en REST, en dos
  de tres—. La coincidencia sugiere un mecanismo común a las dos, quizá la caché negativa de
  DNS de la JVM, pero no se ha comprobado.

**Consecuencia para el costo de fallar.** En este escenario la asimetría se invierte respecto
de la tarea 2.3.3: una solicitud que encuentra el worker detenido cuesta unos 30 ms en gRPC y
10 s en REST. La suite no lo distingue, porque el caso 3 solo exige el 502; pero en REST ese
caso llega al 502 por el mismo camino que el caso 4, el del timeout.

**Corrección (tarea 2.4.1).** La redacción anterior de esta entrada extendía el escenario B al
caso 3 de la suite y predecía que gRPC tardaría más que REST en recuperarse. Era una
inferencia no marcada como tal, y resultó falsa: el caso 3 es el escenario C, con otro
mecanismo. En las corridas oficiales de la suite sobre `1061a27`, la prueba del caso 3 duró
2,8 s en gRPC y 12,5 s en REST, restauración incluida.

**Para la decisión de R5, son dos mecanismos y solo uno es propio de gRPC.** La caché negativa
de DNS, que solo decide en el escenario B, es un valor por defecto de la JVM, común a las dos
versiones, que fija la imagen y que no está declarado en la configuración, la misma situación que la entrada 17 describe para los
valores por defecto de las bibliotecas. La espera creciente es de grpc-java. La decisión tiene
que abarcar los dos.

**A decidir en R5,** junto con la mitigación de la entrada 16: si se acepta como
comportamiento propio de la biblioteca y se declara, o si se ajusta.

**Observado en la tarea 4.1.10 (14 oct 2026): el sistema clasifica ya la asimetría del
escenario C.** En la suite sobre `b06037f`, con `pricing-service` detenido, el orquestador
contó el fallo de la rama como `timeout` en REST y como `error` en gRPC, y la prueba completa
duró 12,46 s y 3,13 s. Es consecuencia de cada protocolo, no un defecto: REST espera el plazo
de una conexión que no llega a abrirse, y gRPC falla sin esperarlo. Avanza en parte la
comprobación corta propuesta más arriba: la llamada gRPC no terminó con `DEADLINE_EXCEEDED`,
que es lo único que se cuenta como vencimiento (D-239). Es coherente con la hipótesis de las
llamadas *fail-fast*, pero el código de estado exacto no se registró, de modo que `UNAVAILABLE`
sigue siendo una inferencia. Su efecto sobre la campaña, si un worker muere durante una
corrida, está en la entrada 23.

**Observado en la tarea 4.2.4 (26 oct 2026): la duración del caso 3 en gRPC varía entre
ejecuciones de la suite.** El reinicio de un worker detenido en gRPC varía entre ejecuciones de la
suite, de 3,1 a 5,8 s, con y sin el flag `-XX:+AlwaysPreTouch`; no se atribuye al flag. Hipótesis
no verificada: la espera creciente de reconexión de los canales gRPC de esta entrada. Las cifras,
de `DegradedSystemIT#workerDetenido` y `MetricsEndpointIT#unWorkerDetenidoCuentaUnFalloDeSuRama`,
fueron de 3,18 y 3,13 s sobre `b06037f` (tarea 4.1.10); de 5,74 y 5,82 s con el flag, sobre
`38ff7e3`; y de 3,69 y 5,34 s sin él, sobre `b9be731`. En REST, las mismas pruebas duraron entre
12,5 y 13,1 s en las tres ejecuciones. Ninguna corrida válida reinicia un worker (entrada 5).

**Worker detenido bajo carga (tarea 4.1.12):** ver la observación de la entrada 36.

---

## 31. Configuración del equipo durante la medición

**Estado:** decidida en R4 (14 oct 2026); las retenciones de paquetes, aplicadas el 13 oct 2026;
la frecuencia y el confinamiento del escritorio, aplicados en cada sesión por el registro de
ejecución de la tarea 4.1.12 y verificados sobre `3c97222` (entrada 36); el confinamiento del
`writeback`, decidido el 22 oct 2026, aplicado en cada sesión desde la tarea 4.2.1 y verificado
sobre `b85bb6d` con la serie `v421` (entrada 36)
**Momento:** cada sesión de medición, desde la prueba preliminar de WP 4.2.

Los parámetros del despliegue (entrada 5) no bastan: el equipo que lo ejecuta tiene su propia
configuración, y varias de sus partes cambian el rendimiento sin que nada lo indique.

- **Frecuencia.** `intel_pstate` en modo activo. Durante cada sesión de medición, gobernador
  `performance` y `no_turbo` = 1, para que la frecuencia no dependa de la temperatura, del
  número de núcleos activos ni de la inactividad previa. Es la mitigación de configuración de la
  deriva de la entrada 21, que el orden aleatorio de las corridas mitiga en el diseño. Los
  aplica y los registra el script de la tarea 4.1.12; no son permanentes.
- **Escritorio.** Durante cada sesión, `user.slice` se confina a las CPU 16–19, los núcleos E,
  con `systemctl set-property --runtime`, de modo que el escritorio no use los núcleos P de los
  contenedores (entrada 5). No se confina `system.slice`, porque contiene a los contenedores y un
  grupo hijo no puede usar CPU que su padre no tenga.
- **Volcado al disco (decidido el 22 oct 2026).** Durante cada sesión, el workqueue `writeback`
  del kernel se confina a las CPU 16–19, las mismas del escritorio, escribiendo su máscara en
  `/sys/devices/virtual/workqueue/writeback/cpumask`. Es fijo, como `no_turbo`: si el archivo no
  existe, la configuración del equipo falla y no se lanza ninguna corrida. Lo aplica, lo comprueba
  y lo revierte el registro de ejecución desde la tarea 4.2.1, verificado sobre `b85bb6d` con la
  serie `v421` (entrada 36).
  - *Mecanismo.* k6 y el lector escriben sus archivos en la caché de páginas; el flusher que las
    lleva al disco es trabajo del workqueue `writeback` (`bdi_wq`, `fs/fs-writeback.c`), creado
    con `WQ_UNBOUND | WQ_SYSFS` en `mm/backing-dev.c` (kernel v7.0). Sus hilos son del kernel: no
    están en `user.slice` ni en el cgroup de ningún contenedor, y podían ejecutarse en las CPU del
    orquestador. La máscara fija a sus trabajadores con `set_cpus_allowed_ptr`
    (`pool_allowed_cpus`, `kernel/workqueue.c`, v7.0): es una restricción firme, no una
    preferencia.
  - *Sin medición previa de su costo.* Confinar es simétrico entre versiones, reversible y sin
    costo: ninguna medición habría cambiado la decisión.
  - *Limitación.* No quedan confinados el hilo del journal del sistema de archivos ni las
    interrupciones del disco.
  - *Fuente.* Se leyó la fuente oficial del kernel v7.0, no la del kernel de Ubuntu
    `7.0.0-38-generic`.
- **Retenciones de paquetes (13 oct 2026).** Para que el entorno no cambie entre corridas:
  - el kernel `7.0.0-38-generic`: imagen, módulos, cabeceras y metapaquetes
    `generic-hwe-24.04`, incluidos los de NVIDIA;
  - Docker 29.8.1: `docker-ce`, `docker-ce-cli`, `containerd.io`, `docker-compose-plugin`,
    `docker-buildx-plugin` y `docker-ce-rootless-extras`.

  Las actualizaciones automáticas de seguridad siguen activas para el resto de paquetes.
- **Reparación previa del entorno.** El 8 oct 2026, una actualización automática instaló el
  kernel -38 como dependencia del metapaquete de NVIDIA, sin sus cabeceras. Los módulos de
  NVIDIA no pudieron construirse, la GPU quedó sin controlador y el escritorio se dibujaba con la
  CPU (`llvmpipe`), lo que además bloqueó las actualizaciones automáticas. Se reparó el 13 oct
  2026 instalando las cabeceras del -38, sin cambiar de kernel; desde entonces la GPU dibuja el
  escritorio.

**Pendiente para la tarea 4.1.12:** registrar en cada corrida `uname -r`, `uname -v`, el
gobernador, `no_turbo`, el confinamiento del escritorio y si algún contenedor murió, con su
causa (entrada 23). *Aplicado en la tarea 4.1.12: `uname -r` en `corridas.csv` y lo demás en los
metadatos de cada corrida, con el estado al empezar y al terminar (entrada 36).*

---

## 32. Lector de cgroups

**Estado:** decidido en R4 (16 oct 2026) e implementado y verificado en la tarea 4.1.11, sobre
`a85a94d`; lo arranca y lo detiene el registro de ejecución de la tarea 4.1.12, verificado sobre
`3c97222` (entrada 36); el anexo H se actualiza al redactar R4
**Momento:** WP 4.1, tarea 4.1.11.

El anexo H (H.3, H.4 y H.5) fija qué hace el lector: cada segundo, en una sola pasada, copia
`cpu.stat`, `memory.stat` y `memory.current` de cada contenedor, completos y sin procesar, a
`contenedores_<corrida>.csv` en formato largo. Esta entrada registra cómo se implementa.

**Decisiones del chat de R4 (16 oct 2026).**

- **Programa y contenedor.** Programa en Python, solo con la biblioteca estándar
  (`measurement/cgroup-reader/reader.py`), en su propio contenedor, con el conjunto de CPU 6–7,
  128 MiB de memoria sin swap y sin reinicio. Imagen `python:3.14.8-slim-trixie`, fijada por el
  digest del índice multiplataforma,
  `sha256:a2b82f3c48559aa0a8446d9af49826b6e2b2016f4cd2afabfe6013ec53729170`. Es un servicio de
  `deploy/compose.common.yml` que los dos despliegues heredan con `extends`, en el perfil de
  Compose `medicion`, de modo que no arranca con el sistema ni durante la suite.
- **Siete contenedores, no cuatro.** El lector lee los cuatro del sistema, k6, Prometheus y él
  mismo: así WP 4.2 puede comprobar que k6 no se satura y medir la sobrecarga de la captura.
  Recibe al arrancar la lista de contenedores a leer, como pares `nombre=id`, y localiza su
  propio cgroup en `/proc/self/cgroup`. En la tarea 4.1.11 k6 y Prometheus aún no existían, y se
  verificó con los cuatro servicios y el propio lector. **H.4 y la Tabla H.7 del anexo H dicen
  «los cuatro contenedores»; se actualizarán al redactar R4.**
- **Horario fijo.** La pasada *k* empieza en el instante inicial más *k* segundos, medidos con un
  reloj monotónico; nunca «leer y luego esperar 1 s». Cada pasada lleva una sola marca de tiempo:
  el reloj de pared al empezarla, en microsegundos desde el 1 de enero de 1970 (UTC). Si una
  pasada no cabe en su segundo, se salta el instante siguiente y se anota la incidencia.
- **Archivos completos**, sin filtrar campos.
- **Contenedor que desaparece.** El lector no se detiene: sigue con los demás, deja de escribir
  filas de ese contenedor y anota la incidencia. Las filas que faltan las detecta la regla de
  H.5.4.
- **Incidencias** en `incidencias_<corrida>.csv`: `id_corrida, t_us, contenedor, tipo, detalle`.
- **Validador de captura** (`measurement/validate_capture.py`), también en Python y solo con la
  biblioteca estándar. Comprueba sobre `contenedores_<corrida>.csv` que cada par de contenedor y
  campo aparece en todas las pasadas del archivo, sin tolerancia; que ningún campo está vacío;
  que entre pasadas consecutivas media 1 s ± 50 ms; y que `usage_usec` nunca decrece. Informa
  además la comparación de la entrada 18, sin criterio. La tolerancia de una lectura en los
  bordes de H.5.4 es frente a la ventana de `corridas.csv`, y se aplicará en la tarea 4.1.12:
  entre la primera y la última pasada del propio archivo no hay bordes, y con tolerancia pasaría
  sin detectarse una lectura que falta en medio de un contenedor.

**Acceso a los cgroups.** Basta con crear el contenedor con el espacio de nombres de cgroup del
equipo (`cgroup: host`). Comprobado con Docker 29.8.1, cgroups v2 y driver systemd: con el
espacio de nombres propio, que es el valor por defecto, `/proc/self/cgroup` vale `0::/` y
`/sys/fs/cgroup` muestra solo el cgroup del contenedor; con el del equipo, Docker monta en
`/sys/fs/cgroup` la jerarquía completa, en solo lectura, y `/proc/self/cgroup` da la ruta del
propio cgroup. El lector corre como uid 1000, con capacidades efectivas nulas, y un intento de
escritura falla con `Read-only file system`. No hace falta el socket de Docker, ni modo
privilegiado, ni capacidades añadidas, ni un volumen adicional.

**Verificación (tarea 4.1.11, sobre `a85a94d`).** En cada versión, con el despliegue levantado
y una solicitud correcta por segundo desde el equipo:

| | REST | gRPC |
|---|---|---|
| Captura de unos 60 s: validador | pasa | pasa |
| Filas · pasadas · duración | 24 300 · 60 · 59,000 s | 24 300 · 60 · 59,000 s |
| Intervalo entre pasadas | 999,9 – 1000,1 ms | 999,9 – 1000,2 ms |
| Incidencias | ninguna | ninguna |
| Salida ante `docker stop` | 0,125 s, código 0 | 0,123 s, código 0 |
| CPU del lector | 247,1 ms en 59 s: 0,42 % de una CPU | 258,4 ms en 59 s: 0,44 % de una CPU |

Con `inventory-service` detenido a mitad de una captura de unos 30 s, en las dos versiones el
lector siguió hasta su parada, anotó una sola incidencia (`contenedor_desaparecido`, de
inventory), las filas de los otros cuatro contenedores continuaron completas y el validador
falló en a) solo por inventory: presente en 14 de 39 pasadas en REST y en 15 de 30 en gRPC. La
captura REST duró 38 s porque el lector se detuvo después de las últimas solicitudes, que con el
worker detenido esperan el timeout. La diferencia de memoria de la comprobación e) está en la
entrada 18.

La CPU del lector es una primera referencia de su sobrecarga, con cinco contenedores y casi sin
carga. **No es la comprobación del 5 %**, cuyo método se fija en la tarea 4.2.1. *Fijado en la
tarea 4.2.1: reducción del throughput entre corridas con captura y sin ella, con N = 10 y tres
resultados posibles (entrada 37, decisión 4).*

---

## 33. Prometheus y la exportación de sus lecturas

**Estado:** decidido en R4 (16 oct 2026) e implementado y verificado en la tarea 4.1.7, sobre
`31916fb`; lo arranca, lo exporta y lo destruye el registro de ejecución de la tarea 4.1.12, con
los requisitos del final de esta entrada, aplicados y verificados sobre `3c97222` (entrada 36)
**Momento:** WP 4.1, tarea 4.1.7.

El anexo H fija el archivo: `orquestador_<corrida>.csv`, de Prometheus, una fila por lectura de
una serie, con `id_corrida` (texto), `t_us` (entero), `metrica` (texto), `etiquetas` (texto: rama
o causa del fallo) y `valor` (decimal); tiempos en microsegundos desde el 1 de enero de 1970
(UTC), decimales con punto, frecuencia de 1 s y datos sin procesar. Esta entrada registra cómo se
implementa.

**Decisiones del chat de R4 (16 oct 2026).**

- **Contenedor.** Prometheus es un servicio de `deploy/compose.common.yml`, heredado por los dos
  despliegues, en el perfil `medicion`, con el conjunto de CPU 6–7, sin reinicio y con imagen
  fijada por digest. Arranca vacío en cada corrida y se destruye al terminar, después de
  exportar: su almacenamiento vive en un tmpfs, no en disco. No publica puertos; se le accede
  por la red del despliegue.
- **Lectura.** Un único trabajo: `orchestrator-service:8080/metrics`, cada 1 s, con un plazo de
  0,5 s por lectura (`deploy/prometheus/prometheus.yml`). Sin reglas, alertas ni almacenamiento
  remoto. Se exporta también `up`, que Prometheus genera en cada lectura.
- **Exportación de lecturas crudas.** Un vector de rango,
  `{__name__=~"scattergather_.*|up"}[<duración>]`, en `/api/v1/query`, nunca `query_range`, que
  evalúa en una cuadrícula y rellenaría una lectura perdida con la anterior.
- **Exportador** (`measurement/export_prometheus.py`): Python, solo con la biblioteca estándar,
  como contenedor efímero en la red del despliegue y con la misma imagen base del lector.
  Recibe el id de corrida, el instante de fin (µs) y la duración (s). `t_us` es la marca de la
  lectura convertida de ms a µs; `valor` se copia tal como lo devuelve Prometheus; `etiquetas`
  son las de la serie sin `__name__`, `job` ni `instance`, como `clave=valor` ordenadas y unidas
  por `;`, o `-` si no tiene. Sale con código distinto de cero si Prometheus no responde o si la
  respuesta no tiene la forma esperada, sin dejar un archivo a medias.
- **Validador.** `measurement/validate_capture.py` reconoce el archivo por su cabecera y aplica
  a `orquestador_<corrida>.csv` la misma regla exacta que al del lector (entrada 32): cada par de
  metrica y etiquetas en todas las lecturas (valores distintos de `t_us`) del archivo, sin
  tolerancia; lecturas consecutivas a 1 s ± 50 ms; `up` = 1 en todas; contadores (`_count`,
  `_sum`, `_total`) no decrecientes; ningún campo vacío; las 24 series más `up`.

**Implementación.** Prometheus 3.13.4, de la rama de soporte extendido vigente (correcciones
hasta el 31 jul 2027), fijado por el digest del índice multiplataforma,
`sha256:87861b8cf91579109319ebc300f3f1060e6da9c05d6ae8ad15a20c879e84e32e`. Memoria: 256 MiB sin
swap, que incluyen el tmpfs de 64 MiB; en un ensayo previo usó unos 32 MiB, con un pico de
40 MiB al arrancar. El sistema de archivos del contenedor es de solo lectura, de modo que el
tmpfs es el único sitio donde puede escribir. El tmpfs lleva modo 1777: Docker le copia el modo
del directorio de la imagen pero no su dueño, y Prometheus, que corre como `nobody`, no podía
escribir. La imagen declara `/prometheus` como volumen; con el tmpfs encima, Docker no crea el
volumen anónimo en disco, comprobado tras bajar el despliegue.

**Cuando una lectura falla, faltan las series.** Prometheus registra `up` = 0 y no guarda
ninguna serie `scattergather_*` en ese instante; el vector de rango descarta además los
marcadores de obsolescencia. Una lectura fallida aparece así en el archivo con `up` y nada más,
y el validador falla en a) y en e) en las mismas lecturas. Es lo que se verificó con el paso 2.

**Verificación (tarea 4.1.7, sobre `31916fb`).** En cada versión, con el despliegue, Prometheus y
el lector levantados (seis contenedores: los cuatro del sistema, Prometheus y el lector) y una
solicitud correcta por segundo desde el equipo:

| | REST | gRPC |
|---|---|---|
| Paso 1, unos 60 s: solicitudes | 60, todas 200 | 60, todas 200 |
| Exportación: filas · series · lecturas | 1 500 · 25 · 60 | 1 500 · 25 · 60 |
| Validador, `orquestador_*.csv` | pasa; intervalo 1000,0 ms | pasa; intervalo 1000,0 ms |
| Validador, `contenedores_*.csv` (64 pasadas) | pasa; 999,9 – 1000,1 ms; sin incidencias | pasa; 999,9 – 1000,1 ms; sin incidencias |
| `scattergather_fanout_seconds_count` en la ventana | de 2 a 60: aumento de 58 | de 2 a 60: aumento de 58 |
| Solicitudes 200 completadas en la ventana | 58 | 58 |
| Paso 2: pausa de 3 s, desde la primera lectura | +10,774 a +13,813 s | +9,859 a +12,892 s |
| Paso 2: lecturas con `up` = 0 (e) y con series ausentes (a) | +11, +12 y +13 s, las mismas | +10, +11 y +12 s, las mismas |
| Paso 2: validador, `orquestador_*.csv` | falla solo en a) y e) | falla solo en a) y e) |
| Paso 2: validador, `contenedores_*.csv` | pasa | pasa |
| CPU de Prometheus, paso 1 | 238,2 ms en 59 s: 0,40 % de una CPU | 253,2 ms en 59 s: 0,43 % de una CPU |
| Memoria de Prometheus, máximo de `memory.current` | 29,7 MiB | 36,1 MiB |
| tmpfs (`shmem`), máximo | 36 KiB | 36 KiB |

La ventana del recuento va de la primera a la última lectura exportada. La primera lectura llegó
entre 1,2 y 1,3 s después de la primera solicitud, de modo que el recuento empezó en 2; al final
vale 60, el total enviado. En el paso 2, la lectura siguiente a la reanudación ya estuvo completa
(en REST, 0,19 s después), y las tres solicitudes enviadas durante la pausa tardaron 3,0, 2,05 y
1,05 s y terminaron en 200. La CPU de Prometheus es una primera referencia de su sobrecarga, con
casi nada de carga. **No es la comprobación del 5 %**, cuyo método se fija en la tarea 4.2.1.
*Fijado en la tarea 4.2.1: entrada 37, decisión 4.*

**Limitación de esta verificación.** El guion que la ejecutó no está versionado, y de él se
documentaron las condiciones, no la secuencia exacta de comandos y esperas: no puede reproducirse
paso a paso desde el repositorio. La prueba preliminar de WP 4.2 vuelve a verificar Prometheus y
su exportación con el arnés versionado de la tarea 4.1.12.

**Requisitos del registro de ejecución (tarea 4.1.12),** observados en esta verificación:

1. **Prometheus debe estar leyendo antes de que empiece la corrida.** Con 3 s entre su arranque y
   la primera solicitud, su primera lectura llegó entre 1,2 y 2,1 s después de ella; en el paso 2
   de gRPC, el archivo quedó con 29 lecturas en lugar de 30. El registro debe esperar a que haya
   una primera lectura con `up` = 1 antes de abrir la ventana de la corrida.
2. **Los contenedores del lector lanzados con `run -d` no se eliminan solos.** Terminan con
   código 0 ante `docker stop`, pero quedan detenidos, y ni siquiera `--profile medicion down` los
   elimina. El registro debe eliminarlos, o lanzarlos con `--rm`.
3. **El despliegue se baja con `--profile medicion down`.** Sin el perfil, `down` no elimina a
   Prometheus, y la red del despliegue queda en uso.

Los requisitos que añadió la verificación de k6, entre ellos el cierre de la ventana con una lectura
de Prometheus posterior a la última respuesta, están en la entrada 35.

---

## 34. Grafana

**Estado:** decidido en R4 (16 oct 2026) e implementado y verificado en la tarea 4.1.8, sobre
`9c838f7`; desde el 19 oct 2026, solo para exploración manual, fuera del arnés de la tarea 4.1.12
**Momento:** WP 4.1, tarea 4.1.8.

Grafana solo visualiza las series del orquestador que recolecta Prometheus. No es un observador
de la medición ni fuente de datos del análisis, que trabaja sobre `orquestador_<corrida>.csv`. El
alcance es el de la contingencia del riesgo 1 del Anexo A: paneles básicos.

**Decisiones del chat de R4 (16 oct 2026).**

- **Solo en las pruebas preliminares de WP 4.2, nunca en la campaña de R6.** Sus consultas
  cargan a Prometheus, que comparte las CPU 6–7 con el lector; el navegador que lo muestra es
  carga más en el equipo; y nada de lo que muestra hace falta para obtener los resultados.
  *En cuanto a las pruebas preliminares, sustituido el 19 oct 2026: ver «Solo exploración manual»,
  al final de esta entrada.*
- **Contenedor.** Servicio de `deploy/compose.common.yml`, heredado por los dos despliegues, en un
  perfil de Compose propio, `visualizacion`, distinto de `medicion`: levantar la medición nunca lo
  arranca. Imagen OSS fijada por digest. Conjunto de CPU 16–19, los núcleos E, que son los del
  escritorio: Grafana y el navegador no compiten con el sistema medido, ni con los observadores,
  ni con k6. Sin reinicio y con límite de memoria justificado.
- **Acceso.** Es el único componente, fuera de los cuatro servicios medidos, que publica un
  puerto, y solo en `127.0.0.1:3000`, para el navegador del equipo. Acceso anónimo de solo
  lectura, sin inicio de sesión y sin complementos externos.
- **Aprovisionamiento.** La fuente de datos (Prometheus, por la red del despliegue) y el tablero
  se aprovisionan desde archivos versionados en `deploy/grafana/`. Nada se configura a mano en la
  interfaz, y la interfaz no puede guardar cambios.
- **Tablero único**, con cinco paneles: la media del fan-out en ventanas de 10 s (incremento de
  `_sum` dividido entre incremento de `_count`); lo mismo para cada rama; los fallos por rama y
  causa y las solicitudes rechazadas; `up`; y el heap usado y reservado.

**El prompt de la tarea decía `invalid_request`,** una serie que no existe. Era un error de
nombre: se refería a `scattergather_rejected_total`, la solicitud sin `productId` (entrada 23).
`invalid_response` ya aparece como causa entre los fallos por rama. Confirmado por el autor el
16 oct 2026.

**Implementación.**

- **Imagen.** Grafana 13.2.4, la estable vigente, fijada por el digest del índice
  multiplataforma, `sha256:dbbc38ea21103cefb50396340cd88afec779c7e070b0a7bf5a75b4ce46651d3f`,
  consultado el 16 oct 2026. Grafana no publica versiones de soporte extendido. Desde la 13.0 la
  edición OSS se publica como `grafana/grafana`; `grafana/grafana-oss` dejó de actualizarse en la
  13.0.2.
- **Complementos empaquetados.** En Grafana 13 la fuente de datos de Prometheus es un complemento
  que la imagen trae ya dentro, no uno externo: no se descarga. Corre como un proceso aparte que
  Grafana arranca al iniciar, igual que otras doce fuentes de datos de la imagen. Las doce se
  desactivan (`GF_PLUGINS_DISABLE_PLUGINS`), y en el contenedor quedan dos procesos: Grafana y la
  fuente de Prometheus. Para arrancarla, Grafana escribe en `/tmp`.
- **Sin salir a Internet.** Desactivados la instalación de complementos que Grafana hace por
  defecto al arrancar, su catálogo, la comprobación de versiones, las estadísticas de uso, las
  noticias, Gravatar y las alertas. La única conexión establecida en la verificación fue con
  `prometheus:9090`.
- **Sin disco.** Sistema de archivos del contenedor en solo lectura, con dos tmpfs de 64 MiB en
  modo 1777: el directorio de datos, cuya base SQLite el aprovisionamiento recrea en cada
  arranque, y `/tmp`. Registro solo en la salida estándar.
- **Memoria.** 512 MiB sin swap, que incluyen los tmpfs. En el ensayo previo Grafana usó 154 MiB
  tras arrancar y responder a la API, y 207 MiB como máximo con el tablero abierto en el
  navegador; el límite deja un margen de unas 2,5 veces.
- **Fallos en ventanas de 10 s.** El panel de fallos muestra el incremento en cada ventana, no el
  contador acumulado, por coherencia con los de medias. Prometheus extrapola el incremento a los
  bordes de la ventana, de modo que el valor puede no ser entero; los recuentos exactos están en
  el CSV.

**Verificación (tarea 4.1.8, sobre `9c838f7`).** En cada versión, con el despliegue, Prometheus y
Grafana levantados y una solicitud correcta por segundo desde el equipo durante 60 s, y con las
comprobaciones por la API de Grafana como usuario anónimo:

| | REST | gRPC |
|---|---|---|
| Solicitudes | 60, todas 200 | 60, todas 200 |
| Salud de la fuente de datos | 200, `OK` | 200, `OK` |
| Consultas de los cinco paneles (7 consultas) | todas con series y valores numéricos | todas con series y valores numéricos |
| Con solo el perfil `medicion`, ¿aparece Grafana en `docker compose config`? | no | no |
| Tablero aprovisionado, `canEdit` y `canSave` | sí, false, false | sí, false, false |
| Guardar un tablero o crear una fuente de datos como anónimo | 403 | 403 |
| `/login` y autenticación básica | 400 y 401 | 400 y 401 |
| cgroup | CPU 16–19, 512 MiB, swap 0 | CPU 16–19, 512 MiB, swap 0 |
| Puerto · reinicio · solo lectura | `127.0.0.1:3000` · no · sí | `127.0.0.1:3000` · no · sí |
| Conexiones TCP establecidas | solo con `prometheus:9090` | solo con `prometheus:9090` |
| Errores en el registro de Grafana | 0 | 0 |
| Memoria tras las comprobaciones | 154 MiB | 150 MiB; 156 MiB de pico con el tablero en el navegador |

En los paneles de fallos y rechazadas los valores son 0, porque no hubo fallos. El tablero se vio
completo en el navegador en las dos versiones. Cada despliegue se bajó con
`--profile medicion --profile visualizacion down`, sin dejar contenedores, redes ni volúmenes.

**Limitación de esta verificación.** El guion que la ejecutó no está versionado, y de él se
documentaron las condiciones, no la secuencia exacta de comandos y esperas: no puede reproducirse
paso a paso desde el repositorio. La prueba preliminar de WP 4.2 no suple esta limitación, porque
Grafana no sigue las corridas del arnés de la tarea 4.1.12 (ver «Solo exploración manual»). La
limitación no afecta a ningún dato: Grafana no es un observador de la medición, y el análisis
trabaja sobre los CSV.

**La sobrecarga de la captura se mide en la tarea 4.2.1 sin Grafana levantado,** porque la campaña
no lo usa. Con Grafana en marcha, sus consultas cargarían a Prometheus, en las CPU de los
observadores, y la sobrecarga medida no sería la de la campaña. Si la medición se hace con el
arnés de la tarea 4.1.12, que nunca levanta Grafana, la condición se cumple por construcción.

**Solo exploración manual (19 oct 2026).** Grafana queda para explorar a mano un despliegue
levantado a mano, fuera del arnés de la tarea 4.1.12. No puede seguir las corridas del arnés:
cada corrida crea Prometheus vacío y recrea la red del despliegue; el arnés no empieza si queda
algún contenedor del proyecto, y baja el despliegue con el perfil `visualizacion`; y REST y gRPC
son proyectos distintos, con redes distintas, que publican los dos `127.0.0.1:3000`, de modo que
un Grafana dentro de un proyecto no puede atender una lista de corridas que mezcle versiones. Que
sobreviviera entre corridas exigiría sacarlo de los dos despliegues y que el arnés lo conectara a
la red de cada corrida y lo desconectara antes de bajarla: hacerlo parte del arnés, que la
tarea 4.1.12 excluye. Decisión del autor.

---

## 35. k6: generador de carga y registro de cada solicitud

**Estado:** decidido en R4 (16 oct 2026); implementado en la tarea 4.1.9 sobre `1cb6887`,
corregido en `f8c6cec` y verificado sobre `d4640bd`, que contiene esa corrección, con la ronda 3
de la verificación. Sus requisitos se aplicaron en la tarea 4.1.12, verificada sobre `3c97222`
(entrada 36), y sus comprobaciones se hicieron en WP 4.2, con la sesión `v422` (27 oct 2026)
**Momento:** WP 4.1, tareas 4.1.1 y 4.1.9.

El anexo H fija lo que k6 debe producir. El tiempo de respuesta es el «intervalo entre el envío de
una solicitud por el generador de carga y la recepción completa de su respuesta» (H.2.1). El
archivo es `solicitudes_<corrida>.csv`, de k6, con una fila por solicitud: `id_corrida` (texto),
`t_inicio_us` (entero), `duracion_ms` (decimal) y `estado_http` (entero), con tiempos en
microsegundos desde el 1 de enero de 1970 (UTC) y decimales con punto (H.5.3). Su número de filas
coincide con las solicitudes enviadas que informa el propio generador (H.5.4). Esta entrada
registra cómo se implementa.

**Decisiones del chat de R4 (16 oct 2026).**

- **Modelo cerrado:** N usuarios virtuales que repiten sin pausa enviar, esperar la respuesta y
  volver a enviar (ejecutor `constant-vus`, duración fija). La concurrencia es N.
- **Plazo de 30 s por solicitud,** por encima de los 10 s del orquestador, para que k6 nunca corte
  una solicitud que el sistema iba a completar.
- **`productId` determinista entre 1 y 1000,** función del usuario virtual y de la iteración, igual
  en las dos versiones (entrada 24).
- **Cada usuario virtual reutiliza su conexión,** como hace k6 por defecto.
- **Solo se registra el código de estado:** el cuerpo se lee entero y se descarta sin analizarlo
  (`discardResponseBodies`), porque bajo carga no se verifica el servicio prestado incorrectamente
  (H.1).
- **Contenedor efímero** del perfil `medicion`, con las CPU 12–15, imagen fijada por digest, en la
  red del despliegue y contra `http://orchestrator-service:8080/api/products/summary`, sin puertos
  publicados (entrada 13).

**Qué mide k6 (tarea 4.1.1).** Contrastado con el código fuente de k6 v2.3.0, en el commit
`e088784`, el mismo que informa la imagen, y con su documentación:

| Pregunta | Respuesta | Fuente |
|---|---|---|
| Qué suma `http_req_duration` | Envío, espera y recepción: desde que k6 tiene la conexión (`GotConn`) hasta que termina de leer el cuerpo, también cuando lo descarta. Excluye `http_req_blocked`, que cubre la espera por una conexión libre y, en la primera solicitud de cada conexión, la resolución DNS y el establecimiento TCP | `lib/netext/httpext/tracer.go`, `Trail.Duration`; `request.go` llama a `Done()` después de `readResponseBody`; referencia de métricas |
| A qué instante corresponde la marca de cada muestra | Al fin de la solicitud: `Time: tr.EndTime`, el `time.Now()` de `Done()`. El inicio es fin − duración, que es exactamente `GotConn` | `tracer.go`; la referencia de métricas dice que la marca se emite al final de la solicitud |
| Resolución de la marca | Nanosegundos, con `timeFormat=unix_nano` en la salida CSV; la duración sale en ms con seis decimales, es decir, en ns | `internal/output/csv/config.go` y `output.go`; `metrics.D` |
| Código de una solicitud sin respuesta | `status` 0, con el motivo en `error_code`: 1050 si vence el plazo, con una duración igual al plazo; 1212 si se rechaza la conexión, con duración 0 | `transport.go`; página de códigos de error |
| Solicitudes enviadas | Una muestra de `http_reqs`, con valor 1, por cada solicitud terminada, con respuesta o sin ella | `tracer.go`, `SaveSamples` |
| Intervalo por iteración | `iteration_duration`: la ejecución completa de la función del usuario virtual, incluido el JavaScript que arma el cuerpo. No se usa | referencia de métricas |

`http_req_duration` coincide con H.2.1: va del envío a la recepción completa. El único matiz es la
primera solicitud de cada conexión, que no incluye el establecimiento de la conexión, porque
ocurre antes del envío. Una prueba de concepto aislada, contra un servidor de juguete, lo
corroboró: en las 11 solicitudes, el inicio reconstruido cayó entre un `Date.now()` tomado justo
antes de `http.post` y otro tomado justo después.

**Implementación.**

- **Versión.** k6 2.3.0, la estable vigente; la serie 1.8 solo recibe parches de seguridad. Imagen
  `grafana/k6:2.3.0@sha256:9c2dee7f8ed74d317e4027c06a10f169b625638189de8d4555d0b3486a5aeb34`, el
  índice multiplataforma, consultado el 16 oct 2026. Sin extensiones xk6.
- **Script** (`measurement/k6/script.js`). `constant-vus` con `VUS` y `DURATION_S`, que recibe por
  variables de entorno, y `gracefulStop` de 35 s: por encima del plazo de 30 s, para que toda
  solicitud en curso al terminar la duración acabe, con respuesta o con plazo vencido, y quede
  registrada antes del corte forzoso. Plazo de 30 s, `discardResponseBodies` y `systemTags`
  `status` y `error_code`. Sin umbrales, sin `check()` y sin pausas.
  `productId = ((i · VUS + v − 1) mod 1000) + 1`, con v el usuario virtual (desde 1) e i su
  iteración (desde 0).
- **Punto de entrada** (`measurement/k6/run.sh`). Recibe `RUN_ID`, `VUS` y `DURATION_S`, los
  valida y se niega a arrancar si ya existe la salida en bruto, porque k6 la truncaría. Lanza k6
  con `--summary-mode=disabled --no-thresholds --no-usage-report --include-system-env-vars=false
  --quiet` y con la salida CSV nativa, `timeFormat=unix_nano`, comprimida por el sufijo `.gz`:
  `runs/k6_<corrida>.csv.gz`. Sin `--no-usage-report`, k6 enviaría a Grafana un informe de uso al
  arrancar.
- **Servicio `k6`** en `deploy/compose.common.yml`, heredado por los dos despliegues: perfil
  `medicion`, CPU 12–15, usuario 1000:1000, `restart: "no"`, sistema de archivos de solo lectura y
  sin puertos. Se lanza con
  `docker compose -f deploy/docker-compose.<versión>.yml run --rm -e RUN_ID=<id> -e VUS=<N> -e DURATION_S=<s> k6`.
- **Conversor** (`measurement/convert_k6.py`). `t_inicio_us = (fin_ns − duración_ns) // 1000`, con
  el fin tomado de la marca de cada muestra de `http_req_duration`. `duracion_ms` se copia con sus
  seis decimales, y `estado_http` sale de la etiqueta `status`. En la misma pasada cuenta las
  filas `http_reqs`, que son las solicitudes enviadas que informa k6, y escribe ese número en la
  salida estándar. Lee en flujo, escribe el archivo completo o nada y no sobrescribe.
- **Validador** (`measurement/validate_capture.py`). Reconoce `solicitudes_<corrida>.csv` por su
  cabecera y recibe las solicitudes enviadas. Comprueba que las filas sean igual a las enviadas,
  sin tolerancia; que no haya campos vacíos; que `estado_http` sea entero, y que `duracion_ms` sea
  un decimal no negativo.

**`estado_http` = 0 es la convención de k6 para una solicitud sin respuesta,** por plazo vencido o
conexión rechazada, y no un código HTTP. Se mantiene así, declarado, y cuenta como error en la
tasa de error bajo carga.

**Que las filas coincidan con `http_reqs` comprueba la conversión, no la captura.** Las dos cifras
salen de las mismas muestras de k6. La comprobación independiente de la captura de k6 es el
balance de flujo contra el orquestador (H.5.4): las respuestas 200 de k6 frente al aumento de
`scattergather_fanout_seconds_count`.

**Sin resumen ni umbrales: `--summary-mode=disabled` y `--no-thresholds`.** Con el resumen o con
los umbrales habilitados, k6 crea un ingestor de métricas que añade cada muestra a su sink
(`internal/metrics/engine/ingester.go:90`), y el sink de las métricas de tipo Trend guarda cada
valor para calcular percentiles (`metrics/sink.go:138`). Los umbrales están habilitados por
defecto aunque el script no defina ninguno, y por eso hace falta también el segundo flag. En la
primera verificación, con el resumen, la memoria anónima de k6 creció 212 B por solicitud en REST
y 228 B en gRPC, y su `memory.current` llegó a 457 MiB en un minuto a 27 000 solicitudes por
segundo: con 1 GiB, k6 habría muerto hacia el tercer minuto. El resumen era de donde salía
`http_reqs.count`; ahora las solicitudes enviadas se cuentan en la salida en bruto.

**Memoria de k6, medida.** En un ensayo contra gRPC, sin resumen ni umbrales, con N = 10, unas
28 000 solicitudes por segundo y 300 s, la memoria anónima osciló entre 72 y 132 MiB con los
ciclos del recolector de Go, sin crecer. La caché de páginas del archivo que escribe k6 se carga a
su cgroup y crece con él, unos 2 MiB/s a ese ritmo: llegó a 620 MiB, con `memory.current` en
755 MiB. Con un límite de prueba de 200 MiB, alcanzado a los 40 s, el kernel liberó esa caché
—`max` de `memory.events` llegó a 6 932 a los 90 s— sin matar a k6 (`oom_kill` 0) y sin cambio
visible en el ritmo, la mediana ni el p99. Por eso, **para vigilar k6 se usa `anon` de
`memory.stat`, no `memory.current`**. `mem_limit` queda en 1 GiB, casi ocho veces la memoria
anónima máxima. La primera justificación, por usuario virtual y medida en una prueba de concepto a
pocos cientos de solicitudes por segundo, se descartó (aprendizajes de método).

**Verificación.** Tres rondas. En cada versión, con el despliegue, Prometheus y el lector
levantados, este último sobre siete contenedores, k6 incluido, y k6 con N = 10 durante 60 s:

| Ronda | Corridas | Revisión | Resultado |
|---|---|---|---|
| 1 | `v419-rest-1`, `v419-grpc-1` | `1cb6887`, con el resumen activo | Antecedente. Validadores y balance (0) pasan. Dos problemas: k6 abrió 6 412 y 16 287 conexiones en lugar de 10, por `max-keep-alive-requests` de Tomcat (corrección de la tarea 4.1.5, entrada 9), y su memoria crecía con cada solicitud (corrección `f8c6cec`) |
| 2 | `v419-rest-2`, `v419-grpc-2` | `d4640bd`, que contiene `f8c6cec` | REST pasa todo. gRPC pasa los validadores, pero el balance da **−33**: la ventana terminó con carga |
| 3 | `v419-rest-3`, `v419-grpc-3` | `d4640bd`, que contiene `f8c6cec` | Pasan todo, con la ventana cerrada 2 s después del fin de k6 |

**La tarea 4.1.9 se da por verificada sobre `d4640bd` con la ronda 3.** La ronda 1, sobre
`1cb6887` y con el resumen activo, queda como antecedente: sus dos problemas motivaron las dos
correcciones. `d4640bd` contiene la de k6, `f8c6cec`, y la de Tomcat. La ronda 2 se registra
porque su −33 es el que motivó el cuarto requisito del final de esta entrada.

En la ronda 1: 640 929 solicitudes en REST y 1 628 312 en gRPC, todas 200; mediana y p99 de
`duracion_ms`, 0,742 y 4,277 ms en REST y 0,272 y 1,395 ms en gRPC; CPU de k6, 94 y 88 µs por
solicitud.

Rondas 2 y 3, sobre `d4640bd`; las duraciones, redondeadas a µs:

| | REST-2 | gRPC-2 | REST-3 | gRPC-3 |
|---|---|---|---|---|
| Solicitudes, todas 200; filas `http_reqs` = filas convertidas | 647 354 | 1 448 974 | 665 044 | 1 564 940 |
| Mediana / p99 de `duracion_ms` | 0,719 / 4,362 ms | 0,286 / 1,745 ms | 0,712 / 4,184 ms | 0,274 / 1,462 ms |
| Validadores de los tres archivos | pasan | pasan | pasan | pasan |
| Primera lectura de Prometheus antes de la primera solicitud | 7,604 s | 7,488 s | 8,082 s | 7,634 s |
| Última lectura respecto de la última respuesta | +0,399 s | **−0,487 s** | +1,917 s | +2,366 s |
| Balance de flujo | 0 | **−33** | 0 | 0 |
| Conexiones que abre k6 | 10 | 10 | 10 | 10 |
| Media de k6 / media del fan-out | 0,887 / 0,710 ms | 0,370 / 0,208 ms | 0,863 / 0,691 ms | 0,340 / 0,187 ms |
| CPU de k6: porcentaje de una CPU; por solicitud | 114,5 %; 106 µs | 251,4 %; 103 µs | 116,0 %; 104 µs | 260,9 %; 99 µs |
| `anon` de k6: media de los segundos 10–20 de carga / de los últimos 10 s | 27,6 / 27,6 MiB | 66,3 / 70,5 MiB | 32,6 / 33,1 MiB | 72,8 / 81,1 MiB |
| `memory.current` máximo de k6 | 114 MiB | 186 MiB | 86 MiB | 230 MiB |
| Salida en bruto por solicitud, comprimida / sin comprimir | 79,1 / 673,0 B | 78,7 / 673,0 B | 79,1 / 673,0 B | 78,6 / 673,0 B |

- **Memoria anónima.** Sube durante los primeros 10 s de carga, el arranque de los usuarios
  virtuales y del recolector, y después oscila sin tendencia. En gRPC-3, las medias por tramos de
  10 s son 72,8, 76,6, 78,4, 75,0 y 81,1 MiB; el último tramo lo levanta un único pico de 128 MiB.
- **Tamaño de la salida.** gzip la reduce unas 8,5 veces: un minuto de gRPC ocupa unos 125 MB
  comprimido y 1,1 GB sin comprimir.

Método del análisis:

- **Balance.** Cuenta las respuestas 200 de k6 cuyo fin, `t_inicio_us + duracion_ms`, cae entre
  la primera y la última lectura exportadas, y lo compara con el aumento de
  `scattergather_fanout_seconds_count` entre esas dos lecturas.
- **Media del fan-out:** aumento de `_sum` entre aumento de `_count`.
- **CPU de k6:** diferencia de `usage_usec` entre la primera y la última pasada del lector dentro
  de la carga.
- **Percentiles:** por rango más cercano.

**El −33 de `v419-grpc-2`.**

- **Qué pasó.** La última lectura de Prometheus de la ventana cayó 0,487 s antes de la última
  respuesta de k6, y quedaron fuera 13 487 respuestas: las que terminan, según
  `t_inicio_us + duracion_ms`, después de la marca de esa lectura.
- **Por qué 13 487 y no 0,487 × 24 150 ≈ 11 800.** El ritmo medio de la corrida incluye el
  arranque en frío. Al final, el ritmo era de 27 687 por segundo, entre 2 283 y 2 920 respuestas
  por tramo de 100 ms alrededor de la lectura, y 0,487 × 27 687 ≈ 13 487.
- **Causa.** Sin el resumen, k6 termina en cuanto acaba la carga, y el arnés fijaba el fin de la
  ventana unos 0,1 s después. Que cayera una lectura en ese hueco era cuestión de suerte: en
  `v419-rest-2` cayó una a +0,399 s. En la ronda 1, escribir el resumen daba más de 1 s de margen.
- **Por qué el desvío cabe en el efecto de borde.** Con N = 10 hay a lo sumo 10 solicitudes en
  curso en el borde. A eso se suma el desfase de las marcas de Prometheus: ajusta la marca de cada
  lectura hasta 2 ms para alinearla con la hora programada (opción oculta
  `scrape.adjust-timestamps`, activa por defecto; `cmd/prometheus/main.go:609-613` en la 3.13.4).
  A 24 000 – 27 000 solicitudes por segundo, 2 ms son unas 50.
- **Comprobación previa.** En una subventana interior de `v419-grpc-1`, con los dos bordes en
  carga, la diferencia fue de −11 o +12 según qué lecturas se tomaran como bordes.

**Arnés de la verificación.** Es un guion fuera del repositorio; esta es su secuencia exacta en la
ronda 3, la misma en las dos versiones. `dc` abrevia
`docker compose -f deploy/docker-compose.<versión>.yml`.

1. `dc up -d --build` y `dc up -d prometheus`.
2. Esperar una lectura de Prometheus con `up` = 1: `docker exec <prometheus> wget -qO-
   'http://localhost:9090/api/v1/query?query=up'`, cada segundo, hasta 60 intentos. Bastaron 7.
3. Obtener con `docker inspect` los ids completos de los cuatro servicios y de Prometheus.
4. Tomar `T_LAUNCH`, el instante actual en µs, y lanzar k6 con el punto de entrada sobrescrito
   solo en la invocación:
   `dc run -d --rm -e RUN_ID=<id> -e VUS=10 -e DURATION_S=60 --entrypoint /bin/sh k6 -c 'sleep 8; /bin/sh /opt/measurement/k6/run.sh; rc=$?; echo "k6 rc=$rc"; sleep 15; exit $rc'`.
   La pausa inicial de 8 s permite pasar su id al lector antes de la carga; la final, de 15 s,
   mantiene vivo su cgroup hasta que se detiene el lector.
5. Lanzar el lector con los seis ids: `dc run -d --rm cgroup-reader <id> /runs
   orchestrator-service=<id> catalog-service=<id> inventory-service=<id> pricing-service=<id>
   prometheus=<id> k6=<id>`.
6. Esperar la línea `k6 rc=` en `docker logs` del contenedor de k6.
7. Esperar 2 s sin carga.
8. Detener al lector con `docker stop` y tomar `T_END`, el instante actual en µs.
9. Exportar: `dc run --rm prometheus-export <id> <T_END> <(T_END − T_LAUNCH) en s>`.
10. Esperar a que el contenedor de k6 termine (`docker wait`) y bajar el despliegue con
    `dc --profile medicion --profile visualizacion down`.
11. `python3 measurement/convert_k6.py <id>`, que da las solicitudes enviadas, y
    `python3 measurement/validate_capture.py` sobre los tres archivos.

En las rondas 1 y 2 faltaba el paso 7. En la ronda 1, además, el paso 6 esperaba el archivo del
resumen y el fin del proceso k6.

**Para WP 4.2.**

- **CPU de k6 por solicitud y riesgo de que k6 se sature antes que el sistema.** k6 gastó entre 88
  y 106 µs de CPU por solicitud en las seis corridas. Con N = 10, en gRPC ya usó el 60–65 % de sus
  4 CPU. Con unos 100 µs por solicitud, su techo ronda las 40 000 solicitudes por segundo. A mayor
  concurrencia, k6 podría saturarse antes que el sistema y convertirse en el cuello de botella
  medido: hay que vigilar su CPU en cada corrida y fijar un criterio de validez.

  **Decidido (decisión del autor, 22 oct 2026).**
  - **N es la concurrencia ofrecida,** el número de usuarios virtuales.
  - **Por corrida, en la fase de medición,** se calculan N_ef = X·R (ley de Little), Z = N/X − R
    (ley del tiempo de respuesta interactivo, anexo H, H.2.4) y la utilización de k6 como
    fracción de sus 4 CPU. Van al reporte, no a la validez.
  - **El déficit de N_ef de gRPC frente a REST** es una amenaza a la validez, que se declara con
    su magnitud.
  - **Criterio de saturación:** k6 no es el cuello de botella mientras su utilización sea menor
    que la del orquestador, ambas como fracción de su conjunto de CPU. Se apoya en el análisis de
    cuellos de botella de Jain (1991): las utilizaciones son proporcionales a las demandas,
    U_i = X·D_i (p. 558, ecuación 33.2), y el dispositivo de mayor demanda total tiene la mayor
    utilización y es el cuello de botella, con la cota X ≤ 1/D_max (pp. 563–564, sección 33.6,
    ecuación 33.10).
  - **Es una adaptación.** En el modelo de Jain, los usuarios y su tiempo de reflexión forman un
    centro de retardo, que no puede ser cuello de botella (p. 563, nota 1). Aquí, los usuarios
    virtuales comparten las 4 CPU de k6, y Z crece con la carga de k6 —81 µs en REST frente a
    91 µs en gRPC en la sesión A—, lo que corresponde a un centro con cola. Por eso la CPU de k6 se
    trata como un dispositivo más y se compara su utilización con la del orquestador, ambas como
    fracción de su conjunto de CPU.

  **Datos de la sesión A de la tarea 4.1.12** (`v4112-p0007-rest-c10-base-r1` y
  `v4112-p0008-grpc-c10-base-r1`, N = 10, sin turbo; entrada 36):

  | | REST | gRPC |
  |---|---|---|
  | X | 4 832/s | 12 270/s |
  | R | 1,988 ms | 0,724 ms |
  | N_ef = X·R | 9,61 | 8,88 |
  | Z | 81 µs | 91 µs |
  | Z por tramos de 5 s | 80–86 µs | 84–93 µs |
  | Utilización de k6 | 27 % | 64 % |
  | Utilización del orquestador | 97 % | 88 % |

  Método, con un guion que no se versiona: la fase de medición es
  [`t_inicio_medicion_us`, `t_fin_medicion_us`) de `corridas.csv`; una solicitud pertenece a la
  fase en que termina (`t_inicio_us + duracion_ms`); X son las solicitudes de la fase entre 30 s;
  R, la media de `duracion_ms`; la CPU, la diferencia de `usage_usec` entre la primera y la última
  pasada del lector dentro de la fase, entre el tiempo transcurrido y el número de CPU del
  conjunto. N_ef, calculado también por integración —el tiempo total en curso de las solicitudes
  dentro de la fase entre 30 s—, da 9,607 y 8,882, igual que X·R.
- **Variación entre corridas.** El ritmo de gRPC varió entre unas 24 000 y 28 000 solicitudes por
  segundo, y el costo de k6, entre 88 y 106 µs por solicitud. Se observó con el regulador de CPU en
  `powersave` y el turbo activo, sin la configuración del equipo de la entrada 31. No se atribuye a
  nada. *Comprobado en `v422`, con la configuración del equipo:* el coeficiente de variación de X
  entre réplicas va del 0,17 % al 0,90 % (entrada 37).

  **N_ef, Z y el criterio de saturación en la sesión `v422`** (27 oct 2026; media y rango de las 3
  réplicas con captura; con N = 10, también las 3 sin captura; `reporte-prueba-preliminar-r4.md`,
  sección 9):

  | Versión, N | N_ef | Z (µs) | U k6 | U orquestador |
  |---|---|---|---|---|
  | REST, 1 | 0,869 [0,868–0,870] | 61,2 [61,0–61,4] | 11,1 % | 50,2 % |
  | REST, 10 | 9,533 [9,529–9,539] | 81,0 [80,7–81,5] | 32,0 % | 97,0 % |
  | REST, 10, sin captura | 9,527 | 81,2 [80,9–81,4] | — | — |
  | REST, 50 | 49,412 [49,401–49,418] | 93,5 [92,7–94,4] | 37,1 % | 98,6 % |
  | gRPC, 1 | 0,800 [0,799–0,801] | 59,4 [59,2–59,6] | 17,2 % | 28,7 % |
  | gRPC, 10 | 8,726 [8,724–8,727] | 92,0 [91,9–92,1] | 71,9 % | 88,9 % |
  | gRPC, 10, sin captura | 8,719 [8,712–8,731] | 92,1 [91,9–92,3] | — | — |
  | gRPC, 50 | 48,192 [48,188–48,194] | 107,8 [107,5–107,9] | 86,5 % | 90,1 % |

  El criterio de saturación se cumple en las 18 corridas con captura. **Con N = 50, en gRPC, k6
  queda a entre 3,2 y 3,9 puntos del orquestador** (86,4–86,7 % frente a 89,8–90,3 %); en REST, a
  más de 61 puntos. Z crece con la carga de k6 en las dos versiones, como en la sesión A. El déficit
  de N_ef frente a N es de 0,20 a 1,81 usuarios en gRPC y de 0,13 a 0,59 en REST, y se declara como
  amenaza a la validez.
- **Escritura a disco de k6.** A 27 000 solicitudes por segundo, k6 escribe unos 2 MiB/s
  comprimidos. Las páginas sucias las vacía el workqueue `writeback` del kernel, cuyos hilos no
  están atados a ningún núcleo y pueden ejecutarse en los del orquestador. Hay que comprobar su
  costo y, si hace falta, confinarlo con `/sys/devices/virtual/workqueue/writeback/cpumask` durante
  las sesiones (entrada 31). *Resuelto en la tarea 4.2.1: confinado sin medir antes su costo, fijo
  en las CPU 16–19 (entrada 31).*
- **Arranque en frío, como dato de partida para el calentamiento (entrada 10).** En
  `v419-grpc-2`, con el orquestador recién arrancado, hubo 806 respuestas en el primer segundo y
  12 554 por segundo de media en los primeros 10 s, frente a unas 27 700 por segundo al final.

**Para WP 5.2.**

- **Margen del orquestador.** Con N = 10, el orquestador ya usa el 97 % (REST) y el 88 % (gRPC)
  de sus 4 CPU en la sesión A de la tarea 4.1.12; en `v422`, el 97,0 % y el 88,9 % con N = 10 y el
  98,6 % y el 90,1 % con N = 50.
- **N = 50 como techo de concurrencia con un k6 de 4 CPU (decisión del autor, 27 oct 2026).** Con
  N = 50, en gRPC, k6 queda a 3–4 puntos de la utilización del orquestador. Un nivel mayor, con
  este generador, acercaría k6 al cuello de botella.

**Requisitos del registro de ejecución (tarea 4.1.12).**

1. **Orden de arranque de k6 y el lector.** `compose run` arranca la carga en cuanto crea el
   contenedor de k6, y su id solo existe a partir de ese momento; el lector, en cambio, necesita
   los ids al arrancar. El registro debe obtener el id de k6 antes de la carga. En la verificación
   se resolvió sobrescribiendo el punto de entrada con una pausa inicial (paso 4 del arnés); el
   registro necesita una solución versionada.
2. **Fin de la ventana del cgroup de k6.** Con `--rm`, el cgroup de k6 desaparece en cuanto el
   contenedor termina. Si el lector sigue activo, anota `contenedor_desaparecido`, faltan lecturas
   de k6 en las últimas pasadas y el validador falla en a). El lector debe detenerse antes de que
   desaparezca el contenedor de k6.
3. **Balance de flujo sobre la corrida completa, con bordes sin carga y exacto.** El criterio de
   H.5.4 se aplica entre una lectura de Prometheus anterior a la primera solicitud y otra
   posterior a la última respuesta, y la diferencia debe ser 0. Con un borde en carga no puede ser
   exacto: entran las solicitudes en curso y el desfase de hasta 2 ms de las marcas de Prometheus.
4. **El registro no cierra la ventana tras un tiempo fijo.** Espera hasta que haya una lectura de
   Prometheus posterior a la última respuesta de k6, con un límite de espera. Si se supera, la
   corrida queda inválida, con su causa registrada. Los 2 s fijos del arnés de verificación
   bastaron, pero no lo garantizan.


**Niveles de concurrencia de la campaña: N = 1, 10 y 50 (D6, 8 nov 2026).** La justificación usa
el nivel de carga de Jain (p. 69) y los valores de U y X de `v422`:
- N = 1, por debajo de la capacidad, como referencia sin contención y no como caso típico;
- N = 10, a plena capacidad;
- N = 50, más allá de ella.

La verificación de R5 usó los extremos, 1 y 50.

**Criterio de saturación en R5.** Se cumple en todas las corridas de `v531` a `v534`. La distancia
mínima de k6 al orquestador fue de 3,6 puntos, en gRPC con N = 50 y payload pequeño (`v532-p0009`).

---

## 36. Registro de ejecución de las corridas

**Estado:** decidido en R4 (19 y 20 oct 2026); implementado en la tarea 4.1.12 sobre `b828472`,
corregido en `3c97222` y verificado sobre `3c97222`; el registro por serie y el `writeback` fijo,
decididos el 22 oct 2026, implementados en la tarea 4.2.1 sobre `b85bb6d` y verificados sobre esa
revisión con la serie `v421`; el anexo H se actualiza al redactar R4 (`plan-r4.md`, «Ediciones
del documento de tesis para la redacción de R4»)
**Momento:** WP 4.1, tarea 4.1.12; WP 4.2, tarea 4.2.1.

El anexo H fija las fases de una corrida (H.5.2), el registro de cada una en `corridas.csv`
(H.5.3), la regla de registros esperados (H.5.4) y los criterios de validez (H.2.5, Tabla H.5).
Esta entrada registra cómo se implementan, y aplica los requisitos de las entradas 31, 32, 33 y
35 para esta tarea.

**Decisiones del chat de R4 (19 y 20 oct 2026).**

- **Dos niveles.** El arnés (`measurement/harness.py`) ejecuta una corrida completa a partir de
  parámetros explícitos, ninguno con valor por defecto: serie, versión, concurrencia, payload,
  réplica, posición y las duraciones del calentamiento, la medición y el cierre. La sesión
  (`measurement/session.py`) recibe una lista de corridas y llama al arnés una vez por cada una,
  en el orden del archivo y en el mismo proceso. El orden aleatorio no se genera aquí (WP 5.3).
- **Despliegue nuevo por corrida,** levantado desde cero y bajado al terminar, con esta
  secuencia: comprobación previa; despliegue; servicios listos sin enviarles solicitudes;
  Prometheus hasta su primera lectura con `up` = 1; k6 retenido antes de enviar nada; el lector;
  `t_inicio_us`; una lectura de Prometheus posterior a `t_inicio_us` y la orden de carga; la
  carga; una lectura posterior al fin de k6; el estado final; `t_fin_us`; parada del lector y
  después de k6; exportación, registros de los servicios y bajada con los perfiles `medicion` y
  `visualizacion`; conversión, validadores, validez y registro. Grafana no forma parte del arnés
  (entrada 34, «Solo exploración manual»).
- **Procedencia.** El arnés se niega a correr si el árbol no está limpio —contando los archivos
  sin seguimiento, que podrían entrar al contexto de construcción— o si las imágenes no salieron
  de la revisión actual. Cada imagen construida lleva la etiqueta
  `pe.edu.pucp.scattergather.revision`, declarada con `build.labels` en `x-servicio-medido` y en
  el lector de `deploy/compose.common.yml` (opción A, autorizada por el autor). El valor lo fija
  `measurement/build_images.py`, que solo construye con el árbol limpio.
- **Equipo (entrada 31).** La sesión aplica el regulador `performance`, `no_turbo` = 1 y
  `AllowedCPUs=16-19` en `user.slice` (`--runtime`) y lo revierte al terminar, también si falla o
  se interrumpe. Cada corrida lee y registra el estado real al empezar y al terminar; si no
  coincide con lo pedido, la sesión se detiene. El confinamiento del workqueue `writeback` queda
  como opción desactivada por defecto (`--writeback-cpus`), hasta que WP 4.2 decida. *Desde la
  tarea 4.2.1, el `writeback` se confina siempre a las CPU 16–19 y la opción ya no existe
  (entrada 31; «Registro por serie y `writeback` fijo», más abajo).*
- **Validez.** Los tres criterios de H.2.5 y cuatro causas más:

  | Causa | Cálculo | Fuente |
  |---|---|---|
  | `tasa_error` | Solicitudes que terminan en la fase de medición con `estado_http` ≠ 200, el 0 incluido, entre todas las que terminan en ella; no pasa con el 1 % o más, ni sin solicitudes | `solicitudes_<id>.csv` |
  | `vencimientos` | Suma de `scattergather_failures_total{cause=timeout}` de las tres ramas en la última lectura, en valor absoluto: los contadores arrancan en cero y nada pasa por el scatter-gather antes de la carga, de modo que cuenta **toda la corrida**, no solo la medición; un vencimiento durante el calentamiento deja un estado distinto en cada versión al empezar la medición | `orquestador_<id>.csv` |
  | `captura` | Regla de series de H.5.4 en [`t_inicio_us`, `t_fin_us`] con una lectura de tolerancia, más los validadores sobre los archivos completos, que detectan una lectura que falta en medio; filas de solicitudes igual a filas `http_reqs`; balance de flujo; sin campos vacíos; y un observador que termina con error (k6, el lector, el exportador o el conversor) | los cuatro archivos y los códigos de salida |
  | `muerte_contenedor` | Algún contenedor —los cuatro servicios, Prometheus, k6 o el lector— que no está en marcha al terminar la carga, con su causa: `OOMKilled`, código de salida e instante | `docker inspect`; `memory.events` |
  | `up` | Alguna lectura de la ventana con `up` ≠ 1 | `orquestador_<id>.csv` |
  | `limite_espera` | Sin la lectura de Prometheus posterior a la carga en 5 s, o k6 sin avisar de su fin en la duración más 95 s | el arnés |
  | `equipo` | El estado real del equipo al terminar no es el pedido; además detiene la sesión | sysfs y cgroups |

  El estrangulamiento de CPU no invalida: el aumento de `nr_throttled` y `throttled_usec` en la
  ventana va a los metadatos.
- **Balance de flujo: desviación aprobada de H.5.4.** Se comprueba sobre la corrida completa, entre
  P_pre, la última lectura de Prometheus con marca anterior a la primera solicitud menos 2 ms, y
  P_post, la primera con marca posterior a la última respuesta más 2 ms, y debe ser exacto: las
  respuestas 200 de k6 frente al aumento de `scattergather_fanout_seconds_count`. Los 2 ms son el
  ajuste de marcas de Prometheus (entrada 35). En los bordes de la medición, ese ajuste y las
  solicitudes en curso hacen que la comprobación pueda fallar sin pérdida real.
- **Ningún intento desaparece del registro.** H.2.5 repite una corrida inválida en otra posición
  «para que repetir corridas no introduzca un sesgo de selección». El intento empieza al crearse
  `runs/<id>/`, después de la comprobación previa: una negativa en la comprobación previa no
  despliega nada y no deja fila. Desde ahí, cada intento acaba en `corridas.csv`:
  - **completada:** los criterios deciden si es válida. Una corrida inválida no detiene la
    sesión, salvo por la causa `equipo`;
  - **interrumpida:** una señal (Ctrl-C, SIGTERM, SIGHUP) antes de `t_fin_us`. Causa
    `interrumpida: señal <señal> en el paso <n> (<nombre>)`, y la sesión se detiene. Una señal
    posterior a `t_fin_us` se atiende al terminar de registrar la corrida;
  - **abortada:** un fallo del entorno o del arnés. Son abortos todos los fallos anteriores a la
    carga, incluida la falta de la lectura de Prometheus previa a ella: sin carga enviada, el
    fallo es del entorno y no de la corrida. Causa `abortada: <detalle>`, y la sesión se detiene.

  En una corrida interrumpida o abortada, los campos que no se llegaron a obtener llevan un valor
  definido, nunca vacío: `t_fin_us`, el instante de la interrupción o del aborto; `t_inicio_us`,
  el del paso 6 o, si no se llegó, `t_fin_us`; `limite_cpu` y `limite_memoria`, `no-obtenido`
  si no se leyeron; `solicitudes_enviadas`, las filas `http_reqs` legibles de la salida en bruto,
  o 0. Las marcas de medición se calculan como siempre si hay L0, y sin L0 valen `t_fin_us`.
- **Archivos.** `runs/<id>/` con todos los de la corrida y `runs/corridas.csv` con una fila por
  intento, exactamente con los campos de H.5.3 (*desde la tarea 4.2.1, `runs/<serie>/corridas.csv`,
  uno por serie; «Registro por serie y `writeback` fijo», más abajo*). Todo lo demás va a `metadatos_<id>.json`: los
  parámetros, la lista y la fila de la sesión, el estado del equipo al empezar y al terminar
  (`uname -v`, regulador, EPP, `no_turbo`, `AllowedCPUs`, `cpuset.cpus.effective` de
  `user.slice`, máscara de `writeback`), las versiones de Docker y Compose, la procedencia de cada
  imagen, el estado final, los límites y `memory.events` de cada contenedor, las marcas de cada
  paso, los códigos de salida, la salida de los validadores y cada comprobación de validez. La
  salida de cada orden y los registros de arranque de los servicios van a `registro_<id>.log`.

**Definiciones de los campos de `corridas.csv`.** El anexo da su tipo y, para algunos, su
propósito; estas definiciones se llevarán al anexo al redactar R4.

| Campo | Definición |
|---|---|
| `id_corrida` | `<serie>-p<posición, 4 cifras>-<versión>-c<concurrencia>-<payload>-r<réplica>`. La posición lo hace único aunque se repita la réplica; la serie separa la prueba preliminar de la campaña, que vuelven a numerar las posiciones |
| `version`, `concurrencia`, `replica`, `posicion` | Los parámetros que recibe el arnés, tal cual. La concurrencia es el número de usuarios virtuales de k6 |
| `payload` | Una etiqueta que recibe el arnés y que solo se registra; nada actúa según su valor, porque el mecanismo de variación del tamaño es una decisión reservada |
| `t_inicio_us`, `t_fin_us` | La ventana de la corrida, sobre la que se aplica H.5.4. Contiene toda la carga y las dos lecturas de Prometheus sin carga del balance. `t_inicio_us` se toma con el lector ya en su primera pasada; `t_fin_us`, tras la lectura posterior a la carga y el estado final, antes de detener al lector |
| `t_inicio_medicion_us`, `t_fin_medicion_us` | L0 + calentamiento y ese instante + medición, recortados a [`t_inicio_us`, `t_fin_us`]. L0 es el inicio de la primera solicitud que registra k6, no el instante de la orden: k6 tarda en inicializarse y su duración cuenta desde el inicio del escenario. El cierre va después, todavía con carga |
| `revision` | El hash completo del commit de HEAD |
| `suma_domain` | SHA-256 de `BOOT-INF/lib/domain-*.jar` dentro de `/app/app.jar`, tomado de las imágenes desplegadas (el método de `verificacion-4.1.10.md`, §5.1), no de la compilación local; igual en las cuatro |
| `imagen` | El digest de la imagen base de ejecución (`eclipse-temurin`), leído de la atestación de procedencia de las imágenes desplegadas. Los identificadores de las imágenes de servicio van a los metadatos |
| `kernel` | `uname -r`; `uname -v` va a los metadatos |
| `limite_cpu`, `limite_memoria` | `cpuset.cpus.effective` y `memory.max` del cgroup de cada uno de los cuatro servicios en marcha, como `servicio=valor` unidos por `;`, en el orden orquestador, catálogo, inventario, precios |
| `solicitudes_enviadas` | El número de filas `http_reqs` de la salida en bruto de k6 |
| `valida` | `true` o `false` |
| `causa_invalidez` | Vacío si es válida; si no, cada causa como `código: detalle`, unidas por `; ` |

**Implementación.**

- **k6 retenido por su entrada estándar** (`measurement/k6/run.sh`). El lector necesita el id
  del contenedor de k6 al arrancar, y debe leer su cgroup desde antes de la primera solicitud
  hasta después de la última (requisitos 1 y 2 de la entrada 35). El punto de entrada escribe
  `k6/run.sh: preparado` y espera la línea `carga`; si la entrada se cierra sin ella, sale con
  código 3 sin enviar nada. Después lanza k6 como hijo, le reenvía SIGTERM, SIGINT y SIGHUP,
  escribe `k6/run.sh: fin rc=<código>` y espera a que se cierre la entrada. El arnés la cierra
  después de detener al lector, de modo que el cgroup de k6 existe en todas sus pasadas y k6
  cumple la regla de series como los demás contenedores. Sin pausas fijas.
- **Servicios listos sin solicitudes,** igual en las dos versiones: la línea `Started … in` de
  Spring Boot en el registro del contenedor, que se escribe después de abrir Tomcat o el servidor
  gRPC, y el puerto en escucha en `/proc/<pid>/net/tcp6`, legible sin privilegios. Los workers
  gRPC no tienen servicio de salud (entrada 27), y llamar a un worker REST lo calentaría solo en
  una versión.
- **Prometheus consultado desde el equipo,** por la IP de su contenedor en la red del despliegue,
  con el vector de rango `up[30s]`: sin `docker exec`, que añadiría un proceso a su cgroup, y sin
  consultas durante la carga.
- **Imagen base y suma de domain.** `docker save` de cada imagen de servicio da la atestación SLSA
  que BuildKit adjunta: su lista de dependencias resueltas registra
  `pkg:docker/eclipse-temurin@21.0.12_8-jre?digest=sha256:49e21e16…`. Es el único lugar de la
  imagen desplegada que guarda ese digest; el almacén de containerd no es legible sin
  privilegios. Una imagen sin atestación, o cuya atestación registra otra revisión, es un fallo
  de procedencia; como corroboración, las capas de la imagen base, presente en el equipo, deben
  ser las primeras de la imagen de servicio. Lo leído se guarda por id de imagen durante la
  sesión: unos 2,4 s por imagen la primera vez.
- **Configuración del equipo con sudo una sola vez** (`measurement/host_config.py`). La sesión
  lanza `sudo python3 -I measurement/host_config.py hold --session-pid <pid>`, que lee el estado
  original, aplica y espera a una señal o a la muerte de la sesión, detectada con un pidfd, y
  entonces revierte y comprueba. sudo reenvía las señales que recibe (man sudo, «Signal
  handling»). La sesión no se fía del ayudante: lee el estado real hasta que coincide con lo
  pedido y, al final, con el original. Al empezar imprime el comando `restore` con el estado
  original, por si el ayudante no pudiera revertir; todos los cambios son además de tiempo de
  ejecución.
- **Comprobación previa de cada corrida:** árbol limpio; imágenes con la etiqueta de HEAD, con
  atestación, y con la misma base y la misma suma de domain en las cuatro; ningún contenedor ni
  red de los dos proyectos; **ningún otro contenedor en marcha en el equipo**, porque correría en
  `system.slice`, fuera del confinamiento del escritorio, y podría usar los núcleos de los
  servicios medidos (decisión del autor, 20 oct 2026); el id no existe; el arnés corre como el
  usuario 1000, dueño de `runs/`, y nunca como root; y un cerrojo en `runs/.lock` impide dos
  sesiones a la vez.
- **Observadores en etapas separadas** (`PrometheusStage`, `K6Stage`, `ReaderStage`), cada una con
  su arranque, su parada y sus archivos, para que WP 4.2 pueda añadir un modo sin el lector ni
  Prometheus, con el que medir la sobrecarga de la captura, sin rehacer el arnés.
- **Pruebas unitarias** en `measurement/tests/`, con `unittest` y sin Docker ni privilegios:
  `python3 -m unittest discover -s measurement/tests -t measurement`. Incluyen el invariante
  `t_inicio ≤ inicio de la medición ≤ fin de la medición ≤ t_fin` en 420 combinaciones, el
  ayudante sobre un sysfs falso —revierte ante SIGTERM, SIGINT y la muerte de la sesión— y la
  retención de `run.sh` con un k6 falso.

**Correcciones dentro de la tarea.**

- **`__pycache__/` en `.gitignore`.** Al importar los módulos, Python escribe
  `measurement/__pycache__/`, que git cuenta como archivos sin seguimiento: el arnés se habría
  negado a correr desde su primera ejecución real. Unas corridas de humo previas, fuera del
  repositorio, no lo detectaron porque sustituían la comprobación del árbol; se corrigió antes
  del commit `b828472`.
- **Modo crudo del terminal (`3c97222`).** En la primera sesión, sobre `b828472`, sudo puso el
  terminal en modo crudo mientras vivía el ayudante, porque con `use_pty` lo hace si la entrada
  estándar es el terminal: los saltos de línea dejaban de volver al principio de la línea. sudo
  se lanza ahora con la entrada estándar en `/dev/null`; pide la contraseña por `/dev/tty`. No
  afectaba a ningún dato. En el mismo commit se añadió la comprobación de contenedores ajenos.

**Verificación (tarea 4.1.12, sobre `3c97222`).** Todo con el árbol limpio y las imágenes
construidas con `build_images.py` sobre esa revisión.

- **Pruebas unitarias:** 79, todas pasan.
- **Negativas, sin pedir la contraseña,** con la sesión y la lista de la sesión A: con un archivo
  sin seguimiento, «el árbol de trabajo no está limpio»; con `catalog-service` REST construido con
  la etiqueta `000…0`, «scattergather-rest-catalog-service no salió de la revisión actual»; con un
  contenedor ajeno en marcha, «hay contenedores en marcha que no son del sistema: ajeno-prueba».
  Código 1, sin carpeta ni fila. Lo ejecutó el asistente.
- **Tres sesiones,** lanzadas por el autor desde su terminal, todas con N = 10, calentamiento de
  10 s, medición de 30 s y cierre de 5 s, payload `base` y la serie `v4112`; las listas están en
  `runs/listas/`.

Sesión A, las corridas de verificación:

| | `v4112-p0007-rest-c10-base-r1` | `v4112-p0008-grpc-c10-base-r1` |
|---|---|---|
| Resultado | completada, válida | completada, válida |
| Solicitudes enviadas = filas = respuestas 200 | 182 164 | 454 242 |
| Balance de flujo | 0 | 0 |
| Tasa de error en la medición | 0 de 144 952 | 0 de 368 105 |
| Vencimientos · lecturas con `up` ≠ 1 | 0 · 0 | 0 · 0 |
| H.5.4: lecturas esperadas · series fuera de tolerancia | 46 · 0 de 567 del lector, 0 de 25 del orquestador | 46 · 0 · 0 |
| Validadores · códigos de salida | pasan · todos 0 | pasan · todos 0 |
| Lectura previa · L0 · última respuesta · lectura posterior · `t_fin`, desde `t_inicio` | +0,576 · +0,634 · +45,634 · +46,576 · +46,885 s | +0,601 · +0,633 · +45,632 · +46,601 · +46,910 s |
| Equipo al empezar y al terminar | `performance` ×20, `no_turbo` 1, `user.slice` 16-19 | igual |
| Incidencias del lector · estrangulamiento | 0 · 0 | 0 · 0 |
| `imagen` · `suma_domain` | `sha256:49e21e16…` · `be043c74…` | igual |

La última respuesta llega 45,0 s después de L0, la suma de las tres fases. La carga cabe en la
ventana con una lectura sin carga a cada lado.

Sesión B, el worker detenido y el regulador cambiado, con un vigilante en una segunda terminal
que detuvo `inventory-service` 20 s después del inicio de la carga de la corrida 9 y escribió
`powersave` en el regulador de la CPU 8 20 s después del de la corrida 10:

| | `v4112-p0009-rest-c10-base-r1` | `v4112-p0010-grpc-c10-base-r1` |
|---|---|---|
| Resultado | completada, no válida; la sesión siguió | completada, no válida; la sesión se detuvo y revirtió |
| Causas | `muerte_contenedor: inventory-service: código de salida 143`; `vencimientos: 10`; `tasa_error: 54.9006 %`; `captura`: el validador de contenedores falla en a) y 81 campos de inventory quedan fuera de 46 ± 1 | `equipo: el estado cambió durante la corrida: regulador distinto de performance: cpu8=powersave` |
| Incidencias del lector | `contenedor_desaparecido` de inventory a +21,8 s | ninguna |
| Balance de flujo | 0 (37 852 = 37 852) | 0 (448 254 = 448 254) |

La corrida 11 de la lista no se ejecutó: no tiene carpeta ni fila.

Sesión C, Ctrl-C a +18,24 s de `t_inicio`, durante la carga de `v4112-p0012-rest-c10-base-r1`:
fila con `interrumpida: señal SIGINT en el paso 8 (carga)`, `t_fin_us` en el instante de la
interrupción, `t_inicio_medicion_us` = L0 + 10 s (+10,735 s) y `t_fin_medicion_us` recortado a
`t_fin_us`; 44 890 solicitudes enviadas. El ayudante revirtió en cuanto recibió la señal, mientras
el arnés detenía los observadores; k6 paró de forma ordenada (código 105, aborto externo) y su
salida en bruto quedó entera; los tres validadores pasan; el despliegue se bajó sin dejar
contenedores ni redes. La sesión salió por la interrupción.

Tras cada sesión el equipo quedó en su estado original —las 20 CPU en `powersave`, `no_turbo` = 0,
`user.slice` en 0-19 con `AllowedCPUs` vacío y la máscara de `writeback` en `fffff`—, con el
árbol limpio y sin contenedores del sistema. sudo pidió la contraseña en la sesión A y no en las
B y C, porque sus credenciales seguían en caché en ese terminal.

**Corridas anteriores al arreglo.** `v4112-p0001-rest-c10-base-r1` y
`v4112-p0002-grpc-c10-base-r1`, sobre `b828472`, son válidas, con balance 0 y la regla de H.5.4
cumplida. Quedan en `corridas.csv` como corridas de `b828472`, anteriores al arreglo del modo
crudo; la verificación de la tarea cita solo `3c97222`.

**Observación, sin explicar: un worker detenido bajo carga en REST.** En `p0009`, el orquestador
REST no esperó el plazo en todas las solicitudes: las 10 llamadas a inventory en curso al
detenerlo, una por usuario virtual, vencieron a los 10 s (`cause=timeout`), y las 61 925
siguientes fallaron enseguida con `cause=error` (502, mediana de 1,8 ms). En la suite de R2, con
una sola solicitud y sin carga, el worker detenido daba vencimiento en REST (entrada 23, tabla
de causas; entrada 30, escenario C). Es otro escenario.

*Hipótesis, no verificada:* las llamadas en curso iban por conexiones abiertas cuyo otro extremo
desapareció sin cerrarlas, y esperan el plazo; tras vencer, el cliente abre conexiones nuevas, y
la resolución del nombre del worker en el DNS de Docker fallaría al instante con el contenedor
detenido, lo que sería un error rápido y no un vencimiento. Con una sola solicitud y sin carga,
en R2, se reutilizaba una conexión abierta. No se investiga ahora: no afecta a la validez,
porque la muerte del contenedor invalida la corrida en las dos versiones, como sea que el
orquestador clasifique el fallo.

**Registro por serie y `writeback` fijo (tarea 4.2.1, decisiones del autor del 22 oct 2026).**

- **Un registro por serie.** El anexo H, Tabla H.10, da a `corridas.csv` el alcance «Corrida,
  para toda la campaña»: el registro de la campaña solo debe contener sus corridas. Cada serie
  tiene el suyo, `runs/<serie>/corridas.csv`, con la misma cabecera y el mismo formato; las
  carpetas de corrida siguen en `runs/<id_corrida>/`, y `runs/.lock` y `runs/listas/` no cambian.
  La comprobación previa de los ids, el registro de la fila y la comprobación de la lista en la
  sesión usan el registro de la serie; la unicidad del id se comprueba contra ese registro y
  contra la existencia de `runs/<id>/`. La serie se valida con la misma regla de siempre antes de
  construir ninguna ruta con ella, también al invocar el arnés directamente.
- **Negativas, en la comprobación previa y antes de pedir la contraseña,** sin carpeta ni fila y
  con código 1: si existe `runs/corridas.csv`, el registro antiguo, común a todas las series, con
  un mensaje que pide migrarlo; y si existe `runs/<serie>/` sin `corridas.csv`, como
  `runs/listas/` o `runs/wp41/`, que la regla de la serie admite: «runs/<serie>/ existe y no es el
  registro de una serie». `runs/<serie>/` se crea solo al escribir la primera fila de la serie,
  para que un fallo anterior no deje una carpeta vacía que bloquee la serie.
- **`writeback` fijo** en las CPU 16–19 (entrada 31): el estado pedido lo incluye siempre, la
  comparación con lo pedido también, y se elimina `--writeback-cpus` de la sesión, del arnés y
  del ayudante. Si no existe la máscara, la sesión se niega antes de pedir la contraseña y el
  ayudante no aplica nada.
- **Pruebas unitarias:** 91, todas pasan (79 antes).

**Verificación (tarea 4.2.1, sobre `b85bb6d`).** Con el árbol limpio y las imágenes construidas con
`build_images.py` sobre esa revisión.

- **Negativa,** con `runs/corridas.csv` todavía en su sitio, ejecutada por el asistente:
  `python3 measurement/session.py v421 runs/listas/v421-humo.csv` respondió «detengo la sesión:
  existe runs/corridas.csv, el registro antiguo, común a todas las series: hay que migrarlo al
  registro de su serie, runs/<serie>/corridas.csv, antes de correr», con código 1, sin pedir la
  contraseña, sin carpeta y sin fila.
- **Migración del registro de la tarea 4.1.12.** Sus siete ids empiezan por `v4112-`. Se movió
  `runs/corridas.csv` a `runs/v4112/corridas.csv`, con el mismo SHA-256 antes y después:
  `83f47cae835cdf9d13a241c8e5d324c6704fd8be82fee0b2a7ad15c9d122048e`. Las carpetas de corrida no
  se tocaron.
- **Una sesión,** lanzada por el autor desde su terminal con `runs/listas/v421-humo.csv`: N = 10,
  calentamiento de 10 s, medición de 30 s, cierre de 5 s, payload `base`, una corrida por versión.

| | `v421-p0001-rest-c10-base-r1` | `v421-p0002-grpc-c10-base-r1` |
|---|---|---|
| Resultado | completada, válida | completada, válida |
| Solicitudes enviadas = filas = respuestas 200 | 178 124 | 465 698 |
| Balance de flujo | 0 | 0 |
| Tasa de error en la medición | 0 de 140 367 | 0 de 377 956 |
| Vencimientos · lecturas con `up` ≠ 1 | 0 · 0 | 0 · 0 |
| H.5.4: lecturas esperadas · series fuera de tolerancia | 46 · 0 de 567 del lector, 0 de 25 del orquestador | igual |
| Validadores · códigos de salida | pasan · todos 0 | pasan · todos 0 |
| Lectura previa · L0 · última respuesta · lectura posterior · `t_fin`, desde `t_inicio` | +0,611 · +0,810 · +45,807 · +46,611 · +46,857 s | +0,660 · +0,736 · +45,734 · +46,660 · +46,924 s |
| Equipo al empezar y al terminar | `performance` ×20, `no_turbo` 1, `user.slice` 16-19, `writeback` `f0000` (CPU 16-19) | igual |
| Incidencias del lector · estrangulamiento | 0 · 0 | 0 · 0 |
| `imagen` · `suma_domain` | `sha256:49e21e16…` · `be043c74…` | igual |

`runs/v421/corridas.csv` tiene la cabecera de H.5.3 una sola vez y las dos filas, que cumplen el
formato de H.5.3 y H.5.4; `runs/corridas.csv` ya no existe. Tras la sesión, el equipo quedó en su
estado original —las 20 CPU en `powersave`, `no_turbo` = 0, `user.slice` en 0-19 con
`AllowedCPUs` vacío y la máscara de `writeback` en `fffff`—, con el árbol limpio y sin
contenedores ni redes del sistema.

**Para WP 4.2.**

- **Ritmo sin turbo.** Con `no_turbo` = 1, el ritmo es la mitad del de la tarea 4.1.9, con el
  turbo activo: unas 4 830 solicitudes por segundo en REST y 12 270 en gRPC en la medición de la
  sesión A, frente a unas 11 000 y 26 000. Aleja el riesgo de que k6 se sature (entrada 35).

  **Corrección (26 oct 2026): sin turbo, el riesgo de que k6 se sature no se aleja.** La última
  frase de esta viñeta es falsa. Sin turbo, k6 también se ralentiza: unos 210 µs de CPU por
  solicitud en gRPC, frente a unos 100 µs con turbo. Su utilización sigue en el 64 %, como con
  turbo, y Z se duplicó, de 39–43 a 81–91 µs (entrada 35).
- **Modo sin captura,** para medir la sobrecarga: el arnés ya separa los observadores en etapas.
- **Confinamiento del `writeback`:** preparado como opción de la sesión, sin decidir. *Resuelto en
  la tarea 4.2.1: fijo en las CPU 16–19 en cada sesión (entrada 31).*

**Datos.** Las carpetas de las corridas y `runs/corridas.csv` están en el equipo de medición y no
se versionan (`runs/` está en `.gitignore`). *Desde la tarea 4.2.1, el registro de la tarea
4.1.12 está en `runs/v4112/corridas.csv`, y el de la serie `v421`, en `runs/v421/corridas.csv`.*

---

## 37. Prueba preliminar de validación

**Estado:** decidido por el autor el 26 oct 2026; implementado en la tarea 4.2.1 en `0859702`, con
el resultado de la sobrecarga en tres casos en `18f6c46`, y verificado sobre `0859702` con la
serie `v421s`. La sesión preliminar, `v422`, se ejecutó sobre `8958dd5` en las tareas 4.2.2 y
4.2.3, y sus resultados fijan el intervalo de 1 s, el calentamiento de 55 s y el cierre de 10 s
(27 oct 2026). En la tarea 5.3.1 (15 nov 2026): piso absoluto en la regla del codo (`33fe5a5`),
diagnóstico extendido del calentamiento con `v533` y `v534`, calentamiento de 140 s para R6 (D7) y
criterio nuevo de aborto por el nivel de payload
**Momento:** WP 4.2, tarea 4.2.1; resultados en las tareas 4.2.2 y 4.2.3; revisión en la tarea
5.3.1.

Esta entrada fija los parámetros de la prueba preliminar y el método con que se analiza:
sobrecarga de la captura, calentamiento, niveles y réplicas, memoria e hilos. Añade al registro
de ejecución (entrada 36) un modo sin captura y la lectura de los hilos, y al repositorio el
análisis de una serie, `measurement/analyze_series.py`, que solo usa la biblioteca estándar.

**Decisión 4 — sobrecarga de la captura.** El anexo H, en H.5.1, dice: «El intervalo de 1 s es
provisional: si la sobrecarga medida en R4 supera el 5 % (Tabla 7.1, p. 100), se amplía, con el
mismo valor en ambas versiones».

- **Qué se quita y qué no.** Una corrida sin captura no levanta ni el lector de cgroups ni
  Prometheus. k6 registra igual en los dos modos, y Micrometer sigue en el orquestador, porque
  forma parte del sistema medido en las dos versiones (entrada 23).
- **Con qué se compara.** El throughput X, calculado con los datos de k6 —respuestas 200 de la
  fase de medición entre su duración—, entre corridas con captura y sin ella: tres de cada modo
  por versión, con N = 10.
- **Criterio, con tres resultados fijados antes de la sesión `v422`.** La reducción relativa es
  (media_no − media_si) / media_no, y sus extremos son los del intervalo de confianza del 95 % de
  la diferencia divididos entre la misma media.
  - *Cumple:* el extremo superior de la reducción es menor que 0,05. Se mantiene 1 s.
  - *No cumple:* el extremo inferior es mayor que 0,05. El intervalo de muestreo pasa a 2 s en
    las dos versiones y se vuelve a medir.
  - *No concluyente:* el intervalo contiene 0,05. Se ejecutan 3 corridas más con captura y 3 sin
    ella por versión, con N = 10, y se decide con n = 6. Si sigue sin ser concluyente, se decide
    por la estimación puntual y se declara como limitación.
- **Por qué tres resultados.** Con n = 3 el intervalo es ancho (t[0,975; 4] = 2,776), y exigir
  que su extremo superior quede por debajo del 5 % obligaría a ampliar el intervalo de muestreo
  por falta de corridas, no por la captura. Si el intervalo contiene el valor de referencia, la
  diferencia no es significativa y hacen falta más datos (Jain, 1991, p. 210, paso 7). La regla
  se fijó antes de `v422` a la vista de la verificación con `v421s`, que dio una reducción del
  4,84 % en REST y del 3,28 % en gRPC con una corrida por modo: se cita como motivo, no como
  resultado.
- **Intervalo.** Observaciones no pareadas, según Jain (1991), sección 13.4.2, «Unpaired
  Observations», p. 210, pasos 4 a 6: s = √(s_a²/n_a + s_b²/n_b) y
  ν = (s_a²/n_a + s_b²/n_b)² / [(1/(n_a+1))·(s_a²/n_a)² + (1/(n_b+1))·(s_b²/n_b)²] − 2; intervalo
  (media_no − media_si) ∓ t[0,975; ν]·s. Los cuantiles salen de una tabla fija de 0,975 con ν de 1
  a 30, y ν se redondea hacia abajo, con la convención de la entrada 5 (D-394). Si ν < 1, se usa
  ν = 1 y se anota; si ν > 30, se usa 30 y se anota. *Inferencia matemática, no medida:* con esta
  fórmula ν ≥ min(n_a, n_b) − 1, de modo que con dos o más corridas por modo la primera regla
  nunca actúa. Las varianzas y ν se calculan con fracciones exactas sobre los valores de X, para
  que un ν que vale exactamente un entero no pierda un grado por el redondeo binario.
- **Adaptación de Jain.** Jain (1991, p. 94) define la sobrecarga de un monitor: «Most monitors
  slightly perturb the system operation. They may consume system resources, such as CPU or
  storage. [...] This consumption of system resources is called overhead». Para los monitores
  software, la Tabla 7.1 (p. 100) dice «Less than 5% adequate», y es la fuente del 5 %. Medir la
  sobrecarga como reducción del throughput mide esa perturbación del funcionamiento del sistema,
  e incluye lo que la suma de la CPU del lector y de Prometheus no incluiría: la atención a
  `/metrics` dentro del orquestador, cada segundo, y la interferencia en la caché.
- **Solo con N = 10.** El costo de la captura es fijo por segundo, y su efecto sobre X es máximo
  donde el orquestador está saturado: el 97 % y el 88 % de sus 4 CPU en la sesión A (entrada 35).
  Es un razonamiento declarado, no medido; si los resultados lo piden, se añade N = 50. *Cerrado
  con `v422`: no hizo falta, porque el resultado fue «cumple» en las dos versiones.*
- **Datos complementarios** en `sobrecarga.csv`: la media de las medianas de R en los dos modos y
  la utilización del lector y de Prometheus en las corridas con captura, como fracción de su
  conjunto de CPU (6–7). En `v421s`, el lector usó el 0,12 % y Prometheus entre el 0,08 y el
  0,10 %.

**Decisión 5 — calentamiento** (entrada 10). Método de eliminación de datos iniciales de Jain
(1991, pp. 424–426), adaptado a corridas medidas, como ya declaraba la entrada 10.

- **Trayectorias.** Para cada combinación de versión y N con captura, por intervalos de 1 s desde
  L0, hasta L0 + calentamiento + medición: el tiempo medio de respuesta de las respuestas 200,
  cada una asignada al segundo en que termina, y la memoria, `anon + kernel + sock`, de cada uno
  de los cuatro servicios, con cada pasada del lector asignada al segundo
  ⌊(t − L0) / 1 s⌋. La memoria se añade al tiempo de respuesta porque el heap se ocupa durante la
  carga (entrada 18): un calentamiento que estabilizara solo R dejaría la subida de la memoria
  dentro de la medición. Se promedian segundo a segundo entre las réplicas de la combinación.
- **Eliminación.** Para l = 0…l_max, la media de la trayectoria promedio sin sus l primeros
  segundos y el cambio relativo rc(l) = (media_l − media_0) / media_0. l_max = 60 en `v422`; con
  trayectorias más cortas, l_max = longitud − 10.
- **Codo.** El menor l en [0, l_max] con |rc(l)| ≥ 0,99 · |rc(l_max)|. Sin transitorio: si
  max |rc(l)| < 0,01 en todo [0, l_max], el codo es 0. Sin codo: si el codo pasa de l_max − 5, la
  trayectoria no se estabilizó. Los umbrales son una elección propia: Jain presenta estos métodos
  como heurísticos (p. 423).
- **Calentamiento propuesto.** El máximo de los codos de todas las combinaciones y trayectorias,
  redondeado hacia arriba a un múltiplo de 5 s. Si alguna trayectoria no tiene codo, el
  calentamiento queda indeterminado, y `calentamiento.csv` informa las trayectorias sin codo y,
  aparte, el máximo de las demás.
- **Por qué el 99 % y no un umbral absoluto.** La primera regla, sustituida antes del commit A,
  tomaba el menor l con |rc(l + k) − rc(l)| < 0,01 para k = 1…5. En trayectorias con un
  transitorio pequeño frente a su media detectaba el codo demasiado pronto: en `v424s`, la memoria
  del orquestador daba codo en 4 y 5 s, aunque sube hasta +19 s (tabla del 99 % de la entrada 18),
  porque eliminar su subida solo mueve la media de la trayectoria un 6 % (rc(l_max) = 0,063 en
  gRPC). El 99 % es proporcional al tamaño del transitorio. Es la misma heurística de Jain; el
  umbral es una elección propia.
- **El umbral de entrada se aplica al efecto sobre la media, igual que el 99 %.** Un transitorio
  que mueve la media de la trayectoria menos de un 1 % cuenta como «sin transitorio», porque
  eliminarlo no cambiaría la estimación de la media más de un 1 %. El máximo muestreado de
  memoria no se ve afectado, porque una subida hacia una meseta tiene su máximo en la meseta,
  dentro de la fase de medición. Por eso el resultado depende de la longitud de la trayectoria.
  Una subida lineal del 6 % hasta l = 19, seguida de una meseta:

  | Longitud | l_max | max \|rc\| | Codo |
  |---|---|---|---|
  | 40 s | 30 | 1,44 % | 18 |
  | 60 s | 50 | 0,95 % | 0 |
  | 70 s | 60 | 0,82 % | 0 |
  | 90 s | 60 | 0,63 % | 0 |

  Las pruebas unitarias fijan los dos casos, 40 y 90 s.
- **Contraste con datos reales,** sobre `v4112-p0007-rest-c10-base-r1` y
  `v4112-p0008-grpc-c10-base-r1`, una réplica por versión, con trayectorias de 40 s y l_max = 30;
  los codos esperados, calculados por el autor, y los de `analyze_series.py` coinciden en las diez
  trayectorias:

  | Trayectoria | REST | gRPC |
  |---|---|---|
  | R | 17 | 14 |
  | Memoria del orquestador | 15 | 19 |
  | catalog | 23 | 18 |
  | inventory | 20 | 17 |
  | pricing | 19 | 17 |

**Decisión 6 — parámetros de la sesión preliminar, `v422`.** 24 corridas, con payload `base`,
calentamiento de 30 s, medición de 60 s y cierre de 10 s:

- con captura: REST y gRPC × N = 1, 10 y 50 × réplicas 1–3 (18);
- sin captura: REST y gRPC × N = 10 × réplicas 1–3 (6);
- posiciones 1–24 en un único orden aleatorio que mezcla versiones y modos, generado con
  `random.Random(20261026).shuffle` sobre la lista ordenada por (captura, versión, N, réplica),
  con el orden natural de las cadenas: «no» antes que «si» y «grpc» antes que «rest». La lista
  está en `runs/listas/v422.csv` (SHA-256
  `73e6a5f3d0beccacdd7d42506b894561809eae6f3680ba1331bb95f03132cc90`).

| Pos. | Corrida | Pos. | Corrida | Pos. | Corrida |
|---|---|---|---|---|---|
| 1 | REST, N = 50, r2, con captura | 9 | REST, N = 50, r3, con captura | 17 | gRPC, N = 10, r3, sin captura |
| 2 | gRPC, N = 10, r2, sin captura | 10 | gRPC, N = 10, r2, con captura | 18 | REST, N = 1, r3, con captura |
| 3 | gRPC, N = 50, r3, con captura | 11 | gRPC, N = 10, r3, con captura | 19 | gRPC, N = 50, r1, con captura |
| 4 | REST, N = 10, r2, con captura | 12 | REST, N = 10, r3, sin captura | 20 | REST, N = 1, r1, con captura |
| 5 | REST, N = 10, r1, con captura | 13 | gRPC, N = 10, r1, con captura | 21 | REST, N = 10, r2, sin captura |
| 6 | REST, N = 1, r2, con captura | 14 | gRPC, N = 1, r1, con captura | 22 | REST, N = 50, r1, con captura |
| 7 | gRPC, N = 1, r3, con captura | 15 | gRPC, N = 50, r2, con captura | 23 | gRPC, N = 1, r2, con captura |
| 8 | REST, N = 10, r3, con captura | 16 | gRPC, N = 10, r1, sin captura | 24 | REST, N = 10, r1, sin captura |

Justificación de los niveles: N = 1 es el peor caso del calentamiento, porque asigna menos memoria
por segundo y la subida de `anon` es la más lenta (entrada 18); N = 10 es el nivel en que el
orquestador ya está saturado (entrada 35), donde la sobrecarga de la captura pesa más; N = 50 es
el peor caso de la memoria y de k6.

*Limitación:* tres réplicas por combinación dan una estimación tosca de la varianza, que el anexo
H usa en H.6.10 para dimensionar las réplicas de la campaña. Si R5 elige niveles fuera de 1–50, se
vuelven a comprobar el calentamiento, la memoria y k6.

**Decisión 8 — memoria** (entradas 5 y 18). Los límites de memoria se aceptan para los niveles de
la sesión si en todas sus corridas `memory.events` da `max` = 0 y `oom_kill` = 0 en los cuatro
servicios, leído al terminar la carga. El margen frente a 1 GiB se informa con el máximo de
`memory.current` y el de `anon + kernel + sock` de cada servicio (`resumen_corridas.csv`). En
`v421s`, `max` y `oom_kill` valieron 0 en todos los contenedores, y el margen mínimo fue de
440,0 MiB por `memory.current`, en el orquestador gRPC.

**Decisión 9 — hilos** (entrada 19). En todas las corridas, con captura o sin ella, en el paso 10
—estado final, con la carga ya terminada—, el arnés lee desde el equipo `/proc/<pid>/task/*/comm`
del proceso principal de cada uno de los cuatro servicios (`State.Pid` de `docker inspect`), con
el método de la entrada 19, legible sin privilegios, y guarda en los metadatos, en `hilos`, el
total y el recuento por nombre. Los nombres se guardan tal cual, truncados por el kernel a 15
caracteres y sin agrupar; un hilo que termina entre el listado y la lectura no se cuenta y se
informa aparte. Si una lectura falla, se anota y la corrida no se invalida. El recuento de `v421s`
y su comparación con la tabla de la tarea 4.1.5 están en la entrada 19.

**Modo sin captura en el registro de ejecución.** La lista de la sesión lleva al final la columna
obligatoria `captura`, con los valores `si` o `no`, sin valor por defecto: una lista con la
cabecera anterior se rechaza entera antes de empezar. El arnés recibe `--capture si|no`, también
obligatorio. `captura` no forma parte del id, que ya es único por la posición, y `corridas.csv`
no cambia de campos; el modo se lee de los metadatos.

- **Secuencia.** En una corrida sin captura se omiten los pasos 3, 5 y 9 (Prometheus, el lector y
  la lectura posterior a la carga); `t_inicio_us` se toma con k6 ya retenido; el paso 7 da la
  orden de carga sin lectura previa, y la ventana se cierra cuando k6 avisa de su fin. El resto
  no cambia, incluida la bajada con los perfiles `medicion` y `visualizacion`. Las corridas con
  captura no cambian en nada.
- **Criterios evaluados:** `tasa_error`; `muerte_contenedor`, de los cuatro servicios y k6;
  `equipo`; `limite_espera` de k6; y, de `captura`, las filas de solicitudes frente a las filas
  `http_reqs`, el validador de solicitudes —que comprueba además los campos vacíos— y los códigos
  de salida de k6 y del conversor.
- **Criterios no evaluados**, porque dependen de Prometheus o del lector: `vencimientos`, `up`,
  balance de flujo, series de H.5.4 del lector y del orquestador, sus dos validadores, los códigos
  de salida del lector y del exportador y el límite de espera de la lectura posterior a la carga.
  Tampoco «la carga cabe en [`t_inicio_us`, `t_fin_us`]», que no depende de ellos pero no está
  entre los criterios decididos para este modo.
- **Metadatos:** `modo_captura` y `criterios_no_evaluados`, también en las corridas con captura,
  con la lista vacía. Los metadatos de todas las corridas registran además los límites del cgroup
  de cada observador —k6, Prometheus y el lector—, leídos al anotarlo, para calcular su
  utilización como fracción de su conjunto de CPU.

**Análisis de una serie** (`python3 measurement/analyze_series.py <serie>`). Lee
`runs/<serie>/corridas.csv`, las carpetas y los metadatos de sus corridas, y escribe en
`runs/<serie>/analisis/`, que no se versiona: `resumen_corridas.csv`, una fila por corrida;
`calentamiento.csv` y `trayectorias_<versión>_c<N>.csv`; `sobrecarga.csv`; `varianza.csv`, con la
media, la desviación y el coeficiente de variación entre réplicas de X, de la mediana y el p99 de
R, de la demanda de CPU del orquestador y de la suma de los cuatro servicios, y de la media de
memoria de los cuatro; e `indicador_r4.csv`, con cada comprobación de captura de cada corrida con
captura y una línea final que dice si todas cumplen el 100 % de los registros esperados sin
valores nulos. No modifica nada de lo leído.

- **Convenciones.** La fase de medición es [`t_inicio_medicion_us`, `t_fin_medicion_us`); una
  solicitud pertenece a la fase en que termina; L0 es el menor `t_inicio_us` de
  `solicitudes_<id>.csv`, como en el registro de ejecución; percentiles por rango más cercano.
- **Dos bases, según el uso** (decisión del autor). X y las medidas del tiempo de respuesta
  —media, mediana, p90, p95 y p99— se calculan solo con las respuestas 200: es el servicio prestado
  correctamente de H.2.1, y así X y R miden lo mismo. Las leyes operacionales, N_ef = X_todas ·
  R_todas y Z = N / X_todas − R_todas, usan todas las solicitudes que terminan en la fase, con
  cualquier código, el 0 incluido: un usuario virtual recorre su ciclo con cualquier resultado, y
  una solicitud fallida también ocupa el sistema mientras dura, de modo que la ley de Little solo
  es exacta con todas. En una corrida válida las dos bases difieren en menos del 1 % de las
  solicitudes.
- **CPU.** La utilización es la diferencia de `usage_usec` entre la primera y la última pasada del
  lector dentro de la fase, entre el tiempo transcurrido y el número de CPU del conjunto; la
  demanda, esa CPU por segundo entre X, en ms por solicitud 200. El criterio de k6 de la entrada
  35 se informa por corrida.
- **Memoria.** `anon + kernel + sock`, con su media y su máximo en la fase; el máximo de
  `memory.current`, de `sock` y de `memory.current − (anon + file + kernel + sock)`, en todas las
  pasadas de la corrida, como el rango del heap usado del orquestador en todas sus lecturas. La
  media del fan-out es el aumento de `_sum` entre el de `_count` en la fase.
- **Agregados.** El calentamiento, la sobrecarga y la varianza usan solo corridas válidas; las
  columnas que una corrida sin captura no tiene van con «-».

**Verificación (tarea 4.2.1, sobre `0859702`).** Pruebas unitarias: 125, todas pasan; 127 sobre
`18f6c46`. Imágenes construidas con `build_images.py` sobre `0859702`. Una sesión lanzada por el
autor con `runs/listas/v421s.csv`: N = 10, calentamiento de 10 s, medición de 30 s, cierre de 5 s,
payload `base`, una corrida por versión y modo.

| | `p0001`, REST, con captura | `p0002`, REST, sin captura | `p0003`, gRPC, sin captura | `p0004`, gRPC, con captura |
|---|---|---|---|---|
| Resultado | completada, válida | completada, válida | completada, válida | completada, válida |
| Solicitudes enviadas = filas = respuestas 200 | 177 099 | 184 214 | 458 870 | 445 794 |
| Tasa de error en la medición | 0 de 139 427 | 0 de 146 512 | 0 de 372 932 | 0 de 360 706 |
| Pasos registrados | 1–13 | 1, 2, 4, 6, 7, 8, 10–13 | 1, 2, 4, 6, 7, 8, 10–13 | 1–13 |
| Contenedores | siete | los cuatro servicios y k6 | los cuatro servicios y k6 | siete |
| Archivos `orquestador_` y `contenedores_` | sí | no existen | no existen | sí |
| Balance de flujo · vencimientos · `up` ≠ 1 | 0 · 0 · 0 | no evaluados | no evaluados | 0 · 0 · 0 |
| H.5.4: lecturas esperadas · series fuera de tolerancia | 46 · 0 de 567 y 0 de 25 | no evaluado | no evaluado | 46 · 0 de 567 y 0 de 25 |
| L0 · última respuesta · `t_fin`, desde `t_inicio` | +0,734 · +45,731 · +46,888 s | +0,020 · +45,019 · +45,293 s | +0,020 · +45,018 · +45,435 s | +0,734 · +45,733 · +46,924 s |
| X (respuestas 200 por segundo) | 4 647,6 | 4 883,7 | 12 431,1 | 12 023,5 |
| `memory.events`: `max` · `oom_kill` | 0 · 0 | 0 · 0 | 0 · 0 | 0 · 0 |

En las dos corridas sin captura, el registro no contiene ninguna orden de Prometheus, del lector
ni del exportador, y anota que se omiten los pasos 3, 5 y 9; sus metadatos registran
`modo_captura: "no"` y los once criterios no evaluados. En todas, el equipo quedó al terminar con
`no_turbo` = 1, `user.slice` en 16-19 y el `writeback` en `f0000`; `imagen` y `suma_domain` son
los de siempre (`sha256:49e21e16…`, `be043c74…`). Tras la sesión, el árbol quedó limpio y sin
contenedores ni redes de los dos proyectos.

`analyze_series.py v421s`, sobre `0859702` y de nuevo sobre `18f6c46`, escribió sus siete
archivos. Con una réplica por combinación, el calentamiento y la sobrecarga solo se comprueban
como funcionamiento, no como resultado: codos de 14 a 22 s y un propuesto de 25 s; reducción del
4,84 % en REST y del 3,28 % en gRPC, sin intervalo y sin resultado, porque cada modo tiene n = 1.
k6 quedó por debajo del orquestador (26,1 % frente a 97,1 % en REST y 62,6 % frente a 88,8 % en
gRPC); N_ef, de 9,60 a 9,62 en REST y de 8,87 a 8,90 en gRPC; Z, 81 y 91 µs. El indicador de R4
da las dos corridas con captura conformes.

**Resultados de la sesión `v422` (tareas 4.2.2 y 4.2.3, 27 oct 2026).** Lanzada por el autor
sobre `8958dd5` con `runs/listas/v422.csv`, entre las 23:30 del 26 oct y las 00:28 del 27 oct, y
analizada con `analyze_series.py v422` sobre la misma revisión. El reporte completo, con sus
tablas y el método de las agregaciones, es `reporte-prueba-preliminar-r4.md`.

- **Validez.** Las 24 corridas son válidas, con una tasa de error del 0 % en todas, y el equipo
  quedó igual al empezar y al terminar cada una.
- **Indicador de R4.** Las 18 corridas con captura cumplen las nueve comprobaciones de captura;
  la línea final de `indicador_r4.csv` da «sí».
- **Sobrecarga, decisión 4.** Reducción del 0,94 % en REST (IC 95 %: −0,83 a 2,71 %; ν = 3,34 → 3)
  y del 0,51 % en gRPC (−1,32 a 2,35 %; ν = 2,70 → 2): **cumple** en las dos. El lector usó el
  0,12 % de su conjunto de CPU, y Prometheus, el 0,055 % en REST y el 0,086 % en gRPC.
- **Calentamiento, decisión 5.** Codos de R entre 13 y 27 s, y de la memoria, entre 16 y 54 s;
  ninguna trayectoria sin codo ni sin transitorio. El máximo, 54 s, en el inventory REST con N = 10,
  da un **propuesto de 55 s**.
- **Memoria, decisión 8.** `max` = 0 y `oom_kill` = 0 en los cuatro servicios de las 24 corridas.
  Margen mínimo frente a 1 GiB de 439,8 MiB, por `memory.current`, en el orquestador gRPC con
  N = 50 (entrada 18).
- **k6.** El criterio de saturación de la entrada 35 se cumple en las 18 corridas con captura; con
  N = 50 en gRPC, k6 queda a 3,2–3,9 puntos del orquestador (entrada 35).
- **Hilos, decisión 9.** Ninguna lectura falló. Los recuentos por N están en la entrada 19.
- **Varianza.** El coeficiente de variación de X entre réplicas va del 0,17 % al 0,90 %, y el de
  la mediana de R, del 0,27 % al 1,08 %.

**Decisiones que fija `v422` (decisión del autor, 27 oct 2026).**

- **Intervalo de muestreo de 1 s,** por el resultado «cumple» de la decisión 4 en las dos
  versiones. No hace falta la segunda ronda del resultado no concluyente ni N = 50.
- **Calentamiento de 55 s para R5 y R6** (entrada 10), por la regla de la decisión 5 tal como se
  fijó antes de la sesión, sin cambiarla a la vista de los datos.
- **Cierre de 10 s,** sin cambios.

**Qué producen los codos tardíos de la memoria.** Medido como la subida desde s30 —el fin del
calentamiento de la sesión— hasta la meseta, la media de s80–s89, en las trayectorias promedio:

- Los de los orquestadores —salvo el gRPC con N = 1— y los de los workers REST con N = 10 y 50,
  con codos de 16 a 54 s, responden a derivas de 0,7 a 3,6 MiB, menos del 0,8 % del nivel. La
  regla del 99 % las alcanza porque es proporcional al transitorio. Son cuatro de los seis codos de
  50 a 54 s: el orquestador, catalog e inventory REST con N = 10 y pricing REST con N = 50; el de
  54 s, que fija el calentamiento, corresponde a 2,8 MiB, el 0,59 %. Los otros dos, inventory y
  pricing gRPC con N = 10, son del punto siguiente.
- Los workers gRPC con N = 10 y 50 tienen un segundo escalón de unos 7 MiB entre s45 y s60, del
  1,5 %, dentro de una subida desde s30 de 9,4 a 10,4 MiB, del 2,1 al 2,3 %; sus codos van de 42 a
  51 s.
- Con N = 1, la subida principal de los workers no ha terminado en s30: de 11,6 a 70,3 MiB, del 2,5
  al 15,8 %, con codos de 30 a 39 s; y 16,9 MiB, el 3,0 %, en el orquestador gRPC, con codo de 42 s.
  Es el caso más lento, como esperaba la entrada 18.

El calentamiento de 55 s cubre todos los codos, también los de N = 1, que con los 30 s de la
sesión dejaban parte de la subida de la memoria dentro de la medición.

**Datos.** `runs/v421s-p*/` y `runs/v422-p*/`, con los registros en `runs/v421s/corridas.csv` y
`runs/v422/corridas.csv` y los análisis en `runs/v421s/analisis/` y `runs/v422/analisis/`; las
listas, en `runs/listas/v421s.csv` y `runs/listas/v422.csv`. No se versionan.

**Revisión en la tarea 5.3.1 (15 nov 2026).**

**Piso absoluto en la regla del codo (`33fe5a5`).**
- **La regla.** El codo pasa a ser el menor l con |rc(l_max) − rc(l)| ≤ máx(0,01 · |rc(l_max)|,
  0,001). El resto no cambia: codo 0 si |rc| < 0,01 en todo l, y sin codo por encima de
  l_max − 5. Sustituye al criterio |rc(l)| ≥ 0,99 · |rc(l_max)|.
- **El problema que corrige.** En un transitorio pequeño, el 1 % de |rc(l_max)| exigía detener
  derivas lentas de una fracción de un 0,1 % de la media, y el codo caía al final de la deriva y
  no del transitorio.
- **Justificación del valor.** El sesgo residual que tolera el piso, un 0,1 % de la media, es 25
  veces menor que el semiancho objetivo del 2,5 %. El valor es una décima parte del umbral de «sin
  transitorio», 0,01.
- **Consecuencia, declarada en la prueba de la regla.** Con el piso, el codo de una subida gradual
  puede caer antes de que la subida termine, cuando lo que queda de ella mueve la media menos de un
  0,1 %.
- **Pruebas.** Los codos recalculados coinciden con los de un cálculo independiente de la misma
  regla en los 140 comparados: los de las 130 trayectorias de `v531`, `v532` y `v533` con
  l_max = 60, y los de las 10 de `v533` también con l_max = 175.

**Procedimiento del calentamiento de R6.**
- Decide la regla con l_max = 60 aplicada a `v532`, la verificación sobre la revisión final.
- Solo las trayectorias que esa regla deja sin codo se extienden, con corridas de 175 s de
  calentamiento:
  - `v533`: 6 corridas de rest y grpc con N = 1 y payload grande, sobre `3cb3f3a`;
  - `v534`: 6 corridas de grpc c50 mediano y rest c50 grande, sobre `60b032f`.
- Para ellas, el codo es el de la misma regla con l_max = longitud − 60 = 175
  (`measurement/diagnostics/warmup_extended.py`, `05d74f1`).
- El calentamiento es el mayor de los codos, redondeado hacia arriba a un múltiplo de 5 s.

| Trayectoria sin codo en `v532` | Codo extendido | Sesión |
|---|---|---|
| Memoria de pricing, gRPC, N = 1, grande | 138 s | `v533` |
| Memoria de pricing, REST, N = 1, grande | 69 s | `v533` |
| Memoria de pricing, gRPC, N = 50, mediano | 89 s | `v534` |
| Memoria del orquestador, REST, N = 50, grande | sin codo | `v534` |

**Trayectorias no estacionarias.** Una trayectoria que sigue sin codo en la corrida extendida se
declara no estacionaria y no fija el calentamiento. Es el caso de la memoria del orquestador REST
con N = 50 y payload grande:
- **anon sube a ritmo constante**: +0,27 MiB/s en la fase de medición, +0,2675 [+0,2661; +0,2689]
  MiB/s en `v534` (175–234 s) y +0,2706 en `v532` (55–114 s). Explica toda la subida de
  `memory.current`; kernel y sock no se mueven.
- **El suelo del heap tras la recolección sube a la vez**: el mínimo del heap usado en ventanas de
  20 s pasa de 50,9 a 103,1 MiB entre el principio y el final de la corrida de `v534`.
- **El heap reservado está en 512 MiB desde el inicio** (`-Xms512m -Xmx512m`), y las páginas del
  heap entran en anon al tocarse por primera vez. Lo que queda sin tocar es como mucho de 129 a
  135 MiB por corrida: el reservado menos el máximo de heap usado observado. Las series registradas
  no permiten dar una cota inferior.
- **La subida depende de la combinación de N = 50 y payload grande.** La pendiente de anon en la
  fase es de +0,018 MiB/s en REST con N = 50 y mediano; de +0,005 MiB/s en REST con N = 1 y grande
  (`v533`); y de +0,010 MiB/s en gRPC con N = 50 y grande.
- **Consecuencia: sesgo a la baja frente a la meseta.** La memoria media de esa celda en la
  medición queda por debajo de la meseta que alcanzaría el proceso, que no se observa en 235 s. Se
  declara como limitación de la métrica de memoria en esa celda.

**Resultado: calentamiento único de 140 s para R6 (D7, 15 nov 2026).** Lo fija la memoria de
pricing de gRPC con N = 1 y payload grande: codo extendido de 138 s en `v533`. El cierre se
mantiene en 10 s, y la medición, en 60 s.

**Criterio nuevo de aborto (Tabla H.5).** catalog e inventory escriben al arrancar el nivel de
payload que leen de `SCATTERGATHER_PAYLOAD` (entrada 3). El registro de ejecución, en el paso 2,
exige esa línea exactamente una vez y con la etiqueta de la corrida; si falta, se repite o no
coincide, la corrida se aborta y la sesión se detiene (`harness.py`, `ef64083`).

**Datos.** `runs/v531-p*/` a `runs/v534-p*/`, con sus registros en `runs/<serie>/corridas.csv` y sus
análisis en `runs/<serie>/analisis/`. El diagnóstico extendido está en
`runs/v533/diagnostico_calentamiento/` y `runs/v534/diagnostico_calentamiento/`. Las listas están
versionadas en `measurement/listas/`. Los datos no se versionan.

---

## 38. Lecturas de memoria inconsistentes

**Estado:** resuelta en la tarea 5.3.1 (15 nov 2026): el análisis excluye esas lecturas desde
`3cb3f3a`
**Momento:** tarea 5.3.1.

En algunas pasadas del lector de cgroups, la suma de los componentes de la métrica de memoria
(entrada 18) supera a `memory.current` de la misma pasada: (anon + kernel + sock) − memory.current
> 1 MiB.
- En `v422` esa diferencia es negativa en todas las pasadas.
- En las cuatro series de R5, fuera de los cuatro casos de abajo, no pasa de +0,8 MiB: el máximo es
  0,797 MiB, en catalog de `v532`. Su percentil 99,9 es negativo en todos los servicios.

**Las observadas.** En los cuatro casos el exceso está en `sock`, y la pasada anterior y la
siguiente son normales:

| Corrida | Servicio | Segundo desde L0 | Exceso | `sock` | `memory.current` |
|---|---|---|---|---|---|
| `v531-p0020-grpc-c50-grande-r2` | orquestador | 64,1 | 395,02 MiB | 397,45 MiB | 609,2 MiB |
| `v531-p0027-grpc-c1-grande-r2` | inventory | 24,1 | 21,21 MiB | 22,43 MiB | 453,3 MiB |
| `v532-p0025-grpc-c1-grande-r1` | inventory | 76,1 | 42,90 MiB | 43,93 MiB | 449,6 MiB |
| `v534-p0001-grpc-c50-mediano-r2` | orquestador | 140,2 | 163,26 MiB | 165,91 MiB | 578,3 MiB |

**Qué dice la documentación del kernel.** El `Documentation/admin-guide/cgroup-v2.rst` del kernel
del equipo es idéntico byte a byte en la etiqueta `Ubuntu-hwe-7.0-7.0.0-38.38_24.04.4`
(`102c85de1d67…`) y en la etiqueta upstream `v7.0` (`028ef9c96e96…`):
- `memory.current` es «The total amount of memory currently being used by the cgroup and its
  descendants».
- Entre los usos que contabiliza el controlador están los «TCP socket buffers».
- `sock` es «Amount of memory used in network transmission buffers».

El documento no dice si `sock` forma parte de `memory.current`, ni si `kernel` incluye a `sock`. El
lector lee `memory.stat` y `memory.current` uno tras otro en cada pasada, con una sola marca de
tiempo, y no registra el intervalo entre las dos lecturas.

**Decisión (tarea 5.3.1, `3cb3f3a`).** Una lectura de un servicio en que la suma supera a
`memory.current` en más de 1 MiB se marca como inconsistente y se excluye de todos los cálculos que
la usan:
- la media y el máximo de la memoria del servicio;
- la suma de servicios, de la que se excluye la pasada entera, porque exige los cuatro servicios en
  la misma pasada;
- la trayectoria de memoria del servicio en el calentamiento, donde el promedio de ese segundo usa
  solo las réplicas con lectura válida.

`comprobaciones.csv` informa el número de lecturas excluidas por corrida y servicio, y
`calentamiento.csv`, los segundos que se promediaron con menos réplicas. No invalida la corrida.

**Efecto, comprobado con el analizador anterior y el nuevo sobre `v422` y `v531`.**
- En `v422` no cambia nada.
- En `v531` cambian solo:
  - la media y el máximo de memoria del orquestador en `p0020`: de 614,0 y 1 004,3 MiB a 607,4 y
    610,5 MiB;
  - la suma de servicios de esa corrida;
  - las filas de memoria de grpc c50 grande en `varianza.csv`;
  - el codo de la memoria del orquestador de grpc c50 grande, de «sin codo» a 43 s, y el de la
    memoria de inventory de grpc c1 grande, de 22 a 23 s.

  La lectura de `p0027` cae en el calentamiento, fuera de la fase de medición, y solo afecta a su
  trayectoria.
- El margen de memoria frente a 1 GiB se sigue calculando con `memory.current`, que estas lecturas
  no alteran.

---

## Aprendizajes de método

Lecciones que no son decisiones ni correcciones de un texto concreto, sino de cómo se trabaja.

- **Una afirmación sobre el comportamiento del sistema vale para el escenario en que se
  midió.** Extenderla a otro escenario es una inferencia, y debe marcarse como tal hasta que se
  compruebe. Seis afirmaciones se han corregido por no hacerlo:
  - El grupo de hilos de Netty del cliente gRPC (entrada 19, corregida en la tarea 2.3.4). Se
    afirmó que arrancaba completo con la primera llamada; lo que arranca los hilos es el
    reparto de los temporizadores de deadline entre sus bucles.
  - El mecanismo del DNS en la recuperación de un worker (entrada 30, corregida en la tarea
    2.4.1). Medido en un arranque en frío, en el que el canal nunca había resuelto el nombre,
    se extendió al caso 3 de la suite, en el que el canal reconecta a una dirección ya
    resuelta.
  - La neutralidad de la suite de extremo a extremo (D-129 y el inventario de pruebas,
    corregidos en la tarea 2.4.1). Se afirmó que servía sin cambios para la versión gRPC
    antes de ejecutarla contra ella; una de sus pruebas llamaba a los workers por HTTP/JSON.
  - El costo de fallar ante un worker caído (entradas 30 y 16, corregidas en la tarea 2.4.1).
    La medición de la tarea 2.3.3 se tomó fuera de contenedores, contra un puerto local
    cerrado, donde el sistema operativo rechaza la conexión al instante: REST fallaba deprisa
    y gRPC, tras el primer intento, más deprisa aún. En la red de Compose, un servicio detenido
    deja de resolver y su IP anterior queda inalcanzable, de modo que el intento REST se cuelga
    hasta el timeout y la asimetría se invierte. La medición no era mala: el escenario era otro.
  - El número de artefactos descargados al construir desde un clon limpio
    (`verificacion-v2.1.md`, corregido tras la actividad V2.1). Se escribió «más de 800» a
    partir de contar las líneas de descarga del registro de la build, sin comprobar que Maven
    escribe dos por cada archivo —una al empezar y otra al terminar—, de modo que la cifra
    probablemente doblaba la real. No era un recuento, sino una cifra derivada presentada como
    medida. Se sustituyó por la afirmación cualitativa que de verdad sostiene la evidencia —que
    hubo descargas, luego la caché no lo contenía todo—, sin volver a construir para recuperar
    el número.
  - La memoria de k6 (entrada 35, corregida en la tarea 4.1.9). Su límite se justificó como
    función del número de usuarios virtuales, con una prueba de concepto contra un servidor de
    juguete a unos cientos de solicitudes por segundo. Contra el sistema, a 10 000 – 27 000
    solicitudes por segundo, la memoria crecía con cada solicitud por el resumen de k6, algo que
    a aquel ritmo y en 20 s no se veía.

---

## Correcciones documentales

No son decisiones pendientes: son afirmaciones que hoy están escritas y que no se sostienen.

### C1. La justificación del classpath limpio en `CLAUDE.md`

**Estado:** aplicada en la sección 4 de `CLAUDE.md`.

**Texto anterior:** el módulo REST no debe tener gRPC en su classpath porque «cargar clases
del otro protocolo distorsionaría la medición de memoria».

**Problema:** el argumento es débil. Las clases se cargan de forma perezosa, de modo que un
jar presente pero nunca usado consume muy poco.

**Argumento correcto:** la autoconfiguración de Spring Boot es condicional a lo que hay en el
classpath. Un jar de gRPC presente en la versión REST podría hacer que el framework levantara
un servidor gRPC que nadie pidió, con su propia biblioteca de red y sus hilos, corriendo
dentro del proceso medido. No es ruido en la memoria: es un subsistema entero contaminando
las cuatro métricas.

La conclusión no cambia; la justificación aguanta mucho mejor una pregunta del jurado.

*Pendiente asociado:* qué activa exactamente el soporte gRPC de Spring Boot 4 debe
verificarse en WP 2.3, revisando las condiciones de su autoconfiguración.

*Avance en la tarea 2.3.3, lado cliente:* el soporte de cliente se activa con la sola
presencia de las clases de stub de grpc-java y de Spring gRPC en el classpath. Crea la fábrica
de canales para Netty, porque está `grpc-netty`, y no crea ningún servidor: el starter de
cliente no incluye el módulo de servidor. Comprobado con el informe de condiciones de Spring
Boot sobre el orquestador gRPC.

*Lado servidor, tarea 2.3.4:* el soporte de servidor se activa con la presencia de las
clases del servidor y de al menos un servicio gRPC como bean. Crea la fábrica de servidores
para Netty, porque está `grpc-netty`. Solo serviría gRPC desde el contenedor de servlets con
`grpc-servlet-jakarta` en una aplicación web (entrada 2). Registra por defecto los servicios
de reflexión y de salud, en cuanto hay un servicio, y un interceptor de manejo de
excepciones en cada llamada. La observación exige `micrometer-core` y un `ObservationRegistry`.
Comprobado con el informe de condiciones sobre los workers gRPC. Con esto el pendiente
asociado queda resuelto.

*Segunda ubicación:* el mismo argumento débil figuraba en el comentario de
`domain/pom.xml`, donde también quedó enmendado.

### C2. Una afirmación universal en el Javadoc de `OrchestratorConfiguration`

**Estado:** aplicada en el Javadoc de la clase.

**Texto anterior:** «nada queda librado a un valor por defecto implícito del framework o de
la JDK».

**Problema:** no es exacto. Siguen siendo valores por defecto el caché de conexiones ociosas,
el tiempo de vida de las conexiones persistentes y el comportamiento de reutilización.
Ninguno es grave, pero la frase es una afirmación universal que un lector puede refutar con un
solo contraejemplo.

**A hacer:** acotarla a lo que efectivamente se revisó, sobre todo si la frase se reproduce en
el documento de tesis.

### C3. Versión de Java del entorno experimental

**Estado:** resuelta.

El host y el contenedor ejecutan la misma versión y build de OpenJDK (21.0.12+8), pero
builds de distribuidores distintos: el host usa el paquete `openjdk-21-jre-headless` de
Ubuntu y el contenedor usa Eclipse Temurin.

Como las mediciones se obtienen de los contenedores, el entorno experimental que debe
declararse en el documento es **Eclipse Temurin 21.0.12+8**.

### C4. El comentario del caso 3 habla de conexión rechazada

**Estado:** resuelta en la actividad V2.1.

`DegradedSystemIT#workerDetenido` comenta «Conexión rechazada», y el comentario de
`workerCongelado` describe el caso 3 como «un rechazo inmediato». El reporte REST de la corrida
del 28 sep lo registró como evidencia medida, y no se había medido. En contenedores no ocurre:
con el worker detenido, la versión REST espera el timeout completo antes del 502, y la gRPC
falla en unos 30 ms sin que se haya establecido por qué (entrada 30, escenario C). El reporte
REST ya está corregido; el comentario de la prueba no, porque es código de la suite y cambiarlo
después de la corrida verificada es una decisión aparte. No afecta al resultado: la prueba solo
exige el 502.

**Corregida en V2.1**, la actividad que revisa el repositorio para dejarlo reproducible y
coherente con la versión final. Los comentarios de `workerDetenido` y `workerCongelado` dicen
ahora lo medido, y los dos reportes dejan constancia de que la suite cambió solo en eso
después de `1061a27`. Esperar hasta entonces permite que los dos reportes sigan
afirmando, sin nota al pie, que ambas versiones se verificaron sobre `1061a27`.

### C5. El executor por defecto del `HttpClient` no es un techo fijo

**Estado:** resuelta (15 nov 2026). Aplicada en `8eb5696` junto con la variante (b2) y mantenida en
`29a3534`, que revierte (b2) y conserva la corrección en el Javadoc (entrada 14).

**Texto actual**, en el Javadoc de `workerRestClient` de `OrchestratorConfiguration`, en el
orquestador REST: «el cliente de la JDK entrega esas continuaciones en un pool de hilos de
plataforma si no se le indica otra cosa. Ese pool sería un techo fijo escondido dentro de la ruta
de la solicitud».

**Problema:** el código de la JDK 21 dice lo contrario. Sin `executor(...)`, el `HttpClient` crea
un pool en caché (Corretto 21.0.9, `jdk/internal/net/http/HttpClientImpl.java`, líneas 467–473):

```java
Executor ex = builder.executor;
if (ex == null) {
    ex = Executors.newCachedThreadPool(new DefaultThreadFactory(id));
    isDefaultExecutor = true;
} else {
    isDefaultExecutor = false;
}
```

y `Executors.newCachedThreadPool` (`java/util/concurrent/Executors.java`, líneas 232–237) es un
`ThreadPoolExecutor` de 0 a `Integer.MAX_VALUE` hilos, retirados a los 60 s sin uso:

```java
return new ThreadPoolExecutor(0, Integer.MAX_VALUE,
                              60L, TimeUnit.SECONDS,
                              new SynchronousQueue<Runnable>(),
                              threadFactory);
```

Es un pool de hilos de plataforma, pero sin techo: no es el pool de tamaño fijo que la frase
describe. El código se leyó en el `src.zip` de Corretto 21.0.9, porque la imagen de ejecución es de
solo JRE y no trae fuentes; que sea igual en Temurin 21.0.12 es inferencia.

**Por qué importa:** esa afirmación sostenía la decisión de pasar el executor de hilos virtuales al
`HttpClient`, que la variante (b2) de la entrada 14 revierte. En la misma tarea se actualiza
también el Javadoc del orquestador gRPC, que describe su executor de canal con la frase «El mismo
executor de hilos virtuales del fan-out, como en la versión REST».

**Aplicada (tarea 5.3.1).** `8eb5696` sustituye la frase del «techo fijo escondido» por la
descripción del pool en caché y quita el executor de las dos bibliotecas (variante b2). `29a3534`
revierte el cambio de configuración, pero los Javadoc restituidos conservan la corrección. El
`HttpClient` y el canal gRPC vuelven a recibir el executor de hilos virtuales del fan-out, y el
motivo que se documenta ya no es un techo fijo, que no existe, sino lo que ocurrió sin ese
executor: los hilos `HttpClient-*-Worker` de `v531` (entrada 14).

---

## Resumen por momento del cronograma

Anotación entre paréntesis: **(abierta)** falta decidir o verificar; **(a aplicar)** la
decisión está tomada y queda implementarla; **(a documentar)** la decisión está tomada y solo
queda redactarla; **(parcialmente cerrada)** una parte resuelta y otra abierta;
**(resuelta)** nada pendiente. Se añaden al estado, cuando corresponde,
**(ampliada)**, que indica que el texto de la entrada creció en una revisión posterior a su
redacción original, y **(menor)**, para lo que no bloquea ningún paso del cronograma.

| Momento | Entradas |
|---|---|
| WP 2.2 — tarea 2.2.1 | 6 (resuelta) |
| WP 2.3 (7–13 sep) | 1 (resuelta), 2 (resuelta en cuanto a la confirmación, ampliada), 4 (a documentar, ampliada), 11 (resuelta en cuanto al tipo Protobuf de `productId`: `int64`), 16 (parcialmente cerrada, ampliada), 27 (resuelta en WP 2.3, ampliada), 28 (resuelta), 29 (resuelta en V2.1: Maven Wrapper), C1 (resuelta) |
| WP 2.4 (14–20 sep) | 30 (abierta, ampliada y corregida: el caso 3 es el escenario C, medido en las dos versiones), C4 (resuelta en V2.1) |
| Redacción R2 (14–20 sep) | 2 (a documentar, ampliada) + 19 (a documentar), 7 (a documentar), 8 (a documentar, ampliada), 10 (a documentar: inactividad declarada solo en gRPC), 15 (abierta, ampliada), 26 (abierta, menor), C2 (resuelta) |
| R3, definición de métricas (cerrado el 6 oct) | 16 (parcialmente cerrada, ampliada: mitigación decidida y documentada en el anexo H), 18 (documentada en el anexo H; la comprobación de `sock` sigue en la validación de R4, ampliada), 20 (a aplicar en R4 en cuanto a la captura, ampliada), 23 (a aplicar en R4, ampliada), 25 (resuelta en cuanto a R2, ampliada) |
| WP 4.1 (ventana 21 sep – 11 oct; se ejecuta desde el 13 oct) | 5 (resuelta en la tarea 4.1.5; `-XX:+AlwaysPreTouch` ensayado y retirado en la tarea 4.2.4, entre `38ff7e3` y `b9be731`, y corregido el 27 oct 2026 con el reanálisis por tramos: efecto estable solo en REST, retirada mantenida; memoria y heap confirmados a N = 10 con el margen de la serie `v424s` y con N = 1, 10 y 50 en `v422`; ampliada), 13 (resuelta: aplicada en la tarea 4.1.9, ampliada), 17 (`outputTimestamp` fijado y comprobado en la tarea 4.1.10: una sola suma del jar de `domain` en las ocho imágenes, sobre `b06037f`), 20 (resuelta en cuanto al límite de CPU: sin cuota, tarea 4.1.5, ampliada), 22 (resuelta en la tarea 4.1.5: solo JRE y digests, ampliada), 23 (aplicada en las tareas 4.1.10 y 4.1.6 y comprobada con la suite sobre `b06037f`; queda el vencimiento durante la lectura del cuerpo, ampliada), 24 (regla provisional aplicada en la tarea 4.1.9; corregida: por encima de 2^53 no hay 502, sino sustitución silenciosa), 27 (aplicada y comprobada en la tarea 4.1.6, ampliada), 32 (resuelta en la tarea 4.1.11 y verificada sobre `a85a94d`; H.4 y la Tabla H.7, a documentar al redactar R4; método de la comprobación del 5 %, fijado en la tarea 4.2.1, entrada 37), 33 (resuelta en la tarea 4.1.7 y verificada sobre `31916fb`; sus tres requisitos, aplicados en la tarea 4.1.12; método de la comprobación del 5 %, en la entrada 37), 34 (resuelta en la tarea 4.1.8 y verificada sobre `9c838f7`; desde el 19 oct 2026, solo exploración manual, fuera del arnés de la tarea 4.1.12; la medición de la sobrecarga de la tarea 4.2.1 no lo incluye si se hace con el arnés, que nunca levanta Grafana; ampliada), 35 (resuelta en las tareas 4.1.1 y 4.1.9 y verificada sobre `d4640bd`; sus cuatro requisitos, aplicados en la tarea 4.1.12), 36 (resuelta en la tarea 4.1.12 y verificada sobre `3c97222`; las ediciones del anexo H, a documentar al redactar R4), C3 (resuelta) |
| Validación de R4 | 10 (resuelta en cuanto a la duración: 55 s para R5 y R6, fijada con `v422`; arranque en frío bajo carga observado en la tarea 4.1.9, ampliada), 18 (comprobación de `sock` cerrada para N = 1, 10 y 50 con `v422`: hasta 0,316 MiB, error menor que el 0,06 %; abierta en cuanto al criterio de la comprobación e) del validador, con un residuo de 11,69 MiB sin explicar en `v422-p0004`; interpretación del nivel precisada en la tarea 4.2.4: refleja la configuración del heap, la diferencia entre versiones mezcla la memoria fuera del heap y las regiones que estrena G1, y el calentamiento debe cubrir la subida de `anon`; ampliada), 19 (medida en contenedores en la tarea 4.1.5, contada bajo carga en el paso 10 desde la tarea 4.2.1 y por N con `v422`: los portadores de los workers REST crecen con N —2, 10–11 y 38–41—; explicados en el diagnóstico de fijación del 9 nov 2026, sobre `bc893a5` y con el análisis de `da68b1e`: compensación por la lectura bloqueante del cuerpo en Tomcat, clasificación (i), a declarar con las entradas 2 y 8; quinto portador del orquestador REST sin explicar, (iv); ampliada), 31 (decidida y aplicada en la tarea 4.1.12: frecuencia y confinamiento del escritorio en cada sesión; confinamiento del `writeback`, decidido el 22 oct 2026 y fijo en las CPU 16–19 desde la tarea 4.2.1, verificado sobre `b85bb6d`; ampliada), 35 (CPU de k6: decidida en la tarea 4.2.1 (N ofrecida, N_ef y Z informados, criterio de saturación) y comprobada con `v422`: se cumple en las 18 corridas con captura, con k6 a 3–4 puntos del orquestador en gRPC con N = 50; variación entre corridas, comprobada con `v422`; escritura a disco, resuelta en la tarea 4.2.1), 36 (worker detenido bajo carga en REST, observado sin explicar), 37 (decidida el 26 oct 2026 e implementada en la tarea 4.2.1 en `0859702` y `18f6c46`, verificada sobre `0859702` con `v421s`: modo sin captura, sobrecarga con tres resultados, calentamiento con la regla del 99 %, parámetros de `v422`, criterio de memoria e hilos; resultados de `v422` registrados en las tareas 4.2.2 y 4.2.3: indicador de R4 cumplido, 1 s, 55 s y 10 s de cierre; resuelta) |
| WP 5.2 (26 oct – 1 nov) | 3 (resuelta: mecanismo del anexo J implementado en la tarea 5.2.2, `c688445`, ampliada), 10 (resuelta: 140 s para R6, D7, y sin inactividad de canales entre escenarios, ampliada), 11 (resuelta: criterio enunciado y tamaños medidos, ampliada), 21 (modificada por D10: tres bloques aleatorizados; se aplica en R6, ampliada), 24 (resuelta: regla de 1 a 1000 definitiva, ampliada), 30 (abierta, ampliada: la duración del caso 3 en gRPC varía entre ejecuciones de la suite, de 3,1 a 5,8 s, observada en la tarea 4.2.4), 35 (N = 50 como techo de concurrencia con un k6 de 4 CPU, decidido con `v422`; niveles 1, 10 y 50, D6, ampliada) |
| R5, verificación (tarea 5.3.1, hasta el 15 nov) | 14 (resuelta: variante b2 ensayada en `v531`, descartada y revertida en `29a3534`; contención de monitores como limitación, ampliada), 17 (`domain` sin cambios desde `c688445`; congelación en R6, ampliada), 18 (lecturas inconsistentes, entrada 38, ampliada), 19 (hilos Worker de b2, ampliada), 37 (piso absoluto, diagnóstico extendido y 140 s, ampliada), 38 (resuelta: lecturas de memoria inconsistentes excluidas en `3cb3f3a`), C5 (resuelta) |
| Antes de la campaña R6 | 9 (parcialmente cerrada, ampliada: parámetros de conexión de Tomcat declarados en la corrección de la tarea 4.1.5), 17 (resuelta en la tarea 6.1.1: `domain` congelado en A2 = `98d92ec` y equivalencia verificada sobre A2 en los tres niveles, jar `1cfd7398…`, ampliada), 21 (aplicada en la tarea 6.1.1: una lista y una semilla por bloque en A2; «la corrida abortada», en singular; listas creadas durante la campaña, en `runs/listas/`, ampliada) |
| Análisis R6 | 12 (a documentar, ampliada; comparación con el corpus pendiente de cita), 20 (a aplicar, ampliada), 25 (a documentar: «tasa de error bajo carga») |
