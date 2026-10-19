# Plan de trabajo — Resultado 4 (infraestructura de medición configurada y validada)

Este archivo existe para que los mensajes de commit puedan referenciar identificadores de
tarea y para dar contexto sobre el orden de trabajo. No es el cronograma completo del
proyecto; solo cubre R4.

## Enfoque

Integración y validación incremental, como establece el procedimiento de R4 del capítulo 1 del
documento de tesis: cada herramienta se configura y se verifica de forma aislada antes de
conectarla con la siguiente, y una vez integradas todas se ejecuta la prueba preliminar
conjunta. **R4 materializa el anexo H**, producto de R3: qué se mide, dónde, cada cuánto, en qué
formato y con qué regla de registros esperados. Las decisiones se razonan y se validan en el
chat de R4; este repositorio registra su estado y la evidencia que las sostiene.

Los medios de verificación de R4 son los archivos de configuración de las herramientas de
medición, en este repositorio, y el reporte de prueba preliminar de validación.

## Paquetes de trabajo

| ID | Paquete | Horas | Ventana | Estado |
|---|---|---|---|---|
| WP 4.1 | Aprender herramientas y configurar stack | 23 | 21 sep – 11 oct 2026 | En curso |
| WP 4.2 | Definir y ejecutar pruebas de validación | 7.5 | 12 – 25 oct 2026 | Pendiente |

Los desgloses y la actividad V4.1 reproducen literalmente los identificadores y los nombres
de tarea del Anexo A del documento de tesis, que es la fuente autorizada.

## Desglose de WP 4.1

| ID | Tarea | Estado |
|---|---|---|
| 4.1.1 | Aprender k6: documentación, ejemplos y pruebas de concepto aisladas | Cerrada, sin commit propio |
| 4.1.2 | Aprender Micrometer y su integración con Spring Boot | Cerrada, sin commit propio |
| 4.1.3 | Aprender Prometheus: configuración básica y scraping de métricas | Cerrada, sin commit propio |
| 4.1.4 | Aprender Grafana: conexión a Prometheus y creación de paneles | Cerrada, sin commit propio |
| 4.1.5 | Analizar interacción de contenedores Docker con procesos del sistema operativo y fijar parámetros del sistema: límites de CPU y memoria, flags de la JVM, imagen base y ubicación del generador de carga (mitigación riesgo 2) | Cerrada |
| 4.1.6 | Configurar Micrometer en el orquestador de ambas versiones del sistema y verificar exposición de métricas | Cerrada |
| 4.1.7 | Configurar Prometheus y verificar recolección y exportación de métricas a CSV | Cerrada |
| 4.1.8 | Configurar Grafana y crear paneles de visualización de las series del orquestador | Cerrada |
| 4.1.9 | Configurar k6 con script que envía solicitudes al orquestador y registra cada una en CSV | Cerrada |
| 4.1.10 | Instrumentar el punto de medición del fan-out en domain y ejecutar la suite de R2 como prueba de regresión | Cerrada |
| 4.1.11 | Implementar y verificar el lector de cgroups | Cerrada |
| 4.1.12 | Implementar el registro de ejecución de las corridas | Pendiente |

**La tarea 4.1.1 está cerrada sin commit propio; no es una tarea omitida.** El aprendizaje de k6
—qué intervalo registra, a qué instante corresponde la marca de cada muestra, con qué resolución
puede obtenerse y qué código da una solicitud sin respuesta— se contrastó con su código fuente y su
documentación, con pruebas de concepto aisladas, y está en la entrada 35; la tarea 4.1.9 lo aplica.

**La tarea 4.1.2 está cerrada sin commit propio; no es una tarea omitida.** El aprendizaje de
Micrometer y de su integración con Spring Boot se hizo en el chat de R4, al diseñar el punto de
medición P2 y la tarea 4.1.6, que lo aplica.

**La tarea 4.1.3 está cerrada sin commit propio; no es una tarea omitida.** El aprendizaje de
Prometheus se hizo en el chat de R4, al decidir cómo lee el orquestador y cómo se exportan sus
lecturas crudas, y la tarea 4.1.7 lo aplica.

**La tarea 4.1.4 está cerrada sin commit propio; no es una tarea omitida.** Se aplicó la
contingencia del riesgo 1 del Anexo A: Grafana queda en paneles básicos, y su aprendizaje se
redujo a lo que exigió la tarea 4.1.8, que lo aplica.

**La tarea 4.1.5 se corrigió el 19 oct 2026**, con los parámetros de conexión de Tomcat; su revisión
verificada pasa a ser `d4640bd` (entrada 9 de `decisiones-pendientes.md`).

## Desglose de WP 4.2

| ID | Tarea | Estado |
|---|---|---|
| 4.2.1 | Definir parámetros de la prueba preliminar de validación y comprobaciones trasladadas de R3 | Pendiente |
| 4.2.2 | Ejecutar prueba preliminar sobre versión REST y verificar captura según la regla de registros esperados | Pendiente |
| 4.2.3 | Ejecutar prueba preliminar sobre versión gRPC y verificar captura según la regla de registros esperados | Pendiente |
| 4.2.4 | Corregir errores de configuración detectados durante pruebas preliminares | Pendiente |

## Actividad de verificación del curso

V4.1 es una actividad de verificación del curso y no pertenece a ningún paquete de trabajo.

| ID | Actividad | Estado |
|---|---|---|
| V4.1 | Autorevisión del reporte de prueba preliminar de validación | Pendiente |

## Criterios de cierre

- **WP 4.1:** cada herramienta está configurada, con su configuración en este repositorio, y
  verificada de forma aislada:
  - los parámetros del sistema están fijados, aplicados de forma idéntica en los dos
    despliegues y justificados en `decisiones-pendientes.md`;
  - los dos orquestadores exponen las series del punto P2 —tiempo del fan-out y de cada rama,
    fallos por causa y heap— con el mismo conjunto de medidores, y ninguna instrumentación por
    solicitud queda activada como efecto secundario de las dependencias de medición
    (entrada 27);
  - la suite de R2 pasa en las dos versiones sobre la revisión instrumentada, con tasa de error
    funcional 0 %, y el jar de `domain` es idéntico byte a byte en las ocho imágenes;
  - k6, el lector de cgroups y la exportación de Prometheus producen los archivos de la sección
    H.5.3 del anexo H con sus campos y tipos, y el registro de ejecución produce `corridas.csv`
    con todos sus campos;
  - Grafana muestra las series del orquestador.
- **WP 4.2:** cada corrida de la prueba preliminar, en las dos versiones, cumple la regla de
  registros esperados de la sección H.5.4: el 100 % de los registros esperados y ningún valor
  nulo, que es el indicador de R4. Cada comprobación asignada a WP 4.2 tiene su resultado en el
  reporte de prueba preliminar de validación y, si exige ajustar el esquema (intervalo de
  muestreo de H.5.1, composición de la memoria de la entrada 18), el ajuste está aplicado.

## Convención de commits

Commits pequeños y frecuentes. El commit que cierra una tarea lleva su identificador al
inicio del mensaje:

```
4.1.10 Instrumenta el punto de medición del fan-out en domain
```

## Particularidades de R4

Única sección que no forma parte del esqueleto común de los planes. Recoge lo que distingue a
este resultado.

**Retraso de WP 4.1.** Su ventana terminó el 11 oct 2026 sin que se iniciara. WP 4.1 y WP 4.2 se
ejecutan entre el 13 y el 25 oct 2026, y la redacción de R4 pasa a la semana del 26 oct.

**Conciliación con el Anexo A (13 oct 2026).** Las tareas de R4 se definieron antes de R3 y no
reflejaban el anexo H. Como ninguna se había iniciado, se ajustaron al plan vigente, con el mismo
criterio que se aplicó a las de R6 al cerrar R3; las tareas ya cerradas conservan su nombre, como
la 3.3.2. Se mantienen los identificadores y las tareas nuevas se añaden al final: 4.1.10, 4.1.11
y 4.1.12. Las horas se redistribuyen dentro de cada paquete, cuyo total no cambia. El aprendizaje
se reduce, porque la configuración se implementa con un asistente y Grafana queda en paneles
básicos, como prevé la contingencia del riesgo 1. Esas horas pasan a las tareas nuevas y a la
4.1.5, que asume el paso 4 del marco de Jain (anexo H, Tabla H.2).

**Alcance de Grafana.** Solo visualiza las series que recolecta Prometheus, es decir, las del
orquestador. La CPU y la memoria no pasan por Prometheus: el lector de cgroups las copia a un
archivo (anexo H, H.3), y la demanda de CPU por solicitud solo existe en el análisis, porque
requiere los recuentos de k6.

**Orden de ejecución.** Los identificadores no indican el orden. La 4.1.10 va primero: es el
único cambio en `domain`, su verificación exige la suite en las dos versiones y no depende de
los parámetros del sistema. La 4.1.12 va al final, porque integra a todos los observadores.
La suite de R2 se ejecuta después de la 4.1.6, y no al terminar la parte de domain de la
4.1.10: es una prueba de regresión de la instrumentación completa, que incluye su registro con
Micrometer en los orquestadores y las dependencias que este añade (entrada 27). Se ejecuta sin
límites de recursos, en las mismas condiciones que en R2, para que un fallo solo pueda
atribuirse a la instrumentación; los parámetros de la 4.1.5 se aplican después. La 4.1.10 tiene
por eso dos commits, con el de la 4.1.6 entre ellos, y la comparación del jar de domain en las
ocho imágenes se hace en ese cierre.

**`project.build.outputTimestamp` se fija en R4** (tarea 4.1.10), y no antes de la campaña como
preveía la entrada 17. La suite se ejecuta de todos modos sobre la revisión instrumentada, y así
la prueba preliminar valida `suma_domain` con la misma forma que usará la campaña. La
verificación de equivalencia que respalde la campaña se hace sobre la revisión que se congele
después de la tarea 5.2.2.

**Dónde se atiende cada asunto trasladado a R4.**

| Asunto | Origen | Tarea |
|---|---|---|
| Intervalo de tiempo que reporta k6 por solicitud y por iteración | plan-r3.md | 4.1.1 |
| Procesamiento de red del kernel y su asignación al cgroup del contenedor | plan-r3.md | 4.1.5 |
| Instrumentación por solicitud y conjunto de medidores | Entrada 27 | 4.1.6 |
| Regla provisional de identificadores para el script | Entrada 24 | 4.1.9 |
| Punto de medición del fan-out y suite de regresión | Entradas 23 y 17 | 4.1.10 |
| Versión del kernel en los metadatos de cada corrida | plan-r3.md | 4.1.12 |
| Réplicas preliminares para la duración del calentamiento | Entrada 10 | 4.2.1 a 4.2.3 |
| Si `kernel` incluye a `sock`, bajo carga | Entrada 18 | 4.2.2 y 4.2.3 |
| Sobrecarga de la captura, con método fijado en la 4.2.1 | plan-r3.md | 4.2.2 y 4.2.3 |
| Sobrecarga de la captura medida sin Grafana levantado | Entrada 34 | 4.2.1 |
| Hilos de la biblioteca de red dentro de los contenedores | Entrada 19 | 4.2.2 y 4.2.3 |

Las entradas 9 y 14 decían «idealmente durante la validación de R4»; este plan las deja para
antes de la campaña de R6.
