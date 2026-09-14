package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.IDENTIFICADORES;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.assertAsciiImprimible;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;

class InventoryInfoGeneratorTest {

    @ParameterizedTest(name = "productId = {0}")
    @ValueSource(longs = {0L, 1L, 42L, 999L, 1_000_000L, Long.MAX_VALUE, -42L, Long.MIN_VALUE})
    @DisplayName("Invocaciones sucesivas con el mismo productId producen el mismo DTO, campo por campo")
    void esDeterminista(long productId) {
        InventoryInfoDTO primera = InventoryInfoGenerator.generate(productId);
        InventoryInfoDTO segunda = InventoryInfoGenerator.generate(productId);
        InventoryInfoDTO tercera = InventoryInfoGenerator.generate(productId);

        assertAll(
                () -> assertEquals(primera.productId(), segunda.productId()),
                () -> assertEquals(primera.availableQuantity(), segunda.availableQuantity()),
                () -> assertEquals(primera.warehouse(), segunda.warehouse()),
                () -> assertEquals(primera, tercera));
    }

    @Test
    @DisplayName("El productId solicitado se devuelve sin alterar")
    void devuelveElProductIdSolicitado() {
        for (long productId : IDENTIFICADORES) {
            assertEquals(productId, InventoryInfoGenerator.generate(productId).productId());
        }
    }

    @Test
    @DisplayName("availableQuantity siempre tiene tres dígitos")
    void laCantidadSiempreTieneTresDigitos() {
        // El rango arranca en 100 para que el campo numérico no cambie de ancho con el
        // productId. Un ancho variable haría que el tamaño de la respuesta dependiera del
        // identificador, que es lo que el resto de la generación evita.
        for (long productId : IDENTIFICADORES) {
            int cantidad = InventoryInfoGenerator.generate(productId).availableQuantity();
            assertAll(
                    () -> assertTrue(cantidad >= 100 && cantidad <= 999,
                            "cantidad fuera de [100, 999] con productId = " + productId + ": " + cantidad),
                    () -> assertEquals(3, Integer.toString(cantidad).length()));
        }
    }

    @Test
    @DisplayName("La longitud de warehouse no depende del productId")
    void laLongitudNoDependeDelProductId() {
        int referencia = InventoryInfoGenerator.generate(IDENTIFICADORES[0]).warehouse().length();

        for (long productId : IDENTIFICADORES) {
            assertEquals(referencia, InventoryInfoGenerator.generate(productId).warehouse().length(),
                    "warehouse cambia de longitud con productId = " + productId);
        }
    }

    @Test
    @DisplayName("warehouse es ASCII imprimible")
    void generaSoloAscii() {
        for (long productId : IDENTIFICADORES) {
            assertAsciiImprimible("warehouse", InventoryInfoGenerator.generate(productId).warehouse());
        }
    }
}
