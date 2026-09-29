package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

import java.io.IOException;
import java.net.ConnectException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Acceso al sistema <b>ya desplegado</b>.
 *
 * <p>Estas pruebas no levantan nada. Asumen que los contenedores están en marcha y fallan
 * con un mensaje accionable si no lo están. No se usa Testcontainers ni ninguna librería
 * que gestione el ciclo de vida de los contenedores: el sistema que se verifica debe ser
 * exactamente el que después se somete a carga, levantado de la misma forma.
 *
 * <p>Toda esta clase es neutral respecto al protocolo. La interfaz externa del sistema es
 * HTTP/REST en las dos versiones, conforme a la sección D.3.4 del Anexo D, de modo que la
 * versión gRPC se verifica con este mismo código apuntando a su propio despliegue.
 */
final class DeployedSystem {

    /**
     * URL base del orquestador. Es la misma en las dos versiones, que publican el orquestador
     * en el mismo puerto; -De2e.baseUrl solo hace falta si se publicara en otro.
     */
    static final String BASE_URL = System.getProperty("e2e.baseUrl", "http://localhost:8080");

    static final String RUTA_RESUMEN = "/api/products/summary";

    /**
     * Timeout del cliente de pruebas. Debe superar con holgura el timeout de 10 s que el
     * orquestador aplica hacia los workers: si fuera menor, el caso de timeout mediría el
     * corte del cliente de pruebas en lugar del del sistema.
     */
    private static final Duration TIMEOUT_CLIENTE = Duration.ofSeconds(40);

    private static final HttpClient CLIENTE = HttpClient.newBuilder()
            .version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(Duration.ofSeconds(5))
            .build();

    private static final ObjectMapper JSON = JsonMapper.builder().build();

    private DeployedSystem() {
    }

    static ObjectMapper json() {
        return JSON;
    }

    /**
     * Comprueba que el sistema responde antes de ejecutar ninguna prueba.
     *
     * <p>Falla con instrucciones concretas en lugar de dejar que cada prueba se rompa por su
     * cuenta con una excepción de conexión.
     */
    static void exigirSistemaLevantado() {
        try {
            HttpResponse<String> r = enviar(1L);
            if (r.statusCode() != 200) {
                fail("""
                        El sistema responde en %s pero devuelve %d en lugar de 200.
                        Revisa que los cuatro servicios estén arriba:
                          docker compose -f %s ps
                        """.formatted(BASE_URL, r.statusCode(), DockerCompose.rutaDelArchivo()));
            }
        } catch (RuntimeException e) {
            if (tieneCausa(e, ConnectException.class)) {
                fail("""
                        No hay nada escuchando en %s.

                        Estas pruebas NO levantan el sistema: lo dan por desplegado. Arráncalo con
                          docker compose -f %s up -d --build
                        y vuelve a ejecutar
                          %s
                        """.formatted(BASE_URL, DockerCompose.rutaDelArchivo(),
                        DockerCompose.comandoDeLaSuite()));
            }
            throw e;
        }
    }

    /**
     * Espera a que el sistema vuelva a responder 200, tras restaurar un servicio detenido.
     *
     * <p>No forma parte de ninguna aserción: es limpieza entre casos. Un arranque de Spring
     * Boot en contenedor tarda unos segundos, y encadenar el siguiente caso antes de tiempo
     * produciría un fallo que no corresponde a un defecto del sistema.
     */
    static void esperarDisponible(Duration limite) {
        long fin = System.nanoTime() + limite.toNanos();
        RuntimeException ultimoFallo = null;
        while (System.nanoTime() < fin) {
            try {
                if (enviar(1L).statusCode() == 200) {
                    return;
                }
            } catch (RuntimeException e) {
                ultimoFallo = e;
            }
            try {
                Thread.sleep(500);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException("Interrumpido esperando al sistema", e);
            }
        }
        fail("El sistema no volvió a responder 200 en " + limite
                + (ultimoFallo != null ? ". Último fallo: " + ultimoFallo.getMessage() : ""));
    }

    /** Emite la solicitud de resumen y verifica el código de estado esperado. */
    static HttpResponse<String> exigirEstado(long productId, int estadoEsperado) {
        HttpResponse<String> respuesta = enviar(productId);
        RequestLedger.verificada(respuesta.statusCode() == estadoEsperado);
        assertEquals(estadoEsperado, respuesta.statusCode(),
                () -> "Cuerpo de la respuesta: " + respuesta.body());
        return respuesta;
    }

    /** Emite la solicitud de resumen y devuelve el resumen ya deserializado. */
    static ProductSummaryDTO resumenDe(long productId) {
        return JSON.readValue(exigirEstado(productId, 200).body(), ProductSummaryDTO.class);
    }

    /** Emite la solicitud sin comparar el estado. Se usa en las mediciones de tiempo. */
    static HttpResponse<String> enviar(long productId) {
        HttpRequest peticion = HttpRequest.newBuilder()
                .uri(URI.create(BASE_URL + RUTA_RESUMEN))
                .timeout(TIMEOUT_CLIENTE)
                .header("Content-Type", "application/json")
                .header("Accept", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString("{\"productId\": " + productId + "}"))
                .build();
        return ejecutar(peticion);
    }

    /** Llamada directa a un worker, usada solo para medir la latencia de cada rama. */
    static HttpResponse<String> llamarWorker(String servicio, int puerto, long productId) {
        HttpRequest peticion = HttpRequest.newBuilder()
                .uri(URI.create("http://localhost:" + puerto + "/api/" + servicio + "/info"))
                .timeout(TIMEOUT_CLIENTE)
                .header("Content-Type", "application/json")
                .header("Accept", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString("{\"productId\": " + productId + "}"))
                .build();
        return ejecutar(peticion);
    }

    private static HttpResponse<String> ejecutar(HttpRequest peticion) {
        try {
            RequestLedger.contar();
            return CLIENTE.send(peticion, HttpResponse.BodyHandlers.ofString());
        } catch (IOException e) {
            throw new IllegalStateException("Fallo de E/S contra " + peticion.uri(), e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("Interrumpido esperando " + peticion.uri(), e);
        }
    }

    private static boolean tieneCausa(Throwable t, Class<? extends Throwable> tipo) {
        for (Throwable c = t; c != null; c = c.getCause()) {
            if (tipo.isInstance(c)) {
                return true;
            }
        }
        return false;
    }
}
