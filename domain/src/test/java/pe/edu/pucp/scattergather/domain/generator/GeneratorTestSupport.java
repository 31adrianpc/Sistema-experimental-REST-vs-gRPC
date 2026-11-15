package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/**
 * Utilidades compartidas por las pruebas de los tres generadores.
 *
 * <p>Existe para que las tres clases de prueba apliquen exactamente el mismo conjunto de
 * identificadores y el mismo criterio de ASCII. Si cada una usara los suyos, una asimetría
 * entre generadores podría pasar inadvertida.
 */
final class GeneratorTestSupport {

    private GeneratorTestSupport() {
    }

    /**
     * Identificadores de prueba. Incluye los extremos del rango de {@code long} y valores
     * negativos: el tamaño de la respuesta no debe depender de la magnitud ni del signo del
     * identificador, y {@code Math.floorMod} debe mantener el determinismo en negativos.
     */
    static final long[] IDENTIFICADORES = {
            0L, 1L, 2L, 7L, 8L, 42L, 999L, 1_000L, 1_000_000L, 123_456_789_012L,
            Long.MAX_VALUE, -1L, -42L, -999L, Long.MIN_VALUE
    };

    /**
     * Valores de Δ con los que se prueban los generadores: los tres niveles del experimento y
     * uno mínimo, menor que el texto de relleno, para ejercitar su corte.
     */
    static final int[] DELTAS = {0, 1, 10_000, 100_000};

    /** Longitudes de partida, con Δ = 0, de description y warehouse. */
    static final int LONGITUD_DESCRIPTION = 32;
    static final int LONGITUD_WAREHOUSE = 9;

    /**
     * Huella de la salida de los generadores de catálogo e inventario anterior a la tarea 5.2.2,
     * calculada sobre la revisión 8023451 con {@link #huellaDeLaSalida}: SHA-256 del
     * {@code toString()} de los dos DTO, en ASCII, para los identificadores de −1000 a 1000 y
     * los de {@link #EXTREMOS_DE_LA_HUELLA}. Con Δ = 0 la salida tiene que seguir dando esta
     * huella.
     */
    static final String HUELLA_ANTERIOR_A_5_2_2 =
            "3b5169fabc4ba3e22e5179925ea5bc5a0da916ee2b6b078b798b2490fb96509f";

    static final long[] EXTREMOS_DE_LA_HUELLA = {
            Long.MAX_VALUE, Long.MIN_VALUE, 123_456_789_012L, 65_536L, 1_000_000L, 123_456_789L
    };

    /** Huella de la salida de los dos generadores, en los términos de {@link #HUELLA_ANTERIOR_A_5_2_2}. */
    static String huellaDeLaSalida(CatalogInfoGenerator catalogo, InventoryInfoGenerator inventario) {
        StringBuilder salida = new StringBuilder();
        for (long productId = -1000; productId <= 1000; productId++) {
            anotar(salida, catalogo, inventario, productId);
        }
        for (long productId : EXTREMOS_DE_LA_HUELLA) {
            anotar(salida, catalogo, inventario, productId);
        }
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(salida.toString().getBytes(StandardCharsets.US_ASCII)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void anotar(StringBuilder salida, CatalogInfoGenerator catalogo,
            InventoryInfoGenerator inventario, long productId) {
        salida.append(catalogo.generate(productId)).append('\n')
                .append(inventario.generate(productId)).append('\n');
    }

    /**
     * Verifica que un texto contenga únicamente ASCII imprimible.
     *
     * <p>Fuera de ASCII un carácter ocupa más de un byte en UTF-8, con lo que la longitud en
     * caracteres dejaría de coincidir con el tamaño en bytes sobre el cable, que es lo que
     * el experimento mide. Se excluyen también los caracteres de control.
     */
    static void assertAsciiImprimible(String campo, String valor) {
        valor.codePoints().forEach(cp -> assertTrue(
                cp >= 0x20 && cp <= 0x7E,
                () -> "El campo " + campo + " contiene el punto de código 0x"
                        + Integer.toHexString(cp) + ", fuera de ASCII imprimible: " + valor));
    }
}
