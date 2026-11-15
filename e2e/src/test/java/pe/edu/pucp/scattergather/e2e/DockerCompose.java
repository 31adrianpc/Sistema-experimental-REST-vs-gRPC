package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.fail;

import java.io.IOException;
import java.nio.file.Path;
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

    /**
     * Ruta absoluta del archivo de Compose con el que se invocó la suite, para los mensajes
     * que indican cómo arrancar el despliegue. La propiedad se resuelve desde el directorio
     * del módulo e2e, que es donde failsafe ejecuta las pruebas; la ruta absoluta sirve desde
     * cualquier directorio.
     */
    static String rutaDelArchivo() {
        return Path.of(ARCHIVO).toAbsolutePath().normalize().toString();
    }

    /** Comando para volver a ejecutar la suite contra el mismo archivo de Compose y nivel. */
    static String comandoDeLaSuite() {
        String nivel = " -D" + DeployedPayload.PROPIEDAD + "=" + nivelPedido();
        return System.getProperty("e2e.compose") == null
                ? "./mvnw -B -Pe2e verify" + nivel
                : "./mvnw -B -Pe2e verify -De2e.compose=" + ARCHIVO + nivel;
    }

    /**
     * Comando para levantar el despliegue del archivo de Compose con el nivel de payload pedido.
     * Sin la variable, catalog-service e inventory-service no arrancan.
     */
    static String comandoDeDespliegue() {
        return "SCATTERGATHER_PAYLOAD=" + nivelPedido() + " docker compose -f " + rutaDelArchivo()
                + " up -d --build";
    }

    private static String nivelPedido() {
        return System.getProperty(DeployedPayload.PROPIEDAD, "<pequeno|mediano|grande>");
    }

    /** Registro completo de un servicio del despliegue, sin el prefijo de Compose. */
    static String registroDe(String servicio) {
        return salidaDe(List.of("docker", "compose", "-f", ARCHIVO, "logs", "--no-color",
                "--no-log-prefix", servicio));
    }

    /**
     * Comprueba que el contenedor que publica el puerto del orquestador pertenece al
     * despliegue del archivo de Compose con el que se invocó la suite.
     *
     * <p>Sin esta comprobación, la suite podría verificar la versión equivocada sin
     * advertirlo: con el despliegue REST en marcha y la suite invocada con el archivo de gRPC,
     * las pruebas que solo consultan al orquestador pasarían contra REST. Los dos despliegues
     * publican el mismo puerto, de modo que la respuesta del orquestador no basta para saber
     * cuál contesta.
     *
     * <p>Se identifica el despliegue por las etiquetas que Compose pone a cada contenedor: el
     * nombre de proyecto y el nombre de servicio.
     */
    static void exigirQueElOrquestadorSeaDelDespliegue(int puerto) {
        String proyecto = proyectoDelArchivo();
        String esperado = proyecto + "/orchestrator-service";
        String encontrado = salidaDe(List.of("docker", "ps", "--filter", "publish=" + puerto,
                "--format",
                "{{.Label \"com.docker.compose.project\"}}/{{.Label \"com.docker.compose.service\"}}"))
                .strip();
        if (!encontrado.equals(esperado)) {
            fail("""
                    El orquestador que responde en el puerto %d no pertenece al despliegue con el
                    que se invocó la suite.
                      Encontrado: %s
                      Esperado:   %s, del archivo %s

                    Baja el despliegue en marcha y levanta el de ese archivo:
                      %s
                      %s
                    """.formatted(puerto,
                    encontrado.isEmpty() ? "ningún contenedor de Compose publica ese puerto" : encontrado,
                    esperado, rutaDelArchivo(),
                    encontrado.isEmpty() ? "(libera el puerto)"
                            : "docker compose -p " + encontrado.substring(0, encontrado.indexOf('/')) + " down",
                    comandoDeDespliegue()));
        }
    }

    /** Nombre de proyecto que declara el archivo de Compose, en su clave {@code name}. */
    private static String proyectoDelArchivo() {
        String configuracion = salidaDe(
                List.of("docker", "compose", "-f", ARCHIVO, "config", "--format", "json"));
        return DeployedSystem.json().readTree(configuracion).get("name").asString();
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
        salidaDe(comando);
    }

    /** Ejecuta el comando y devuelve su salida estándar; falla si el comando falla. */
    private static String salidaDe(List<String> comando) {
        try {
            Process proceso = new ProcessBuilder(comando).start();
            String salida = new String(proceso.getInputStream().readAllBytes());
            String errores = new String(proceso.getErrorStream().readAllBytes());
            if (!proceso.waitFor(60, TimeUnit.SECONDS)) {
                proceso.destroyForcibly();
                fail("Se agotó el tiempo ejecutando: " + String.join(" ", comando));
            }
            if (proceso.exitValue() != 0) {
                fail("Falló " + String.join(" ", comando) + System.lineSeparator() + salida + errores);
            }
            return salida;
        } catch (IOException e) {
            fail("No se pudo invocar docker. ¿Está en el PATH? " + e.getMessage());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            fail("Interrumpido ejecutando: " + String.join(" ", comando));
        }
        throw new IllegalStateException("inalcanzable: fail() siempre lanza");
    }
}
