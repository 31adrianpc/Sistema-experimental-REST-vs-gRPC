package pe.edu.pucp.scattergather.domain.orchestration;

import java.util.Locale;
import java.util.Objects;
import java.util.concurrent.CancellationException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.Executor;
import java.util.function.Predicate;
import java.util.function.Supplier;

import pe.edu.pucp.scattergather.domain.client.CatalogClient;
import pe.edu.pucp.scattergather.domain.client.InventoryClient;
import pe.edu.pucp.scattergather.domain.client.PricingClient;
import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Algoritmo scatter-gather del orquestador.
 *
 * <p>Esta clase es el punto en el que se sostiene la comparación: contiene el fan-out, la
 * espera, la verificación de correspondencia y la delegación del ensamblado, y se compila
 * una sola vez para las dos versiones del sistema. Depende únicamente de las tres
 * interfaces de {@link pe.edu.pucp.scattergather.domain.client}, de un {@link Executor}, de
 * un {@link ScatterGatherRecorder} y de una función que reconoce un vencimiento de plazo,
 * todos recibidos por constructor: no conoce HTTP, ni gRPC, ni Spring. Lo que difiere entre
 * versiones queda fuera de este módulo: la línea que ejecuta la llamada, dentro de las
 * implementaciones de esas interfaces, y la función que reconoce un vencimiento.
 *
 * <p>El {@link Executor} se recibe en lugar de crearse aquí para que el modelo de
 * concurrencia sea una decisión de despliegue visible en la configuración de cada versión,
 * y para que ambas puedan recibir exactamente el mismo tipo de executor. Se espera un
 * executor de hilos virtuales: un pool de plataforma de tamaño fijo se saturaría con tres
 * llamadas por solicitud en los niveles altos de concurrencia y pasaría a ser él mismo el
 * cuello de botella medido.
 *
 * <p><b>Punto de medición interno del fan-out (P2).</b> Lo que el generador de carga
 * cronometra es la solicitud completa, y de ella solo el fan-out cambia entre versiones. Esta
 * clase mide ese tramo por separado, con cuatro intervalos por solicitud, todos leídos con
 * {@link System#nanoTime()}:
 *
 * <ul>
 *   <li><b>Fan-out:</b> desde inmediatamente antes de someter la primera llamada al executor
 *       hasta que {@code awaitAll} retorna. Incluye la espera hasta que el executor pone en
 *       marcha cada rama.</li>
 *   <li><b>Cada rama:</b> desde la primera instrucción de su tarea hasta que el cliente
 *       retorna. Excluye la espera hasta que el executor la pone en marcha, que depende del
 *       executor —el mismo en las dos versiones— y no del protocolo.</li>
 * </ul>
 *
 * <p>El reloj se lee aquí, y no en los módulos de protocolo, para que las lecturas sean
 * idénticas en las dos versiones por construcción. Las medidas se entregan al
 * {@link ScatterGatherRecorder}, que solo las acumula.
 *
 * <p><b>Solo se registran los tiempos de las solicitudes servidas correctamente</b>, en una
 * única llamada al final de {@link #aggregate}. Dos razones. El recuento de esas llamadas es
 * así el número de solicitudes completadas, que el balance de flujo de la sección H.5.4 del
 * anexo H compara con las respuestas 200 que cuenta el generador de carga. Y una solicitud
 * que falla por vencimiento dura unos 10 s frente a los milisegundos de una normal: si
 * entrara en la suma, una sola bastaría para desplazar la media.
 *
 * <p><b>Los fallos se cuentan por rama y causa</b>, no se cronometran. La excepción de un
 * cliente se registra en la tarea de su rama, de modo que si fallan dos llamadas se cuentan
 * las dos. Las comprobaciones de la respuesta se detienen en la primera que falla, por lo
 * que una solicitud registra como mucho una respuesta inválida.
 *
 * <p><b>El reconocimiento del vencimiento llega como función.</b> Las categorías de fallo y
 * el momento en que se asignan se deciden aquí, pero distinguir un vencimiento de cualquier
 * otro fallo exige conocer los tipos de excepción de Spring o de gRPC, que {@code domain} no
 * tiene en su classpath. Cada orquestador entrega por eso una función que responde si una
 * excepción es un vencimiento; es lo único de la clasificación que depende del protocolo.
 *
 * <p>La instancia es inmutable y no guarda estado entre invocaciones, por lo que puede
 * compartirse entre hilos. Lo único que se acumula está en el registrador, fuera de esta
 * clase.
 */
public class ScatterGatherOrchestrator {

    private final CatalogClient catalogClient;
    private final InventoryClient inventoryClient;
    private final PricingClient pricingClient;
    private final Executor executor;
    private final ScatterGatherRecorder recorder;
    private final Predicate<Throwable> timeoutPredicate;

    public ScatterGatherOrchestrator(
            CatalogClient catalogClient,
            InventoryClient inventoryClient,
            PricingClient pricingClient,
            Executor executor,
            ScatterGatherRecorder recorder,
            Predicate<Throwable> timeoutPredicate) {

        this.catalogClient = Objects.requireNonNull(catalogClient, "catalogClient");
        this.inventoryClient = Objects.requireNonNull(inventoryClient, "inventoryClient");
        this.pricingClient = Objects.requireNonNull(pricingClient, "pricingClient");
        this.executor = Objects.requireNonNull(executor, "executor");
        this.recorder = Objects.requireNonNull(recorder, "recorder");
        this.timeoutPredicate = Objects.requireNonNull(timeoutPredicate, "timeoutPredicate");
    }

    /**
     * Ejecuta el flujo scatter-gather completo para una solicitud.
     *
     * <p>Emite las tres llamadas de forma concurrente, espera a que las tres terminen,
     * verifica que cada respuesta corresponda a la solicitud que la originó y delega el
     * armado del resultado.
     *
     * <p>La operación es todo o nada. No hay reintentos, ni respuestas parciales, ni
     * valores por defecto: cualquier fallo de cualquiera de las tres llamadas hace fallar
     * la solicitud completa. Esto es deliberado, porque la tasa de error es un criterio de
     * validez de las corridas y cualquier recuperación silenciosa la enmascararía.
     *
     * <p>Es también el punto de medición P2. Si la solicitud se sirve, entrega al
     * registrador el tiempo del fan-out y el de cada rama, en una sola llamada y después de
     * ensamblar el resumen. Si falla, no entrega ningún tiempo: registra la rama y la causa
     * de cada fallo, o el rechazo de la solicitud si no trae {@code productId}. En ningún
     * caso cambia el resultado ni la excepción respecto de una ejecución sin medir.
     *
     * @param request solicitud con el identificador del producto
     * @return resumen consolidado del producto
     * @throws OrchestrationException ante cualquier fallo de la orquestación
     */
    public ProductSummaryDTO aggregate(ProductRequestDTO request) {
        Long productId = requestedProductId(request);

        // Primera lectura del reloj del fan-out: inmediatamente antes de someter la primera
        // llamada, de modo que el intervalo incluye lo que tarda el executor en arrancar
        // cada rama.
        long fanOutStart = System.nanoTime();

        // Fan-out: las tres llamadas se someten al executor antes de esperar por ninguna,
        // de modo que se solapan en el tiempo. Esta es la parte "scatter" del patrón.
        CompletableFuture<Timed<CatalogInfoDTO>> catalogCall =
                callBranch(Branch.CATALOG, () -> catalogClient.fetchCatalogInfo(request));
        CompletableFuture<Timed<InventoryInfoDTO>> inventoryCall =
                callBranch(Branch.INVENTORY, () -> inventoryClient.fetchInventoryInfo(request));
        CompletableFuture<Timed<PricingInfoDTO>> pricingCall =
                callBranch(Branch.PRICING, () -> pricingClient.fetchPricingInfo(request));

        // Fan-in: allOf no se completa hasta que las tres han terminado, incluso si alguna
        // falla temprano. Es la semántica que queremos: ninguna llamada queda en vuelo
        // cuando la solicitud termina, y el costo de una solicitud fallida sigue siendo el
        // de las tres llamadas, no el de la primera que falló.
        awaitAll(catalogCall, inventoryCall, pricingCall);

        // Segunda lectura del reloj del fan-out: en cuanto las tres han terminado. Si
        // awaitAll lanza, no se llega aquí y la solicitud no aporta ningún tiempo.
        long fanOutEnd = System.nanoTime();

        // Llegado este punto las tres se completaron con éxito, por lo que join() no bloquea.
        Timed<CatalogInfoDTO> catalog = catalogCall.join();
        Timed<InventoryInfoDTO> inventory = inventoryCall.join();
        Timed<PricingInfoDTO> pricing = pricingCall.join();

        CatalogInfoDTO catalogInfo = requireResponse(Branch.CATALOG, catalog.value());
        InventoryInfoDTO inventoryInfo = requireResponse(Branch.INVENTORY, inventory.value());
        PricingInfoDTO pricingInfo = requireResponse(Branch.PRICING, pricing.value());

        // Verificación de correspondencia exigida por la sección D.5.3 del Anexo D.
        verifyCorrespondence(Branch.CATALOG, productId, catalogInfo.productId());
        verifyCorrespondence(Branch.INVENTORY, productId, inventoryInfo.productId());
        verifyCorrespondence(Branch.PRICING, productId, pricingInfo.productId());

        ProductSummaryDTO summary =
                ProductSummaryAssembler.assemble(request, catalogInfo, inventoryInfo, pricingInfo);

        // Los tiempos se entregan solo aquí, con la solicitud ya servida.
        recorder.recordSuccess(
                fanOutEnd - fanOutStart, catalog.nanos(), inventory.nanos(), pricing.nanos());
        return summary;
    }

    /**
     * Somete al executor la llamada de una rama y la cronometra. Es el mismo código para las
     * tres ramas: solo cambian la rama y la llamada al cliente.
     *
     * <p>El reloj se lee como primera instrucción de la tarea, ya en el hilo que la ejecuta,
     * y de nuevo en cuanto el cliente retorna. Si el cliente lanza, se registra el fallo de la
     * rama y se relanza la misma excepción, sin envolverla, de modo que {@link #awaitAll} la
     * recibe y la traduce igual que antes de medir. Solo se interceptan
     * {@link RuntimeException}: un {@link Error} pasa sin registrarse.
     */
    private <T> CompletableFuture<Timed<T>> callBranch(Branch branch, Supplier<T> call) {
        return CompletableFuture.supplyAsync(() -> {
            long start = System.nanoTime();
            T value;
            try {
                value = call.get();
            } catch (RuntimeException ex) {
                recorder.recordBranchFailure(
                        branch, timeoutPredicate.test(ex) ? FailureCause.TIMEOUT : FailureCause.ERROR);
                throw ex;
            }
            return new Timed<>(value, System.nanoTime() - start);
        }, executor);
    }

    /**
     * Espera a que las tres llamadas terminen y traduce cualquier fallo a
     * {@link OrchestrationException}.
     *
     * <p>La traducción importa: si la excepción original de la capa de protocolo escapara
     * hacia arriba, el tipo de excepción dependería del protocolo y el manejo de errores
     * dejaría de ser idéntico entre las dos versiones.
     */
    private static void awaitAll(CompletableFuture<?>... calls) {
        try {
            CompletableFuture.allOf(calls).join();
        } catch (CompletionException ex) {
            Throwable cause = (ex.getCause() != null ? ex.getCause() : ex);
            throw new OrchestrationException("Falló al menos una de las llamadas a los workers", cause);
        } catch (CancellationException ex) {
            throw new OrchestrationException("Una de las llamadas a los workers fue cancelada", ex);
        }
    }

    /**
     * Extrae el {@code productId} solicitado.
     *
     * <p>Sin este identificador la verificación de correspondencia sería vacua: comparar
     * {@code null} con {@code null} daría por buena cualquier respuesta. Por eso la
     * ausencia del campo es un fallo, y no un caso que se deje pasar. Se registra como
     * solicitud rechazada, no como fallo de una rama: no llega a emitirse ninguna llamada.
     */
    private Long requestedProductId(ProductRequestDTO request) {
        if (request == null || request.productId() == null) {
            recorder.recordRejectedRequest();
            throw new OrchestrationException("La solicitud no contiene un productId");
        }
        return request.productId();
    }

    /**
     * Rechaza una respuesta ausente en lugar de sustituirla por un valor por defecto.
     */
    private <T> T requireResponse(Branch branch, T response) {
        if (response == null) {
            recorder.recordBranchFailure(branch, FailureCause.INVALID_RESPONSE);
            throw new OrchestrationException("El worker " + workerName(branch) + " no devolvió una respuesta");
        }
        return response;
    }

    /**
     * Verifica que una respuesta corresponda a la solicitud que la originó.
     */
    private void verifyCorrespondence(Branch branch, Long expected, Long actual) {
        if (!expected.equals(actual)) {
            recorder.recordBranchFailure(branch, FailureCause.INVALID_RESPONSE);
            throw new OrchestrationException(
                    "El worker " + workerName(branch) + " respondió con productId " + actual
                            + " cuando se solicitó " + expected);
        }
    }

    /**
     * Nombre del worker de una rama tal como aparece en los mensajes de error: el de la
     * constante, en minúsculas.
     */
    private static String workerName(Branch branch) {
        return branch.name().toLowerCase(Locale.ROOT);
    }

    /**
     * Respuesta de una rama junto con lo que tardó. El valor puede ser {@code null}: que el
     * cliente no devuelva nada se comprueba después, fuera de la tarea de la rama.
     */
    private record Timed<T>(T value, long nanos) {
    }
}
