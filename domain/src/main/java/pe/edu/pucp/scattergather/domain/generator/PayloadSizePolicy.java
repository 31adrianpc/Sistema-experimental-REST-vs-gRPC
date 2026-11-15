package pe.edu.pucp.scattergather.domain.generator;

import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Punto único de cambio del tamaño de las respuestas generadas.
 *
 * <p><b>Si hay que cambiar cuánto ocupa una respuesta, se cambia aquí y en ningún otro
 * sitio.</b> Los generadores obtienen de esta clase todos sus valores de texto, de modo que
 * ninguna longitud queda decidida fuera de este archivo y ninguna capa de protocolo participa en
 * la decisión (CLAUDE.md, sección 6).
 *
 * <p><b>Mecanismo de variación del tamaño (tarea 5.2.2, entrada 3 de
 * {@code docs/decisiones-pendientes.md}).</b> Cada nivel de payload añade un mismo número Δ de
 * caracteres ASCII deterministas al final de dos campos: {@code description}, de
 * {@code CatalogInfoDTO}, y {@code warehouse}, de {@code InventoryInfoDTO}. El valor de partida no
 * se trunca. {@code name} y {@code category} no cambian, y la respuesta de pricing tampoco. La
 * tabla de niveles, {@link #DELTAS}, y el texto de relleno, {@link #FILLER}, viven solo aquí.
 *
 * <p>El relleno se añade con {@link #grow}, un método distinto de {@link #text}, para que
 * {@code name}, que se construye con {@link #text}, no crezca.
 *
 * <p>Tres propiedades conviene no perder al modificar esta clase:
 *
 * <ul>
 *   <li><b>Longitud independiente del {@code productId} y del almacén.</b> {@link #text}
 *       devuelve siempre exactamente {@link #TEXT_LENGTH} caracteres, {@link #codes} produce
 *       códigos de ancho constante y Δ es constante por nivel. El tamaño de la respuesta es así
 *       un valor fijo de cada nivel y no una variable que fluctúe con el identificador que toque
 *       en cada solicitud.</li>
 *   <li><b>Solo caracteres ASCII.</b> Fuera de ASCII, un carácter ocupa más de un byte en UTF-8,
 *       con lo que la longitud en caracteres dejaría de coincidir con el tamaño en bytes sobre el
 *       cable, que es lo que el experimento mide. El relleno usa además solo letras y espacios,
 *       que JSON no escapa.</li>
 *   <li><b>Con Δ = 0 las respuestas son idénticas, byte a byte, a las anteriores a la tarea
 *       5.2.2.</b> El nivel pequeno es el sistema verificado en R2.</li>
 * </ul>
 *
 * <p><b>El relleno se construye una sola vez, al crear la política, y no en cada
 * solicitud.</b> No es una caché en el sentido de CLAUDE.md: es una constante del nivel, como
 * los catálogos de {@link #codes}, de modo que el costo de cada solicitud es constante y no
 * depende de las solicitudes anteriores. Construirlo en cada solicitud añadiría a los workers un
 * costo de CPU proporcional a Δ que no es del protocolo. En cada solicitud solo queda la
 * concatenación del valor de partida con el relleno, que produce la cadena de la respuesta.
 *
 * <p><b>Señal del nivel.</b> El nivel llega a los workers por la variable de entorno
 * {@link #LEVEL_VARIABLE}, sin valor por defecto. {@link #fromEnvironment} la lee y la valida, y
 * la invoca una sola vez el arranque de cada cascarón, que escribe {@link #startupLine} en su
 * salida. Esta clase no escribe nada: el módulo no tiene ciclo de vida ni logging.
 *
 * <p>Las instancias son inmutables, y los generadores que las reciben siguen siendo funciones
 * puras del {@code productId} para un Δ dado.
 */
public final class PayloadSizePolicy {

    /** Variable de entorno con la etiqueta del nivel de payload. */
    public static final String LEVEL_VARIABLE = "SCATTERGATHER_PAYLOAD";

    /**
     * Niveles de payload y su Δ, en caracteres. Es la tabla del experimento: no tiene otra
     * copia en el sistema.
     */
    private static final Map<String, Integer> DELTAS = deltas();

    /**
     * Longitud, en caracteres, de cada campo de texto libre generado con {@link #text}.
     *
     * <p>Es la longitud de partida de {@code name} y {@code description}, igual en todos los
     * niveles. Ver la entrada 11 de {@code docs/decisiones-pendientes.md}.
     */
    private static final int TEXT_LENGTH = 32;

    /**
     * Texto de relleno. Completa los textos de {@link #text} hasta {@link #TEXT_LENGTH} y, repetido,
     * forma los Δ caracteres que añade {@link #grow}. Solo letras y espacios.
     */
    private static final String FILLER = " relleno determinista de prueba";

    private final String level;
    private final int delta;
    private final String padding;

    /**
     * Política con un Δ dado, sin etiqueta de nivel. La usan las pruebas, para fijar Δ sin la
     * variable de entorno.
     *
     * @param delta caracteres que {@link #grow} añade; no negativo
     */
    public PayloadSizePolicy(int delta) {
        this(null, delta);
    }

    private PayloadSizePolicy(String level, int delta) {
        if (delta < 0) {
            throw new IllegalArgumentException("Δ no puede ser negativo: " + delta);
        }
        this.level = level;
        this.delta = delta;
        this.padding = repeatFiller(delta);
    }

    /**
     * Política del nivel con esa etiqueta.
     *
     * @param level etiqueta del nivel: una de las claves de {@link #DELTAS}
     * @return política del nivel
     * @throws IllegalArgumentException si la etiqueta falta o no es un nivel
     */
    public static PayloadSizePolicy forLevel(String level) {
        Integer delta = level == null ? null : DELTAS.get(level);
        if (delta == null) {
            throw new IllegalArgumentException("Nivel de payload no válido: " + quoted(level)
                    + "; los niveles son " + String.join(", ", DELTAS.keySet()));
        }
        return new PayloadSizePolicy(level, delta);
    }

    /**
     * Política del nivel que indica la variable de entorno {@link #LEVEL_VARIABLE}. No tiene
     * valor por defecto: el servicio que la invoca al arrancar no arranca sin ella.
     *
     * @return política del nivel indicado
     * @throws IllegalStateException si la variable falta o su valor no es un nivel
     */
    public static PayloadSizePolicy fromEnvironment() {
        return fromValue(System.getenv(LEVEL_VARIABLE));
    }

    /** Lógica de {@link #fromEnvironment}, separada para probarla sin la variable de entorno. */
    static PayloadSizePolicy fromValue(String value) {
        if (value == null) {
            throw new IllegalStateException("Falta la variable de entorno " + LEVEL_VARIABLE
                    + ", sin valor por defecto; los niveles son " + String.join(", ", DELTAS.keySet()));
        }
        try {
            return forLevel(value);
        } catch (IllegalArgumentException e) {
            throw new IllegalStateException("Variable de entorno " + LEVEL_VARIABLE + ": " + e.getMessage(), e);
        }
    }

    /** Etiqueta del nivel, o {@code null} si la política se creó con un Δ directo. */
    public String level() {
        return level;
    }

    /** Caracteres que {@link #grow} añade al final de un valor. */
    public int delta() {
        return delta;
    }

    /**
     * Línea de formato fijo que el arranque de los cascarones escribe en su salida, y que el
     * registro de ejecución lee para comprobar el nivel desplegado:
     * {@code Nivel de payload: etiqueta=<nivel> delta=<Δ>}.
     */
    public String startupLine() {
        return "Nivel de payload: etiqueta=" + level + " delta=" + delta;
    }

    /**
     * Añade al final del valor los Δ caracteres de relleno del nivel, sin truncarlo.
     *
     * @param value valor de partida
     * @return el valor seguido de Δ caracteres; el mismo valor si Δ = 0
     */
    public String grow(String value) {
        return delta == 0 ? value : value.concat(padding);
    }

    /**
     * Construye un texto determinista de longitud exactamente {@link #TEXT_LENGTH}.
     *
     * <p>El texto empieza por la etiqueta y el identificador, para que la respuesta siga
     * siendo legible al inspeccionarla a mano, y se completa con relleno fijo. Si la
     * cabecera ya excede la longitud, se trunca: la longitud resultante no depende de la
     * magnitud del {@code productId}. No depende del nivel de payload.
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
     * respuesta. No depende del nivel de payload.
     *
     * <p>Se invoca una sola vez, al crear cada generador, nunca por solicitud.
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

    private static Map<String, Integer> deltas() {
        Map<String, Integer> deltas = new LinkedHashMap<>();
        deltas.put("pequeno", 0);
        deltas.put("mediano", 10_000);
        deltas.put("grande", 100_000);
        return Collections.unmodifiableMap(deltas);
    }

    /** {@link #FILLER} repetido hasta exactamente {@code length} caracteres. */
    private static String repeatFiller(int length) {
        StringBuilder padding = new StringBuilder(length);
        while (padding.length() < length) {
            padding.append(FILLER, 0, Math.min(FILLER.length(), length - padding.length()));
        }
        return padding.toString();
    }

    private static String quoted(String value) {
        return value == null ? "ausente" : "«" + value + "»";
    }
}
