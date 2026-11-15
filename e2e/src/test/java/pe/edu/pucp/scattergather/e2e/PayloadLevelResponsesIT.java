package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeFalse;

import java.util.Arrays;
import java.util.Map;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;
import pe.edu.pucp.scattergather.domain.generator.CatalogInfoGenerator;
import pe.edu.pucp.scattergather.domain.generator.InventoryInfoGenerator;
import pe.edu.pucp.scattergather.domain.generator.PayloadSizePolicy;
import pe.edu.pucp.scattergather.domain.generator.PricingInfoGenerator;
import pe.edu.pucp.scattergather.domain.orchestration.ProductSummaryAssembler;

/**
 * Las respuestas del sistema desplegado con el nivel de payload mediano o grande (tarea 5.2.2).
 *
 * <p>Con el nivel pequeno la verificación es {@link ReferenceResponsesIT}, y esta prueba se omite.
 * Con los otros dos, para los diez identificadores del conjunto de referencia:
 *
 * <ol>
 *   <li><b>Frente al conjunto de referencia del nivel pequeno.</b> Todos los campos coinciden con
 *       él salvo {@code description} y {@code warehouse}, que empiezan por su valor de referencia
 *       y le añaden exactamente Δ caracteres ASCII imprimibles, el mismo relleno en los dos. No
 *       depende del código de generación: ancla los dos niveles a la salida de R2.</li>
 *   <li><b>Frente a los generadores de {@code domain}.</b> La respuesta es igual, campo por campo,
 *       a la que producen los generadores con el Δ del nivel, ensamblada como lo hace el
 *       orquestador.</li>
 * </ol>
 *
 * <p>Si las dos versiones pasan la segunda comprobación, sus respuestas son iguales entre sí
 * campo por campo, sin versionar un conjunto de referencia de varios megabytes. Lo que esta
 * prueba no cubre son los defectos del propio generador; los cubren las pruebas unitarias de
 * {@code domain}.
 *
 * <p>Vale sin modificación para las dos versiones, como {@link ReferenceResponsesIT}.
 */
class PayloadLevelResponsesIT {

    private static Map<Long, ProductSummaryDTO> referencia;
    private static PayloadSizePolicy politica;

    @BeforeAll
    static void prepararse() {
        DeployedSystem.exigirSistemaLevantado();
        assumeFalse(DeployedPayload.esPequeno(),
                "con el nivel pequeno la verificación es ReferenceResponsesIT");
        politica = DeployedPayload.politica();
        referencia = ReferenceResponsesIT.cargar();
    }

    @Test
    @DisplayName("Las diez respuestas añaden Δ caracteres a description y warehouse, y nada más")
    void crecenSoloDescriptionYWarehouse() {
        int delta = politica.delta();
        assertAll(Arrays.stream(ReferenceSet.IDENTIFICADORES)
                .mapToObj(productId -> () -> {
                    ProductSummaryDTO base = referencia.get(productId);
                    assertNotNull(base, () -> "Falta el productId " + productId + " en la referencia");
                    ProductSummaryDTO obtenido = DeployedSystem.resumenDe(productId);

                    String rellenoDescription = relleno("description", base.description(),
                            obtenido.description(), delta, productId);
                    String rellenoWarehouse = relleno("warehouse", base.warehouse(),
                            obtenido.warehouse(), delta, productId);

                    assertAll(
                            () -> assertEquals(rellenoDescription, rellenoWarehouse,
                                    "description y warehouse no llevan el mismo relleno, productId "
                                            + productId),
                            () -> assertEquals(base, new ProductSummaryDTO(
                                    obtenido.productId(), obtenido.name(), base.description(),
                                    obtenido.category(), obtenido.availableQuantity(),
                                    base.warehouse(), obtenido.basePrice(), obtenido.discount(),
                                    obtenido.finalPrice()),
                                    "cambió un campo que no debía crecer, productId " + productId));
                }));
    }

    @Test
    @DisplayName("Las diez respuestas son las que producen los generadores de domain con el Δ del nivel")
    void coincidenConLosGeneradores() {
        CatalogInfoGenerator catalogo = new CatalogInfoGenerator(politica);
        InventoryInfoGenerator inventario = new InventoryInfoGenerator(politica);

        assertAll(Arrays.stream(ReferenceSet.IDENTIFICADORES)
                .mapToObj(productId -> () -> {
                    ProductSummaryDTO esperado = ProductSummaryAssembler.assemble(
                            new ProductRequestDTO(productId), catalogo.generate(productId),
                            inventario.generate(productId), PricingInfoGenerator.generate(productId));
                    assertEquals(esperado, DeployedSystem.resumenDe(productId),
                            () -> "El resumen del productId " + productId
                                    + " difiere del que producen los generadores con el nivel "
                                    + politica.level());
                }));
    }

    /** Comprueba que el valor obtenido es el de partida más Δ caracteres ASCII imprimibles, y los devuelve. */
    private static String relleno(String campo, String partida, String obtenido, int delta, long productId) {
        assertTrue(obtenido.startsWith(partida),
                () -> campo + " no empieza por su valor de referencia, productId " + productId);
        assertEquals(partida.length() + delta, obtenido.length(),
                () -> campo + " no mide su longitud de referencia más Δ = " + delta + ", productId "
                        + productId);
        String relleno = obtenido.substring(partida.length());
        assertTrue(relleno.chars().allMatch(c -> c >= 0x20 && c <= 0x7E),
                () -> "el relleno de " + campo + " no es ASCII imprimible, productId " + productId);
        return relleno;
    }
}
