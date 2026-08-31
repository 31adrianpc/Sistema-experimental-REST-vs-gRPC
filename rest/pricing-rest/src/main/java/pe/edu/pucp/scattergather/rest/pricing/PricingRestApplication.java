package pe.edu.pucp.scattergather.rest.pricing;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Punto de arranque de pricing-service en la versión REST.
 *
 * <p>Worker de precios: retorna precio base, descuento y precio final.
 */
@SpringBootApplication
public class PricingRestApplication {

    public static void main(String[] args) {
        SpringApplication.run(PricingRestApplication.class, args);
    }
}
