package pe.edu.pucp.scattergather.rest.orchestrator;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de orchestrator-service en la versión REST.
 *
 * <p>Orquestador: recibe la solicitud del generador de carga, emite las tres peticiones concurrentes a los workers y agrega las respuestas.
 */
@SpringBootApplication
public class OrchestratorRestApplication {

    public static void main(String[] args) {
        SpringApplication.run(OrchestratorRestApplication.class, args);
    }
}
