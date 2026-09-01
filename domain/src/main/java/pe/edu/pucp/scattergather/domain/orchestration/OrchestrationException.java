package pe.edu.pucp.scattergather.domain.orchestration;

/**
 * Fallo de la orquestación scatter-gather.
 *
 * <p>{@link ScatterGatherOrchestrator} canaliza por este tipo <b>todos</b> sus modos de
 * fallo: llamada fallida a un worker, worker sin respuesta, solicitud sin
 * {@code productId} y respuesta cuyo {@code productId} no corresponde con el solicitado.
 * Que el tipo sea único no es cosmético: permite que la capa de protocolo traduzca
 * cualquier fallo de orquestación a una sola respuesta de error, sin distinguir casos ni
 * producir resultados parciales.
 *
 * <p>Es una excepción no verificada porque atraviesa {@link java.util.concurrent.Executor}
 * y {@link java.util.concurrent.CompletableFuture}, que no admiten excepciones verificadas.
 */
public class OrchestrationException extends RuntimeException {

    private static final long serialVersionUID = 1L;

    public OrchestrationException(String message) {
        super(message);
    }

    public OrchestrationException(String message, Throwable cause) {
        super(message, cause);
    }
}
