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
| WP 3.1 | Definir métricas y herramientas de captura | 10.5 | 14 – 27 sep 2026 | Cerrado |
| WP 3.2 | Definir puntos de medición y frecuencia | 3 | 28 sep – 4 oct 2026 | Cerrado |
| WP 3.3 | Especificar método de análisis estadístico | 9 | 5 – 18 oct 2026 | Cerrado |

Los desgloses y la actividad V3.1 reproducen literalmente los identificadores y los nombres
de tarea del Anexo A del documento de tesis, que es la fuente autorizada.

## Desglose de WP 3.1 (cerrado)

| ID | Tarea | Estado |
|---|---|---|
| 3.1.1 | Solicitar préstamo, identificar capítulos relevantes, escanear y leer secciones del libro de Jain (1991) | Cerrada, sin commit propio |
| 3.1.2 | Definir y redactar las 4 métricas con unidades e interpretación en el contexto scatter-gather | Cerrada, sin commit propio |
| 3.1.3 | Identificar, justificar y redactar herramientas de captura por métrica | Cerrada, sin commit propio |

**La tarea 3.1.1 está cerrada sin commit propio; no es una tarea omitida.** Su producto son
los escaneos del libro, que no se versionan en este repositorio. Se leyeron los capítulos 2, 3,
7, 12, 13, 16, 20, 22, 23 y 33, y las secciones 15.4–15.5, 18.7–18.8 y 25.3–25.5.

## Desglose de WP 3.2 (cerrado)

| ID | Tarea | Estado |
|---|---|---|
| 3.2.1 | Determinar y redactar puntos de medición en el flujo scatter-gather | Cerrada, sin commit propio |
| 3.2.2 | Definir y redactar frecuencia de recolección y formato de almacenamiento | Cerrada, sin commit propio |

## Desglose de WP 3.3 (cerrado)

| ID | Tarea | Estado |
|---|---|---|
| 3.3.1 | Repasar conceptos base y de análisis descriptivo y pruebas de hipótesis | Cerrada, sin commit propio |
| 3.3.2 | Seleccionar y justificar pruebas estadísticas a aplicar (normalidad, t-test o Mann-Whitney) | Cerrada, sin commit propio |
| 3.3.3 | Redactar especificación del método de análisis estadístico | Cerrada, sin commit propio |

**La tarea 3.3.1 está cerrada sin commit propio; no es una tarea omitida.** El repaso se hizo
sobre los capítulos de Jain (1991) listados en la tarea 3.1.1.

**Las tareas de definir y redactar están cerradas sin commit propio; no son tareas omitidas.**
Su producto es texto del anexo H del documento de tesis, que no se versiona en este
repositorio. Las decisiones con efecto sobre el sistema o sobre su medición quedaron registradas
en `decisiones-pendientes.md` en el commit `5d8c194`, y la redacción se verificó el 6 oct 2026.

## Actividad de verificación del curso

V3.1 es una actividad de verificación del curso y no pertenece a ningún paquete de trabajo.

| ID | Actividad | Estado |
|---|---|---|
| V3.1 | Autorevisión del documento de especificación del esquema de medición | Cerrada |

**V3.1 se cerró con el registro del cierre de R3.** La autorrevisión se hizo el 6 oct 2026
sobre el anexo H y la sección 5.2.1 del documento de tesis: cada afirmación atribuida a Jain
(1991) se contrastó con la página citada, y se comprobó la coherencia de ambos con el capítulo 1
tras los ajustes listados en «Particularidades de R3».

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

**Estados de tarea.** Durante el trabajo, este plan usó «Pendiente» para las tareas no
iniciadas y «En curso» para las de definir y redactar cuya definición estaba validada en el chat
de R3 y cuya redacción faltaba. Al cierre, las ocho tareas están cerradas sin commit propio,
porque ninguna produce archivos de este repositorio: su producto es texto del anexo H o material
que no se versiona, como los escaneos del libro. La actividad V3.1 se cierra con el commit que
registra el cierre de R3.

**El nombre de la tarea 3.3.2 no describe el método adoptado.** Se reproduce literalmente del
Anexo A. El método seleccionado no usa la prueba de Mann-Whitney ni una prueba formal de
normalidad: es un análisis de varianza del diseño factorial con verificación de supuestos sobre
los residuos, según Jain (1991). El cambio se refleja en el procedimiento de R3 del capítulo 1.

**Dónde está cada cosa.** El razonamiento y el texto de las decisiones están en el anexo H,
redactado en el chat de R3. Las decisiones con efecto sobre el sistema o sobre su medición
tienen su estado en `decisiones-pendientes.md`, entradas 10, 16, 17, 18, 20, 21, 23 y 25. La
evidencia empírica de R3 está en `verificacion-cgroups-r3.md`.

**Ajustes al capítulo 1 del documento de tesis (aplicados).**

1. Indicador de R3 y columna «Resultado» de la Tabla 2: añadir el método de análisis
   estadístico.
2. Sexto paso del procedimiento de R3: sustituir la elección entre t de Student y Mann-Whitney
   por el método adoptado.
3. Indicador de R6: «tasa de error del sistema bajo prueba» pasa a «tasa de error bajo carga».
4. Procedimiento de R6, pasos segundo y tercero: ejecutaban todas las corridas REST y después
   todas las gRPC, que es la confusión con la deriva que describe la entrada 21. Ahora siguen
   un orden aleatorio.
5. Procedimiento de R4, primer paso, y fila de Micrometer de la Tabla 4: atribuían a
   Micrometer la CPU y la memoria, que ahora se leen de los cgroups.

Los cinco ajustes se aplicaron en el documento de tesis y se verificaron el 6 oct 2026.

**Comprobaciones trasladadas a R4.**

- Si `kernel` incluye a `sock` (entrada 18 y `verificacion-cgroups-r3.md`, §6).
- Qué intervalo de tiempo reporta k6 por solicitud y por iteración.
- Si el procesamiento de red del kernel se carga al cgroup del contenedor.
- Sobrecarga de la captura: lector de cgroups y Prometheus.
- Que agregar las dependencias de medición a los orquestadores no active, como efecto
  secundario, ninguna instrumentación por solicitud en ninguna de las dos versiones, y que ambos
  orquestadores expongan el mismo conjunto de medidores (entrada 27).
- Registrar la versión del kernel del host en los metadatos de cada corrida.
- Instrumentar el punto de medición del fan-out en `domain` (entrada 23) y volver a ejecutar la
  suite de R2 sobre la revisión instrumentada, como prueba de regresión. La verificación de
  equivalencia que respalde la campaña se hace sobre la revisión que se congele para ella,
  después de la tarea 5.2.2 (entrada 17).

Las viñetas quinta y séptima se precisaron al iniciar R4 (13 oct 2026), en concordancia con las
secciones H.3 y H.4 del anexo H.

**El cierre de R3 no cierra el capítulo 5.** El capítulo 5 del documento de tesis corresponde
al objetivo específico 2, que comprende R3 y R4. Su introducción ya presenta ambos resultados;
la sección de R4 y la parte de la discusión que le corresponde se redactan al cerrar R4.
