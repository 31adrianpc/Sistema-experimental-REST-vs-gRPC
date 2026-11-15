package pe.edu.pucp.scattergather.rest.catalog.config;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import pe.edu.pucp.scattergather.domain.generator.CatalogInfoGenerator;
import pe.edu.pucp.scattergather.domain.generator.PayloadSizePolicy;

/**
 * Cableado del generador de catalog-service, versión REST.
 *
 * <p>Igual que la {@code WorkerConfiguration} del worker gRPC equivalente: las dos versiones
 * leen el nivel de payload de la misma forma y escriben la misma línea de arranque.
 */
@Configuration(proxyBeanMethods = false)
public class WorkerConfiguration {

    private static final Logger LOG = LoggerFactory.getLogger(WorkerConfiguration.class);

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
    public CatalogInfoGenerator catalogInfoGenerator(PayloadSizePolicy payloadSizePolicy) {
        return new CatalogInfoGenerator(payloadSizePolicy);
    }
}
