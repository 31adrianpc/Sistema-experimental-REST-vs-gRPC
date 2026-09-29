package pe.edu.pucp.scattergather.grpc.pricing;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de pricing-service en la versión gRPC.
 *
 * <p>Worker de precios: retorna precio base, descuento y precio final.
 */
@SpringBootApplication
public class PricingGrpcApplication {

    public static void main(String[] args) {
        SpringApplication.run(PricingGrpcApplication.class, args);
    }
}
