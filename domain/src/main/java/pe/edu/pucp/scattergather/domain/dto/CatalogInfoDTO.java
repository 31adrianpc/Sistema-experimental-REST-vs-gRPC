package pe.edu.pucp.scattergather.domain.dto;

/**
 * Respuesta del worker de catálogo.
 *
 * <p>El campo {@code productId} se incluye para que el orquestador verifique la
 * correspondencia entre esta respuesta y la solicitud que la originó.
 *
 * @param productId   identificador del producto
 * @param name        nombre del producto
 * @param description descripción del producto
 * @param category    categoría del producto
 */
public record CatalogInfoDTO(
        Long productId,
        String name,
        String description,
        String category) {
}
