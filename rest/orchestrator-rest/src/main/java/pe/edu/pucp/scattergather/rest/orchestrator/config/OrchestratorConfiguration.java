package pe.edu.pucp.scattergather.rest.orchestrator.config;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.concurrent.Executor;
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
 * módulo {@code domain} recibe las tres interfaces ya implementadas, un executor, el
 * registrador de las medidas y la función que reconoce un vencimiento de plazo, y no
 * observa ninguna diferencia respecto de la versión gRPC.
 *
 * <p>Los parámetros de comunicación que se revisaron —versión de HTTP, timeout de conexión,
 * timeout de lectura, executor y compresión— se declaran de forma explícita en este archivo
 * o en {@code application.yml}, en lugar de quedar librados a un valor por defecto. La
 * revisión no es exhaustiva: siguen rigiendo los valores por defecto del caché de
 * conexiones ociosas, del tiempo de vida de las conexiones persistentes y del
 * comportamiento de reutilización. Las decisiones tomadas están documentadas junto a cada
 * método.
 *
 * <p>Importa {@link MetricsConfiguration}, la misma en las dos versiones, que registra las
 * medidas del punto de medición del fan-out y las expone en {@code GET /metrics}.
 */
@Configuration(proxyBeanMethods = false)
@EnableConfigurationProperties(OrchestratorProperties.class)
@Import(MetricsConfiguration.class)
public class OrchestratorConfiguration {

    /**
     * Executor de hilos virtuales, usado tanto para el fan-out del orquestador como para
     * la entrega de las respuestas HTTP.
     *
     * <p>La regla, la misma en las dos versiones: <b>las dos bibliotecas cliente reciben el
     * executor de hilos virtuales del fan-out</b>. Aquí lo recibe el cliente HTTP de la JDK; en
     * la versión gRPC, el canal.
     *
     * <p>Los hilos virtuales no tienen un tamaño máximo que agotar, de modo que compartir el
     * executor no introduce riesgo de inanición, y <b>no existe ningún pool de tamaño fijo en
     * la ruta de la solicitud</b>. Un pool fijo, con tres llamadas por solicitud, se saturaría
     * en los niveles altos de concurrencia y pasaría a ser él mismo el cuello de botella
     * medido, en lugar del protocolo.
     *
     * <p><b>La variante b2 se ensayó y se descartó.</b> En ella cada biblioteca cliente usaba su
     * executor por defecto, y el fan-out seguía en hilos virtuales. Se ensayó en la sesión
     * v531 y se descartó porque triplicó la demanda de CPU del orquestador REST con 50
     * usuarios, de 0,63 a 1,86 ms por solicitud. Ver la entrada 14 de
     * {@code docs/decisiones-pendientes.md}.
     */
    @Bean
    public ExecutorService scatterGatherExecutor() {
        return Executors.newVirtualThreadPerTaskExecutor();
    }

    @Bean
    public CatalogClient catalogClient(OrchestratorProperties properties, ExecutorService scatterGatherExecutor) {
        return new RestCatalogClient(
                workerRestClient(properties.catalog().url(), properties.timeout(), scatterGatherExecutor));
    }

    @Bean
    public InventoryClient inventoryClient(OrchestratorProperties properties, ExecutorService scatterGatherExecutor) {
        return new RestInventoryClient(
                workerRestClient(properties.inventory().url(), properties.timeout(), scatterGatherExecutor));
    }

    @Bean
    public PricingClient pricingClient(OrchestratorProperties properties, ExecutorService scatterGatherExecutor) {
        return new RestPricingClient(
                workerRestClient(properties.pricing().url(), properties.timeout(), scatterGatherExecutor));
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
     * <p>Cuatro parámetros quedan fijados de forma explícita:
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
     *   <li><b>Executor de hilos virtuales.</b> {@code JdkClientHttpRequestFactory} ejecuta
     *       toda petición mediante {@code sendAsync}, y el cliente de la JDK entrega sus tareas
     *       internas en el executor que se le indique: aquí, el del fan-out. Sin
     *       {@code executor(...)}, el cliente de la JDK 21 usaría un pool en caché de hilos de
     *       plataforma, {@code HttpClient-<id>-Worker-<n>}: un {@code ThreadPoolExecutor} de 0
     *       a {@code Integer.MAX_VALUE} hilos, retirados a los 60 s sin uso
     *       ({@code HttpClientImpl} y {@code Executors.newCachedThreadPool}). No es un pool de
     *       tamaño fijo ni un techo en la ruta de la solicitud (corrección C5 de
     *       {@code docs/decisiones-pendientes.md}). Ver {@link #scatterGatherExecutor}.</li>
     * </ul>
     *
     * <p>La compresión se desactiva de forma explícita porque
     * {@code JdkClientHttpRequestFactory} la trae <b>activada</b>: sin esta línea el
     * orquestador anuncia {@code Accept-Encoding: gzip, deflate} en cada petición. Hoy no
     * tendría efecto, porque Spring Boot no habilita la compresión en Tomcat, pero
     * bastaría con que un worker la activara para que la versión REST comprimiera y la
     * versión gRPC no, que es justamente la asimetría que el diseño experimental prohíbe.
     */
    private static RestClient workerRestClient(String baseUrl, Duration timeout, Executor executor) {
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .connectTimeout(timeout)
                .executor(executor)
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
