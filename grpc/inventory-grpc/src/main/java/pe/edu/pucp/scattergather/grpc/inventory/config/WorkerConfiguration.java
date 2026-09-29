package pe.edu.pucp.scattergather.grpc.inventory.config;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.springframework.boot.grpc.server.autoconfigure.GrpcServerExecutorProvider;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Configuración del servidor gRPC del worker que no se puede declarar por propiedad.
 */
@Configuration(proxyBeanMethods = false)
public class WorkerConfiguration {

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
}
