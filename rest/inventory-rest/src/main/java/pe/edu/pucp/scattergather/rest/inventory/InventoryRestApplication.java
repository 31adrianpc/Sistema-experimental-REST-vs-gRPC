package pe.edu.pucp.scattergather.rest.inventory;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de inventory-service en la versión REST.
 *
 * <p>Worker de inventario: retorna cantidad disponible y almacén.
 */
@SpringBootApplication
public class InventoryRestApplication {

    public static void main(String[] args) {
        SpringApplication.run(InventoryRestApplication.class, args);
    }
}
