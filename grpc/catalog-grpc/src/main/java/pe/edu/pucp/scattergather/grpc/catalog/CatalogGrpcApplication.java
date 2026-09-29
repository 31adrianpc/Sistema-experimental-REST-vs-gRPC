package pe.edu.pucp.scattergather.grpc.catalog;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de catalog-service en la versión gRPC.
 *
 * <p>Worker de catálogo: retorna nombre, descripción y categoría del producto.
 */
@SpringBootApplication
public class CatalogGrpcApplication {

    public static void main(String[] args) {
        SpringApplication.run(CatalogGrpcApplication.class, args);
    }
}
