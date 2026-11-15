package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.IDENTIFICADORES;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.LONGITUD_WAREHOUSE;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.assertAsciiImprimible;

import java.util.stream.LongStream;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.FieldSource;
import org.junit.jupiter.params.provider.ValueSource;

import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;

class InventoryInfoGeneratorTest {

    private static InventoryInfoGenerator generador(int delta) {
        return new InventoryInfoGenerator(new PayloadSizePolicy(delta));
    }

    @ParameterizedTest(name = "productId = {0}")
    @ValueSource(longs = {0L, 1L, 42L, 999L, 1_000_000L, Long.MAX_VALUE, -42L, Long.MIN_VALUE})
    @DisplayName("Invocaciones sucesivas con el mismo productId producen el mismo DTO, campo por campo")
    void esDeterminista(long productId) {
        InventoryInfoGenerator generador = generador(10_000);
        InventoryInfoDTO primera = generador.generate(productId);
        InventoryInfoDTO segunda = generador.generate(productId);
        InventoryInfoDTO tercera = generador(10_000).generate(productId);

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
            assertEquals(productId, generador(0).generate(productId).productId());
        }
    }

    @Test
    @DisplayName("availableQuantity siempre tiene tres dígitos")
    void laCantidadSiempreTieneTresDigitos() {
        // El rango arranca en 100 para que el campo numérico no cambie de ancho con el
        // productId. Un ancho variable haría que el tamaño de la respuesta dependiera del
        // identificador, que es lo que el resto de la generación evita.
        for (long productId : IDENTIFICADORES) {
            int cantidad = generador(0).generate(productId).availableQuantity();
            assertAll(
                    () -> assertTrue(cantidad >= 100 && cantidad <= 999,
                            "cantidad fuera de [100, 999] con productId = " + productId + ": " + cantidad),
                    () -> assertEquals(3, Integer.toString(cantidad).length()));
        }
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("Con cada Δ, warehouse mide lo mismo para todos los productId y los diez almacenes")
    void laLongitudNoDependeDelProductIdNiDelAlmacen(int delta) {
        InventoryInfoGenerator generador = generador(delta);

        // De 0 a 99 se recorren los diez almacenes; IDENTIFICADORES añade los extremos.
        LongStream.concat(LongStream.range(0, 100), LongStream.of(IDENTIFICADORES)).forEach(productId ->
                assertEquals(LONGITUD_WAREHOUSE + delta, generador.generate(productId).warehouse().length(),
                        "warehouse cambia de longitud con productId = " + productId));
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("El relleno se añade al final de warehouse sin truncarlo, y availableQuantity no cambia")
    void elRellenoSeAnadeAlFinalSinTruncar(int delta) {
        InventoryInfoGenerator base = generador(0);
        InventoryInfoGenerator crecido = generador(delta);

        for (long productId = 0; productId < 100; productId++) {
            InventoryInfoDTO esperado = base.generate(productId);
            InventoryInfoDTO dto = crecido.generate(productId);
            long id = productId;
            assertAll(
                    () -> assertTrue(dto.warehouse().startsWith(esperado.warehouse()),
                            "warehouse no empieza por su valor de partida con productId = " + id),
                    () -> assertEquals(esperado.availableQuantity(), dto.availableQuantity()),
                    () -> assertEquals(esperado.productId(), dto.productId()));
        }
    }

    @Test
    @DisplayName("Con Δ > 0, el relleno de warehouse se concatena en cada solicitud, como el de description")
    void elRellenoSeConcatenaEnCadaSolicitud() {
        // Las dos ramas que crecen hacen el mismo trabajo por solicitud: si el catálogo de
        // almacenes guardara los valores ya rellenos, inventory devolvería siempre la misma
        // instancia y no copiaría nada, mientras catalog concatena en cada solicitud.
        InventoryInfoGenerator generador = generador(10_000);
        String primera = generador.generate(42L).warehouse();
        String segunda = generador.generate(42L).warehouse();
        assertAll(
                () -> assertEquals(primera, segunda),
                () -> assertNotSame(primera, segunda));
    }

    @Test
    @DisplayName("Los diez almacenes siguen siendo distintos con relleno")
    void recorreTodosLosAlmacenes() {
        InventoryInfoGenerator generador = generador(10_000);
        long distintos = LongStream.range(0, 100)
                .mapToObj(generador::generate)
                .map(InventoryInfoDTO::warehouse)
                .distinct()
                .count();

        assertEquals(10, distintos);
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("warehouse es ASCII imprimible")
    void generaSoloAscii(int delta) {
        InventoryInfoGenerator generador = generador(delta);
        for (long productId : IDENTIFICADORES) {
            assertAsciiImprimible("warehouse", generador.generate(productId).warehouse());
        }
    }
}
