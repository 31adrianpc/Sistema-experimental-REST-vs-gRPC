package pe.edu.pucp.scattergather.domain.orchestration;

import java.util.Objects;
import java.util.concurrent.CancellationException;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.Executor;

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
 * interfaces de {@link pe.edu.pucp.scattergather.domain.client} y de un
 * {@link Executor} recibido por constructor: no conoce HTTP, ni gRPC, ni Spring. La única
 * línea que difiere entre versiones está dentro de las implementaciones de esas
 * interfaces, fuera de este módulo.
 *
 * <p>El {@link Executor} se recibe en lugar de crearse aquí para que el modelo de
 * concurrencia sea una decisión de despliegue visible en la configuración de cada versión,
 * y para que ambas puedan recibir exactamente el mismo tipo de executor. Se espera un
 * executor de hilos virtuales: un pool de plataforma de tamaño fijo se saturaría con tres
 * llamadas por solicitud en los niveles altos de concurrencia y pasaría a ser él mismo el
 * cuello de botella medido.
 *
 * <p>La instancia es inmutable y sin estado entre invocaciones, por lo que puede
 * compartirse entre hilos.
 */
public class ScatterGatherOrchestrator {

    private final CatalogClient catalogClient;
    private final InventoryClient inventoryClient;
    private final PricingClient pricingClient;
    private final Executor executor;

    public ScatterGatherOrchestrator(
            CatalogClient catalogClient,
            InventoryClient inventoryClient,
            PricingClient pricingClient,
            Executor executor) {

        this.catalogClient = Objects.requireNonNull(catalogClient, "catalogClient");
        this.inventoryClient = Objects.requireNonNull(inventoryClient, "inventoryClient");
        this.pricingClient = Objects.requireNonNull(pricingClient, "pricingClient");
        this.executor = Objects.requireNonNull(executor, "executor");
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
     * @param request solicitud con el identificador del producto
     * @return resumen consolidado del producto
     * @throws OrchestrationException ante cualquier fallo de la orquestación
     */
    public ProductSummaryDTO aggregate(ProductRequestDTO request) {
        Long productId = requestedProductId(request);

        // Fan-out: las tres llamadas se someten al executor antes de esperar por ninguna,
        // de modo que se solapan en el tiempo. Esta es la parte "scatter" del patrón.
        CompletableFuture<CatalogInfoDTO> catalogCall =
                CompletableFuture.supplyAsync(() -> catalogClient.fetchCatalogInfo(request), executor);
        CompletableFuture<InventoryInfoDTO> inventoryCall =
                CompletableFuture.supplyAsync(() -> inventoryClient.fetchInventoryInfo(request), executor);
        CompletableFuture<PricingInfoDTO> pricingCall =
                CompletableFuture.supplyAsync(() -> pricingClient.fetchPricingInfo(request), executor);

        // Fan-in: allOf no se completa hasta que las tres han terminado, incluso si alguna
        // falla temprano. Es la semántica que queremos: ninguna llamada queda en vuelo
        // cuando la solicitud termina, y el costo de una solicitud fallida sigue siendo el
        // de las tres llamadas, no el de la primera que falló.
        awaitAll(catalogCall, inventoryCall, pricingCall);

        // Llegado este punto las tres se completaron con éxito, por lo que join() no bloquea.
        CatalogInfoDTO catalogInfo = requireResponse("catalog", catalogCall.join());
        InventoryInfoDTO inventoryInfo = requireResponse("inventory", inventoryCall.join());
        PricingInfoDTO pricingInfo = requireResponse("pricing", pricingCall.join());

        // Verificación de correspondencia exigida por la sección D.5.3 del Anexo D.
        verifyCorrespondence("catalog", productId, catalogInfo.productId());
        verifyCorrespondence("inventory", productId, inventoryInfo.productId());
        verifyCorrespondence("pricing", productId, pricingInfo.productId());

        return ProductSummaryAssembler.assemble(request, catalogInfo, inventoryInfo, pricingInfo);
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
     * ausencia del campo es un fallo, y no un caso que se deje pasar.
     */
    private static Long requestedProductId(ProductRequestDTO request) {
        if (request == null || request.productId() == null) {
            throw new OrchestrationException("La solicitud no contiene un productId");
        }
        return request.productId();
    }

    /**
     * Rechaza una respuesta ausente en lugar de sustituirla por un valor por defecto.
     */
    private static <T> T requireResponse(String worker, T response) {
        if (response == null) {
            throw new OrchestrationException("El worker " + worker + " no devolvió una respuesta");
        }
        return response;
    }

    /**
     * Verifica que una respuesta corresponda a la solicitud que la originó.
     */
    private static void verifyCorrespondence(String worker, Long expected, Long actual) {
        if (!expected.equals(actual)) {
            throw new OrchestrationException(
                    "El worker " + worker + " respondió con productId " + actual
                            + " cuando se solicitó " + expected);
        }
    }
}
