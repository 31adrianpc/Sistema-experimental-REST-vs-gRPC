# Plan de trabajo — Resultado 3 (especificación del esquema de medición experimental)

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de trabajo. No es el cronograma completo del
proyecto; solo cubre R3.

## Enfoque

Marco de Jain (1991) para estudios de evaluación de rendimiento, como establece el
procedimiento de R3 del capítulo 1 del documento de tesis. **El producto de R3 es un
documento, no código:** la especificación del esquema de medición, que constituye el anexo H
del documento de tesis. Las decisiones se razonan y se validan en el chat de R3; este
repositorio registra su estado y la evidencia que las sostiene.

## Paquetes de trabajo

| ID | Paquete | Horas | Ventana | Estado |
|---|---|---|---|---|
| WP 3.1 | Definir métricas y herramientas de captura | 10.5 | 14 – 27 sep 2026 | En curso |
| WP 3.2 | Definir puntos de medición y frecuencia | 3 | 28 sep – 4 oct 2026 | En curso |
| WP 3.3 | Especificar método de análisis estadístico | 9 | 5 – 18 oct 2026 | En curso |

Los desgloses y la actividad V3.1 reproducen literalmente los identificadores y los nombres
de tarea del Anexo A del documento de tesis, que es la fuente autorizada.

## Desglose de WP 3.1 (en curso)

| ID | Tarea | Estado |
|---|---|---|
| 3.1.1 | Solicitar préstamo, identificar capítulos relevantes, escanear y leer secciones del libro de Jain (1991) | Cerrada, sin commit propio |
| 3.1.2 | Definir y redactar las 4 métricas con unidades e interpretación en el contexto scatter-gather | En curso |
| 3.1.3 | Identificar, justificar y redactar herramientas de captura por métrica | En curso |

**La tarea 3.1.1 está cerrada sin commit propio; no es una tarea omitida.** Su producto son
los escaneos del libro, que no se versionan en este repositorio. Se leyeron los capítulos 2, 3,
7, 12, 13, 16, 20, 22, 23 y 33, y las secciones 15.4–15.5, 18.7–18.8 y 25.3–25.5.

## Desglose de WP 3.2 (en curso)

| ID | Tarea | Estado |
|---|---|---|
| 3.2.1 | Determinar y redactar puntos de medición en el flujo scatter-gather | En curso |
| 3.2.2 | Definir y redactar frecuencia de recolección y formato de almacenamiento | En curso |

## Desglose de WP 3.3 (en curso)

| ID | Tarea | Estado |
|---|---|---|
| 3.3.1 | Repasar conceptos base y de análisis descriptivo y pruebas de hipótesis | Cerrada, sin commit propio |
| 3.3.2 | Seleccionar y justificar pruebas estadísticas a aplicar (normalidad, t-test o Mann-Whitney) | En curso |
| 3.3.3 | Redactar especificación del método de análisis estadístico | Pendiente |

**La tarea 3.3.1 está cerrada sin commit propio; no es una tarea omitida.** El repaso se hizo
sobre los capítulos de Jain (1991) listados en la tarea 3.1.1.

## Actividad de verificación del curso

V3.1 es una actividad de verificación del curso y no pertenece a ningún paquete de trabajo.

| ID | Actividad | Estado |
|---|---|---|
| V3.1 | Autorevisión del documento de especificación del esquema de medición | Pendiente |

## Criterios de cierre

- **WP 3.1:** las secciones de métricas y de herramientas de captura del anexo H están
  redactadas y validadas por el autor.
- **WP 3.2:** las secciones de puntos de medición, frecuencia de recolección y formato de
  almacenamiento del anexo H están redactadas y validadas por el autor. El formato incluye la
  regla que fija los registros esperados por corrida, que es la que aplica el indicador de R4.
- **WP 3.3:** la sección del método de análisis estadístico del anexo H está redactada y
  validada por el autor.

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
3.2.2 Registra el formato de almacenamiento del esquema de medición
```

## Particularidades de R3

Única sección que no forma parte del esqueleto común de los planes. Recoge lo que distingue a
este resultado.

**Estados de tarea.** Además de «Cerrada» y «Cerrada, sin commit propio», este plan usa
«Pendiente» para las tareas no iniciadas y «En curso» para las de definir y redactar cuya
definición está validada en el chat de R3 y cuya redacción en el anexo H falta.

**El nombre de la tarea 3.3.2 no describe el método adoptado.** Se reproduce literalmente del
Anexo A. El método seleccionado no usa la prueba de Mann-Whitney ni una prueba formal de
normalidad: es un análisis de varianza del diseño factorial con verificación de supuestos sobre
los residuos, según Jain (1991). El cambio se refleja en el procedimiento de R3 del capítulo 1.

**Dónde está cada cosa.** El razonamiento y el texto de las decisiones están en el anexo H,
redactado en el chat de R3. Las decisiones con efecto sobre el sistema o sobre su medición
tienen su estado en `decisiones-pendientes.md`, entradas 10, 16, 17, 18, 20, 21, 23 y 25. La
evidencia empírica de R3 está en `verificacion-cgroups-r3.md`.

**Ajustes pendientes al capítulo 1 del documento de tesis.**

1. Indicador de R3 y columna «Resultado» de la Tabla 2: añadir el método de análisis
   estadístico.
2. Sexto paso del procedimiento de R3: sustituir la elección entre t de Student y Mann-Whitney
   por el método adoptado.
3. Indicador de R6: «tasa de error del sistema bajo prueba» pasa a «tasa de error bajo carga».
4. Procedimiento de R6, pasos segundo y tercero: hoy ejecutan todas las corridas REST y
   después todas las gRPC, que es la confusión con la deriva que describe la entrada 21.
5. Procedimiento de R4, primer paso, y fila de Micrometer de la Tabla 4: hoy atribuyen a
   Micrometer la CPU y la memoria, que pasan a leerse de los cgroups.

**Comprobaciones trasladadas a R4.**

- Si `kernel` incluye a `sock` (entrada 18 y `verificacion-cgroups-r3.md`, §6).
- Qué intervalo de tiempo reporta k6 por solicitud y por iteración.
- Si el procesamiento de red del kernel se carga al cgroup del contenedor.
- Sobrecarga de la captura: lector de cgroups y Prometheus.
- Que añadir Micrometer a los orquestadores no active la observación de Spring MVC en una sola
  versión (entrada 27).
- Registrar la versión del kernel del host en los metadatos de cada corrida.
