# Reporte de pruebas funcionales — versión REST

Medio de verificación de WP 2.2. El contenido de este reporte procede de una ejecución real
de la suite; los números no están redactados de memoria.

---

## 1. Condiciones de la ejecución

| | |
|---|---|
| Versión del sistema | REST |
| Revisión del repositorio | `1061a27` |
| Fecha de la ejecución | 29 sep 2026 |
| Despliegue | `docker compose -f deploy/docker-compose.rest.yml build`, y después `up -d`, con el despliegue gRPC bajado |
| JVM de los contenedores | Eclipse Temurin 21.0.12+8 |
| Comando de la suite | `mvn -B -Pe2e verify` |
| Resultado global | **BUILD SUCCESS** |

**Revisión.** La suite se ejecutó sobre `1061a27`, con el árbol de trabajo limpio, y con las
cuatro imágenes reconstruidas desde esa revisión: la etapa Maven de cada `Dockerfile` se
ejecutó de nuevo. Esa revisión contiene todo lo que intervino en la ejecución: el código de los
servicios, los `Dockerfile` y la propia suite. **Es la misma revisión sobre la que se verificó
la versión gRPC**, en la corrida inmediatamente anterior (ver
`reporte-pruebas-funcionales-grpc.md`): las dos versiones se verificaron sobre la misma
revisión del repositorio.

Esta corrida sustituye a la del 28 sep 2026 sobre `f29dee0`, y con ella queda saldado el
rastro que venía de `63bef62`. Entre las dos, `rest/` cambió solo en comentarios —la nota
recíproca del Javadoc de `ProductSummaryController` (tarea 2.3.3) y el encabezado común de los
`Dockerfile` (tarea 2.3.5)—, y la suite cambió en la tarea 2.4.1: dejó de medir los workers por
separado (D-219) y comprueba el despliegue que verifica (D-221).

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

### 2.2 Pruebas de extremo a extremo

| Caso | Prueba | Resultado | Evidencia medida |
|---|---|---|---|
| 1 | Camino feliz: 200 con los nueve campos | ✅ | Los nueve campos presentes para `productId` 42 |
| 1b | `finalPrice` llega calculado desde pricing | ✅ | Coincide con `basePrice × (1 − discount)` tras dos fronteras de serialización |
| 2 | Fan-out paralelo | ✅ | **10 013 ms** con los tres workers congelados |
| 3 | Worker detenido → 502 | ✅ | 502 tras esperar el timeout: la prueba completa, con la restauración del worker, duró **12,5 s** |
| 4 | Worker congelado → 502 por timeout | ✅ | Cortó a los **10 013 ms** |
| 7 | Sistema contra el conjunto de referencia | ✅ | Las diez respuestas coinciden campo por campo |
| — | Latencia del orquestador en el camino feliz | ✅ | Mediana de 50 repeticiones: 5,170 ms, bajo la cota de humo de 100 ms |
| 5 | Regeneración del conjunto de referencia | ⏭️ omitida | Solo se activa con `-De2e.regenerate=true` |

**Total de extremo a extremo: 8 pruebas, 7 ejecutadas, 1 omitida, 0 fallos.**

**Numeración de los casos de extremo a extremo.** Los números proceden de la lista numerada del
enunciado de la tarea 2.2.2, que mezclaba casos de prueba y requisitos sobre el conjunto de
referencia. Del 1 al 4 son casos: camino feliz, paralelismo, worker caído y timeout. El 5 pedía
generar el conjunto de referencia, y es la prueba de regeneración, que aquí figura como
omitida. El 6 pedía colocar ese archivo en una ubicación neutral respecto al protocolo: es un
requisito de ubicación, no una prueba, y por eso no hay caso 6 (D-143). El 7 pedía validar el
sistema contra el archivo, y es la prueba del conjunto de referencia. El caso 1b es el
segundo método del caso 1.

**Caso 3: no hay conexión rechazada en contenedores.** La corrida del 28 sep registró «502 con
la conexión rechazada», y no se había medido. Medido ahora: con el worker detenido, la
solicitud espera el timeout completo, unos 10 s, antes del 502. El contenedor detenido deja su
dirección sin nadie que responda, y el intento de conexión queda colgado. El caso sigue
verificando lo que declara —un worker caído produce 502, sin respuesta parcial—, pero en esta
versión llega a ese 502 por el mismo camino que el caso 4. Ver la entrada 30 de
`decisiones-pendientes.md`, escenario C.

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

Las cifras son la segunda línea de `e2e/target/e2e-ledger.txt`, que se escribe en modo
anexado; la primera corresponde a la corrida gRPC que la precedió.

**Por qué 97 y no 307, como en la corrida del 28 sep.** No desapareció ninguna prueba ni
ninguna verificación: son las mismas 8 pruebas de extremo a extremo y las mismas 15 solicitudes
con resultado esperado. Las 210 solicitudes de diferencia son exactamente las llamadas directas
a los workers de la medición de diagnóstico que la suite retiró en la tarea 2.4.1 (D-219): 20 de
calentamiento y 50 de medición para cada uno de los tres workers. Ninguna de ellas declaraba un
resultado esperado, de modo que no formaban parte del denominador de la tasa de error funcional
y su retiro no reduce la cobertura.

Los 502 de los casos 3 y 4 **no cuentan como errores**: son el comportamiento correcto del
sistema ante un worker caído o colgado, y las pruebas los declaran como el resultado
esperado. Un 200 en cualquiera de esos dos casos sí habría sido un error.

Se cumple el criterio de cierre de WP 2.2: tasa de error funcional del 0 %.

---

## 4. Evidencia del paralelismo del fan-out

Es el resultado que más trabajo costó obtener y conviene detallarlo, porque el método
directo no sirve a la escala de este sistema.

### 4.1 Por qué no vale medir sobre el camino feliz

#### Medición de diagnóstico del 28 sep 2026, sobre `f29dee0`

**Estas medianas no las produce la suite actual.** Las tomó una medición de diagnóstico que
llamaba a cada worker directamente, desde el host, por HTTP/JSON. Se retiró de la suite en la
tarea 2.4.1 porque no podía aplicarse a la versión gRPC, cuyos workers no hablan HTTP/JSON
(D-219). Se conservan porque son el material que explica por qué la prueba de paralelismo
necesita congelar los workers. Una corrida posterior de la suite no las reproduce, y eso no
indica que algo se haya roto. Temporizar cada rama del fan-out pasa al punto de medición
interno de la entrada 23 de `decisiones-pendientes.md`.

Medianas de 50 repeticiones, en milisegundos:

| Medida | Mediana |
|---|---|
| `catalog-service` | 1,012 |
| `inventory-service` | 0,984 |
| `pricing-service` | 0,937 |
| **Suma de las tres en secuencia** | **2,933** |
| **Orquestador, una solicitud** | **6,383** |
| Sobrecoste propio del orquestador | 5,371 |

El sobrecoste propio es la mediana del orquestador menos la de la llamada más lenta.

El orquestador cuesta más que las tres llamadas seguidas. No es que el fan-out sea
secuencial: su sobrecoste propio —recepción en Tomcat, dos conversiones de Jackson y su
propia pila de cliente HTTP— supera a las tres latencias sumadas. La diferencia entre solapar
las llamadas o encadenarlas es de unos 2 ms sobre un total de más de 6, de modo que la
comparación no distingue un fan-out paralelo de uno secuencial.

En una primera ejecución con esta técnica la razón orquestador/suma fue de **2,30**, con el
umbral fijado en 0,60. La prueba falló, y con razón: el método no mide lo que pretende medir.

### 4.2 Cómo se demostró

Se aplica la misma comparación forzando una latencia por llamada grande y conocida. Con los
tres workers congelados mediante `docker pause`, cada llamada tarda exactamente el timeout
configurado, 10 s:

| | |
|---|---|
| Predicción si las tres llamadas se solapan | ~10 000 ms (una sola espera) |
| Predicción si se ejecutan encadenadas | ~30 000 ms (tres esperas) |
| **Medición** | **10 013 ms** |

La solicitud completa costó **una** vez el timeout, con 13 ms de desviación sobre la
predicción paralela. El fan-out es paralelo. La corrida del 28 sep midió 10 015 ms.

---

## 5. Conjunto de respuestas de referencia

Archivo: `e2e/src/test/resources/reference/product-summary-reference.json`, diez respuestas.
Ubicación neutral respecto al protocolo: la versión gRPC se validó contra este mismo
archivo en WP 2.4, con la misma prueba y sin modificarla, y lo reprodujo campo por campo (ver
`reporte-pruebas-funcionales-grpc.md`, §5).

| `productId` | Dígitos | `discount` | `category` | `warehouse` |
|---|---|---|---|---|
| 1 | 1 | 0,25 | Categoria-01 | Almacen-1 |
| 8 | 1 | 0,50 | Categoria-08 | Almacen-8 |
| 42 | 2 | 0,00 | Categoria-02 | Almacen-2 |
| 999 | 3 | 0,00 | Categoria-19 | Almacen-9 |
| 1 001 | 4 | 0,50 | Categoria-01 | Almacen-1 |
| 65 536 | 5 | 0,25 | Categoria-16 | Almacen-6 |
| 1 000 000 | 7 | 0,25 | Categoria-00 | Almacen-0 |
| 123 456 789 | 9 | 0,00 | Categoria-09 | Almacen-9 |
| 123 456 789 012 | 12 | 0,00 | Categoria-12 | Almacen-2 |
| 9 223 372 036 854 775 807 | 19 | 0,25 | Categoria-07 | Almacen-7 |

Los diez cubren de uno a diecinueve dígitos, los tres valores posibles de `discount` y, con
`Long.MAX_VALUE`, la rama de truncamiento de `PayloadSizePolicy`. La justificación completa
está en el código, en `ReferenceSet.IDENTIFICADORES`.

---

## 6. Observaciones para R2 y R6

1. **El sobrecoste del orquestador domina sobre el coste de red a esta escala.** Con
   respuestas de 64 a 133 bytes y workers cuya mediana no llegaba a 1,1 ms en la medición de
   diagnóstico del §4.1, el orquestador añadía unos 5 ms propios. Al interpretar las mediciones de R6 hay que tener
   presente que una parte grande del tiempo de respuesta no es atribuible al protocolo.
   Refuerza la anotación de la entrada 12 del registro de decisiones pendientes.

2. **El timeout de 10 s se comporta como está declarado.** Los casos 2 y 4 lo midieron de
   forma independiente y dieron 10 013 ms y 10 013 ms.

3. **El sistema degradado falla limpiamente.** Worker detenido (caso 3) y worker colgado (caso
   4) producen el mismo 502 sin cuerpo, sin reintentos y sin respuestas parciales. En
   contenedores, los dos llegan al 502 por el timeout; la conexión rechazada que registraba la
   corrida anterior no se había medido y no ocurre.
