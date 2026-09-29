package pe.edu.pucp.scattergather.grpc.orchestrator;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de orchestrator-service en la versión gRPC.
 *
 * <p>Orquestador: recibe la solicitud del generador de carga, emite las tres peticiones concurrentes a los workers y agrega las respuestas.
 */
@SpringBootApplication
public class OrchestratorGrpcApplication {

    public static void main(String[] args) {
        SpringApplication.run(OrchestratorGrpcApplication.class, args);
    }
}
