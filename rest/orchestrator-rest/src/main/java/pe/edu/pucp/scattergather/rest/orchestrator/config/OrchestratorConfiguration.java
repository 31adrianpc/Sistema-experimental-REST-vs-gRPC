package pe.edu.pucp.scattergather.rest.orchestrator.config;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

import pe.edu.pucp.scattergather.domain.client.CatalogClient;
import pe.edu.pucp.scattergather.domain.client.InventoryClient;
import pe.edu.pucp.scattergather.domain.client.PricingClient;
import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherOrchestrator;
import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherRecorder;
import pe.edu.pucp.scattergather.metrics.MetricsConfiguration;
import pe.edu.pucp.scattergather.rest.orchestrator.client.RestCatalogClient;
import pe.edu.pucp.scattergather.rest.orchestrator.client.RestInventoryClient;
import pe.edu.pucp.scattergather.rest.orchestrator.client.RestPricingClient;
import pe.edu.pucp.scattergather.rest.orchestrator.client.RestTimeoutDetector;

/**
 * Cableado de la versión REST del orquestador.
 *
 * <p>Aquí, y solo aquí, se decide que la comunicación con los workers sea HTTP. El
 * módulo {@code domain} recibe las tres interfaces ya implementadas, el executor del fan-out, el
 * registrador de las medidas y la función que reconoce un vencimiento de plazo, y no
 * observa ninguna diferencia respecto de la versión gRPC.
 *
 * <p>Los parámetros de comunicación que se revisaron —versión de HTTP, timeout de conexión,
 * timeout de lectura, executor y compresión— se declaran de forma explícita en este archivo
 * o en {@code application.yml}, en lugar de quedar librados a un valor por defecto. El executor
 * es la excepción deliberada: el cliente HTTP conserva el suyo por defecto, por decisión y no por
 * omisión (ver {@link #scatterGatherExecutor}). La revisión no es exhaustiva: siguen rigiendo los
 * valores por defecto del caché de conexiones ociosas, del tiempo de vida de las conexiones
 * persistentes y del comportamiento de reutilización. Las decisiones tomadas están documentadas
 * junto a cada método.
 *
 * <p>Importa {@link MetricsConfiguration}, la misma en las dos versiones, que registra las
 * medidas del punto de medición del fan-out y las expone en {@code GET /metrics}.
 */
@Configuration(proxyBeanMethods = false)
@EnableConfigurationProperties(OrchestratorProperties.class)
@Import(MetricsConfiguration.class)
public class OrchestratorConfiguration {

    /**
     * Executor de hilos virtuales del fan-out: en él corren las tres llamadas a los workers de
     * cada solicitud. Es su único uso.
     *
     * <p>La regla, la misma en las dos versiones: <b>cada biblioteca cliente con sus hilos
     * internos por defecto; el fan-out, en hilos virtuales</b> (variante b2 de la entrada 14 de
     * {@code docs/decisiones-pendientes.md}). El cliente HTTP de la JDK no recibe este executor:
     * conserva el suyo por defecto, igual que el canal gRPC de la otra versión.
     *
     * <p>Los hilos virtuales evitan el techo de un pool de tamaño fijo, que con tres llamadas por
     * solicitud se saturaría en los niveles altos de concurrencia y pasaría a ser él mismo el
     * cuello de botella medido, en lugar del protocolo.
     *
     * <p>Hasta la variante b2, este executor se pasaba también al cliente HTTP, que ejecutaba en
     * él sus tareas internas. El diagnóstico de fijación de la entrada 14 registró, en esas
     * tareas, esperas de un monitor del selector del cliente, y en la JDK 21 un hilo virtual que
     * espera un monitor bloquea su portador. Con el executor por defecto, esas tareas corren en
     * hilos de plataforma del propio cliente.
     */
    @Bean
    public ExecutorService scatterGatherExecutor() {
        return Executors.newVirtualThreadPerTaskExecutor();
    }

    @Bean
    public CatalogClient catalogClient(OrchestratorProperties properties) {
        return new RestCatalogClient(
                workerRestClient(properties.catalog().url(), properties.timeout()));
    }

    @Bean
    public InventoryClient inventoryClient(OrchestratorProperties properties) {
        return new RestInventoryClient(
                workerRestClient(properties.inventory().url(), properties.timeout()));
    }

    @Bean
    public PricingClient pricingClient(OrchestratorProperties properties) {
        return new RestPricingClient(
                workerRestClient(properties.pricing().url(), properties.timeout()));
    }

    /**
     * El orquestador es una clase de {@code domain} sin anotaciones de Spring, por lo que
     * se declara como bean aquí. Es la forma de mantener el módulo compartido libre del
     * framework sin renunciar a la inyección de dependencias.
     *
     * <p>Recibe además lo que necesita el punto de medición del fan-out: el registrador de
     * las medidas, que define {@link MetricsConfiguration} igual para las dos versiones, y la
     * función que reconoce un vencimiento de plazo, que en esta versión es
     * {@link RestTimeoutDetector#isTimeout}.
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
                scatterGatherRecorder, RestTimeoutDetector::isTimeout);
    }

    /**
     * Construye el cliente HTTP de un worker.
     *
     * <p>Se construye a mano en lugar de partir de un {@code RestClient.Builder}
     * autoconfigurado porque en Spring Boot 4 la autoconfiguración de {@code RestClient}
     * vive en un módulo que {@code spring-boot-starter-web} ya no arrastra. Construirlo
     * aquí resulta además preferible para el experimento: no se incorpora instrumentación
     * de observabilidad ni ningún otro comportamiento implícito a la ruta medida.
     *
     * <p>Cuatro parámetros quedan decididos de forma explícita:
     *
     * <ul>
     *   <li><b>Un cliente HTTP por worker.</b> Cada uno mantiene su propio conjunto de
     *       conexiones, de modo que la carga hacia un worker no compite por conexiones con
     *       la de otro. Refleja además la estructura que tendrá la versión gRPC, con un
     *       canal por worker.</li>
     *   <li><b>HTTP/1.1.</b> El cliente de la JDK intenta HTTP/2 por defecto y cae a
     *       HTTP/1.1 si el servidor no lo soporta. Dejarlo implícito haría que la versión
     *       REST midiera una negociación de protocolo variable; fijarlo mantiene la
     *       comparación entre REST sobre HTTP/1.1 y gRPC sobre HTTP/2, que es la que
     *       describe el Anexo D.</li>
     *   <li><b>Timeout de conexión y de lectura.</b> Ambos toman el mismo valor declarado
     *       en configuración. Sin reintentos en ningún nivel: agotado el timeout, la
     *       llamada falla y con ella la solicitud completa.</li>
     *   <li><b>Executor por defecto, deliberadamente.</b> No se llama a {@code executor(...)}.
     *       {@code JdkClientHttpRequestFactory} ejecuta toda petición mediante
     *       {@code sendAsync}, y sin executor propio el cliente de la JDK 21 entrega sus tareas
     *       internas en un pool en caché de hilos de plataforma,
     *       {@code HttpClient-<id>-Worker-<n>}: un {@code ThreadPoolExecutor} de 0 a
     *       {@code Integer.MAX_VALUE} hilos, retirados a los 60 s sin uso ({@code HttpClientImpl}
     *       y {@code Executors.newCachedThreadPool}). No es un pool de tamaño fijo, de modo que
     *       no pone un techo en la ruta de la solicitud (corrección C5 de
     *       {@code docs/decisiones-pendientes.md}). El hilo virtual del fan-out sigue siendo el
     *       que espera la respuesta. Ver {@link #scatterGatherExecutor}.</li>
     * </ul>
     *
     * <p>La compresión se desactiva de forma explícita porque
     * {@code JdkClientHttpRequestFactory} la trae <b>activada</b>: sin esta línea el
     * orquestador anuncia {@code Accept-Encoding: gzip, deflate} en cada petición. Hoy no
     * tendría efecto, porque Spring Boot no habilita la compresión en Tomcat, pero
     * bastaría con que un worker la activara para que la versión REST comprimiera y la
     * versión gRPC no, que es justamente la asimetría que el diseño experimental prohíbe.
     */
    private static RestClient workerRestClient(String baseUrl, Duration timeout) {
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(timeout)
                .build();

        JdkClientHttpRequestFactory requestFactory = new JdkClientHttpRequestFactory(httpClient);
        requestFactory.setReadTimeout(timeout);
        requestFactory.enableCompression(false);

        return RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(requestFactory)
                .build();
    }
}
