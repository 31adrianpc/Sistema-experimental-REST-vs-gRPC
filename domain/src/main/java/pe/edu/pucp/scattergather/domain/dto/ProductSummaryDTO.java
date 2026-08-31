package pe.edu.pucp.scattergather.domain.dto;

/**
 * Respuesta agregada que el orquestador retorna al generador de carga.
 *
 * <p>Estructura plana: no anida los DTOs de los workers, sino que copia directamente sus
 * campos. Ver la nota sobre la planitud en la documentación del paquete.
 *
 * @param productId         identificador del producto, tomado de la solicitud entrante
 * @param name              nombre del producto, tomado de {@link CatalogInfoDTO}
 * @param description       descripción del producto, tomada de {@link CatalogInfoDTO}
 * @param category          categoría del producto, tomada de {@link CatalogInfoDTO}
 * @param availableQuantity cantidad disponible, tomada de {@link InventoryInfoDTO}
 * @param warehouse         nombre del almacén, tomado de {@link InventoryInfoDTO}
 * @param basePrice         precio base, tomado de {@link PricingInfoDTO}
 * @param discount          tasa de descuento, tomada de {@link PricingInfoDTO}
 * @param finalPrice        precio final, tomado de {@link PricingInfoDTO}
 */
public record ProductSummaryDTO(
        Long productId,
        String name,
        String description,
        String category,
        Integer availableQuantity,
        String warehouse,
        Double basePrice,
        Double discount,
        Double finalPrice) {
}
