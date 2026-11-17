# Plan de trabajo — Resultado 6

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de trabajo. No es el cronograma completo del
proyecto; solo cubre R6.

## Enfoque

R6 ejecuta la campaña de medición con los escenarios de R5 —2 versiones × 3 niveles de
concurrencia (N = 1, 10 y 50) × 3 niveles de payload, r = 9, 162 corridas en 3 bloques de 54— y
analiza sus datos con el esquema del anexo H. La campaña corre con el registro de ejecución
(`measurement/session.py`) sobre una revisión congelada, y su documentación se escribe después de
la campaña, para que ninguna sesión cambie de revisión. Este repositorio registra el estado de las
tareas, la congelación y su verificación, y la ejecución de cada bloque.

## Paquetes de trabajo

| ID | Tareas | Horas | Estado |
|---|---|---|---|
| WP 6.1 | 6.1.1 a 6.1.4 | 12 | En registro |
| WP 6.2 | 6.2.1 a 6.2.3 | 4 | Pendiente |
| WP 6.3 | 6.3.1 a 6.3.4 | 9.5 | Pendiente |

Los desgloses y las actividades V6.1 y V6.2 reproducen literalmente los identificadores, los
nombres de tarea y las horas del Anexo A del documento de tesis; las horas de cada paquete son la
suma de las de sus tareas.

## Desglose de WP 6.1

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 6.1.1 | Verificar estado inicial del entorno antes de cada sesión de ejecución (total acumulado) | 2 | Cerrada (17 nov 2026); última comprobación el 16 nov 2026, antes del bloque 3 |
| 6.1.2 | Ejecutar la primera mitad de las corridas, en orden aleatorio, con supervisión activa (*) | 4 | Ejecutada; pendiente de registro |
| 6.1.3 | Ejecutar la segunda mitad de las corridas, en orden aleatorio, con supervisión activa (*) | 4 | Ejecutada; pendiente de registro |
| 6.1.4 | Repetir las corridas inválidas en una posición nueva del orden de ejecución (contingencia riesgo 2) | 2 | Pendiente de registro |

(*) La nota del Anexo A dice: «Duración sujeta a revisión una vez definido el número de
escenarios y repeticiones en R5». R5 lo definió: 162 corridas, unas 11,3 h de máquina, unas 3,75 h
por bloque (`plan-r5.md`). **Las 4 h + 4 h se mantienen**, porque las sesiones corren sin
intervención y su duración es tiempo de máquina, no de atención.

**Supervisión activa** es, en 6.1.2 y 6.1.3:
- las comprobaciones de la tarea 6.1.1 antes de cada sesión;
- las comprobaciones automáticas del registro de ejecución durante la sesión;
- la revisión de la validez de cada bloque al terminar.

**Las tareas 6.1.2 y 6.1.3 se ejecutan como los tres bloques de J.7** (opción C, decisión del
autor), y no como dos mitades de 81 corridas. Su cierre se registra en «Particularidades de R6».

## Desglose de WP 6.2

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 6.2.1 | Exportar los datos de k6, del lector de cgroups y de Prometheus y verificar la tasa de captura del 100 % | 1.5 | Pendiente |
| 6.2.2 | Detectar y gestionar outliers en el dataset | 1 | Pendiente |
| 6.2.3 | Consolidar y estructurar el dataset final | 1.5 | Pendiente |

## Desglose de WP 6.3

| ID | Tarea | Horas | Estado |
|---|---|---|---|
| 6.3.1 | Aplicar análisis descriptivo por escenario y protocolo (tendencia central, dispersión, percentiles) | 3 | Pendiente |
| 6.3.2 | Verificar los supuestos del modelo sobre los residuos y elegir la escala de análisis | 1.5 | Pendiente |
| 6.3.3 | Calcular intervalos de confianza por escenario y análisis de varianza factorial por métrica | 2 | Pendiente |
| 6.3.4 | Redactar resultados e interpretación del análisis estadístico | 3 | Pendiente |

## Actividades de verificación del curso

V6.1 y V6.2 son actividades de verificación del curso y no pertenecen a ningún paquete de trabajo.

| ID | Actividad | Horas | Estado |
|---|---|---|---|
| V6.1 | Autorevisión del dataset consolidado (completitud y calidad) | 1 | Pendiente |
| V6.2 | Autorevisión del análisis estadístico y coherencia de resultados | 1 | Pendiente |

## Orden por dependencia

Los identificadores no indican el orden:

traslados de R5 → 6.1.1 → bloques 1–3 → 6.1.4 → 6.2.1 → 6.2.2 → 6.2.3 → V6.1 → 6.3.1 ∥ 6.3.2 →
6.3.3 → 6.3.4 → V6.2

## Criterios de cierre

- **WP 6.1:** las 162 corridas del diseño están ejecutadas sobre la revisión congelada, y cada uno
  de los 18 escenarios tiene sus 9 réplicas válidas; las corridas inválidas, si las hay, se han
  repetido en la lista final de la tarea 6.1.4.

  Este criterio se redactó al cerrar el paquete, a partir de los nombres de sus tareas y de la
  decisión D10 (entrada 21), y no antes de ejecutarlo.

Los criterios de WP 6.2 y WP 6.3 se registran al iniciar cada paquete.

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
6.1.1 Fija el calentamiento de 140 s en el generador de listas
```

## Particularidades de R6

Única sección que no forma parte del esqueleto común de los planes. Recoge lo que distingue a
este resultado.

**Los traslados de R5 se commitean con el identificador 6.1.1, sin horas propias** (decisión del
autor). Sus horas reales salen de la holgura semanal.

| Asunto trasladado (`plan-r5.md`) | Dónde se atendió |
|---|---|
| El calentamiento de 140 s en `measurement/make_run_list.py` | A1 = `9cc3879`: `WARMUP_S = 140`, `--first-replica` obligatorio y metadato `primera_replica` |
| Las tres listas de bloque de la campaña | A2 = `98d92ec`: `measurement/listas/r6-block1.csv` a `r6-block3.csv` |
| Congelar `domain` y verificar la equivalencia sobre la revisión congelada | A2, verificada el 16 nov 2026 (`verificacion-6.1.1.md`) |
| La lista final de corridas inválidas, con su propia semilla | Tarea 6.1.4 |

**Commits de la 6.1.1.**

| Commit | Contenido |
|---|---|
| `9cc3879` (A1) | Calentamiento de 140 s y `--first-replica` en el generador de listas; `VerificationListTest` comprueba que la sesión sigue aceptando `v531` a `v534`, sin compararlas con el generador. 165 pruebas OK |
| `98d92ec` (A2) | Las tres listas de bloque, reproducidas byte a byte desde A1 |

**Serie y listas.** La campaña es la serie `r6`. Cada bloque tiene su lista, generada con su propia
semilla mediante `--first-replica`, y la numeración de réplicas y posiciones continúa entre
bloques:

| Lista | Réplicas | Semilla | Posiciones | SHA-256 |
|---|---|---|---|---|
| `r6-block1.csv` | 1–3 | 2026111601 | 1–54 | `2360f987cfdf9d17548f66e19b1318556e27a807c2d8ad4c11de247c57a15ecf` |
| `r6-block2.csv` | 4–6 | 2026111602 | 55–108 | `e3efd2bba8ae1046e90f4423b2020ad82d3c28b2e42ab608333344724c3b8ceb` |
| `r6-block3.csv` | 7–9 | 2026111603 | 109–162 | `5e02df9a9b31db16844076f8404372c1480f651e6b2f47e881e578b6ff17cd92` |

La semilla 2026111604 queda fijada para la lista final de la tarea 6.1.4.

**Revisión congelada: A2 = `98d92ec`.** La campaña corre entera sobre A2, y la documentación de
R6 se escribe después de la campaña, en revisiones que solo tocan `docs/` y `CLAUDE.md`. Las listas
que se crearan durante la campaña —la de una sesión abortada o la final de la 6.1.4— irían a
`runs/listas/`, que no se versiona, para no cambiar de revisión (entrada 21).

**Verificación de la congelación (16 nov 2026, 03:35–03:41).** Sobre A2 y con las imágenes de la
campaña pasan las cinco comprobaciones de `verificacion-6.1.1.md`:
- (i) la suite de R2 en las 2 versiones × 3 niveles, con tasa de error funcional del 0 %;
- (ii) el jar de `domain`, idéntico en las ocho imágenes: jar `1cfd7398…`, contenido `cc220afc…`;
- (iii) el grafo de módulos y las dependencias de ejecución de cada versión;
- (iv) la misma longitud y el mismo SHA-256 del cuerpo por id entre versiones, para los ids 1–1000
  y los 10 de referencia, en los tres niveles;
- (v) `domain` sin cambios desde `c688445`.

Dos diferencias de condiciones respecto de la tarea 4.1.10: sin `--no-cache`, porque se verifican
las imágenes de la campaña, de `build_images.py`, y con los límites de `compose.common.yml`. La
configuración del equipo no se aplicó, porque solo la aplica el registro de ejecución.
