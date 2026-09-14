package pe.edu.pucp.scattergather.e2e;

/**
 * Definición del conjunto de respuestas de referencia.
 *
 * <p>Neutral respecto al protocolo: la versión gRPC se valida contra exactamente el mismo
 * archivo y los mismos identificadores, sin tocar esta clase.
 */
final class ReferenceSet {

    /** Ruta del archivo dentro del classpath de pruebas. */
    static final String RECURSO = "/reference/product-summary-reference.json";

    /**
     * Los diez identificadores del conjunto de referencia.
     *
     * <p><b>Por qué estos diez.</b> Tres criterios se cruzan en la selección.
     *
     * <p><i>Órdenes de magnitud.</i> Cubren de uno a diecinueve dígitos: 1, 1, 2, 3, 4, 5,
     * 7, 9, 12 y 19. El identificador es un {@code Long} y aparece literalmente en la
     * respuesta, de modo que su número de dígitos es lo único que hace variar el tamaño del
     * resumen. Recorrer el rango completo deja constancia de ese efecto en el conjunto de
     * referencia, en lugar de medirlo solo con identificadores pequeños.
     *
     * <p><i>Cobertura de las ramas de generación.</i> Los generadores derivan sus valores
     * por módulo del identificador: el descuento tiene tres valores posibles, la categoría
     * veinte y el almacén diez. Los diez identificadores están elegidos para que los restos
     * módulo 3 incluyan 0, 1 y 2, de modo que los <b>tres descuentos</b> aparezcan en el
     * conjunto. Sin esa condición, un cambio en uno de los tres pasaría inadvertido al
     * comparar la versión gRPC contra este archivo.
     *
     * <p><i>El caso límite de truncamiento.</i> Con {@code Long.MAX_VALUE}, la cabecera del
     * campo {@code description} supera por sí sola la longitud fija de 32 caracteres, lo que
     * ejercita la rama de truncamiento de {@code PayloadSizePolicy}. Es la única de las diez
     * que la recorre.
     *
     * <p><b>Salvedad sobre el generador de carga.</b> Los identificadores de más de quince
     * dígitos no son representables de forma exacta como número en JavaScript, de modo que
     * este conjunto sirve para la verificación funcional desde JUnit pero no para construir
     * escenarios de k6 sin tratarlos como texto.
     */
    static final long[] IDENTIFICADORES = {
            1L,                    // 1 dígito,  resto 1 -> descuento 0,25
            8L,                    // 1 dígito,  resto 2 -> descuento 0,50
            42L,                   // 2 dígitos, resto 0 -> descuento 0,00
            999L,                  // 3 dígitos, resto 0
            1_001L,                // 4 dígitos, resto 2
            65_536L,               // 5 dígitos, resto 1
            1_000_000L,            // 7 dígitos, resto 1
            123_456_789L,          // 9 dígitos, resto 0
            123_456_789_012L,      // 12 dígitos, resto 0
            Long.MAX_VALUE         // 19 dígitos, resto 1, ejercita el truncamiento
    };

    private ReferenceSet() {
    }
}
