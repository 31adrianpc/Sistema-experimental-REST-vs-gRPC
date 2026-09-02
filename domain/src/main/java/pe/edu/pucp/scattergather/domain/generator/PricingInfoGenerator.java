package pe.edu.pucp.scattergather.domain.generator;

import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;

/**
 * Genera la respuesta de pricing-service.
 *
 * <p>Función pura del {@code productId}, en los mismos términos que
 * {@link CatalogInfoGenerator}. Es el único de los tres generadores que ejecuta un
 * cálculo: {@code finalPrice = basePrice × (1 − discount)}, conforme a la sección D.5.3
 * del Anexo D. El orquestador no lo recalcula.
 */
public final class PricingInfoGenerator {

    private PricingInfoGenerator() {
    }

    /** Precio base mínimo y amplitud del rango; produce precios enteros de 10 a 999. */
    private static final double MIN_BASE_PRICE = 10.0;
    private static final int BASE_PRICE_RANGE = 990;

    /**
     * Descuentos posibles, como valor decimal.
     *
     * <p>Los tres valores son fracciones binarias exactas, y el precio base es entero, de
     * modo que {@code basePrice × (1 − discount)} es exacto en coma flotante. No es un
     * detalle cosmético: con descuentos como 0,10 el producto arrastraría un residuo
     * binario y {@code finalPrice} se serializaría como 123.30000000000001. En JSON eso
     * son diecisiete dígitos de longitud variable según el {@code productId}, mientras que
     * en Protobuf un {@code double} ocupa ocho bytes fijos pase lo que pase. Sería una
     * ventaja estructural para Protobuf originada únicamente en la elección de los datos
     * de prueba, ajena al protocolo.
     */
    private static final double[] DISCOUNTS = {0.00, 0.25, 0.50};

    /**
     * @param productId identificador del producto
     * @return información de precio correspondiente al identificador
     */
    public static PricingInfoDTO generate(long productId) {
        double basePrice = MIN_BASE_PRICE + Math.floorMod(productId, BASE_PRICE_RANGE);
        double discount = DISCOUNTS[Math.floorMod(productId, DISCOUNTS.length)];
        double finalPrice = basePrice * (1 - discount);

        return new PricingInfoDTO(productId, basePrice, discount, finalPrice);
    }
}
