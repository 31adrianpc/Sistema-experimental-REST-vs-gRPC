package pe.edu.pucp.scattergather.grpc.orchestrator.config;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import io.grpc.Codec;
import io.grpc.CompressorRegistry;
import io.grpc.DecompressorRegistry;
import io.grpc.ManagedChannelBuilder;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.grpc.client.GrpcChannelBuilderCustomizer;
import org.springframework.grpc.client.GrpcChannelFactory;

import pe.edu.pucp.scattergather.domain.client.CatalogClient;
import pe.edu.pucp.scattergather.domain.client.InventoryClient;
import pe.edu.pucp.scattergather.domain.client.PricingClient;
import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherOrchestrator;
import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherRecorder;
import pe.edu.pucp.scattergather.grpc.orchestrator.client.GrpcCatalogClient;
import pe.edu.pucp.scattergather.grpc.orchestrator.client.GrpcInventoryClient;
import pe.edu.pucp.scattergather.grpc.orchestrator.client.GrpcPricingClient;
import pe.edu.pucp.scattergather.grpc.orchestrator.client.GrpcTimeoutDetector;
import pe.edu.pucp.scattergather.grpc.proto.CatalogServiceGrpc;
import pe.edu.pucp.scattergather.grpc.proto.InventoryServiceGrpc;
import pe.edu.pucp.scattergather.grpc.proto.PricingServiceGrpc;
import pe.edu.pucp.scattergather.metrics.MetricsConfiguration;

/**
 * Cableado de la versión gRPC del orquestador.
 *
 * <p>Aquí, y solo aquí, se decide que la comunicación con los workers sea gRPC. El módulo
 * {@code domain} recibe las tres interfaces ya implementadas, el executor del fan-out, el
 * registrador de las medidas y la función que reconoce un vencimiento de plazo, y no observa
 * ninguna diferencia respecto de la versión REST.
 *
 * <p>Los canales son los que autoconfigura el soporte gRPC de Spring Boot, uno por worker,
 * con nombre {@code catalog}, {@code inventory} y {@code pricing}. Cada ajuste que se revisó
 * se declara de forma explícita: por propiedad en {@code application.yml} cuando el soporte
 * ofrece una —dirección, deadline, texto plano, balanceo, inactividad y keepalive—, y en
 * {@link #workerChannelCustomizer} cuando no la ofrece —reintentos, compresión—. El executor
 * del canal es la excepción deliberada: conserva el suyo por defecto, por decisión y no por
 * omisión (ver {@link #scatterGatherExecutor}). La revisión no es exhaustiva: siguen rigiendo los
 * valores por defecto de los tamaños máximos de mensaje y de metadatos, y el user-agent de
 * grpc-java.
 *
 * <p>Importa {@link MetricsConfiguration}, la misma en las dos versiones, que registra las
 * medidas del punto de medición del fan-out y las expone en {@code GET /metrics}.
 */
@Configuration(proxyBeanMethods = false)
@Import(MetricsConfiguration.class)
public class OrchestratorConfiguration {

    /** Nombres de los canales: las claves bajo {@code spring.grpc.client.channel}. */
    static final String CATALOG_CHANNEL = "catalog";
    static final String INVENTORY_CHANNEL = "inventory";
    static final String PRICING_CHANNEL = "pricing";

    /**
     * Executor de hilos virtuales del fan-out: en él corren las tres llamadas a los workers de
     * cada solicitud. Es su único uso.
     *
     * <p>La regla, la misma en las dos versiones: <b>cada biblioteca cliente con sus hilos
     * internos por defecto; el fan-out, en hilos virtuales</b> (variante b2 de la entrada 14 de
     * {@code docs/decisiones-pendientes.md}). Los canales gRPC no reciben este executor:
     * conservan el suyo por defecto, igual que el cliente HTTP de la otra versión.
     *
     * <p>Los hilos virtuales evitan el techo de un pool de tamaño fijo, que con tres llamadas por
     * solicitud se saturaría en los niveles altos de concurrencia y pasaría a ser él mismo el
     * cuello de botella medido, en lugar del protocolo.
     */
    @Bean
    public ExecutorService scatterGatherExecutor() {
        return Executors.newVirtualThreadPerTaskExecutor();
    }

    /**
     * Ajustes de los tres canales que el soporte de Spring Boot no ofrece como propiedad.
     * Se aplica a cada canal que crea la fábrica autoconfigurada, después de los ajustes que
     * vienen de las propiedades.
     *
     * <p>No fija el executor del canal, deliberadamente: el canal conserva el de grpc-java por
     * defecto (ver {@link #scatterGatherExecutor}). En este sistema no debería cambiar el
     * comportamiento: grpc-java usa el executor del canal solo para las llamadas que no traen
     * executor propio, y un stub bloqueante siempre lo trae, porque ejecuta la entrega de la
     * respuesta en el mismo hilo que espera. Las tres llamadas del fan-out corren, por tanto,
     * íntegras sobre su hilo virtual, con el executor del canal fijado o sin fijar. Es una
     * inferencia del código de grpc-java; la comprueba la sesión de verificación previa a la
     * campaña (entrada 14). Hasta la variante b2 se le pasaba el executor de hilos virtuales del
     * fan-out, «como en la versión REST»; al dejar REST de pasarlo, se deja también aquí.
     *
     * <ul>
     *   <li><b>Sin reintentos.</b> grpc-java trae el subsistema de reintentos activado por
     *       defecto. Desactivarlo elimina también los reintentos transparentes, los que
     *       repiten una llamada que no llegó a la aplicación del servidor: solo existen dentro
     *       de ese subsistema.</li>
     *   <li><b>Sin compresión.</b> Es el equivalente a desactivar la compresión en el cliente
     *       REST. grpc-java anuncia {@code grpc-accept-encoding: gzip} en cada llamada; con un
     *       registro de descompresores que solo contiene la identidad, el anuncio desaparece.
     *       La identidad tiene que seguir registrada, porque el servidor declara siempre la
     *       codificación de su respuesta, aunque sea la identidad. El registro de compresores
     *       vacío impide además comprimir las solicitudes.</li>
     * </ul>
     */
    @Bean
    public <T extends ManagedChannelBuilder<T>> GrpcChannelBuilderCustomizer<T>
            workerChannelCustomizer() {
        return (target, builder) -> {
            builder.disableRetry();
            builder.compressorRegistry(CompressorRegistry.newEmptyInstance());
            builder.decompressorRegistry(DecompressorRegistry.emptyInstance().with(Codec.Identity.NONE, false));
        };
    }

    @Bean
    public CatalogClient catalogClient(GrpcChannelFactory channelFactory) {
        return new GrpcCatalogClient(
                CatalogServiceGrpc.newBlockingStub(channelFactory.createChannel(CATALOG_CHANNEL)));
    }

    @Bean
    public InventoryClient inventoryClient(GrpcChannelFactory channelFactory) {
        return new GrpcInventoryClient(
                InventoryServiceGrpc.newBlockingStub(channelFactory.createChannel(INVENTORY_CHANNEL)));
    }

    @Bean
    public PricingClient pricingClient(GrpcChannelFactory channelFactory) {
        return new GrpcPricingClient(
                PricingServiceGrpc.newBlockingStub(channelFactory.createChannel(PRICING_CHANNEL)));
    }

    /**
     * El orquestador es una clase de {@code domain} sin anotaciones de Spring, por lo que
     * se declara como bean aquí, igual que en la versión REST.
     *
     * <p>Recibe además lo que necesita el punto de medición del fan-out: el registrador de
     * las medidas, que define {@link MetricsConfiguration} igual para las dos versiones, y la
     * función que reconoce un vencimiento de plazo, que en esta versión es
     * {@link GrpcTimeoutDetector#isTimeout}.
     */
    @Bean
    public ScatterGatherOrchestrator scatterGatherOrchestrator(
            CatalogClient catalogClient,
            InventoryClient inventoryClient,
            PricingClient pricingClient,
            ExecutorService scatterGatherExecutor,
            ScatterGatherRecorder scatterGatherRecorder) {

        return new ScatterGatherOrchestrator(
                catalogClient, inventoryClient, pricingClient, scatterGatherExecutor,
                scatterGatherRecorder, GrpcTimeoutDetector::isTimeout);
    }
}
