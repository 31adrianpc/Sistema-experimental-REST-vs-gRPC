# Reporte de pruebas funcionales — versión REST

Medio de verificación de WP 2.2. El contenido de este reporte procede de una ejecución real
de la suite; los números no están redactados de memoria.

---

## 1. Condiciones de la ejecución

| | |
|---|---|
| Versión del sistema | REST |
| Revisión del repositorio | `63bef62` |
| Despliegue | `docker compose -f deploy/docker-compose.rest.yml up -d --build` |
| JVM de los contenedores | Eclipse Temurin 21.0.12+8 |
| Comando de la suite | `mvn -B -Pe2e verify` |
| Resultado global | **BUILD SUCCESS** |

**Nota sobre la revisión citada.** La suite se ejecutó sobre cambios que aún no estaban
commiteados: el módulo `e2e` y el perfil `-Pe2e` entraron en `3e43146`, posterior a
`63bef62`. `domain/`, `rest/` y `deploy/` son idénticos entre ambas revisiones, de modo que el
sistema verificado es el vigente; el POM raíz solo difiere en el perfil `e2e`, que la
construcción de las imágenes no activa. La situación se regulariza al cerrar la tarea
2.3.2: la entrada 28 de `decisiones-pendientes.md` obliga a reconstruir las imágenes REST y
a volver a pasar la suite, y el reporte de ese pase citará una revisión que lo contenga
todo.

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
| 2 | Fan-out paralelo | ✅ | **10 010 ms** con los tres workers congelados |
| 3 | Worker detenido → 502 | ✅ | 502 inmediato, conexión rechazada |
| 4 | Worker congelado → 502 por timeout | ✅ | Cortó a los **10 010 ms** |
| 7 | Sistema contra el conjunto de referencia | ✅ | Las diez respuestas coinciden campo por campo |
| — | Regeneración del conjunto de referencia | ⏭️ omitida | Solo se activa con `-De2e.regenerate=true` |

**Total de extremo a extremo: 8 pruebas, 7 ejecutadas, 1 omitida, 0 fallos.**

---

## 3. Tasa de error

La suite emitió **307 solicitudes HTTP**. De ellas, **15 declararon un código de estado
esperado** y son las que constituyen la verificación; el resto son calentamiento, medición de
latencia y sondeos de disponibilidad entre casos, que no comparan su resultado con nada y por
tanto no pueden aportar ni acierto ni error.

| | |
|---|---|
| Solicitudes emitidas | 307 |
| Solicitudes con expectativa declarada | 15 |
| Resultados distintos del esperado | **0** |
| **Tasa de error** | **0,00 %** |

Los 502 de los casos 3 y 4 **no cuentan como errores**: son el comportamiento correcto del
sistema ante un worker caído o colgado, y las pruebas los declaran como el resultado
esperado. Un 200 en cualquiera de esos dos casos sí habría sido un error.

Se cumple el criterio de cierre de WP 2.2: tasa de error del 0 %.

---

## 4. Evidencia del paralelismo del fan-out

Es el resultado que más trabajo costó obtener y conviene detallarlo, porque el método
directo no sirve a la escala de este sistema.

### 4.1 Por qué no vale medir sobre el camino feliz

Medianas de 50 repeticiones, en milisegundos:

| Medida | Mediana |
|---|---|
| `catalog-service` | 1,333 |
| `inventory-service` | 0,670 |
| `pricing-service` | 0,724 |
| **Suma de las tres en secuencia** | **2,726** |
| **Orquestador, una solicitud** | **3,720** |
| Sobrecoste propio del orquestador | 2,387 |

El orquestador cuesta más que las tres llamadas seguidas. No es que el fan-out sea
secuencial: su sobrecoste propio —recepción en Tomcat, dos conversiones de Jackson y su
propia pila de cliente HTTP— es del mismo orden que las tres latencias sumadas. La
diferencia entre solapar las llamadas o encadenarlas es de unos 2 ms sobre un total de casi
4, de modo que la comparación no distingue un fan-out paralelo de uno secuencial.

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
| **Medición** | **10 010 ms** |

La solicitud completa costó **una** vez el timeout, con 10 ms de desviación sobre la
predicción paralela. El fan-out es paralelo.

---

## 5. Conjunto de respuestas de referencia

Archivo: `e2e/src/test/resources/reference/product-summary-reference.json`, diez respuestas.
Ubicación neutral respecto al protocolo: la versión gRPC se validará contra este mismo
archivo en WP 2.4, con la misma prueba y sin modificarla.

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
   respuestas de 64 a 133 bytes y workers que responden en menos de 1,5 ms, el orquestador
   añade del orden de 2 a 3 ms propios. Al interpretar las mediciones de R6 hay que tener
   presente que una parte grande del tiempo de respuesta no es atribuible al protocolo.
   Refuerza la anotación de la entrada 12 del registro de decisiones pendientes.

2. **El timeout de 10 s se comporta como está declarado.** Los casos 2 y 4 lo midieron de
   forma independiente y ambos dieron 10 010 ms.

3. **El sistema degradado falla limpiamente en los dos modos.** Conexión rechazada (caso 3)
   y conexión colgada (caso 4) producen el mismo 502 sin cuerpo, sin reintentos y sin
   respuestas parciales.
