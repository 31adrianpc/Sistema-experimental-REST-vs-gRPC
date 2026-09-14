package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.fail;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.TimeUnit;

/**
 * Manda sobre el despliegue para los casos que exigen degradarlo.
 *
 * <p>Invoca el binario {@code docker compose} mediante {@link ProcessBuilder}. No se usa
 * Testcontainers ni ninguna librería equivalente: el sistema verificado debe ser el mismo
 * que después se somete a carga, levantado con el mismo archivo de Compose.
 *
 * <p>El archivo de Compose es un parámetro, de modo que la versión gRPC apunte al suyo sin
 * tocar este código. Los nombres de servicio son los del Anexo D y coinciden en las dos
 * versiones.
 */
final class DockerCompose {

    private static final String ARCHIVO =
            System.getProperty("e2e.compose", "../deploy/docker-compose.rest.yml");

    private DockerCompose() {
    }

    static void detener(String servicio) {
        ejecutar("stop", servicio);
    }

    static void arrancar(String servicio) {
        ejecutar("start", servicio);
    }

    static void congelar(String servicio) {
        ejecutar("pause", servicio);
    }

    static void descongelar(String servicio) {
        ejecutar("unpause", servicio);
    }

    /**
     * Devuelve a {@code unpause} un servicio del que no se sabe si quedó congelado.
     * Se usa en la limpieza: si el servicio ya está corriendo, el fallo se ignora.
     */
    static void descongelarSiHaceFalta(String servicio) {
        try {
            ejecutar("unpause", servicio);
        } catch (AssertionError ignorado) {
            // El servicio no estaba congelado. Es el estado deseado.
        }
    }

    private static void ejecutar(String... argumentos) {
        List<String> comando = new ArrayList<>(List.of("docker", "compose", "-f", ARCHIVO));
        comando.addAll(List.of(argumentos));
        try {
            Process proceso = new ProcessBuilder(comando)
                    .redirectErrorStream(true)
                    .start();
            String salida = new String(proceso.getInputStream().readAllBytes());
            if (!proceso.waitFor(60, TimeUnit.SECONDS)) {
                proceso.destroyForcibly();
                fail("Se agotó el tiempo ejecutando: " + String.join(" ", comando));
            }
            if (proceso.exitValue() != 0) {
                fail("Falló " + String.join(" ", comando) + System.lineSeparator() + salida);
            }
        } catch (IOException e) {
            fail("No se pudo invocar docker compose. ¿Está docker en el PATH? " + e.getMessage());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            fail("Interrumpido ejecutando: " + String.join(" ", comando));
        }
    }
}
