# Inventario de pruebas

Un método por fila. Cubre las pruebas existentes tras WP 2.4: **32 métodos** que producen
**53 ejecuciones**. Son las mismas que tras WP 2.2: la tarea 2.4.1 renombró un método y retiró
de él la medición directa de los workers (D-219), sin añadir ni quitar ninguno.

Agrupado por clase y ordenado de menor a mayor alcance: generadores, orquestador y extremo
a extremo.

**Pruebas de R4.** La tarea 4.1.10 añadió a `ScatterGatherOrchestratorTest` el grupo «Punto
de medición del fan-out», con nueve métodos, y la tarea 4.1.6 añadió `MetricsEndpointIT`, al
final de «Extremo a extremo». Verifican la infraestructura de medición, no el sistema de R2:
no entran en las cifras de arriba ni en el resumen por cláusula, y su columna IOV queda en
«Ninguna». Con ellas, la suite tiene 54 pruebas unitarias y 12 de extremo a extremo
(`verificacion-4.1.10.md`).

---

## Las tres cláusulas del IOV de R2

| Clave | Cláusula |
|---|---|
| **A** | Ejecución correcta del flujo scatter-gather |
| **B** | Equivalencia de respuestas entre versiones |
| **C** | Tasa de error del 0 % |

**Nota de trazabilidad.** El IOV no está transcrito en este repositorio: estas tres
cláusulas provienen del documento de tesis. Antes de citar este inventario en la memoria,
conviene contrastar la redacción exacta.

Criterio de asignación, aplicado de forma deliberadamente restrictiva:

- Contribuye a **A** si verifica un paso del flujo —reparto, espera, comprobación de
  correspondencia, armado— o la respuesta correcta de uno de sus participantes.
- Contribuye a **B** si fija datos que las dos versiones tienen que reproducir igual.
- Contribuye a **C** si observa el desenlace de solicitudes reales, o si impide que un fallo
  se presente como un éxito y quede fuera del recuento.
- **Ninguna** cuando la prueba protege algo real que no es ninguna de las tres. Doce métodos
  caen aquí, casi todos guardando los parámetros de composición de los datos
  experimentales de la entrada 11 del registro de decisiones pendientes. No se fuerza su
  asignación: son pruebas útiles que sostienen otra cosa.

---

## Generadores

### `CatalogInfoGeneratorTest` — unitaria

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `esDeterminista` | 8 | Pedir tres veces los datos del mismo producto devuelve exactamente lo mismo | La generación dejó de ser reproducible. Sin eso, no cabe esperar que dos versiones distintas coincidan, ni comparar dos corridas separadas en el tiempo | **B** |
| `devuelveElProductIdSolicitado` | 1 | La respuesta viene rotulada con el producto que se pidió | El orquestador se quedó sin nada real que comparar al comprobar que cada respuesta corresponde a su solicitud | **A** |
| `laLongitudNoDependeDelProductId` | 1 | Los textos miden lo mismo sea cual sea el producto | El tamaño de la respuesta pasó a depender del identificador, de parámetro fijo a variable suelta | Ninguna |
| `respetaLaLongitudDeclarada` | 1 | Los textos miden los 32 caracteres declarados | Cambió el tamaño de respuesta declarado. Es una alarma puesta a propósito: obliga a que el cambio sea deliberado y visible | Ninguna |
| `generaSoloAscii` | 1 | Los textos no llevan caracteres acentuados ni de control | El número de caracteres dejó de coincidir con el número de bytes que viajan por la red, que es lo que se mide | Ninguna |
| `recorreTodasLasCategorias` | 1 | Las veinte categorías llegan a usarse | El reparto de categorías se atascó y dejó de variar con el producto | Ninguna |

### `InventoryInfoGeneratorTest` — unitaria

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `esDeterminista` | 8 | Pedir tres veces el inventario del mismo producto devuelve exactamente lo mismo | Igual que en catálogo: se perdió la reproducibilidad | **B** |
| `devuelveElProductIdSolicitado` | 1 | La respuesta viene rotulada con el producto que se pidió | Igual que en catálogo | **A** |
| `laCantidadSiempreTieneTresDigitos` | 1 | La cantidad disponible está siempre entre 100 y 999 | Un campo numérico cambió de ancho según el producto, haciendo variar el tamaño de la respuesta | Ninguna |
| `laLongitudNoDependeDelProductId` | 1 | El nombre de almacén mide lo mismo sea cual sea el producto | Igual que la longitud de textos en catálogo | Ninguna |
| `generaSoloAscii` | 1 | El nombre de almacén no lleva caracteres acentuados ni de control | Igual que en catálogo | Ninguna |

### `PricingInfoGeneratorTest` — unitaria

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `esDeterminista` | 8 | Pedir tres veces el precio del mismo producto devuelve exactamente lo mismo | Igual que en los otros dos generadores | **B** |
| `aplicaLaFormulaDelAnexoD` | 1 | El precio final es el precio base menos el descuento, con igualdad exacta | El único cálculo del sistema dejó de seguir la fórmula que fija el documento de diseño aprobado | **A** |
| `elPrecioFinalEsExacto` | 1 | El precio final no arrastra decimales sobrantes del cálculo | Se reintrodujo una ventaja estructural para el formato binario que nace solo de los datos de prueba: en texto, un precio con decimales sobrantes ocupa mucho más y de longitud variable | Ninguna |
| `usaLosTresDescuentosDefinidos` | 1 | Solo aparecen los tres descuentos previstos, y los tres se usan | Cambió el conjunto de descuentos, con el que se eligió el conjunto de respuestas de referencia | Ninguna |
| `elPrecioBaseEstaEnRango` | 1 | El precio base se mantiene entre 10 y 999 | El rango de precios se salió de lo declarado | Ninguna |
| `devuelveElProductIdSolicitado` | 1 | La respuesta viene rotulada con el producto que se pidió | Igual que en los otros dos generadores | **A** |

---

## Orquestador

### `ScatterGatherOrchestratorTest` — unitaria, con los tres workers simulados

Grupo **Camino feliz**:

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `copiaLosNueveCampos` | 1 | El resumen final reúne los nueve datos, cada uno traído de donde corresponde | El armado del resultado dejó de respetar la tabla de origen de campos del documento de diseño | **A** |
| `invocaCadaClienteExactamenteUnaVez` | 1 | Cada uno de los tres servicios se consulta una sola vez, y no se les hace ninguna otra petición | **Apareció un reintento.** Es la aserción más importante del archivo: un reintento silencioso disimularía los fallos y la tasa de error dejaría de significar nada | **A**, **C** |
| `noRecalculaFinalPrice` | 1 | El precio final llega al resumen tal como lo dio el servicio de precios, incluso si es incoherente con sus propios datos | El orquestador se puso a calcular. Ese cálculo pertenece al servicio de precios y a nadie más, y añadiría trabajo dentro del tramo medido | **A** |

Grupo **Casos de fallo**:

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `unClienteLanzaExcepcion` | 1 | Si un servicio falla, la solicitud entera falla, y el motivo original no se pierde | Se empezó a devolver un resultado parcial cuando algo falló. Un fallo disfrazado de éxito quedaría fuera del recuento de errores | **A**, **C** |
| `unClienteDevuelveNull` | 1 | Si un servicio no responde nada, la solicitud falla en lugar de rellenar el hueco | Apareció un valor por defecto tapando una respuesta ausente | **A**, **C** |
| `unClienteRespondeConOtroProductId` | 1 | Si una respuesta corresponde a otro producto, la solicitud falla | Se perdió la comprobación de correspondencia, que el documento de diseño declara obligatoria. El sistema podría mezclar datos de productos distintos sin avisar | **A**, **C** |
| `solicitudSinProductId` | 1 | Una solicitud sin identificador falla antes de molestar a ningún servicio | La comprobación de correspondencia quedó vacía de contenido: comparar un hueco con otro hueco da por buena cualquier respuesta | **A** |

Grupo **Punto de medición del fan-out** (R4, tarea 4.1.10). Usa un orquestador aparte, con un
registrador de prueba que anota cada llamada y un predicado que solo reconoce como vencimiento
una excepción de prueba:

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `exitoEntregaLosCuatroTiempos` | 1 | Una solicitud servida entrega sus cuatro tiempos en una sola llamada, todos mayores que cero y el del fan-out no menor que el de ninguna rama, sin registrar ningún fallo | El orquestador dejó de entregar los tiempos, los entrega más de una vez, o las lecturas del reloj quedaron fuera de orden | Ninguna |
| `laDuracionDeLaRamaCubreLoQueTardaSuCliente` | 1 | Una rama cuyo cliente tarda al menos 20 ms registra al menos 20 ms, y el fan-out también | El reloj de la rama dejó de abarcar la llamada al cliente | Ninguna |
| `vencimientoSeCuentaComoTimeout` | 1 | La excepción que el predicado reconoce se cuenta como vencimiento de su rama, y la solicitud no aporta tiempos | Los vencimientos dejaron de distinguirse del resto de fallos, que es lo que permite invalidar las corridas que los contengan (entrada 16) | Ninguna |
| `otroFalloSeCuentaComoError` | 1 | Una excepción que el predicado no reconoce se cuenta como error de su rama | Un fallo cualquiera pasó a contarse como vencimiento, o en otra rama | Ninguna |
| `respuestaNulaSeCuentaComoRespuestaInvalida` | 1 | Una respuesta nula se cuenta como respuesta inválida de su rama | La comprobación de la respuesta dejó de registrar su fallo | Ninguna |
| `otroProductIdSeCuentaComoRespuestaInvalida` | 1 | Una respuesta de otro producto se cuenta como respuesta inválida de su rama | La comprobación de correspondencia dejó de registrar su fallo | Ninguna |
| `solicitudSinProductIdSeCuentaComoRechazada` | 1 | Una solicitud sin identificador se cuenta como rechazada, aparte de los fallos de rama, sin consultar a ningún servicio | El rechazo dejó de contarse, o se cuenta como fallo de una rama que nunca se llamó | Ninguna |
| `dosClientesFallanSeCuentanDosFallos` | 1 | Si fallan dos servicios se cuentan dos fallos, uno por rama y cada uno con su causa | Los fallos pasaron a contarse por solicitud, perdiendo los de las ramas que no llegan a `awaitAll` | Ninguna |
| `laRamaRelanzaLaMismaExcepcion` | 1 | La excepción que llega como causa del fallo de la orquestación es la misma que lanzó el cliente | Registrar el fallo alteró la excepción que se traduce, y con ello el manejo de errores sin medir | Ninguna |

---

## Extremo a extremo

Todas contra el sistema desplegado en contenedores, y todas a través de la interfaz externa,
que es HTTP/REST en las dos versiones. **La neutralidad respecto al protocolo se comprobó en la
tarea 2.4.1; antes se había supuesto.** Al escribir la suite se afirmó que las mismas pruebas
verificarían la versión gRPC sin cambios, y no era cierto: la prueba de latencia llamaba a cada
worker por HTTP/JSON, y falló contra el despliegue gRPC. Esa medición se retiró de la suite
(D-219), y desde entonces las mismas pruebas, sin cambios, se ejecutan contra las dos
versiones.

### `ProductSummaryEndpointIT` — extremo a extremo

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `devuelveElResumenCompleto` | 1 | Una petición al sistema real devuelve respuesta correcta con los nueve datos presentes | El flujo completo dejó de funcionar sobre contenedores, aunque las piezas funcionen por separado | **A**, **C** |
| `elPrecioFinalLlegaCalculadoDesdePricing` | 1 | El precio final sobrevive intacto al ir y venir por la red entre dos servicios | Algún campo se pierde o se altera al convertirse a texto y de vuelta, en una de las dos fronteras | **A** |

### `ReferenceResponsesIT` — extremo a extremo

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `elSistemaReproduceElConjuntoDeReferencia` | 1, con diez comparaciones dentro | Las respuestas del sistema para diez productos coinciden dato por dato con el archivo de referencia | Las dos versiones dejaron de responder lo mismo. **Es la única prueba que sostiene directamente la equivalencia entre versiones** | **B**, **C** |

### `FanOutParallelismIT` — extremo a extremo

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `elFanOutEsParalelo` | 1 | Con los tres servicios congelados, la solicitud cuesta una sola espera y no tres seguidas | **Las tres consultas dejaron de hacerse a la vez.** Es la única prueba de todo el inventario que lo demuestra: las del orquestador usan servicios simulados y no dicen nada sobre concurrencia real | **A** |
| `latenciaDelOrquestadorEnElCaminoFeliz` | 1 | Mide y publica la mediana del orquestador en el camino feliz, y avisa si el sistema se vuelve groseramente lento | Nada del IOV. Deja constancia del tiempo de una solicitud completa en cada versión. Se llamaba `latenciaDeReferenciaDelCaminoFeliz` y medía además cada worker por separado; esa parte se retiró en la tarea 2.4.1 (D-219) | Ninguna |

### `DegradedSystemIT` — extremo a extremo

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `workerDetenido` | 1 | Con un servicio apagado, el sistema responde con error y no con datos a medias | El sistema degradado dejó de fallar limpiamente. Fija además que ese error es el resultado esperado y no cuenta en la tasa de error | **A**, **C** |
| `workerCongelado` | 1 | Con un servicio colgado, el sistema espera el plazo declarado, corta y responde con error | O el plazo dejó de respetarse, o el sistema se queda colgado indefinidamente en lugar de cortar | **A**, **C** |

### `MetricsEndpointIT` — extremo a extremo (R4, tarea 4.1.6)

Contra `GET /metrics` del orquestador. Las tres últimas comparan dos lecturas, antes y después
de provocar un desenlace, porque el despliegue acumula las solicitudes de las pruebas
anteriores.

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `exponeExactamenteLasSeriesEsperadas` | 1 | El orquestador expone exactamente las 24 series del punto de medición del fan-out, con sus nombres y etiquetas, ni una más | Falta una serie o apareció otra: una dependencia activó medidores automáticos, o cambió el nombre o las etiquetas de uno. La regla de registros esperados del anexo H dejaría de cuadrar | Ninguna |
| `lasSolicitudesCorrectasSumanEnLosRecuentos` | 1 | Tras diez solicitudes correctas, el recuento del fan-out y el de cada rama suben exactamente diez, y ningún contador de fallos ni de rechazos cambia | El orquestador dejó de entregar los tiempos de las solicitudes servidas, los entrega más de una vez, o cuenta como fallo lo que no lo es. El balance con las respuestas 200 del generador de carga dejaría de cerrar | Ninguna |
| `unWorkerCongeladoCuentaUnVencimiento` | 1 | Con un worker congelado, sube en 1 el contador de vencimientos de su rama y ningún otro, y la solicitud fallida no aporta tiempo | Un vencimiento dejó de reconocerse como tal, o se cuenta en otra rama. Es la prueba de la regla con que cada versión reconoce un vencimiento | Ninguna |
| `unWorkerDetenidoCuentaUnFalloDeSuRama` | 1 | Con un worker detenido, sube en 1 la suma de vencimientos y errores de su rama y ningún otro contador. Imprime cuál de las dos causas registró | El fallo de una llamada dejó de contarse, o se cuenta en otra rama. No exige una causa concreta: cada versión llega al fallo por un camino distinto (entrada 30) | Ninguna |

### `ReferenceResponsesGeneratorIT` — extremo a extremo

| Método | Ejec. | Qué verifica | Qué se rompió si se pone roja | IOV |
|---|---|---|---|---|
| `regenerar` | 1, omitida salvo petición expresa | Nada: no es una verificación, produce el archivo de referencia a partir del sistema desplegado | Nada del IOV. Es la herramienta que fabrica el artefacto sobre el que se apoya la cláusula B, y está desactivada a propósito para que la prueba que valida ese archivo no acabe comparándolo contra sí mismo | Ninguna |

---

## Resumen por cláusula del IOV

| Cláusula | Métodos | Unitarios | Extremo a extremo |
|---|---|---|---|
| **A** — Ejecución correcta del flujo scatter-gather | **16** | 11 | 5 |
| **B** — Equivalencia de respuestas entre versiones | **4** | 3 | 1 |
| **C** — Tasa de error del 0 % | **8** | 4 | 4 |
| Ninguna de las tres | **12** | 10 | 2 |

Las cláusulas no son excluyentes: ocho métodos sostienen A y C a la vez. Veinte de los
treinta y dos métodos contribuyen a alguna cláusula.

### Tres observaciones sobre este reparto

**La cláusula B se sostiene sobre un solo método.** `elSistemaReproduceElConjuntoDeReferencia`
es la única prueba que compara respuestas contra la referencia común. Los tres métodos de
determinismo son condición previa —sin generación reproducible la equivalencia no es ni
esperable— pero no la comprueban. Es una concentración que conviene tener presente.

**Demostrada en WP 2.4.** Con una sola versión implementada, esa prueba solo confirmaba que la
versión REST reproducía su propia referencia, y la cláusula B figuraba aquí como preparada, no
demostrada. Ya no lo está. En la tarea 2.4.1, la misma prueba, sin cambios, se ejecutó contra el
despliegue gRPC sobre `1061a27` y reprodujo campo por campo las diez respuestas de la
referencia, generada desde REST y nunca regenerada. Como evidencia complementaria, el JSON de
salida de las dos versiones fue idéntico byte a byte para los diez identificadores
(`reporte-pruebas-funcionales-grpc.md`, §5).

**Evidencia adelantada (tarea 2.3.4).** La comprobación de humo de la versión gRPC la demuestra
por adelantado. Con los cuatro servicios gRPC en marcha, las respuestas del orquestador para
los identificadores 1, 42 y `Long.MAX_VALUE` coincidieron en sus nueve campos con el conjunto
de referencia, y fueron idénticas byte a byte al JSON del orquestador REST: 231, 231 y 250
bytes. Incluye el caso de `productId` 42, cuyo `discount` 0,0 no viaja por la red gRPC —un
campo en su valor cero no se transmite— y aun así reaparece igual. Son tres identificadores
de diez y fuera de contenedores. WP 2.4 lo cerró con la suite completa contra el despliegue
gRPC, como se describe en el párrafo anterior.

**El paralelismo depende de una sola prueba, y es frágil por dos motivos distintos.**
`elFanOutEsParalelo` es la única evidencia de que las tres consultas se solapan. Lleva escrito
el valor del plazo de espera, lo que la entrada 26 del registro recoge como pendiente, y
necesita mandar sobre los contenedores, de modo que no puede ejecutarse contra un despliegue
que esté sirviendo una corrida de carga.
