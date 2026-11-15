/**
 * Generación determinista de las respuestas de los tres workers.
 *
 * <p>Cada generador es una <b>función pura del {@code productId}</b> para un nivel de payload
 * dado: sin aleatoriedad, sin reloj y sin estado entre invocaciones. El mismo identificador
 * produce exactamente la misma respuesta en cualquier ejecución y en cualquiera de las dos
 * versiones del sistema. De ello depende que las diferencias observadas en las métricas sean
 * atribuibles al protocolo y no al contenido de las respuestas.
 *
 * <p>{@link pe.edu.pucp.scattergather.domain.generator.PayloadSizePolicy} es el único punto
 * donde se decide el tamaño de las respuestas: la tabla de niveles de payload, el texto de
 * relleno y la lectura de la variable de entorno que indica el nivel. Los generadores de
 * catálogo e inventario la reciben en su constructor; el de precios no depende del nivel y sigue
 * siendo estático. Ver la entrada 3 de {@code docs/decisiones-pendientes.md}.
 */
package pe.edu.pucp.scattergather.domain.generator;
