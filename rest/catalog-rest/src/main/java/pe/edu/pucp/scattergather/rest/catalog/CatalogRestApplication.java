package pe.edu.pucp.scattergather.rest.catalog;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de catalog-service en la versión REST.
 *
 * <p>Worker de catálogo: retorna nombre, descripción y categoría del producto.
 */
@SpringBootApplication
public class CatalogRestApplication {

    public static void main(String[] args) {
        SpringApplication.run(CatalogRestApplication.class, args);
    }
}
