package pe.edu.pucp.scattergather.domain.dto;

/**
 * Respuesta del worker de precios.
 *
 * <p>El campo {@code productId} se incluye para que el orquestador verifique la
 * correspondencia entre esta respuesta y la solicitud que la originó.
 *
 * <p>{@code finalPrice} lo calcula pricing-service mediante la fórmula
 * {@code finalPrice = basePrice × (1 − discount)}. El orquestador no lo recalcula.
 *
 * @param productId  identificador del producto
 * @param basePrice  precio base del producto
 * @param discount   tasa de descuento como valor decimal (ej. 0.10 = 10 %)
 * @param finalPrice precio final tras aplicar el descuento
 */
public record PricingInfoDTO(
        Long productId,
        Double basePrice,
        Double discount,
        Double finalPrice) {
}
