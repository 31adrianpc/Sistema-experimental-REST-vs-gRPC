package pe.edu.pucp.scattergather.metrics;

import io.micrometer.prometheusmetrics.PrometheusConfig;
import io.micrometer.prometheusmetrics.PrometheusMeterRegistry;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherRecorder;

/**
 * Configuración de las medidas del punto de medición interno del fan-out (P2).
 *
 * <p>La importan de forma explícita los dos orquestadores, con {@code @Import}: no depende del
 * escaneo de componentes, cuyo alcance es el paquete de cada aplicación. Es el mismo código
 * compilado en las dos versiones.
 *
 * <p><b>Sin actuator ni autoconfiguración de métricas.</b> {@code spring-boot-starter-actuator}
 * y los módulos de métricas y de observación de Spring Boot crearían un registro de
 * observación, que activa instrumentación por solicitud que nadie pidió en Spring MVC y en el
 * cliente gRPC (entrada 27 de {@code docs/decisiones-pendientes.md}), y decenas de medidores
 * automáticos de la JVM, de Tomcat y del proceso, que la regla de registros esperados del
 * anexo H tendría que verificar uno por uno. Aquí se declara a mano lo único que hace falta:
 * un registro, el {@link ScatterGatherRecorder} que lo alimenta y el controlador que lo
 * expone. No se crea ningún {@code ObservationRegistry}.
 *
 * <p><b>El registro no es un bean.</b> Se crea aquí y se entrega al recorder y al controlador,
 * pero no se publica en el contexto. Algunas autoconfiguraciones que ya están en el classpath
 * de los orquestadores se activan con solo encontrar un bean {@code MeterRegistry}: la de
 * Tomcat, en los dos, añadiría sus medidores de sesiones al registro. Sin ese bean no se activa
 * ninguna, tampoco una que llegara con una versión futura de Spring Boot, y el conjunto de
 * series expuestas es exactamente el que registra {@link MicrometerScatterGatherRecorder}.
 *
 * <p>{@link PrometheusMeterRegistry} no arranca hilos propios: acumula en memoria y solo
 * trabaja cuando se lee.
 */
@Configuration(proxyBeanMethods = false)
public class MetricsConfiguration {

    private final PrometheusMeterRegistry registry = new PrometheusMeterRegistry(PrometheusConfig.DEFAULT);

    @Bean
    public ScatterGatherRecorder scatterGatherRecorder() {
        return new MicrometerScatterGatherRecorder(registry);
    }

    @Bean
    public MetricsController metricsController() {
        return new MetricsController(registry);
    }
}
