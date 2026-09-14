package pe.edu.pucp.scattergather.e2e;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Contador de solicitudes HTTP emitidas por la suite y de resultados inesperados.
 *
 * <p>Existe para poder declarar la <b>tasa de error</b> del reporte de pruebas funcionales
 * con un número medido y no estimado. El criterio de cierre de WP 2.2 exige tasa de error
 * del 0 %, y en esta etapa cualquier error es un defecto de implementación.
 *
 * <p>Una solicitud cuenta como inesperada cuando su código de estado no coincide con el que
 * la prueba declaró esperar. Los 502 de los casos de worker caído y de timeout son el
 * comportamiento correcto y por tanto <b>no</b> son errores: la prueba los declara como
 * esperados.
 *
 * <p>El volcado se escribe al terminar la JVM, en modo anexado, porque failsafe puede
 * ejecutar las clases en más de un proceso.
 */
final class RequestLedger {

    private static final AtomicInteger TOTAL = new AtomicInteger();
    private static final AtomicInteger VERIFICADAS = new AtomicInteger();
    private static final AtomicInteger INESPERADAS = new AtomicInteger();

    private static final Path SALIDA = Path.of("target", "e2e-ledger.txt");

    static {
        Runtime.getRuntime().addShutdownHook(new Thread(RequestLedger::volcar));
    }

    private RequestLedger() {
    }

    /** Cuenta una solicitud emitida. Se invoca una sola vez por solicitud, al ejecutarla. */
    static void contar() {
        TOTAL.incrementAndGet();
    }

    /**
     * Cuenta una solicitud cuyo código de estado se compara con una expectativa declarada.
     *
     * <p>Es el denominador de la tasa de error. Quedan fuera las solicitudes de
     * calentamiento, las de medición de latencia y los sondeos de disponibilidad, que se
     * emiten sin comparar su resultado y por tanto no pueden aportar ni un acierto ni un
     * error.
     */
    static void verificada(boolean coincide) {
        VERIFICADAS.incrementAndGet();
        if (!coincide) {
            INESPERADAS.incrementAndGet();
        }
    }

    private static void volcar() {
        try {
            Files.createDirectories(SALIDA.getParent());
            Files.writeString(SALIDA,
                    "solicitudes=" + TOTAL.get()
                            + " verificadas=" + VERIFICADAS.get()
                            + " inesperadas=" + INESPERADAS.get()
                            + System.lineSeparator(),
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            // El volcado es material para el reporte, no una aserción: si falla, no debe
            // tumbar la ejecución de las pruebas.
            System.err.println("No se pudo escribir el registro de solicitudes: " + e.getMessage());
        }
    }
}
