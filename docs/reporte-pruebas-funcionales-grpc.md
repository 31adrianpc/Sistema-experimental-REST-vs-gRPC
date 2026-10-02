# Reporte de pruebas funcionales — versión gRPC

Medio de verificación de WP 2.4. El contenido de este reporte procede de una ejecución real
de la suite; los números no están redactados de memoria.

---

## 1. Condiciones de la ejecución

| | |
|---|---|
| Versión del sistema | gRPC |
| Revisión del repositorio | `1061a27` |
| Fecha de la ejecución | 29 sep 2026 |
| Despliegue | `docker compose -f deploy/docker-compose.grpc.yml build`, y después `up -d`, con el despliegue REST bajado |
| JVM de los contenedores | Eclipse Temurin 21.0.12+8 |
| Comando de la suite | `mvn -B -Pe2e verify -De2e.compose=../deploy/docker-compose.grpc.yml` |
| Resultado global | **BUILD SUCCESS** |

**Revisión.** La suite se ejecutó sobre `1061a27`, con el árbol de trabajo limpio. Esa revisión
contiene todo lo que intervino en la ejecución: el código de los servicios, los `Dockerfile`
desde los que se construyeron las cuatro imágenes y la propia suite. **Es la misma revisión
sobre la que se verificó la versión REST**, a continuación de esta corrida (ver
`reporte-pruebas-funcionales-rest.md`).

**La misma suite que la versión REST, sin cambios.** Ninguna prueba se modificó para esta
ejecución ni distingue la versión contra la que corre. Lo único que cambia es el archivo de
Compose, que la suite usa para degradar el despliegue. Antes de ejecutar ninguna prueba, la
suite comprobó que el orquestador que respondía en el puerto 8080 pertenecía al proyecto
`scattergather-grpc` (D-221), de modo que no pudo verificar la versión equivocada.

**Preparación de la suite.** Para llegar a esta ejecución, la tarea 2.4.1 hizo dos cambios en la
suite, commiteados antes de ejecutarla. Retiró una medición de diagnóstico que llamaba a los
workers por HTTP/JSON y no podía aplicarse a esta versión (D-219). Y añadió la comprobación del
despliegue verificado (D-221). Una corrida exploratoria anterior, sobre `5ebdd01`, falló en esa
medición y no se cita en este reporte.

**Cambios posteriores a `1061a27`.** La suite cambió en dos puntos, ninguno de comportamiento.
La actividad V2.1 corrigió en `DegradedSystemIT` el comentario que atribuía al caso 3 una
conexión rechazada, que la medición de esta corrida desmintió (corrección C4 de
`decisiones-pendientes.md`). Y el mensaje que indica cómo repetir la suite cuando el sistema no
está desplegado propone ahora `./mvnw -B -Pe2e verify` en lugar de `mvn -B -Pe2e verify`, para
que la instrucción sea ejecutable con solo JDK 21 y Docker (D-233). Ninguno de los dos cambia lo
que la suite verifica ni el sistema medido, y por eso no se repitió la corrida. La suite se lanzó con el Maven 3.8.7 del
host; desde V2.1 el proceso usa Maven Wrapper, `./mvnw`, fijado a 3.9.16, y la suite pasa también
con él (`verificacion-v2.1.md`, §1.3). Las dos versiones se reconstruyeron y verificaron además
desde un clon limpio del repositorio en V2.1 (misma referencia, §1.2).

Las pruebas de extremo a extremo golpean el sistema ya desplegado. No lo levantan: si no
está en marcha, fallan con instrucciones para arrancarlo. No se usa Testcontainers.

---

## 2. Resultado por caso

### 2.1 Pruebas unitarias del módulo `domain`

| Clase | Pruebas | Resultado |
|---|---|---|
| `CatalogInfoGeneratorTest` | 13 | ✅ |
| `InventoryInfoGeneratorTest` | 12 | ✅ |
| `PricingInfoGeneratorTest` | 13 | ✅ |
| `ScatterGatherOrchestratorTest` | 7 | ✅ |
| **Total** | **45** | **0 fallos, 0 errores** |

Son las mismas pruebas que en la versión REST: el módulo `domain` es común a las dos.

### 2.2 Pruebas de extremo a extremo

| Caso | Prueba | Resultado | Evidencia medida |
|---|---|---|---|
| 1 | Camino feliz: 200 con los nueve campos | ✅ | Los nueve campos presentes para `productId` 42 |
| 1b | `finalPrice` llega calculado desde pricing | ✅ | Coincide con `basePrice × (1 − discount)` tras dos fronteras de serialización, una de ellas Protobuf |
| 2 | Fan-out paralelo | ✅ | **10 021 ms** con los tres workers congelados |
| 3 | Worker detenido → 502 | ✅ | 502; la prueba completa, con la restauración del worker, duró **2,8 s** |
| 4 | Worker congelado → 502 por deadline | ✅ | Cortó a los **10 025 ms** |
| 7 | Sistema contra el conjunto de referencia | ✅ | Las diez respuestas coinciden campo por campo |
| — | Latencia del orquestador en el camino feliz | ✅ | Mediana de 50 repeticiones: 4,633 ms, bajo la cota de humo de 100 ms |
| 5 | Regeneración del conjunto de referencia | ⏭️ omitida | Solo se activa con `-De2e.regenerate=true`, y nunca contra esta versión |

**Total de extremo a extremo: 8 pruebas, 7 ejecutadas, 1 omitida, 0 fallos.**

**Numeración de los casos de extremo a extremo.** Los números proceden de la lista numerada del
enunciado de la tarea 2.2.2, que mezclaba casos de prueba y requisitos sobre el conjunto de
referencia. Del 1 al 4 son casos: camino feliz, paralelismo, worker caído y timeout. El 5 pedía
generar el conjunto de referencia, y es la prueba de regeneración, que aquí figura como
omitida. El 6 pedía colocar ese archivo en una ubicación neutral respecto al protocolo: es un
requisito de ubicación, no una prueba, y por eso no hay caso 6 (D-143). El 7 pedía validar el
sistema contra el archivo, y es la prueba del conjunto de referencia. El caso 1b es el
segundo método del caso 1.

Las cotas de los casos 2 y 4 se calibraron contra la versión REST (D-135 y D-137). Las dos se
cumplen con margen: 8 a 18 s para el caso 2 y 8 a 25 s para el caso 4.

---

## 3. Tasa de error funcional

Es la **tasa de error funcional** de R2: resultados distintos del declarado entre las
solicitudes que declaran un resultado esperado. No es la tasa de error de las corridas de carga
de R6, que se calcula sobre todas las solicitudes y con otro umbral; la entrada 25 de
`decisiones-pendientes.md` explica por qué no pueden compararse.

La suite emitió **97 solicitudes HTTP**. De ellas, **15 declararon un código de estado
esperado** y son las que constituyen la verificación; el resto son calentamiento, medición de
latencia y sondeos de disponibilidad entre casos, que no comparan su resultado con nada y por
tanto no pueden aportar ni acierto ni error.

| | |
|---|---|
| Solicitudes emitidas | 97 |
| Solicitudes con expectativa declarada | 15 |
| Resultados distintos del esperado | **0** |
| **Tasa de error funcional** | **0,00 %** |

Las cifras son la primera línea de `e2e/target/e2e-ledger.txt`, que se vació antes de esta
corrida. El registro se escribe en modo anexado, y la segunda línea corresponde a la corrida
REST que siguió.

Los 502 de los casos 3 y 4 **no cuentan como errores**: son el comportamiento correcto del
sistema ante un worker caído o colgado, y las pruebas los declaran como el resultado
esperado.

Se cumple el criterio de cierre de WP 2.4: tasa de error funcional del 0 %.

---

## 4. Evidencia del paralelismo del fan-out

Con los tres workers congelados mediante `docker pause`, cada llamada agota el deadline
configurado, 10 s:

| | |
|---|---|
| Predicción si las tres llamadas se solapan | ~10 000 ms (una sola espera) |
| Predicción si se ejecutan encadenadas | ~30 000 ms (tres esperas) |
| **Medición** | **10 021 ms** |

La solicitud completa costó **una** vez el deadline. El fan-out es paralelo también en esta
versión, como se esperaba: el algoritmo es el mismo, `ScatterGatherOrchestrator` de `domain`,
y solo cambia la llamada bloqueante que ejecuta cada rama. El método, y por qué no sirve medir
sobre el camino feliz, están en el reporte REST, §4.

---

## 5. Equivalencia funcional con la versión REST

### 5.1 Evidencia formal: el conjunto de respuestas de referencia

Archivo: `e2e/src/test/resources/reference/product-summary-reference.json`, diez respuestas.
Se generó desde la versión REST en la tarea 2.2.2 y **no se regeneró**: su último cambio en el
historial es de esa tarea, y el árbol quedó limpio tras la corrida. La versión gRPC lo reprodujo
campo por campo en los diez identificadores, que cubren de uno a diecinueve dígitos, los tres
valores de `discount` y la rama de truncamiento de `Long.MAX_VALUE` (reporte REST, §5).

Es la prueba que sostiene la **cláusula B del IOV**, equivalencia de respuestas entre
versiones, que queda demostrada con esta ejecución.

### 5.2 Evidencia complementaria: el JSON de salida, byte a byte

Con los dos despliegues construidos sobre `1061a27`, el cuerpo de la respuesta del orquestador
para cada uno de los diez identificadores del conjunto de referencia se capturó de cada versión
y se comparó como secuencia de bytes:

| `productId` | Bytes | ¿Idéntico entre versiones? |
|---|---|---|
| 1 | 231 | Sí |
| 8 | 229 | Sí |
| 42 | 231 | Sí |
| 999 | 232 | Sí |
| 1 001 | 233 | Sí |
| 65 536 | 237 | Sí |
| 1 000 000 | 238 | Sí |
| 123 456 789 | 240 | Sí |
| 123 456 789 012 | 243 | Sí |
| 9 223 372 036 854 775 807 | 250 | Sí |

Los diez son idénticos: 2 364 bytes en total. Es una comparación más estricta que la formal,
que compara campos y no texto (D-146): fija además el orden de los campos y la representación
de los números. Incluye los identificadores cuyo `discount` es 0,0, que en la red gRPC no viaja
—un campo en su valor cero no se transmite— y aun así reaparece igual en la salida.

Amplía la comprobación de humo de la tarea 2.3.4, que cubrió tres identificadores con los
servicios fuera de contenedores.

---

## 6. Observaciones

1. **El caso 3 recorre un camino distinto en cada versión, y los dos terminan en 502.** Con el
   worker detenido, la solicitud falló en unos 30 ms en gRPC y esperó el timeout completo, unos
   10 s, en REST. En REST no hubo una conexión rechazada: comprobado desde su orquestador, la
   dirección del contenedor detenido queda sin nadie que responda. Por qué gRPC falla tan
   deprisa no está establecido. El detalle y las cifras están en la entrada 30 de
   `decisiones-pendientes.md`, escenario C. La prueba solo exige el 502, de modo que pasa en
   las dos; pero su comentario, que habla de conexión rechazada, no describe lo que ocurre en
   contenedores. Se corrigió en V2.1 (corrección C4 de `decisiones-pendientes.md`).

2. **La recuperación tras el caso 3 fue rápida.** La prueba completa duró 2,8 s, restauración
   incluida, dentro de la espera de disponibilidad de hasta 90 s (D-132).

3. **La mediana del orquestador no es una comparación de rendimiento.** Fue de 4,633 ms en esta
   corrida y de 5,170 ms en la REST. Son una corrida de cada versión, tomadas desde el host, y la
   entrada 12 ya registró una variación del 72 % entre dos corridas del mismo sistema. La
   comparación de rendimiento es objeto de R6.
