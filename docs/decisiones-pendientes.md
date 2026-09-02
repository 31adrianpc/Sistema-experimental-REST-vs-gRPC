# Decisiones pendientes y deuda documental

Registro de asuntos abiertos que deben resolverse antes del cierre del proyecto. Cada
entrada indica en qué momento corresponde atenderla.

---

## 1. Comunicar al asesor la actualización de la sección D.6.2

**Estado:** pendiente
**Momento:** próxima reunión semanal.

La sección D.6.2 del Anexo D fue reescrita: la implementación usa el soporte oficial de
gRPC incorporado a Spring Boot y no la librería de terceros originalmente documentada. El
cambio ya está reflejado en `anexo-d-diseno-arquitectonico.md` y en el documento de tesis.

Dado que el Anexo D cuenta con aprobación formal del asesor, corresponde informarle de la
modificación. La justificación es más sólida que la original: con ambos protocolos
soportados por autoconfiguración de primera parte del mismo framework, la equivalencia
estructural afirmada en D.6.1 deja de depender de una librería externa.

**Verificación pendiente:** confirmar los nombres exactos de los artefactos al añadir la
dependencia en WP 2.3, y ajustar la redacción si difieren.

---

## 2. Declarar la asimetría Tomcat / Netty como limitación

**Estado:** pendiente
**Momento:** redacción del capítulo R2 (CA2.1, 14 – 20 sep 2026).

Los *workers* de la versión REST se ejecutan sobre un contenedor de servlets (Tomcat) y
los de la versión gRPC sobre Netty. Esta diferencia es inherente al protocolo y no puede
eliminarse manteniendo implementaciones idiomáticas de ambos. Debe declararse
explícitamente como limitación, no omitirse.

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

**Estado:** no resuelto
**Momento:** WP 2.3 (7 – 13 sep 2026).

Protobuf genera sus propias clases de mensaje, por lo que la versión gRPC necesitará una
conversión entre mensaje y DTO del dominio que la versión REST no tiene, dado que Jackson
convierte directamente. Es una asimetría acotada pero real. Debe decidirse si se acepta y
se documenta, o si se reestructura el flujo de datos para igualar el número de
conversiones por frontera en ambas versiones.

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

**Estado:** riesgo bajo, por confirmar
**Momento:** tarea 2.2.1.

Spring Boot 4 adopta JUnit 6. Las versiones de JUnit y Mockito vienen gestionadas por el
BOM de `spring-boot-starter-test`, por lo que la compatibilidad la cura Spring. Confirmar
al escribir las primeras pruebas.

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

---

## 10. Calentamiento previo a la medición

**Estado:** pendiente
**Momento:** definición de escenarios de carga (WP 5.2).

El `DispatcherServlet` se inicializa de forma perezosa en la primera solicitud. Es un costo
único, pero contamina las primeras observaciones de cada corrida. Definir una fase de
calentamiento cuyas observaciones se excluyan del análisis, idéntica en ambas versiones.

---

## 11. Composición de los datos experimentales

**Estado:** fijada de forma incidental, pendiente de justificación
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
