# Plan de trabajo — Resultado 5

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de trabajo. No es el cronograma completo del
proyecto; solo cubre R5.

## Enfoque

R5 define los escenarios de carga de la campaña: los niveles de concurrencia, los tamaños y la
estructura de los payloads y el número de repeticiones por escenario. Su producto principal es
texto del documento de tesis, el anexo J; las decisiones se razonan en el chat de R5 y se
registran allí. Este repositorio registra lo que esas decisiones exigen implementar —el mecanismo de
variación del payload y las herramientas para listas y análisis— y la evidencia con que se
verificaron: las sesiones `v531` a `v534`.

## Paquetes de trabajo

| ID | Tareas | Horas | Estado |
|---|---|---|---|
| WP 5.1 | 5.1.1 y 5.1.2 | 3.5 | Cerrado en el documento de tesis |
| WP 5.2 | 5.2.1 y 5.2.2 | 3 | Cerrado |
| WP 5.3 | 5.3.1 y 5.3.2 | 3 | Cerrado (16 nov 2026) |

Los desgloses y la actividad V5.1 reproducen literalmente los identificadores y los nombres de
tarea del plan del proyecto, con sus horas planificadas, sin cambiarlas; las horas de cada paquete
son la suma de las de sus tareas. El plan no fija la ventana de cada paquete.

## Desglose de WP 5.1

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 5.1.1 | Revisar estudios del corpus para identificar rangos de concurrencia y tamaños de payload utilizados | 2 | Cerrada, sin commit propio |
| 5.1.2 | Sintetizar y justificar rangos aplicables al contexto scatter-gather del experimento | 1.5 | Cerrada, sin commit propio |

## Desglose de WP 5.2

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 5.2.1 | Definir y redactar niveles de concurrencia del experimento | 1.5 | Cerrada, sin commit propio |
| 5.2.2 | Definir y redactar tamaños y estructura de los payloads | 1.5 | Cerrada en `c688445` |

## Desglose de WP 5.3

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 5.3.1 | Calcular el número de repeticiones necesarias por escenario (precisión de los intervalos de confianza al 95 %) | 2 | Cerrada (15 nov 2026) |
| 5.3.2 | Redactar justificación del número de repeticiones basada en el marco de Jain | 1 | Cerrada (16 nov 2026), sin commit propio |

**Las tareas 5.1.1, 5.1.2, 5.2.1 y 5.3.2 no tienen commit propio, porque su producto es texto de
la tesis; no son tareas omitidas.** 5.3.2 se cerró el 16 nov 2026 en el documento de tesis: su
producto es J.6 y el cuarto paso del procedimiento del capítulo 6, que quedaron definitivos ese día.

**Las horas de 5.3.1 se mantienen en 2.** Incluyen trabajo que el plan no previó y que no tuvo horas
asignadas: la implementación de D2 y D3, el diagnóstico de fijación y las sesiones `v531` a `v534`.

## Actividad de verificación del curso

V5.1 es una actividad de verificación del curso y no pertenece a ningún paquete de trabajo.

| ID | Actividad | Horas | Estado |
|---|---|---|---|
| V5.1 | Autorevisión del documento de escenarios de carga | 1 | Cerrada (16 nov 2026) |

**V5.1 se cerró el 16 nov 2026** en el documento de tesis. Revisó la 5.3.2 sin cambiar ningún
parámetro y corrigió seis puntos de texto:
- filas duplicadas en la Tabla J.8;
- «unos» en la Tabla J.4;
- la atribución de los niveles de carga a Jain en el capítulo 6;
- una repetición en la descripción;
- la salvedad de la cota del 5 % en J.6;
- las duraciones de la sesión de verificación en J.8.

## Criterios de cierre

- **WP 5.1:** los rangos de concurrencia y de payload del corpus están identificados, sintetizados y
  justificados en el documento de tesis.
- **WP 5.2:** los niveles están definidos y redactados, y el mecanismo de payload está implementado
  y verificado:
  - **Concurrencia:** N = 1, 10 y 50 (D6, 8 nov 2026). Justificación con el nivel de carga de Jain
    (p. 69) y los valores de U y X de `v422`: N = 1 por debajo de la capacidad, como referencia sin
    contención y no como caso típico; N = 10, a plena capacidad; N = 50, más allá de ella.
  - **Payload:** tres niveles, `pequeno`, `mediano` y `grande`, con Δ = 0, 10 000 y 100 000
    caracteres añadidos a `description` y `warehouse` (entrada 3 de `decisiones-pendientes.md`).
    Con `pequeno`, las respuestas son idénticas byte a byte a las de R2.
  - **Verificación funcional:** la suite e2e de R2 pasa en las dos versiones y los tres niveles,
    con equivalencia campo por campo, y el contenido de `domain` es idéntico en las ocho imágenes
    (sobre `ef64083`).
- **WP 5.3:** el número de repeticiones está calculado y la sesión de verificación cumple los
  criterios de la Tabla J.6 sobre la revisión final:
  - **r = 9**, por la salvaguarda de D9, con un CV máximo entre réplicas del 12,7 % en `v532` (p99,
    gRPC, N = 1, payload grande).
  - **Criterios de la Tabla J.6 en `v532`, sobre `3cb3f3a`:**
    - memoria: `max` y `oom_kill` a 0, con un margen mínimo de 404,9 MiB frente a 1 GiB por
      `memory.current`;
    - k6 por debajo del orquestador en todas las corridas;
    - 0 errores y 0 vencimientos de plazo;
    - al menos 37 946 solicitudes correctas en la fase de medición de cada corrida.

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
5.2.2 Implementa el mecanismo de variación del tamaño de payload
```

Los commits del ensayo y la reversión de la variante (b2) llevan el prefijo `Entrada 14:`, porque
aplican y revierten una decisión de esa entrada de `decisiones-pendientes.md`.

## Particularidades de R5

Única sección que no forma parte del esqueleto común de los planes. Recoge lo que distingue a
este resultado.

**Commits de R5.**

| Commit | Contenido |
|---|---|
| `c688445` | 5.2.2: mecanismo de variación del payload, señal del nivel y pruebas de `domain` y e2e |
| `8eb5696` | Entrada 14: variante (b2), cada biblioteca cliente con su executor por defecto |
| `ef64083` | 5.3.1: registro de ejecución con el nivel de payload, generador de listas, lista restante, análisis ampliado, tamaños de los mensajes internos y lista `v531` |
| `29a3534` | Entrada 14: reversión de la variante (b2) |
| `e3c9f31` | 5.3.1: listas `v532` y `v533` |
| `05d74f1` | 5.3.1: diagnóstico extendido del calentamiento |
| `3cb3f3a` | 5.3.1: exclusión de las lecturas de memoria inconsistentes (entrada 38) |
| `33fe5a5` | 5.3.1: piso absoluto en el criterio del codo (entrada 37) |
| `60b032f` | 5.3.1: lista `v534` |

**Sesiones de verificación.** Todas tienen la misma suma del jar de `domain`,
`1cfd7398118166a8…`, y la revisión y la etiqueta de las imágenes coinciden con su HEAD.

| Serie | Revisión | Corridas | Para qué |
|---|---|---|---|
| `v531` | `ef64083` | 36, todas válidas | Ensayo de la variante (b2): triplicó la demanda de CPU del orquestador REST con N = 50 (entrada 14) |
| `v532` | `3cb3f3a` | 36, todas válidas | Verificación sobre la revisión final: criterios de la Tabla J.6, CV entre réplicas, calentamiento con l_max = 60; reproduce `v422` |
| `v533` | `3cb3f3a` | 6, todas válidas | Diagnóstico del calentamiento con N = 1 y payload grande, 175 s de calentamiento |
| `v534` | `60b032f` | 6, todas válidas | Diagnóstico del calentamiento de grpc c50 mediano y rest c50 grande, 175 s de calentamiento |

`v532`, `v533` y `v534` no tienen incidencias del lector, vencimientos ni errores. Las lecturas de
memoria excluidas están en la entrada 38.

**Calentamiento de R6: 140 s (D7).** Procedimiento y datos en la entrada 37: decide la regla del
codo con l_max = 60 aplicada a `v532`, y solo las trayectorias sin codo se extienden con `v533` y
`v534`.
La memoria del orquestador REST con N = 50 y payload grande sigue sin codo en la corrida extendida
y se declara no estacionaria. Medición de 60 s y cierre de 10 s, sin cambios.

**Lo que se traslada a R6.**

| Asunto | Origen | Atendido en R6 |
|---|---|---|
| El calentamiento de 140 s en `measurement/make_run_list.py`, que en R5 fijaba 55 s | Entradas 10 y 37; D7 | A1 = `9cc3879` (tarea 6.1.1) |
| Las tres listas de bloque de la campaña: 2 versiones × 3 niveles de N × 3 de payload, r = 9, 162 corridas en 3 bloques de 54, con 140/60/10 s | Entrada 21; D10 | A2 = `98d92ec` (tarea 6.1.1) |
| Congelar `domain` y verificar la equivalencia sobre la revisión congelada, con la suite de R2 en los tres niveles | Entrada 17 | A2, verificada el 16 nov 2026 (`verificacion-6.1.1.md`) |
| La lista final de corridas inválidas, barajada con su propia semilla | Tarea 6.1.4; D10 | Tarea 6.1.4 (`plan-r6.md`) |

Los tres primeros se commitearon con el identificador 6.1.1, sin horas propias (`plan-r6.md`).

Con 40 s de sobrecarga por corrida, la observada en `v532`, cada bloque dura unas 3,75 h y la
campaña unas 11,25 h de corridas: 162 × (140 + 60 + 10 + 40) s.

**Datos de las sesiones.** No están versionados: `runs/` está en `.gitignore`. Cada corrida está en
`runs/<id_corrida>/`, con su fila en `runs/<serie>/corridas.csv`, y el análisis de cada serie, en
`runs/<serie>/analisis/`. El diagnóstico extendido está en
`runs/v533/diagnostico_calentamiento/` y `runs/v534/diagnostico_calentamiento/`. Las listas sí
están versionadas, en `measurement/listas/`.

**Reproducibilidad de las listas.** Desde A1, el generador fija 140 s y exige `--first-replica`, y
ya no reproduce las listas de R5. `v531` y `v532` se reproducen byte a byte con el generador de
`f51cabd` y los parámetros de sus metadatos, comprobado con `cmp` el 16 nov 2026
(`verificacion-6.1.1.md`, §2.4). `v533` y `v534` se escribieron a mano, con 175 s de calentamiento,
y no son regenerables.
