/**
 * Generación determinista de las respuestas de los tres workers.
 *
 * <p>Paquete todavía vacío. Su contenido se implementa en la tarea 2.1.3.
 *
 * <p>Cada generador debe ser una <b>función pura del {@code productId}</b>: sin
 * aleatoriedad, sin reloj y sin estado entre invocaciones. El mismo identificador ha de
 * producir exactamente la misma respuesta en cualquier ejecución y en cualquiera de las
 * dos versiones del sistema. De ello depende que las diferencias observadas en las
 * métricas sean atribuibles al protocolo y no al contenido de las respuestas.
 *
 * <p>El tamaño de la respuesta debe quedar modificable desde un único punto de este
 * paquete, de modo que la variación de tamaños de payload que exigirá el experimento no
 * toque ninguna capa de protocolo. La estrategia concreta de variación está pendiente de
 * justificación metodológica (ver {@code docs/decisiones-pendientes.md}, entrada 3) y no
 * debe implementarse todavía.
 */
package pe.edu.pucp.scattergather.domain.generator;
