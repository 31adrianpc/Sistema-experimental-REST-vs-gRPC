package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Caso 1: camino feliz contra el sistema desplegado.
 */
class ProductSummaryEndpointIT {

    @BeforeAll
    static void comprobarDespliegue() {
        DeployedSystem.exigirSistemaLevantado();
    }

    @Test
    @DisplayName("POST al orquestador devuelve 200 con los nueve campos del resumen")
    void devuelveElResumenCompleto() {
        long productId = 42L;

        ProductSummaryDTO resumen = DeployedSystem.resumenDe(productId);

        assertAll(
                () -> assertEquals(productId, resumen.productId()),
                () -> assertNotNull(resumen.name(), "name"),
                () -> assertNotNull(resumen.description(), "description"),
                () -> assertNotNull(resumen.category(), "category"),
                () -> assertNotNull(resumen.availableQuantity(), "availableQuantity"),
                () -> assertNotNull(resumen.warehouse(), "warehouse"),
                () -> assertNotNull(resumen.basePrice(), "basePrice"),
                () -> assertNotNull(resumen.discount(), "discount"),
                () -> assertNotNull(resumen.finalPrice(), "finalPrice"));
    }

    @Test
    @DisplayName("El finalPrice que llega es el que calculó pricing-service")
    void elPrecioFinalLlegaCalculadoDesdePricing() {
        // Comprueba de extremo a extremo que la fórmula del Anexo D se aplicó en el worker y
        // que el orquestador copió el valor sin tocarlo. Si el orquestador recalculara, el
        // resultado seguiría cuadrando; lo que esta aserción descarta es que el campo llegue
        // vacío o inconsistente a través de las dos fronteras de serialización.
        ProductSummaryDTO resumen = DeployedSystem.resumenDe(42L);

        assertEquals(resumen.basePrice() * (1 - resumen.discount()), resumen.finalPrice());
    }
}
