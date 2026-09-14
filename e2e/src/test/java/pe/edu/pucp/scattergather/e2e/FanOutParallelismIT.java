package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Duration;
import java.util.Arrays;
import java.util.List;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Caso 2: el fan-out ocurre de verdad en paralelo.
 *
 * <p>Es la única prueba de toda la suite que lo demuestra. Las pruebas unitarias del
 * orquestador usan mocks y un executor de mismo hilo: verifican el contrato, no la
 * concurrencia.
 *
 * <p><b>Por qué no se mide sobre el camino feliz.</b> El planteamiento natural —cronometrar
 * una solicitud y compararla con la suma de las tres llamadas por separado— no funciona a la
 * escala de este sistema, y conviene dejar constancia de por qué. Los workers responden en
 * torno a 1 ms, mientras que el orquestador añade del orden de 5 ms propios: recepción en
 * Tomcat, dos conversiones de Jackson y su propia pila de cliente HTTP. Ese coste fijo es
 * varias veces mayor que la señal que se busca, de modo que la diferencia entre ejecutar las
 * tres llamadas solapadas o una detrás de otra —unos 2 ms— queda sepultada. Medido así, el
 * orquestador resulta más lento que las tres llamadas en secuencia, y la comparación no
 * distingue un fan-out paralelo de uno secuencial. El método
 * {@link #latenciaDeReferenciaDelCaminoFeliz()} deja registradas esas medianas.
 *
 * <p><b>Cómo se demuestra entonces.</b> Se aplica la misma comparación, pero forzando una
 * latencia por llamada que sea grande y conocida en lugar de la del camino feliz.
 * Congelando los tres workers con {@code docker pause}, cada llamada tarda exactamente el
 * timeout configurado, 10 s. Con eso:
 *
 * <ul>
 *   <li>si las tres llamadas se solapan, las tres esperas transcurren a la vez y la
 *       solicitud completa cuesta <b>una</b> vez el timeout, unos 10 s;</li>
 *   <li>si se ejecutaran una detrás de otra, cada espera empezaría al terminar la anterior y
 *       la solicitud costaría <b>tres</b> veces el timeout, unos 30 s.</li>
 * </ul>
 *
 * <p>La señal pasa de 2 ms a 20 s. El umbral se sitúa en 18 s, lo bastante por encima de la
 * predicción paralela para absorber el arranque de las esperas y el sobrecoste del
 * orquestador, y lo bastante por debajo de la secuencial para que no quepa confusión.
 */
class FanOutParallelismIT {

    private static final List<String> WORKERS =
            List.of("catalog-service", "inventory-service", "pricing-service");

    /** Timeout declarado en scattergather.timeout. Es la latencia por llamada que se fuerza. */
    private static final long TIMEOUT_POR_LLAMADA_MS = 10_000;

    private static final long COTA_SUPERIOR_MS = 18_000;
    private static final long COTA_INFERIOR_MS = 8_000;

    private static final Duration LIMITE_RESTAURACION = Duration.ofSeconds(90);

    private static final int CALENTAMIENTO = 20;
    private static final int REPETICIONES = 50;

    @BeforeAll
    static void comprobarDespliegue() {
        DeployedSystem.exigirSistemaLevantado();
    }

    @AfterEach
    void restaurarElDespliegue() {
        WORKERS.forEach(DockerCompose::descongelarSiHaceFalta);
        DeployedSystem.esperarDisponible(LIMITE_RESTAURACION);
    }

    @Test
    @DisplayName("Con los tres workers congelados, la solicitud cuesta un timeout y no tres")
    void elFanOutEsParalelo() {
        WORKERS.forEach(DockerCompose::congelar);

        long inicio = System.nanoTime();
        DeployedSystem.exigirEstado(42L, 502);
        long transcurrido = (System.nanoTime() - inicio) / 1_000_000;

        String medida = """

                Tres workers congelados, timeout por llamada %d ms:
                  solicitud completa   %d ms
                  prediccion paralela  ~%d ms   (una sola espera)
                  prediccion secuencial ~%d ms  (tres esperas encadenadas)
                """.formatted(TIMEOUT_POR_LLAMADA_MS, transcurrido,
                TIMEOUT_POR_LLAMADA_MS, 3 * TIMEOUT_POR_LLAMADA_MS);
        System.out.println(medida);

        assertTrue(transcurrido >= COTA_INFERIOR_MS,
                () -> "La solicitud terminó en " + transcurrido + " ms, antes de que pudiera "
                        + "haber esperado el timeout: la medición no es válida." + medida);

        assertTrue(transcurrido < COTA_SUPERIOR_MS,
                () -> "La solicitud costó " + transcurrido + " ms, compatible con tres esperas "
                        + "encadenadas y no con tres solapadas: el fan-out no es paralelo." + medida);
    }

    @Test
    @DisplayName("Latencia de referencia del camino feliz, para el reporte")
    void latenciaDeReferenciaDelCaminoFeliz() {
        // No demuestra paralelismo, por lo explicado en la documentación de la clase. Queda
        // en la suite porque las medianas son el material que sostiene esa explicación y
        // porque documentan el sobrecoste propio del orquestador, que hay que tener presente
        // al interpretar las mediciones de R6: a esta escala domina sobre el coste de red.
        for (int i = 0; i < CALENTAMIENTO; i++) {
            DeployedSystem.enviar(42L);
            DeployedSystem.llamarWorker("catalog", 8081, 42L);
            DeployedSystem.llamarWorker("inventory", 8082, 42L);
            DeployedSystem.llamarWorker("pricing", 8083, 42L);
        }

        double orquestador = medianaMs(() -> DeployedSystem.enviar(42L));
        double catalogo = medianaMs(() -> DeployedSystem.llamarWorker("catalog", 8081, 42L));
        double inventario = medianaMs(() -> DeployedSystem.llamarWorker("inventory", 8082, 42L));
        double precio = medianaMs(() -> DeployedSystem.llamarWorker("pricing", 8083, 42L));
        double suma = catalogo + inventario + precio;

        System.out.printf("""

                Medianas de %d repeticiones en el camino feliz, en milisegundos:
                  catalog            %.3f
                  inventory          %.3f
                  pricing            %.3f
                  suma secuencial    %.3f
                  orquestador        %.3f
                  sobrecoste propio  %.3f   (orquestador menos la llamada mas lenta)
                %n""", REPETICIONES, catalogo, inventario, precio, suma, orquestador,
                orquestador - Math.max(catalogo, Math.max(inventario, precio)));

        // Cota de humo, no de paralelismo: detecta una regresión gruesa de latencia sin
        // afirmar nada sobre el solapamiento de las llamadas.
        assertTrue(orquestador < 100.0,
                () -> "La mediana del orquestador es de " + orquestador + " ms");
    }

    private static double medianaMs(Runnable solicitud) {
        double[] muestras = new double[REPETICIONES];
        for (int i = 0; i < REPETICIONES; i++) {
            long inicio = System.nanoTime();
            solicitud.run();
            muestras[i] = (System.nanoTime() - inicio) / 1_000_000.0;
        }
        Arrays.sort(muestras);
        int mitad = muestras.length / 2;
        return muestras.length % 2 == 0
                ? (muestras[mitad - 1] + muestras[mitad]) / 2
                : muestras[mitad];
    }
}
