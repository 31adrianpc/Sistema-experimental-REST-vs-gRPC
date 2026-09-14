package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.IDENTIFICADORES;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.assertAsciiImprimible;

import java.util.stream.LongStream;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;

class CatalogInfoGeneratorTest {

    @ParameterizedTest(name = "productId = {0}")
    @ValueSource(longs = {0L, 1L, 42L, 999L, 1_000_000L, Long.MAX_VALUE, -42L, Long.MIN_VALUE})
    @DisplayName("Invocaciones sucesivas con el mismo productId producen el mismo DTO, campo por campo")
    void esDeterminista(long productId) {
        CatalogInfoDTO primera = CatalogInfoGenerator.generate(productId);
        CatalogInfoDTO segunda = CatalogInfoGenerator.generate(productId);
        CatalogInfoDTO tercera = CatalogInfoGenerator.generate(productId);

        assertAll(
                () -> assertEquals(primera.productId(), segunda.productId()),
                () -> assertEquals(primera.name(), segunda.name()),
                () -> assertEquals(primera.description(), segunda.description()),
                () -> assertEquals(primera.category(), segunda.category()),
                () -> assertEquals(primera, tercera));
    }

    @Test
    @DisplayName("El productId solicitado se devuelve sin alterar")
    void devuelveElProductIdSolicitado() {
        for (long productId : IDENTIFICADORES) {
            assertEquals(productId, CatalogInfoGenerator.generate(productId).productId());
        }
    }

    @Test
    @DisplayName("La longitud de cada campo de texto no depende del productId")
    void laLongitudNoDependeDelProductId() {
        CatalogInfoDTO referencia = CatalogInfoGenerator.generate(IDENTIFICADORES[0]);

        for (long productId : IDENTIFICADORES) {
            CatalogInfoDTO dto = CatalogInfoGenerator.generate(productId);
            assertAll(
                    () -> assertEquals(referencia.name().length(), dto.name().length(),
                            "name cambia de longitud con productId = " + productId),
                    () -> assertEquals(referencia.description().length(), dto.description().length(),
                            "description cambia de longitud con productId = " + productId),
                    () -> assertEquals(referencia.category().length(), dto.category().length(),
                            "category cambia de longitud con productId = " + productId));
        }
    }

    @Test
    @DisplayName("La longitud de texto declarada hoy es de 32 caracteres")
    void respetaLaLongitudDeclarada() {
        // Prueba deliberadamente frágil. TEXT_LENGTH es un parámetro del experimento, no un
        // detalle de implementación: está registrado en la entrada 11 de
        // docs/decisiones-pendientes.md. Que esta prueba falle al cambiarlo es el
        // comportamiento buscado, porque obliga a que el cambio sea deliberado y visible.
        CatalogInfoDTO dto = CatalogInfoGenerator.generate(42L);

        assertAll(
                () -> assertEquals(32, dto.name().length()),
                () -> assertEquals(32, dto.description().length()));
    }

    @Test
    @DisplayName("Todos los campos de texto son ASCII imprimible")
    void generaSoloAscii() {
        for (long productId : IDENTIFICADORES) {
            CatalogInfoDTO dto = CatalogInfoGenerator.generate(productId);
            assertAsciiImprimible("name", dto.name());
            assertAsciiImprimible("description", dto.description());
            assertAsciiImprimible("category", dto.category());
        }
    }

    @Test
    @DisplayName("El catálogo de categorías se recorre por completo y sin repetir longitud")
    void recorreTodasLasCategorias() {
        long distintas = LongStream.range(0, 100)
                .mapToObj(CatalogInfoGenerator::generate)
                .map(CatalogInfoDTO::category)
                .distinct()
                .count();

        assertEquals(20, distintas);
    }
}
