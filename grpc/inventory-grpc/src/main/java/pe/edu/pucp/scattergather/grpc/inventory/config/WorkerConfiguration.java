package pe.edu.pucp.scattergather.grpc.inventory.config;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.grpc.server.autoconfigure.GrpcServerExecutorProvider;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import pe.edu.pucp.scattergather.domain.generator.InventoryInfoGenerator;
import pe.edu.pucp.scattergather.domain.generator.PayloadSizePolicy;

/**
 * Configuración del servidor gRPC del worker que no se puede declarar por propiedad, y cableado
 * de su generador.
 *
 * <p>El cableado del generador es igual que el de la {@code WorkerConfiguration} del worker REST
 * equivalente: las dos versiones leen el nivel de payload de la misma forma y escriben la misma
 * línea de arranque.
 */
@Configuration(proxyBeanMethods = false)
public class WorkerConfiguration {

    private static final Logger LOG = LoggerFactory.getLogger(WorkerConfiguration.class);

    /**
     * Los handlers gRPC atienden en hilos virtuales, como los workers REST.
     *
     * <p>En REST basta {@code spring.threads.virtual.enabled}, que alcanza a Tomcat. Al servidor
     * gRPC no lo alcanza: su autoconfiguración no consulta esa propiedad, y sin esta
     * declaración los handlers correrían en el executor por defecto de grpc-java, un pool de
     * hilos de plataforma. Sería una diferencia de modelo de concurrencia entre las dos
     * versiones.
     */
    @Bean
    public GrpcServerExecutorProvider virtualThreadExecutorProvider() {
        ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor();
        return () -> executor;
    }

    /**
     * Política de tamaño del nivel de payload que indica la variable de entorno
     * {@value PayloadSizePolicy#LEVEL_VARIABLE}. Se crea una sola vez, al arrancar. Si la
     * variable falta o no es un nivel, {@link PayloadSizePolicy#fromEnvironment} lanza una
     * excepción y el servicio no arranca.
     *
     * <p>Escribe en la salida de arranque la línea de formato fijo
     * {@link PayloadSizePolicy#startupLine}, que el registro de ejecución lee antes de iniciar la
     * carga. Es logging de arranque, no de la ruta de la solicitud.
     */
    @Bean
    public PayloadSizePolicy payloadSizePolicy() {
        PayloadSizePolicy policy = PayloadSizePolicy.fromEnvironment();
        LOG.info(policy.startupLine());
        return policy;
    }

    @Bean
    public InventoryInfoGenerator inventoryInfoGenerator(PayloadSizePolicy payloadSizePolicy) {
        return new InventoryInfoGenerator(payloadSizePolicy);
    }
}
