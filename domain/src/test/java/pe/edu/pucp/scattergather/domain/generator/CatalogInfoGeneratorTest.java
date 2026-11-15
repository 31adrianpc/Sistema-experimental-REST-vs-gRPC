package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.IDENTIFICADORES;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.LONGITUD_DESCRIPTION;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.assertAsciiImprimible;

import java.util.stream.LongStream;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.FieldSource;
import org.junit.jupiter.params.provider.ValueSource;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;

class CatalogInfoGeneratorTest {

    private static CatalogInfoGenerator generador(int delta) {
        return new CatalogInfoGenerator(new PayloadSizePolicy(delta));
    }

    @ParameterizedTest(name = "productId = {0}")
    @ValueSource(longs = {0L, 1L, 42L, 999L, 1_000_000L, Long.MAX_VALUE, -42L, Long.MIN_VALUE})
    @DisplayName("Invocaciones sucesivas con el mismo productId producen el mismo DTO, campo por campo")
    void esDeterminista(long productId) {
        CatalogInfoGenerator generador = generador(10_000);
        CatalogInfoDTO primera = generador.generate(productId);
        CatalogInfoDTO segunda = generador.generate(productId);
        CatalogInfoDTO tercera = generador(10_000).generate(productId);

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
            assertEquals(productId, generador(0).generate(productId).productId());
        }
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("Con cada Δ, la longitud de cada campo de texto es la misma para todos los productId")
    void laLongitudNoDependeDelProductId(int delta) {
        CatalogInfoGenerator generador = generador(delta);

        for (long productId : IDENTIFICADORES) {
            CatalogInfoDTO dto = generador.generate(productId);
            assertAll(
                    () -> assertEquals(32, dto.name().length(),
                            "name cambia de longitud con productId = " + productId),
                    () -> assertEquals(LONGITUD_DESCRIPTION + delta, dto.description().length(),
                            "description cambia de longitud con productId = " + productId),
                    () -> assertEquals("Categoria-00".length(), dto.category().length(),
                            "category cambia de longitud con productId = " + productId));
        }
    }

    @Test
    @DisplayName("La longitud de texto de partida es de 32 caracteres")
    void respetaLaLongitudDeclarada() {
        // Prueba deliberadamente frágil. TEXT_LENGTH es un parámetro del experimento, no un
        // detalle de implementación: está registrado en la entrada 11 de
        // docs/decisiones-pendientes.md. Que esta prueba falle al cambiarlo es el
        // comportamiento buscado, porque obliga a que el cambio sea deliberado y visible.
        CatalogInfoDTO dto = generador(0).generate(42L);

        assertAll(
                () -> assertEquals(32, dto.name().length()),
                () -> assertEquals(32, dto.description().length()));
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("El relleno se añade al final de description sin truncarla, y name y category no cambian")
    void elRellenoSeAnadeAlFinalSinTruncar(int delta) {
        CatalogInfoGenerator base = generador(0);
        CatalogInfoGenerator crecido = generador(delta);

        for (long productId : IDENTIFICADORES) {
            CatalogInfoDTO esperado = base.generate(productId);
            CatalogInfoDTO dto = crecido.generate(productId);
            assertAll(
                    () -> assertTrue(dto.description().startsWith(esperado.description()),
                            "description no empieza por su valor de partida con productId = " + productId),
                    () -> assertEquals(esperado.name(), dto.name()),
                    () -> assertEquals(esperado.category(), dto.category()),
                    () -> assertEquals(esperado.productId(), dto.productId()));
        }
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("Todos los campos de texto son ASCII imprimible")
    void generaSoloAscii(int delta) {
        CatalogInfoGenerator generador = generador(delta);
        for (long productId : IDENTIFICADORES) {
            CatalogInfoDTO dto = generador.generate(productId);
            assertAsciiImprimible("name", dto.name());
            assertAsciiImprimible("description", dto.description());
            assertAsciiImprimible("category", dto.category());
        }
    }

    @Test
    @DisplayName("El catálogo de categorías se recorre por completo y sin repetir longitud")
    void recorreTodasLasCategorias() {
        CatalogInfoGenerator generador = generador(0);
        long distintas = LongStream.range(0, 100)
                .mapToObj(generador::generate)
                .map(CatalogInfoDTO::category)
                .distinct()
                .count();

        assertEquals(20, distintas);
    }
}
