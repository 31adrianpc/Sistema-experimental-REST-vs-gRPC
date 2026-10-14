package pe.edu.pucp.scattergather.rest.orchestrator.client;

import java.net.http.HttpTimeoutException;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.Set;

/**
 * Reconoce un vencimiento de plazo entre las excepciones de los clientes REST.
 *
 * <p>Es la única pieza de la clasificación de fallos que depende del protocolo. Cuándo se
 * clasifica y en qué categorías lo decide {@code ScatterGatherOrchestrator}, en
 * {@code domain}, igual para las dos versiones; aquí solo se responde si una excepción dada
 * es un vencimiento, porque responderlo exige conocer los tipos de excepción del cliente HTTP.
 * Su equivalente en la versión gRPC es {@code GrpcTimeoutDetector}.
 *
 * <p>La regla: es un vencimiento si la excepción, o alguna de sus causas, es una
 * {@link HttpTimeoutException} del cliente HTTP de la JDK. Cubre el plazo de lectura y, por
 * herencia, el de conexión, que el cliente señala con {@code HttpConnectTimeoutException}.
 * Se recorre la cadena de causas porque {@code RestClient} no entrega esa excepción
 * directamente, sino envuelta en una propia.
 *
 * <p><b>La forma exacta de la excepción no está verificada.</b> Qué lanza el cliente de la
 * JDK al vencer el plazo de lectura, y cómo lo envuelve Spring, es parte de lo que la
 * entrada 15 de {@code docs/decisiones-pendientes.md} deja pendiente. Se comprobará en la
 * tarea 4.1.6, con el caso del worker congelado de la suite de extremo a extremo: hasta
 * entonces esta regla es una hipótesis, y un vencimiento que no la cumpliera se contaría como
 * error genérico.
 */
public final class RestTimeoutDetector {

    private RestTimeoutDetector() {
    }

    /**
     * Responde si la excepción corresponde a un vencimiento de plazo.
     *
     * <p>El conjunto de causas ya visitadas evita un bucle infinito si la cadena de causas
     * fuera cíclica. Se compara por identidad, no con {@code equals}, que una excepción
     * podría redefinir.
     */
    public static boolean isTimeout(Throwable t) {
        Set<Throwable> visited = Collections.newSetFromMap(new IdentityHashMap<>());
        for (Throwable current = t; current != null && visited.add(current); current = current.getCause()) {
            if (current instanceof HttpTimeoutException) {
                return true;
            }
        }
        return false;
    }
}
