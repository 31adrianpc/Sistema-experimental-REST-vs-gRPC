package pe.edu.pucp.scattergather.domain.orchestration;

/**
 * Rama del fan-out: una por worker.
 *
 * <p>Identifica a qué llamada corresponde cada medida que
 * {@link ScatterGatherOrchestrator} entrega a {@link ScatterGatherRecorder}.
 */
public enum Branch {

    CATALOG,
    INVENTORY,
    PRICING
}
