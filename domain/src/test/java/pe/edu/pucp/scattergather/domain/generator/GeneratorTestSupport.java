package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertTrue;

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
