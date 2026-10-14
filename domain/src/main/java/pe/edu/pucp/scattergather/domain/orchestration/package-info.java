/**
 * Algoritmo de orquestación scatter-gather.
 *
 * <p>{@link pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherOrchestrator}
 * contiene el fan-out, la espera de las tres respuestas, la verificación de
 * correspondencia del {@code productId} y la delegación del ensamblado;
 * {@link pe.edu.pucp.scattergather.domain.orchestration.ProductSummaryAssembler} copia los
 * campos al resumen final.
 *
 * <p>Ambas viven aquí, y no en los módulos de protocolo, precisamente para que no puedan
 * duplicarse ni reimplementarse: son el mismo código compilado una sola vez para las dos
 * versiones del sistema. El orquestador depende únicamente de las tres interfaces de
 * {@link pe.edu.pucp.scattergather.domain.client} y no sabe si por debajo hay HTTP o gRPC.
 *
 * <p>El orquestador es además el punto de medición interno del fan-out: lee el reloj y
 * entrega las medidas a
 * {@link pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherRecorder}, una interfaz
 * sin dependencias que cada versión implementa en su propio módulo.
 * {@link pe.edu.pucp.scattergather.domain.orchestration.Branch} y
 * {@link pe.edu.pucp.scattergather.domain.orchestration.FailureCause} nombran la rama y la
 * causa de cada fallo que se cuenta.
 */
package pe.edu.pucp.scattergather.domain.orchestration;
