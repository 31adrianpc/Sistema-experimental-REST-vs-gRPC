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
memoria total del host, lo que invalida cualquier lectura comparativa del consumo.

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
