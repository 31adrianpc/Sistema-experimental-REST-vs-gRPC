/**
 * Algoritmo de orquestación scatter-gather.
 *
 * <p>Paquete todavía vacío. Su contenido —{@code ScatterGatherOrchestrator} y
 * {@code ProductSummaryAssembler}— se implementa en la tarea 2.1.2.
 *
 * <p>El orquestador depende únicamente de las tres interfaces de
 * {@link pe.edu.pucp.scattergather.domain.client} y no sabe si por debajo hay HTTP o
 * gRPC. Vive aquí, y no en los módulos de protocolo, precisamente para que no pueda
 * duplicarse ni reimplementarse: el fan-out, la espera de las tres respuestas, la
 * verificación de correspondencia del {@code productId} y el ensamblado del resumen son
 * el mismo código compilado una sola vez para ambas versiones.
 */
package pe.edu.pucp.scattergather.domain.orchestration;
