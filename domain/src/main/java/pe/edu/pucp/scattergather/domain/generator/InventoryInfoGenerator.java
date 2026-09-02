package pe.edu.pucp.scattergather.domain.generator;

import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;

/**
 * Genera la respuesta de inventory-service.
 *
 * <p>Función pura del {@code productId}, en los mismos términos que
 * {@link CatalogInfoGenerator}.
 */
public final class InventoryInfoGenerator {

    private InventoryInfoGenerator() {
    }

    /** Catálogo de almacenes, calculado una sola vez al cargar la clase. */
    private static final String[] WAREHOUSES = PayloadSizePolicy.codes("Almacen-", 10);

    /**
     * Cantidad mínima y amplitud del rango.
     *
     * <p>El rango arranca en 100 para que la cantidad tenga siempre tres dígitos. Un
     * campo numérico de ancho variable haría que el tamaño de la respuesta dependiera del
     * {@code productId}, que es justo lo que {@link PayloadSizePolicy} evita en los campos
     * de texto.
     */
    private static final int MIN_QUANTITY = 100;
    private static final int QUANTITY_RANGE = 900;

    /**
     * @param productId identificador del producto
     * @return información de inventario correspondiente al identificador
     */
    public static InventoryInfoDTO generate(long productId) {
        return new InventoryInfoDTO(
                productId,
                MIN_QUANTITY + Math.floorMod(productId, QUANTITY_RANGE),
                WAREHOUSES[Math.floorMod(productId, WAREHOUSES.length)]);
    }
}
