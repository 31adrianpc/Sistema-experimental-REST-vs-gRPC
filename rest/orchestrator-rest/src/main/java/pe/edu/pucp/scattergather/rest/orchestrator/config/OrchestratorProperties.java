package pe.edu.pucp.scattergather.rest.orchestrator.config;

import java.time.Duration;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Parámetros de la comunicación del orquestador con los workers.
 *
 * <p>Las URL base no van escritas en el código porque docker-compose las sobrescribirá
 * con los nombres de servicio de la red de contenedores. La estructura anidada
 * ({@code scattergather.catalog.url}) se eligió para que las variables de entorno
 * equivalentes queden legibles: {@code SCATTERGATHER_CATALOG_URL}.
 *
 * <p>El timeout también se declara aquí, y no en el código, por una razón metodológica:
 * es un parámetro del experimento que debe ser idéntico en las dos versiones del sistema,
 * y tenerlo en configuración lo hace verificable de un vistazo en lugar de obligar a
 * comparar dos fuentes.
 *
 * @param catalog   worker de catálogo
 * @param inventory worker de inventario
 * @param pricing   worker de precios
 * @param timeout   timeout de conexión y de lectura aplicado a los tres workers
 */
@ConfigurationProperties(prefix = "scattergather")
public record OrchestratorProperties(
        Worker catalog,
        Worker inventory,
        Worker pricing,
        Duration timeout) {

    /**
     * @param url URL base del worker, sin la ruta del recurso
     */
    public record Worker(String url) {
    }
}
