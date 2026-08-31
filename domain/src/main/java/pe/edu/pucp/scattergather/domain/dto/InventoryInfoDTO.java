package pe.edu.pucp.scattergather.domain.dto;

/**
 * Respuesta del worker de inventario.
 *
 * <p>El campo {@code productId} se incluye para que el orquestador verifique la
 * correspondencia entre esta respuesta y la solicitud que la originó.
 *
 * @param productId         identificador del producto
 * @param availableQuantity cantidad disponible en inventario
 * @param warehouse         nombre del almacén
 */
public record InventoryInfoDTO(
        Long productId,
        Integer availableQuantity,
        String warehouse) {
}
