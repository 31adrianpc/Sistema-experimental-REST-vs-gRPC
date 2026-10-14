package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Medidas del punto de medición interno del fan-out (P2), expuestas en {@code GET /metrics}.
 *
 * <p>Comprueba que el orquestador expone exactamente las series esperadas y que cada desenlace
 * de una solicitud mueve el medidor que le corresponde, y solo ese. Es común a las dos
 * versiones: el endpoint y los medidores son el mismo código en ambas.
 *
 * <p>Las comprobaciones de valores son <b>diferencias</b> entre una lectura anterior y una
 * posterior, nunca valores absolutos: el despliegue acumula las solicitudes de las pruebas que
 * se ejecutaron antes. Por la misma razón, nada de esta clase puede correr en paralelo con
 * otra prueba que envíe solicitudes.
 *
 * <p>Las lecturas de {@code /metrics} no pasan por {@link RequestLedger}: no son solicitudes al
 * sistema medido, sino a su instrumentación.
 */
class MetricsEndpointIT {

    private static final String RUTA_METRICAS = "/metrics";

    /** Mismo límite de restauración que el resto de la suite. */
    private static final Duration LIMITE_RESTAURACION = Duration.ofSeconds(90);

    /** Solicitudes correctas que se envían para comprobar los recuentos. */
    private static final int SOLICITUDES = 10;

    private static final List<String> RAMAS = List.of("catalog", "inventory", "pricing");
    private static final List<String> CAUSAS = List.of("timeout", "error", "invalid_response");

    /** Worker que se congela y su rama. Distintos del de la prueba de detención. */
    private static final String WORKER_CONGELADO = "inventory-service";
    private static final String RAMA_CONGELADA = "inventory";

    /** Worker que se detiene y su rama. */
    private static final String WORKER_DETENIDO = "pricing-service";
    private static final String RAMA_DETENIDA = "pricing";

    private static final HttpClient CLIENTE = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(Duration.ofSeconds(5))
            .build();

    @BeforeAll
    static void comprobarDespliegue() {
        DeployedSystem.exigirSistemaLevantado();
    }

    @AfterEach
    void restaurarElDespliegue() {
        DockerCompose.descongelarSiHaceFalta(WORKER_CONGELADO);
        DockerCompose.arrancar(WORKER_DETENIDO);
        DeployedSystem.esperarDisponible(LIMITE_RESTAURACION);
    }

    @Test
    @DisplayName("/metrics expone exactamente las 24 series esperadas, ni una más")
    void exponeExactamenteLasSeriesEsperadas() {
        Set<String> expuestas = new TreeSet<>(leerMetricas().keySet());

        assertEquals(seriesEsperadas(), expuestas,
                () -> "Series expuestas (" + expuestas.size() + "): " + expuestas);
    }

    @Test
    @DisplayName("Tras N solicitudes correctas, los recuentos del fan-out y de cada rama suben N")
    void lasSolicitudesCorrectasSumanEnLosRecuentos() {
        Map<String, Double> antes = leerMetricas();

        for (int i = 1; i <= SOLICITUDES; i++) {
            DeployedSystem.exigirEstado(i, 200);
        }

        Map<String, Double> despues = leerMetricas();
        assertEquals(SOLICITUDES, diferencia(antes, despues, "scattergather_fanout_seconds_count"),
                "recuento del fan-out");
        for (String rama : RAMAS) {
            assertEquals(SOLICITUDES, diferencia(antes, despues, recuentoDeRama(rama)),
                    () -> "recuento de la rama " + rama);
        }
        for (String rama : RAMAS) {
            for (String causa : CAUSAS) {
                assertEquals(0, diferencia(antes, despues, fallos(rama, causa)),
                        () -> "fallos de " + rama + " por " + causa);
            }
        }
        assertEquals(0, diferencia(antes, despues, "scattergather_rejected_total"), "rechazos");
    }

    @Test
    @DisplayName("Con un worker congelado, sube en 1 el recuento de vencimientos de su rama")
    void unWorkerCongeladoCuentaUnVencimiento() {
        Map<String, Double> antes = leerMetricas();

        // docker pause congela los procesos del worker, no su pila de red: la llamada queda
        // sin respuesta hasta que vence el plazo, como en el caso 4 de DegradedSystemIT.
        DockerCompose.congelar(WORKER_CONGELADO);
        DeployedSystem.exigirEstado(42L, 502);

        Map<String, Double> despues = leerMetricas();
        for (String rama : RAMAS) {
            for (String causa : CAUSAS) {
                double esperado = rama.equals(RAMA_CONGELADA) && causa.equals("timeout") ? 1 : 0;
                assertEquals(esperado, diferencia(antes, despues, fallos(rama, causa)),
                        () -> "fallos de " + rama + " por " + causa);
            }
        }
        // Una solicitud fallida no aporta ningún tiempo.
        assertEquals(0, diferencia(antes, despues, "scattergather_fanout_seconds_count"),
                "recuento del fan-out");
    }

    @Test
    @DisplayName("Con un worker detenido, sube en 1 la suma de vencimientos y errores de su rama")
    void unWorkerDetenidoCuentaUnFalloDeSuRama() {
        Map<String, Double> antes = leerMetricas();

        DockerCompose.detener(WORKER_DETENIDO);
        DeployedSystem.exigirEstado(42L, 502);

        Map<String, Double> despues = leerMetricas();
        double vencimientos = diferencia(antes, despues, fallos(RAMA_DETENIDA, "timeout"));
        double errores = diferencia(antes, despues, fallos(RAMA_DETENIDA, "error"));

        // No se exige una causa concreta: medido sobre 1061a27, la versión REST espera el
        // plazo y la gRPC falla en unos 30 ms (entrada 30 de docs/decisiones-pendientes.md,
        // escenario C). La causa observada se imprime para el reporte.
        assertEquals(1, vencimientos + errores, "vencimientos más errores de " + RAMA_DETENIDA);
        for (String rama : RAMAS) {
            for (String causa : CAUSAS) {
                if (!rama.equals(RAMA_DETENIDA) || causa.equals("invalid_response")) {
                    assertEquals(0, diferencia(antes, despues, fallos(rama, causa)),
                            () -> "fallos de " + rama + " por " + causa);
                }
            }
        }
        assertEquals(0, diferencia(antes, despues, "scattergather_fanout_seconds_count"),
                "recuento del fan-out");

        System.out.println("Worker detenido: la rama " + RAMA_DETENIDA + " registró "
                + (vencimientos == 1 ? "un vencimiento (timeout)" : "un error (error)"));
    }

    /**
     * Las 24 series que el orquestador debe exponer: tres del fan-out, nueve de las ramas,
     * nueve de fallos, una de rechazos y dos del heap.
     */
    private static Set<String> seriesEsperadas() {
        Set<String> esperadas = new TreeSet<>();
        for (String sufijo : List.of("count", "sum", "max")) {
            esperadas.add("scattergather_fanout_seconds_" + sufijo);
            for (String rama : RAMAS) {
                esperadas.add("scattergather_branch_seconds_" + sufijo + "{branch=\"" + rama + "\"}");
            }
        }
        for (String rama : RAMAS) {
            for (String causa : CAUSAS) {
                esperadas.add(fallos(rama, causa));
            }
        }
        esperadas.add("scattergather_rejected_total");
        esperadas.add("scattergather_heap_used_bytes");
        esperadas.add("scattergather_heap_committed_bytes");
        return esperadas;
    }

    private static String recuentoDeRama(String rama) {
        return "scattergather_branch_seconds_count{branch=\"" + rama + "\"}";
    }

    private static String fallos(String rama, String causa) {
        return "scattergather_failures_total{branch=\"" + rama + "\",cause=\"" + causa + "\"}";
    }

    private static double diferencia(Map<String, Double> antes, Map<String, Double> despues, String serie) {
        if (!antes.containsKey(serie) || !despues.containsKey(serie)) {
            fail("La serie " + serie + " no está en las dos lecturas de " + RUTA_METRICAS);
        }
        return despues.get(serie) - antes.get(serie);
    }

    /**
     * Lee {@code /metrics} y devuelve cada serie con su valor. La clave de una serie es su
     * nombre seguido de sus etiquetas ordenadas por nombre, con la forma
     * {@code nombre{a="x",b="y"}}, de modo que no depende del orden en que el registro las
     * escriba. Las líneas de comentario ({@code # HELP}, {@code # TYPE}) no son series.
     */
    private static Map<String, Double> leerMetricas() {
        HttpResponse<String> respuesta = obtener();
        assertEquals(200, respuesta.statusCode(), () -> "GET " + RUTA_METRICAS + ": " + respuesta.body());

        Map<String, Double> series = new HashMap<>();
        for (String linea : respuesta.body().split("\n")) {
            if (linea.isBlank() || linea.startsWith("#")) {
                continue;
            }
            int finDeLaClave = linea.contains("}") ? linea.lastIndexOf('}') + 1 : linea.indexOf(' ');
            String clave = normalizar(linea.substring(0, finDeLaClave));
            String valor = linea.substring(finDeLaClave).strip().split(" ")[0];
            if (series.put(clave, Double.parseDouble(valor)) != null) {
                fail("Serie repetida en " + RUTA_METRICAS + ": " + clave);
            }
        }
        return series;
    }

    /** Reescribe {@code nombre{b="y",a="x"}} como {@code nombre{a="x",b="y"}}. */
    private static String normalizar(String serie) {
        int llave = serie.indexOf('{');
        if (llave < 0) {
            return serie;
        }
        Map<String, String> etiquetas = new TreeMap<>();
        String cuerpo = serie.substring(llave + 1, serie.length() - 1);
        for (String par : cuerpo.split(",")) {
            if (!par.isBlank()) {
                int igual = par.indexOf('=');
                etiquetas.put(par.substring(0, igual).strip(), par.substring(igual + 1).strip());
            }
        }
        StringBuilder normalizada = new StringBuilder(serie.substring(0, llave)).append('{');
        etiquetas.forEach((nombre, valor) -> {
            if (normalizada.charAt(normalizada.length() - 1) != '{') {
                normalizada.append(',');
            }
            normalizada.append(nombre).append('=').append(valor);
        });
        return normalizada.append('}').toString();
    }

    private static HttpResponse<String> obtener() {
        HttpRequest peticion = HttpRequest.newBuilder()
                .uri(URI.create(DeployedSystem.BASE_URL + RUTA_METRICAS))
                .timeout(Duration.ofSeconds(10))
                .GET()
                .build();
        try {
            return CLIENTE.send(peticion, HttpResponse.BodyHandlers.ofString());
        } catch (IOException e) {
            throw new IllegalStateException("Fallo de E/S contra " + peticion.uri(), e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrumpido esperando " + peticion.uri(), e);
        }
    }
}
