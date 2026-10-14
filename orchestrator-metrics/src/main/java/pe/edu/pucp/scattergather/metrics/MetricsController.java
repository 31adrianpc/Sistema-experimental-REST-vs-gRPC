package pe.edu.pucp.scattergather.metrics;

import java.util.Objects;

import io.micrometer.prometheusmetrics.PrometheusMeterRegistry;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Expone las medidas del orquestador en {@code GET /metrics}, en el formato de texto de
 * Prometheus.
 *
 * <p>Atiende en el mismo puerto que la interfaz externa del orquestador, 8080, en lugar de un
 * puerto de administración aparte: no hay actuator, y un segundo conector de Tomcat sería un
 * componente más dentro del proceso medido.
 *
 * <p>Cada lectura recorre los medidores del registro y escribe su valor actual; no modifica
 * ninguno. Se lee con la frecuencia de muestreo del recolector, no por solicitud.
 */
@RestController
public class MetricsController {

    /**
     * Tipo de contenido del formato de texto 0.0.4 de Prometheus. Se pasa también a
     * {@link PrometheusMeterRegistry#scrape(String)}, de modo que el formato que se escribe y
     * el que se declara en la respuesta son el mismo por construcción.
     */
    static final String CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8";

    private final PrometheusMeterRegistry registry;

    public MetricsController(PrometheusMeterRegistry registry) {
        this.registry = Objects.requireNonNull(registry, "registry");
    }

    @GetMapping(path = "/metrics", produces = CONTENT_TYPE)
    public String metrics() {
        return registry.scrape(CONTENT_TYPE);
    }
}
