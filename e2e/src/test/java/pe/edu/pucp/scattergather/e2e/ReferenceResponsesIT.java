package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.io.InputStream;
import java.util.LinkedHashMap;
import java.util.Map;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import tools.jackson.databind.JsonNode;

import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Caso 7: el sistema desplegado responde exactamente lo que dice el conjunto de referencia.
 *
 * <p><b>Esta prueba vale sin modificación para la versión gRPC.</b> No conoce el protocolo
 * interno: golpea la interfaz externa, que es HTTP/REST en las dos versiones, y compara
 * contra el mismo archivo. En WP 2.4 basta con levantar el despliegue gRPC y ejecutarla con
 * {@code -De2e.compose=../deploy/docker-compose.grpc.yml}.
 *
 * <p>Que ambas versiones reproduzcan este archivo es la evidencia de equivalencia funcional
 * exigida antes de comparar su rendimiento: si difirieran en los datos, comparar sus tiempos
 * no significaría nada.
 *
 * <p>El archivo es el del nivel de payload pequeno, con el que las respuestas son las de R2, y la
 * prueba solo se ejecuta con ese nivel. Los niveles mediano y grande se verifican en
 * {@link PayloadLevelResponsesIT}, sobre este mismo archivo.
 */
class ReferenceResponsesIT {

    private static Map<Long, ProductSummaryDTO> referencia;

    @BeforeAll
    static void prepararse() {
        DeployedSystem.exigirSistemaLevantado();
        assumeTrue(DeployedPayload.esPequeno(),
                "el conjunto de referencia es el del nivel pequeno; los demás niveles los verifica "
                        + "PayloadLevelResponsesIT");
        referencia = cargar();
    }

    @Test
    @DisplayName("Las diez respuestas del sistema desplegado coinciden con el conjunto de referencia")
    void elSistemaReproduceElConjuntoDeReferencia() {
        assertEquals(ReferenceSet.IDENTIFICADORES.length, referencia.size(),
                "El archivo de referencia no contiene los diez identificadores esperados");

        assertAll(java.util.Arrays.stream(ReferenceSet.IDENTIFICADORES)
                .mapToObj(productId -> () -> {
                    ProductSummaryDTO esperado = referencia.get(productId);
                    assertNotNull(esperado, () -> "Falta el productId " + productId + " en la referencia");

                    ProductSummaryDTO obtenido = DeployedSystem.resumenDe(productId);

                    // La comparación es campo por campo, que es lo que significa equivalencia
                    // funcional, y no una comparación textual del JSON: dos versiones podrían
                    // serializar de forma cosméticamente distinta sin diferir en los datos.
                    assertEquals(esperado, obtenido,
                            () -> "El resumen del productId " + productId
                                    + " difiere del conjunto de referencia");
                }));
    }

    static Map<Long, ProductSummaryDTO> cargar() {
        try (InputStream entrada = ReferenceResponsesIT.class.getResourceAsStream(ReferenceSet.RECURSO)) {
            assertNotNull(entrada, () -> """
                    No se encontró el conjunto de referencia en el classpath (%s).
                    Se genera con el sistema REST desplegado:
                      mvn verify -Pe2e -De2e.regenerate=true
                    """.formatted(ReferenceSet.RECURSO));

            JsonNode raiz = DeployedSystem.json().readTree(entrada);
            Map<Long, ProductSummaryDTO> porId = new LinkedHashMap<>();
            for (JsonNode nodo : raiz.get("responses")) {
                ProductSummaryDTO dto =
                        DeployedSystem.json().treeToValue(nodo, ProductSummaryDTO.class);
                porId.put(dto.productId(), dto);
            }
            return porId;
        } catch (java.io.IOException e) {
            throw new IllegalStateException("No se pudo leer el conjunto de referencia", e);
        }
    }
}
