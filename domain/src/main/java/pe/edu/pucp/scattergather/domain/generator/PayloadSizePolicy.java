package pe.edu.pucp.scattergather.domain.generator;

/**
 * Punto único de extensión para el tamaño de las respuestas generadas.
 *
 * <p><b>Si hay que cambiar cuánto ocupa una respuesta, se cambia aquí y en ningún otro
 * sitio.</b> Los tres generadores obtienen de esta clase todos sus valores de texto, de
 * modo que ninguna longitud queda decidida fuera de este archivo y ninguna capa de
 * protocolo participa en la decisión. Es la condición que fija la entrada 3 de
 * {@code docs/decisiones-pendientes.md} («Mecanismo de variación del tamaño de payload»,
 * pendiente para la tarea 5.2.2).
 *
 * <p>Hoy la política es deliberadamente trivial: longitud fija y modesta, igual para todos
 * los campos de texto y para todos los {@code productId}. <b>No se implementa aquí ninguna
 * estrategia de variación de tamaño</b>, porque la decisión sobre cómo debe crecer el
 * payload está abierta y requiere justificación metodológica. Consultar esa entrada antes
 * de tocar esta clase.
 *
 * <p>Dos propiedades de la implementación actual conviene no perder al modificarla:
 *
 * <ul>
 *   <li><b>Longitud independiente del {@code productId}.</b> {@link #text} devuelve siempre
 *       exactamente {@link #TEXT_LENGTH} caracteres y {@link #codes} produce códigos de
 *       ancho constante. Así el tamaño de la respuesta es un valor fijo del experimento y
 *       no una variable que fluctúe con el identificador que toque en cada solicitud.</li>
 *   <li><b>Solo caracteres ASCII.</b> Fuera de ASCII, un carácter ocupa más de un byte en
 *       UTF-8, con lo que la longitud en caracteres dejaría de coincidir con el tamaño en
 *       bytes sobre el cable, que es lo que el experimento mide.</li>
 * </ul>
 */
public final class PayloadSizePolicy {

    private PayloadSizePolicy() {
    }

    /**
     * Longitud, en caracteres, de cada campo de texto libre generado.
     *
     * <p>Este es el parámetro de tamaño del sistema. Ver la nota de la clase.
     */
    private static final int TEXT_LENGTH = 32;

    /** Relleno con el que se completa un texto hasta {@link #TEXT_LENGTH}. Solo ASCII. */
    private static final String FILLER = " relleno determinista de prueba";

    /**
     * Construye un texto determinista de longitud exactamente {@link #TEXT_LENGTH}.
     *
     * <p>El texto empieza por la etiqueta y el identificador, para que la respuesta siga
     * siendo legible al inspeccionarla a mano, y se completa con relleno fijo. Si la
     * cabecera ya excede la longitud, se trunca: la longitud resultante no depende de la
     * magnitud del {@code productId}.
     *
     * @param label      etiqueta que encabeza el texto
     * @param productId  identificador del producto
     * @return texto de {@link #TEXT_LENGTH} caracteres
     */
    public static String text(String label, long productId) {
        StringBuilder text = new StringBuilder(TEXT_LENGTH);
        text.append(label).append(' ').append(productId);
        while (text.length() < TEXT_LENGTH) {
            text.append(FILLER, 0, Math.min(FILLER.length(), TEXT_LENGTH - text.length()));
        }
        text.setLength(TEXT_LENGTH);
        return text.toString();
    }

    /**
     * Construye un catálogo de códigos de ancho constante, del tipo {@code Prefijo-07}.
     *
     * <p>Se usa para los campos que denotan una clasificación y no un texto libre. El
     * índice se rellena con ceros hasta un ancho común, de manera que todos los códigos
     * del catálogo midan lo mismo y la elección de uno u otro no altere el tamaño de la
     * respuesta.
     *
     * <p>Se invoca una sola vez, al inicializar cada generador, nunca por solicitud.
     *
     * @param prefix prefijo común, incluido su separador
     * @param count  cantidad de códigos distintos
     * @return arreglo de {@code count} códigos de igual longitud
     */
    public static String[] codes(String prefix, int count) {
        int width = Integer.toString(count - 1).length();
        String[] codes = new String[count];
        for (int index = 0; index < count; index++) {
            StringBuilder code = new StringBuilder(prefix.length() + width);
            code.append(prefix);
            String digits = Integer.toString(index);
            for (int pad = digits.length(); pad < width; pad++) {
                code.append('0');
            }
            code.append(digits);
            codes[index] = code.toString();
        }
        return codes;
    }
}
