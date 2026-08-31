# Anexo D: Documento de diseño arquitectónico del sistema experimental

> **Nota de transcripción.** Este archivo reproduce el Anexo D del documento de tesis,
> convertido a Markdown para su uso dentro del repositorio. Las figuras se referencian
> desde `diagramas/`.

---

## D.1. Introducción

El presente documento constituye el artefacto principal del primer resultado esperado de
la investigación "Análisis comparativo de rendimiento y consumo de recursos: REST vs gRPC
en la orquestación de microservicios con Spring Boot". Su propósito es definir el diseño
arquitectónico del sistema experimental que será implementado en el segundo resultado
esperado y que servirá como entorno de comparación entre los protocolos REST y gRPC bajo
el patrón scatter-gather.

El documento establece la arquitectura del sistema experimental a través de diagramas C4
de Contexto y Contenedor, un diagrama de secuencia UML del flujo *scatter-gather*, la
definición de la lógica de negocio del sistema y la justificación del stack tecnológico
adoptado. Todos los diagramas han sido elaborados con la herramienta Draw.io, utilizando
la biblioteca de formas C4 nativa para los diagramas del modelo C4 y la biblioteca UML
para el diagrama de secuencia.

El alcance del documento se limita a los niveles de Contexto y Contenedor del modelo C4,
dado que los niveles de Componente y Código corresponden a decisiones de implementación
interna que son objeto del segundo resultado esperado. Las decisiones documentadas en
este artefacto constituyen la especificación de referencia para la implementación del
sistema experimental.

## D.2. Identificación de componentes y responsabilidades

El sistema experimental está compuesto por cuatro servicios y un actor externo. La Tabla
D.1 presenta cada componente con su tipo y responsabilidad dentro del entorno experimental.

**Tabla D.1. Componentes y responsabilidades del sistema experimental**

| Nombre | Tipo | Responsabilidad |
|---|---|---|
| Generador de carga | Actor externo | Emite solicitudes al orquestador para generar la carga experimental. Este rol es desempeñado por k6 en el entorno de medición. |
| `orchestrator-service` | Orquestador | Recibe la solicitud del generador de carga, la distribuye en paralelo a los tres *workers* mediante el patrón *scatter-gather* y agrega las respuestas en un único objeto de transferencia de datos que retorna al generador de carga. |
| `catalog-service` | *Worker* | Retorna los datos básicos del producto (nombre, descripción y categoría) a partir del identificador de producto recibido. |
| `inventory-service` | *Worker* | Retorna la información de inventario del producto (cantidad disponible y almacén) a partir del identificador de producto recibido. |
| `pricing-service` | *Worker* | Retorna la información de precio del producto (precio base, descuento aplicable y precio final) a partir del identificador de producto recibido. |

Ningún servicio dispone de capa de persistencia; las respuestas se generan de forma
determinista a partir del identificador recibido, decisión que elimina la variabilidad
introducida por operaciones de entrada/salida y permite aislar el efecto del protocolo de
comunicación como única variable diferenciadora entre las dos versiones del sistema.

## D.3. Diagramas C4

Los diagramas C4 se elaboraron con la herramienta Draw.io utilizando la biblioteca de
formas C4 nativa, siguiendo la notación del modelo C4 (Brown, 2023). La Figura D.1
presenta la leyenda que define la notación empleada en los tres diagramas y debe
consultarse antes de la lectura de cualquier diagrama de esta sección. Los diagramas de
Contexto y Contenedor se presentan en las Figuras 2, 3 y 4.

![Leyenda de notación C4](diagramas/figura-d1-leyenda-c4.png)

*Figura D.1. Leyenda de notación C4.*

### D.3.1 Diagrama de Contexto

El diagrama de Contexto sitúa el sistema experimental como una unidad en relación con su
único actor externo. A este nivel de abstracción el sistema se trata como una caja negra:
se muestra qué actores interactúan con él y qué información intercambian, sin revelar la
estructura interna ni los protocolos de comunicación entre microservicios. Este diagrama
es válido para ambas versiones del sistema, dado que la variación de protocolo (REST o
gRPC) corresponde únicamente a la comunicación interna entre el orquestador y los
*workers*, y se documenta en el nivel de Contenedor (secciones 3.2 y 3.3).

El sistema experimental recibe solicitudes del generador de carga (rol desempeñado por
k6) que contienen un identificador de producto, y retorna un objeto agregado con la
información consolidada del producto. La interacción entre el generador de carga y el
sistema se realiza mediante HTTP/REST en ambas versiones, de modo que el punto de entrada
al sistema permanece constante a lo largo del experimento.

![Diagrama de Contexto C4](diagramas/figura-d2-contexto.png)

*Figura D.2. Diagrama de Contexto C4 — Sistema Experimental.*

### D.3.2 Diagrama de Contenedor — Versión REST

El diagrama de Contenedor de la versión REST desagrega el sistema experimental en sus
cuatro microservicios y muestra los protocolos de comunicación empleados. Todos los
intercambios entre servicios (tanto la comunicación del generador de carga con el
orquestador como la comunicación interna entre el orquestador y los *workers*) se
realizan mediante HTTP/REST.

![Diagrama de Contenedor C4 — Versión REST](diagramas/figura-d3-contenedor-rest.png)

*Figura D.3. Diagrama de Contenedor C4 — Sistema Experimental (Versión REST).*

### D.3.3 Diagrama de Contenedor — Versión gRPC

El diagrama de Contenedor de la versión gRPC es estructuralmente idéntico al de la
versión REST: contiene los mismos cuatro microservicios con las mismas responsabilidades.
La única diferencia es el protocolo de comunicación entre el orquestador y los *workers*,
que pasa de HTTP/REST a gRPC sobre HTTP/2. La comunicación entre el generador de carga y
el orquestador permanece en HTTP/REST en ambas versiones, garantizando que el punto de
variación experimental esté acotado exclusivamente a la capa de comunicación interna del
sistema.

![Diagrama de Contenedor C4 — Versión gRPC](diagramas/figura-d4-contenedor-grpc.png)

*Figura D.4. Diagrama de Contenedor C4 — Sistema Experimental (Versión gRPC).*

### D.3.4 Justificación de REST en la interfaz externa del sistema

La selección de REST frente a gRPC para la interfaz externa se fundamenta en dos motivos
principales. Primero, esta configuración, que mantiene REST en la frontera y evalúa ambos
protocolos internamente, refleja el modelo híbrido sugerido por la literatura para
microservicios, el cual expone REST a los clientes externos y reserva gRPC para la
comunicación interna (Vairam et al., 2026). Segundo, esta decisión es coherente con la
práctica actual de la industria: debido a su alta estandarización, REST suele ser la
arquitectura predeterminada que los profesionales asumen e implementan en la capa externa
de los sistemas (Borowa et al., 2023).

## D.4. Diagrama de secuencia UML

El diagrama de secuencia UML representa la dinámica temporal del patrón *scatter-gather*:
la recepción de la solicitud por el orquestador, el envío paralelo a los *workers* y la
agregación de respuestas. Se emplea un único diagrama, válido para ambas versiones del
sistema, dado que el flujo lógico es idéntico independientemente del protocolo. El
protocolo entre el orquestador y los *workers* es HTTP/REST en la versión REST y
gRPC/HTTP2 en la versión gRPC; la comunicación entre el generador de carga y el
orquestador es HTTP/REST en ambas versiones.

Las flechas sólidas representan llamadas síncronas y las flechas punteadas representan
mensajes de respuesta, conforme a la notación estándar UML. El bloque par corresponde al
fragmento combinado de paralelismo UML e indica que el orquestador emite las tres
solicitudes de forma concurrente. Una vez recibidas las tres respuestas, el orquestador
verifica la correspondencia de cada respuesta con la solicitud original y construye el
ProductSummaryDTO, que retorna al generador de carga.

![Diagrama de Secuencia UML](diagramas/figura-d5-secuencia.png)

*Figura D.5. Diagrama de Secuencia UML — Flujo Scatter-Gather del Sistema Experimental.*

## D.5. Definición de la lógica de negocio

### D.5.1 Descripción del dominio

El sistema experimental simula la agregación de información de un producto a partir de
múltiples fuentes, caso de uso canónico del patrón *scatter-gather* en sistemas de
comercio electrónico. Ante una solicitud que contiene un identificador de producto, el
orquestador distribuye peticiones en paralelo a tres *workers* especializados (catálogo,
inventario y precio) y consolida sus respuestas en un único objeto de transferencia de
datos.

Ningún servicio dispone de capa de persistencia. Las respuestas de cada *worker* se
generan de forma determinista a partir del identificador de producto recibido. Esta
decisión elimina la variabilidad introducida por operaciones de entrada/salida y
garantiza que las diferencias observadas en las métricas de rendimiento sean atribuibles
al protocolo de comunicación, que es la única variable diferenciadora entre las dos
versiones del sistema.

### D.5.2 Estructura de los objetos de transferencia de datos

La Tabla D.2 presenta los DTOs del sistema experimental, organizados según el flujo de
datos: solicitud de entrada, respuestas de los *workers* y respuesta agregada del
orquestador.

**Tabla D.2. Estructura de los DTOs del sistema experimental**

| DTO | Campo | Tipo | Descripción |
|---|---|---|---|
| ProductRequestDTO | productId | Long | Identificador del producto solicitado |
| CatalogInfoDTO | productId | Long | Identificador del producto |
| | name | String | Nombre del producto |
| | description | String | Descripción del producto |
| | category | String | Categoría del producto |
| InventoryInfoDTO | productId | Long | Identificador del producto |
| | availableQuantity | Integer | Cantidad disponible en inventario |
| | warehouse | String | Nombre del almacén |
| PricingInfoDTO | productId | Long | Identificador del producto |
| | basePrice | Double | Precio base del producto |
| | discount | Double | Tasa de descuento como valor decimal (ej. 0.10 = 10%) |
| | finalPrice | Double | Precio final tras aplicar el descuento |

El generador de carga envía al orquestador un ProductRequestDTO que contiene únicamente
el productId. El orquestador utiliza el mismo ProductRequestDTO para las solicitudes a
cada uno de los tres workers, dado que los tres requieren únicamente el productId. Esta
definición garantiza que la interfaz de entrada sea estructuralmente equivalente en ambas
versiones: en la versión REST el orquestador recibe y reenvía este objeto como cuerpo de
la solicitud HTTP, y en la versión gRPC como mensaje Protobuf.

El campo productId se incluye en los tres DTOs de *worker* para que el orquestador pueda
verificar la correspondencia entre cada respuesta y la solicitud que la originó. El campo
finalPrice es calculado por pricing-service mediante la fórmula
finalPrice = basePrice × (1 − discount).

La Tabla D.3 presenta la estructura del ProductSummaryDTO, objeto de transferencia de
datos que retorna el orquestador al generador de carga con la información consolidada.

**Tabla D.3. Estructura del ProductSummaryDTO**

| Campo | Tipo | Origen |
|---|---|---|
| productId | Long | Solicitud entrante |
| name | String | CatalogInfoDTO |
| description | String | CatalogInfoDTO |
| category | String | CatalogInfoDTO |
| availableQuantity | Integer | InventoryInfoDTO |
| warehouse | String | InventoryInfoDTO |
| basePrice | Double | PricingInfoDTO |
| discount | Double | PricingInfoDTO |
| finalPrice | Double | PricingInfoDTO |

El ProductSummaryDTO tiene estructura plana: no anida los DTOs de los *workers* sino que
copia directamente sus campos. Esta decisión evita introducir diferencias en la
serialización de objetos anidados entre JSON y Protobuf, de modo que la estructura del
DTO no constituya un factor diferenciador adicional entre las dos versiones.

### D.5.3 Lógica de agregación del orquestador

Al recibir un ProductRequestDTO, el orquestador extrae el productId y emite peticiones
concurrentes a los tres *workers*. El orquestador espera a que los tres *workers*
respondan antes de proceder con la agregación. Una vez recibidas las respuestas, verifica
que el productId de cada DTO de *worker* coincida con el de la solicitud original y
construye el ProductSummaryDTO copiando directamente los campos de los tres DTOs sin
ejecutar lógica de negocio adicional. El ProductSummaryDTO resultante se retorna al
generador de carga como respuesta a la solicitud original.

## D.6. Justificación del stack tecnológico

### D.6.1 Java y Spring Boot

El sistema experimental se desarrolla en Java mediante Spring Boot. Spring Boot permite
construir microservicios con configuración mínima y ofrece soporte para ambos protocolos
a comparar dentro del mismo ecosistema: REST a través del módulo Spring Web y gRPC a
través de librerías de integración compatibles con el modelo de programación de Spring.
Esta característica garantiza que las dos versiones del sistema mantengan una estructura
de proyecto equivalente, de modo que el protocolo de comunicación sea la única variable
diferenciadora entre ellas. Adicionalmente, la amplia adopción de Spring Boot en el
desarrollo de microservicios hace que el contexto evaluado corresponda a una combinación
tecnológica de uso extendido, lo que facilita que otros profesionales puedan contrastarlo
con el suyo.

### D.6.2 Soporte de gRPC en Spring Boot

La integración de gRPC en el sistema experimental se realiza mediante el soporte oficial
de Spring, cuya autoconfiguración de cliente y de servidor se incorporó a Spring Boot a
partir de la versión 4.1. Con anterioridad a esta incorporación, la integración de gRPC en
Spring Boot dependía de librerías mantenidas por terceros, como net.devh
grpc-spring-boot-starter o la desarrollada por LogNet; la disponibilidad de soporte
oficial hace innecesaria esa dependencia.

Esta alternativa se selecciona por dos razones. La primera es que refuerza la equivalencia
estructural entre las dos versiones del sistema afirmada en la sección D.6.1: al provenir
el soporte de ambos protocolos del mismo framework, la comunicación se configura mediante
los mismos mecanismos de autoconfiguración y sigue el mismo modelo de programación, de
modo que las diferencias observadas en las mediciones no puedan atribuirse a criterios de
diseño propios de una librería externa. La segunda es que elimina la dependencia respecto
de los ciclos de publicación de un proyecto de terceros, cuya compatibilidad con las
versiones sucesivas de Spring Boot no está garantizada.

### D.6.3 Docker

Todos los microservicios del sistema experimental se despliegan como contenedores Docker.
El uso de contenedores garantiza que el entorno de ejecución sea reproducible y que ambas
versiones del sistema operen bajo condiciones de recursos idénticas durante el
experimento, eliminando la infraestructura como fuente de variabilidad en las mediciones.
