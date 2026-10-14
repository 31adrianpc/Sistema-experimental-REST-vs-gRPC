package pe.edu.pucp.scattergather.grpc.orchestrator.client;

import io.grpc.Status;

/**
 * Reconoce un vencimiento de plazo entre las excepciones de los clientes gRPC.
 *
 * <p>Es la única pieza de la clasificación de fallos que depende del protocolo. Cuándo se
 * clasifica y en qué categorías lo decide {@code ScatterGatherOrchestrator}, en
 * {@code domain}, igual para las dos versiones; aquí solo se responde si una excepción dada
 * es un vencimiento, porque responderlo exige conocer los tipos de excepción de grpc-java.
 * Su equivalente en la versión REST es {@code RestTimeoutDetector}.
 *
 * <p>La regla: es un vencimiento si el estado gRPC de la excepción es
 * {@code DEADLINE_EXCEEDED}. {@link Status#fromThrowable} busca ese estado en la excepción y
 * en sus causas, y devuelve {@code UNKNOWN} si ninguna lo lleva.
 *
 * <p><b>El deadline cubre también la conexión.</b> En gRPC el plazo es único y total: la
 * primera llamada de un canal gasta parte de él en abrir la conexión (entrada 16 de
 * {@code docs/decisiones-pendientes.md}). Si el plazo vence mientras la conexión aún se está
 * abriendo, la llamada termina con el mismo estado y se cuenta igualmente como vencimiento.
 */
public final class GrpcTimeoutDetector {

    private GrpcTimeoutDetector() {
    }

    /**
     * Responde si la excepción corresponde a un vencimiento de plazo.
     */
    public static boolean isTimeout(Throwable t) {
        return Status.fromThrowable(t).getCode() == Status.Code.DEADLINE_EXCEEDED;
    }
}
