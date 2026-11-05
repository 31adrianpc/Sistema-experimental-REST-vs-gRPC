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
| WP 4.1 | Aprender herramientas y configurar stack | 23 | 21 sep – 11 oct 2026 | Cerrado |
| WP 4.2 | Definir y ejecutar pruebas de validación | 7.5 | 12 – 25 oct 2026 | Cerrado |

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
| 4.1.12 | Implementar el registro de ejecución de las corridas | Cerrada |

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

**La tarea 4.1.12 se verificó sobre `3c97222`** (entrada 36 de `decisiones-pendientes.md`). Se
implementó en `b828472` y se corrigió en `3c97222`: sudo dejaba el terminal en modo crudo, y se
añadió la negativa a correr con contenedores ajenos en marcha. Las corridas `v4112-p0001` y
`v4112-p0002`, sobre `b828472`, son válidas y anteriores a esa corrección.

**La tarea 4.1.5 se corrigió el 19 oct 2026**, con los parámetros de conexión de Tomcat; su revisión
verificada pasa a ser `d4640bd` (entrada 9 de `decisiones-pendientes.md`).

## Desglose de WP 4.2

| ID | Tarea | Estado |
|---|---|---|
| 4.2.1 | Definir parámetros de la prueba preliminar de validación y comprobaciones trasladadas de R3 | Cerrada |
| 4.2.2 | Ejecutar prueba preliminar sobre versión REST y verificar captura según la regla de registros esperados | Cerrada |
| 4.2.3 | Ejecutar prueba preliminar sobre versión gRPC y verificar captura según la regla de registros esperados | Cerrada |
| 4.2.4 | Corregir errores de configuración detectados durante pruebas preliminares | Cerrada |

## Actividad de verificación del curso

V4.1 es una actividad de verificación del curso y no pertenece a ningún paquete de trabajo.

| ID | Actividad | Estado |
|---|---|---|
| V4.1 | Autorevisión del reporte de prueba preliminar de validación | Cerrada |

**V4.1 se cerró el 4 nov 2026.** El autor revisó `reporte-prueba-preliminar-r4.md`. Se
contrastó cada columna de `indicador_r4.csv` con `analyze_series.py` y `validate_capture.py`, y
los recuentos de series en las 18 corridas con captura de `v422`; el resultado está en la
sección 4 del reporte. Dos columnas son redundantes con los validadores, sin efecto en ningún
resultado, y `analyze_series.py` no cambia.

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

**Las tareas 4.2.2 y 4.2.3 se ejecutaron en una sola sesión y se cierran con un único commit**
(decisión del autor, 27 oct 2026). H.6.9 exige mezclar las versiones en un orden aleatorio, de modo
que las corridas REST de la 4.2.2 y las gRPC de la 4.2.3 se intercalan en la misma sesión, `v422`,
y su análisis es uno solo. Es una excepción declarada a «ningún commit cruza la frontera entre dos
tareas» (`CLAUDE.md`, disciplina de commits, regla 2). Su medio de verificación es
`reporte-prueba-preliminar-r4.md`. WP 4.2 se cerró el 27 oct 2026, dos días después de su
ventana.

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

**Datos de las verificaciones de WP 4.1.** No están versionados: `runs/` está en `.gitignore`, y
los datos solo existen en el equipo de medición. Los de las tareas anteriores a la 4.1.12 están
en `runs/wp41/`, con sus nombres originales: `v4111-*`, de la 4.1.11 (entrada 32); `v417-*`, de
la 4.1.7 (entrada 33); `v415-*-antes` y `v415-*-despues`, de la corrección de la 4.1.5 (entrada
9); y `v419-*-1` a `-3`, las tres rondas de la 4.1.9 (entrada 35), con los dos resúmenes de k6 de
la ronda 1. Los de la 4.1.12 están en `runs/v4112-p*/`, una carpeta por corrida, con su fila en
`runs/v4112/corridas.csv`, y sus listas en `runs/listas/` (entrada 36). Desde la tarea 4.2.1 cada
serie tiene su propio registro, `runs/<serie>/corridas.csv`; el de la 4.1.12 estaba en
`runs/corridas.csv` y se movió ahí sin cambios, con el SHA-256 comprobado.

## Ediciones del documento de tesis para la redacción de R4

Cambios que las decisiones de R4 imponen al texto del documento de tesis, que no se versiona en
este repositorio. Se aplican al redactar R4, y cada uno remite a la entrada de
`decisiones-pendientes.md` o a la decisión que lo origina.

| Lugar | Edición | Origen |
|---|---|---|
| Anexo A, riesgo 2 | `--cpus` y `--memory` pasan a ser conjuntos de CPU sobre núcleos P completos, sin cuota, y límite de memoria sin swap. Además, en cada sesión el registro de ejecución fija la configuración del equipo: regulador performance y no_turbo = 1, user.slice confinado a las CPU 16–19 y el workqueue writeback del kernel en las mismas CPU; el hilo del journal del sistema de archivos y las interrupciones del disco quedan fuera, como limitación | Entradas 5 y 20; tarea 4.1.5; entrada 31; tarea 4.2.1 |
| Anexo A, Tabla A.13 | «Retención de componentes» en lugar de «actualizaciones suspendidas»: se retienen el kernel y Docker; las actualizaciones automáticas de seguridad siguen activas para el resto | Entrada 31 |
| Anexo H, H.2.1, uso de CPU | El denominador del porcentaje es el número de núcleos del conjunto de CPU del contenedor, no un límite de CPU, porque no hay cuota | Entradas 5 y 20 |
| Anexo H, H.2.1, uso de memoria | Sin -XX:+AlwaysPreTouch, el heap reservado se ocupa al usarse: anon sube durante la carga hasta una meseta. El nivel de la métrica refleja la configuración del heap, y la diferencia entre versiones mezcla la memoria fuera del heap y las regiones del heap que estrena G1, sin poder separarlas. La ocupación del heap del orquestador queda como dato auxiliar, y el calentamiento debe cubrir la subida de la memoria | Entradas 5 y 18; tarea 4.2.4 |
| Anexo H, H.3 y Tabla H.7 | Las series del orquestador incluyen el heap usado y el reservado | Entradas 18 y 27; tarea 4.1.6 |
| Anexo H, H.4 y Tabla H.7 | El lector lee siete contenedores —los cuatro servicios, k6, Prometheus y él mismo—, no cuatro | Entrada 32 |
| Anexo H, H.3, Tabla H.6, fila de Grafana | Dice «Muestra las series durante las corridas; no es fuente de datos del análisis». Pasa a solo exploración manual, sobre un despliegue levantado a mano, fuera del registro de ejecución; sigue sin ser fuente de datos del análisis | Entrada 34 («Solo exploración manual»); D-318 |
| Anexo H, H.2.5 y Tabla H.5 | Causas de invalidez nuevas: muerte de cualquier contenedor, observadores incluidos; `up` ≠ 1; límite de espera superado; cambio del estado del equipo durante la corrida; fallo de un observador, dentro de la captura. Los vencimientos se cuentan en toda la corrida, no solo en la medición. Las corridas interrumpidas y abortadas se registran como no válidas, y una abortada o un cambio del equipo detienen la sesión | Entrada 36 |
| Anexo H, H.5.4 | El balance de flujo se comprueba sobre la corrida completa, entre una lectura de Prometheus anterior a la primera solicitud y otra posterior a la última respuesta, con 2 ms de margen, y debe ser exacto | Entradas 35 (requisito 3) y 36 |
| Anexo H, H.5.3 | Definiciones de los campos de `corridas.csv`, con L0 —la primera solicitud registrada por k6— y el recorte de las marcas de medición a [`t_inicio_us`, `t_fin_us`]; valores definidos para los campos no obtenidos en las corridas interrumpidas y abortadas | Entrada 36, «Definiciones de los campos de `corridas.csv`» |
| Anexo H, H.2.1, tiempo de respuesta | El anexo deja pendiente: «Qué instante exacto registra el generador de carga al inicio del intervalo se verifica en R4». Verificado: k6 registra el instante en que tiene la conexión y empieza a enviar (`GotConn`), y el fin, al terminar de leer el cuerpo; en la primera solicitud de cada conexión, el intervalo no incluye el establecimiento de la conexión, que ocurre antes del envío | Entrada 35, «Qué mide k6» |
| Anexo H, H.5.3, `solicitudes_<corrida>.csv` | `estado_http` = 0 es la convención de k6 para una solicitud sin respuesta, por plazo vencido o conexión rechazada, y cuenta como error | Entrada 35; D-355 |
| Anexo H, H.5.3, `orquestador_<corrida>.csv` | Se exporta también `up`; `etiquetas` se escribe como `clave=valor` ordenadas y unidas por `;`, o `-` si la serie no tiene | Entrada 33; D-303 y D-304 |
| Anexo H, H.5.3, `contenedores_<corrida>.csv` | `memory.current` se escribe con el campo `current`; y el lector escribe además `incidencias_<corrida>.csv` | Entrada 32; D-279 y D-293 |
| Anexo H, H.5.3 | Cada corrida guarda sus archivos en `runs/<id_corrida>/`, junto con `metadatos_<id>.json` y `registro_<id>.log`, y el registro de cada serie está en `runs/<serie>/corridas.csv`, de modo que la campaña tiene el suyo | Entrada 36; tarea 4.2.1 |
| Anexo H, H.2.4, balance de flujo | Dice que el balance se aplica «en la fase de medición» y que es «la base de la regla de registros esperados de H.5». Al editar H.5.4, revisar esa frase para que no contradiga la comprobación sobre la corrida completa | Entradas 35 y 36 |
| Anexo H, H.2.4, ley del tiempo de respuesta interactivo | Z no es constante aunque k6 no se sature, porque crece con la carga de k6; la concurrencia del diseño es la ofrecida, y N_ef = X·R y Z se informan por corrida. El déficit de N_ef entre versiones se declara como amenaza a la validez | Entrada 35; tarea 4.2.1 |
| Anexo H, H.5.1 | La sobrecarga se mide como la reducción del throughput, calculado con los datos de k6, entre corridas con captura y sin ella —sin el lector ni Prometheus; k6 y Micrometer siguen—, con N = 10 y tres corridas de cada modo por versión, e intervalo de confianza del 95 % para observaciones no pareadas (Jain, 1991, §13.4.2). Tres resultados: cumple si el extremo superior de la reducción es menor que el 5 % (se mantiene 1 s); no cumple si el inferior es mayor (2 s en las dos versiones); no concluyente si el intervalo contiene el 5 % (tres corridas más de cada modo y decisión con n = 6, o por la estimación puntual, declarada como limitación). Adaptación declarada: la Tabla 7.1 (p. 100) da el 5 % para monitores software, y la p. 94 define la sobrecarga como la perturbación del funcionamiento del sistema por el consumo de recursos del monitor; medirlo sobre el throughput incluye la atención a `/metrics` en el orquestador y la interferencia en la caché | Entrada 37; tarea 4.2.1 |
| Anexo H, H.5.2 | La duración del calentamiento se fija con trayectorias por segundos desde L0, de la memoria de cada servicio además del tiempo de respuesta, promediadas entre réplicas; regla del codo: el menor l con \|rc(l)\| ≥ 0,99 · \|rc(l_max)\|, 0 sin transitorio (\|rc\| < 0,01) y sin codo por encima de l_max − 5, con l_max = 60; el calentamiento es el máximo de los codos de todas las combinaciones y trayectorias, redondeado hacia arriba a 5 s | Entrada 37; tarea 4.2.1 |
| Anexo H, H.6.10 | La varianza para dimensionar las réplicas sale de tres réplicas preliminares por combinación de la sesión `v422`, una estimación tosca que se declara como limitación | Entrada 37; tarea 4.2.1 |
| Anexo H, H.5.1 | Dice «El intervalo de 1 s es provisional: si la sobrecarga medida en R4 supera el 5 % […], se amplía». La sobrecarga medida en R4 fue como máximo del 2,7 % (extremo superior del intervalo de confianza, REST) y el intervalo de 1 s queda confirmado. Se cita Jain (1991, p. 94) para la definición de sobrecarga | Entrada 37; tareas 4.2.2 y 4.2.3 |
| Anexo H, H.5.2 | Dice «La duración resultante se fija en R5». La prueba preliminar de R4 da 55 s con la regla del codo de la entrada 37, que R5 adopta, más el cierre de 10 s | Entrada 37 y entrada 10; tareas 4.2.2 y 4.2.3 |
