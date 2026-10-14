package pe.edu.pucp.scattergather.domain.orchestration;

/**
 * Causa del fallo de una rama del fan-out.
 *
 * <p>Las categorías y el momento en que se asignan los decide
 * {@link ScatterGatherOrchestrator}, de modo que son las mismas en las dos versiones del
 * sistema. Lo único que depende del protocolo es reconocer un vencimiento de plazo, y eso
 * llega al orquestador como una función.
 */
public enum FailureCause {

    /** Venció el plazo de la llamada al worker. */
    TIMEOUT,

    /** Cualquier otro fallo de la llamada al worker. */
    ERROR,

    /** La llamada retornó, pero con una respuesta nula o con otro {@code productId}. */
    INVALID_RESPONSE
}
