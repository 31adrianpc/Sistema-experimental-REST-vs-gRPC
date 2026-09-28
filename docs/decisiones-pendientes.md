# Decisiones pendientes y deuda documental

Registro de asuntos abiertos que deben resolverse antes del cierre del proyecto. Cada
entrada indica en qué momento corresponde atenderla.

---

## 1. Comunicar al asesor la actualización de la sección D.6.2

**Estado:** parcialmente cerrada
**Momento:** lo que sigue abierto, en WP 2.3.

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

**Verificación pendiente:** solo la confirmación empírica al compilar en WP 2.3. Es lo único
que sigue abierto.

---

## 2. Asimetría Tomcat / Netty, mantenida por decisión

**Estado:** decidida; confirmación empírica y redacción pendientes
**Momento:** WP 2.3 para la confirmación; redacción del capítulo R2 (CA2.1, 14 – 20 sep
2026) para la justificación.

Los *workers* de la versión REST se ejecutan sobre un contenedor de servlets (Tomcat) y
los de la versión gRPC sobre Netty.

**La diferencia ya no es inherente.** Spring Boot 4.1 permite servir gRPC desde el
contenedor de servlets, de modo que las dos versiones podrían compartir servidor. La
afirmación con la que se abrió esta entrada —que la diferencia no podía eliminarse
manteniendo implementaciones idiomáticas de ambos protocolos— ya no se sostiene.

**Fuente:** la guía de migración oficial de Spring gRPC 1.1. **Confirmación empírica
pendiente en WP 2.3**, al compilar con los starters de la entrada 1.

**Decisión: se mantiene Netty.** gRPC sobre servlet es un camino poco habitual y menos
optimizado. Ganar simetría de servidor costaría representatividad y sesgaría la
comparación en contra de gRPC.

**A documentar:** la asimetría se declara como decisión deliberada, no como limitación
inevitable. **La justificación debe mencionar la alternativa considerada**, servir gRPC
desde el contenedor de servlets, y el motivo por el que se descartó.

---

## 3. Mecanismo de variación del tamaño de payload

**Estado:** no decidido
**Momento:** tarea 5.2.2 (26 oct – 1 nov 2026).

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

**Estado:** no decidido
**Momento:** WP 4.1 (21 sep – 11 oct 2026).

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

---

## 9. Verificar el tope de conexiones del cliente HTTP

**Estado:** pendiente
**Momento:** antes de las corridas de R6, idealmente durante la validación de R4.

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
| `max-connections` y `accept-count` de Tomcat | Los tres workers | **Por defecto implícito** |

El cuarto merece atención especial: los `application.yml` de los workers no lo declaran, de
modo que hoy operan con valores por defecto —históricamente 8 192 y 100— justo lo que el
resto del sistema evita de forma deliberada. Aunque los niveles de concurrencia previstos
queden holgadamente por debajo, conviene declararlos para que dejen de ser implícitos.

Los descriptores de archivo son lo primero que conviene comprobar: cada conexión consume
uno, y un límite bajo del contenedor saturaría antes que cualquier otro de los cuatro.

---

## 10. Calentamiento previo a la medición

**Estado:** pendiente
**Momento:** definición de escenarios de carga (WP 5.2).

El `DispatcherServlet` se inicializa de forma perezosa en la primera solicitud. Es un costo
único, pero contamina las primeras observaciones de cada corrida. Definir una fase de
calentamiento cuyas observaciones se excluyan del análisis, idéntica en ambas versiones.

---

## 11. Composición de los datos experimentales

**Estado:** fijada de forma incidental, pendiente de justificación; el tipo Protobuf de
`productId` quedó fijado en la tarea 2.3.2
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

**Ampliación con las mediciones de WP 2.2.** La verificación funcional dejó medianas de 50
repeticiones sobre el sistema desplegado, en milisegundos:

| Medida | Mediana |
|---|---|
| `catalog-service` | 1,333 |
| `inventory-service` | 0,670 |
| `pricing-service` | 0,724 |
| Suma de las tres en secuencia | 2,726 |
| Orquestador, una solicitud completa | 3,720 |
| Sobrecoste propio del orquestador | 2,387 |

El dato que importa para la discusión: **el sobrecoste fijo del orquestador es del mismo
orden que la latencia de las tres llamadas internas juntas.** Recepción en Tomcat, dos
conversiones de Jackson y la propia pila de cliente HTTP cuestan tanto como todo el
scatter-gather que envuelven.

Con payloads de este tamaño, por tanto, no solo cabe esperar que gRPC no muestre ventaja:
buena parte del tiempo de respuesta medido desde k6 no será atribuible al protocolo en
ninguna de las dos versiones. Ver la entrada 23, que trata de cómo aislarlo.

**Salvedad sobre estas cifras.** Se tomaron desde el host, atravesando los puertos
publicados, no desde dentro de la red de Compose. Sirven para establecer el orden de
magnitud del fenómeno, no como valor definitivo del sobrecoste.

---

## 13. Ubicación del generador de carga

**Estado:** no decidido
**Momento:** WP 4.1, junto con los límites de recursos.

Debe decidirse si k6 se ejecuta en el host o como un contenedor más dentro de la red de
Compose. La decisión afecta dos cosas: el camino de red que recorre la solicitud externa, y
la contención de CPU con los servicios medidos.

Ejecutar k6 en el host implica que compite por la misma CPU que los contenedores cuyo
consumo se está midiendo. Todo el experimento corre en una sola máquina, condición que
Vairam et al. (2026) declaran explícitamente como amenaza a la validez de su propio
estudio, de modo que corresponde documentar cómo se mitiga.

Cualquiera sea la elección, debe ser idéntica en ambas versiones y quedar declarada.

---

## 14. Fijación de hilos virtuales en la ruta caliente

**Estado:** pendiente de verificación
**Momento:** antes de las corridas de R6, idealmente durante la validación de R4.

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

**Estado:** decidida con una condición; verificación y mitigación pendientes
**Momento:** WP 2.3 para el deadline; R3 o R5 para la mitigación.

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

**Nota adicional:** el timeout de conexión solo se paga al abrir conexiones nuevas, es decir,
durante la rampa inicial de cada escenario. Es una razón más a favor de la fase de
calentamiento de la entrada 10.

---

## 17. Deriva temporal del artefacto `domain`

**Estado:** no decidido — requiere una regla operativa
**Momento:** antes del inicio de la campaña de medición (R6).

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

---

## 18. Qué se mide como «uso de memoria»

**Estado:** no decidido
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

---

## 19. Hilos de plataforma internos de la biblioteca de red

**Estado:** a registrar como limitación
**Momento:** capítulo R2, junto a la asimetría Tomcat/Netty de la entrada 2.

La versión REST crea un cliente HTTP por worker, y cada cliente mantiene su propio hilo de
plataforma interno: tres hilos que no aparecen en el código y sí en las métricas de recursos.

La versión gRPC tendrá su equivalente en los hilos de Netty, y el número no será
necesariamente tres. Es una asimetría acotada, del mismo tipo que la ya registrada en la
entrada 2, y conviene declararla junto con ella en lugar de por separado.

**Justificación de un cliente por worker, a documentar:** cada cliente tiene su propio pool
de conexiones, de modo que la carga hacia un worker no compite por conexiones con la de otro;
y la estructura resultante —tres clientes frente a tres canales gRPC— hace que ambas
versiones tengan la misma forma.

---

## 20. Recolección de los contadores de estrangulamiento de CPU

**Estado:** no decidido
**Momento:** WP 4.1, junto con los límites de recursos.

El límite de CPU de un contenedor no es un tope de velocidad sino una cuota por ventana de
tiempo: agotada la cuota, el contenedor queda congelado hasta el siguiente periodo. El
estrangulamiento no se manifiesta como lentitud uniforme sino como **picos de latencia en la
cola de la distribución**, que es indistinguible a simple vista de un comportamiento de
protocolo.

Los cgroups exponen contadores de cuántas veces y cuánto tiempo estrangularon.

**A decidir:** recogerlos junto con las cuatro métricas principales. Son la evidencia que
permite atribuir o descartar un percentil alto anómalo, y sin ellos esa duda no se puede
zanjar a posteriori.

---

## 21. Orden de las corridas y deriva de frecuencia

**Estado:** no decidido
**Momento:** WP 5.2, definición de escenarios de carga.

Un procesador de escritorio ajusta su frecuencia según carga y temperatura. En una campaña
larga, las corridas tardías pueden ejecutarse a menor frecuencia que las tempranas.

Si por comodidad se ejecutaran primero todas las corridas REST y después todas las gRPC, esa
deriva quedaría **alineada con la variable en estudio** y sería indistinguible de un efecto
del protocolo.

**Mitigación:** aleatorizar o alternar el orden de las corridas entre versiones, de modo que
cualquier deriva sistemática se reparta entre ambas en lugar de acumularse en una. Es una
decisión de diseño experimental, no de configuración.

**Alcance de los límites de recursos, a declarar en limitaciones:** los cgroups reparten
tiempo de CPU, pero no la caché del procesador, ni el ancho de banda de memoria, ni la pila
de red del kernel, que es única y compartida por los cuatro contenedores y por el generador
de carga. Es la misma amenaza que Vairam et al. (2026) declaran sobre su propio estudio.

---

## 22. Etiqueta exacta de la imagen base, y JRE frente a JDK

**Estado:** parcialmente decidido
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

---

## 23. Punto de medición interno del fan-out

**Estado:** no decidido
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

---

## 24. Rango de identificadores utilizable por k6

**Estado:** no decidido
**Momento:** WP 5.2, definición de escenarios de carga.

k6 se programa en JavaScript, y en JavaScript los enteros por encima de 2^53 no se
representan de forma exacta. Un `productId` que supere ese umbral puede alterarse al
construir el cuerpo de la solicitud, antes incluso de salir del generador de carga.

El efecto sería particularmente engañoso. El orquestador verifica que el `productId` de cada
respuesta coincida con el de la solicitud, verificación obligatoria según la sección D.5.3 del
Anexo D. Un identificador alterado en tránsito dispararía esa verificación y produciría un
502 por cada solicitud afectada. Esos errores parecerían defectos del sistema medido cuando
en realidad serían defectos del generador de carga, y contaminarían la tasa de error, que es
criterio de validez de las corridas.

**A decidir:** o bien acotar los identificadores de los escenarios por debajo de 2^53, o bien
tratarlos como texto en el generador. Cualquiera de las dos opciones debe ser idéntica en
ambas versiones y quedar declarada.

**Alcance limitado al generador de carga.** El conjunto de respuestas de referencia de WP 2.2
sí incluye `Long.MAX_VALUE`, porque lo consume JUnit y no k6. Esa elección no cambia: cubre la
rama de truncamiento de `PayloadSizePolicy` y no interviene en las corridas de carga.

---

## 25. Las dos tasas de error no son la misma

**Estado:** no decidido — requiere fijar nomenclatura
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

**Estado:** decidida, a aplicar en WP 2.3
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

---

## 28. Módulos de cada versión en un perfil de Maven propio

**Estado:** aplicada en la tarea 2.3.2 (D-151 y D-152); pendiente el pase de la suite sobre
las imágenes REST reconstruidas, que se hace sobre la revisión que contiene el cambio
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

**Estado:** no decidido
**Momento:** WP 2.3, antes de las tareas 2.3.3 y 2.3.4, que añaden los módulos gRPC que
habrá que compilar.

`protobuf-maven-plugin` 5.1.8, la versión que fija el padre (D-159), exige Maven 3.9.6 o
posterior. El host de desarrollo tiene Maven 3.8.7, de modo que `mvn -Pgrpc` falla en él
antes de generar código. Las imágenes no están afectadas: construyen con
`maven:3.9.16-eclipse-temurin-21` (D-092). La compilación de la tarea 2.3.2 se verificó en esa
misma imagen, ejecutada sobre el directorio del repositorio.

La versión REST, `domain` y la suite de `e2e` siguen construyendo con Maven 3.8.7, porque
ninguno activa el perfil `grpc`.

**A decidir:** cómo se construye la versión gRPC fuera de Docker. Opciones: actualizar Maven
en el host; añadir Maven Wrapper fijado a 3.9.16, la misma versión que las imágenes; o
declarar que la versión gRPC solo se construye en contenedor. La elección afecta a la
reproducibilidad que verifica la actividad V2.1.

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
| WP 2.3 (7–13 sep) | 1 (parcialmente cerrada), 2 (parcialmente cerrada), 4 (a documentar, ampliada), 11 (resuelta en cuanto al tipo Protobuf de `productId`: `int64`), 16 (parcialmente cerrada), 27 (a aplicar, ampliada), 28 (parcialmente cerrada), 29 (abierta), C1 (parcialmente cerrada: corrección aplicada, pendiente asociado abierto) |
| Redacción R2 (14–20 sep) | 2 (parcialmente cerrada) + 19 (a documentar), 7 (a documentar), 8 (a documentar), 15 (abierta, ampliada), 26 (abierta, menor), C2 (resuelta) |
| R3, definición de métricas | 16 (parcialmente cerrada), **18** (abierta), 23 (abierta), 25 (abierta) |
| WP 4.1 (21 sep – 11 oct) | 5 (abierta), 13 (abierta), 20 (abierta), 22 (parcialmente cerrada), 27 (a aplicar, ampliada), C3 (resuelta) |
| Validación de R4 | 9 (abierta, ampliada), 14 (abierta) |
| WP 5.2 (26 oct – 1 nov) | 3 (abierta), 10 (abierta), 11 (a documentar, ampliada), 21 (abierta), 24 (abierta) |
| Antes de la campaña R6 | 17 (abierta) |
| Análisis R6 | 12 (a documentar, ampliada), 20 (abierta) |
