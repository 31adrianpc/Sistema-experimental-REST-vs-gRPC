package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.IDENTIFICADORES;

import java.math.BigDecimal;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.LongStream;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;

class PricingInfoGeneratorTest {

    @ParameterizedTest(name = "productId = {0}")
    @ValueSource(longs = {0L, 1L, 42L, 999L, 1_000_000L, Long.MAX_VALUE, -42L, Long.MIN_VALUE})
    @DisplayName("Invocaciones sucesivas con el mismo productId producen el mismo DTO, campo por campo")
    void esDeterminista(long productId) {
        PricingInfoDTO primera = PricingInfoGenerator.generate(productId);
        PricingInfoDTO segunda = PricingInfoGenerator.generate(productId);
        PricingInfoDTO tercera = PricingInfoGenerator.generate(productId);

        assertAll(
                () -> assertEquals(primera.productId(), segunda.productId()),
                () -> assertEquals(primera.basePrice(), segunda.basePrice()),
                () -> assertEquals(primera.discount(), segunda.discount()),
                () -> assertEquals(primera.finalPrice(), segunda.finalPrice()),
                () -> assertEquals(primera, tercera));
    }

    @Test
    @DisplayName("finalPrice = basePrice × (1 − discount), con igualdad exacta")
    void aplicaLaFormulaDelAnexoD() {
        // Comparación exacta, sin tolerancia. Es posible porque los descuentos son
        // fracciones binarias exactas y el precio base es entero; ver la prueba siguiente.
        for (long productId : IDENTIFICADORES) {
            PricingInfoDTO dto = PricingInfoGenerator.generate(productId);
            double esperado = dto.basePrice() * (1 - dto.discount());

            assertEquals(esperado, dto.finalPrice(),
                    "finalPrice no sigue la fórmula con productId = " + productId);
        }
    }

    @Test
    @DisplayName("finalPrice no arrastra residuo de coma flotante")
    void elPrecioFinalEsExacto() {
        // Verifica la decisión de restringir discount a fracciones binarias exactas, que la
        // entrada 11 de docs/decisiones-pendientes.md registra como parámetro experimental.
        // Con descuentos como 0,10 el producto daría valores del tipo 123.30000000000001,
        // que en JSON ocuparían diecisiete dígitos de longitud variable según el productId
        // mientras que en Protobuf un double ocupa ocho bytes fijos.
        for (long productId : IDENTIFICADORES) {
            PricingInfoDTO dto = PricingInfoGenerator.generate(productId);
            BigDecimal valorBinarioExacto = new BigDecimal(dto.finalPrice()).stripTrailingZeros();

            assertTrue(valorBinarioExacto.scale() <= 2,
                    "finalPrice arrastra residuo binario con productId = " + productId
                            + ": " + valorBinarioExacto);
        }
    }

    @Test
    @DisplayName("discount solo toma los tres valores definidos, y los tres se usan")
    void usaLosTresDescuentosDefinidos() {
        Set<Double> observados = LongStream.range(0, 100)
                .mapToObj(PricingInfoGenerator::generate)
                .map(PricingInfoDTO::discount)
                .collect(Collectors.toSet());

        assertEquals(Set.of(0.00, 0.25, 0.50), observados);
    }

    @Test
    @DisplayName("basePrice se mantiene dentro del rango declarado")
    void elPrecioBaseEstaEnRango() {
        for (long productId : IDENTIFICADORES) {
            double basePrice = PricingInfoGenerator.generate(productId).basePrice();
            assertTrue(basePrice >= 10.0 && basePrice <= 999.0,
                    "basePrice fuera de [10, 999] con productId = " + productId + ": " + basePrice);
        }
    }

    @Test
    @DisplayName("El productId solicitado se devuelve sin alterar")
    void devuelveElProductIdSolicitado() {
        for (long productId : IDENTIFICADORES) {
            assertEquals(productId, PricingInfoGenerator.generate(productId).productId());
        }
    }
}
