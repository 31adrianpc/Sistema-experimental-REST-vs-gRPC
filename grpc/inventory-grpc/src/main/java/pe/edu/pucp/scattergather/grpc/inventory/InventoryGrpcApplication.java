package pe.edu.pucp.scattergather.grpc.inventory;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de inventory-service en la versión gRPC.
 *
 * <p>Worker de inventario: retorna cantidad disponible y almacén.
 */
@SpringBootApplication
public class InventoryGrpcApplication {

    public static void main(String[] args) {
        SpringApplication.run(InventoryGrpcApplication.class, args);
    }
}
