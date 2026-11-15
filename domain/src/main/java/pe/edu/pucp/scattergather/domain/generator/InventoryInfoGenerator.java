package pe.edu.pucp.scattergather.domain.generator;

import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;

/**
 * Genera la respuesta de inventory-service.
 *
 * <p>Función pura del {@code productId} para la política de tamaño que recibe, en los mismos
 * términos que {@link CatalogInfoGenerator}. {@code warehouse} crece con el nivel de payload.
 *
 * <p>El relleno se añade al almacén en cada solicitud, como el de {@code description} en
 * {@link CatalogInfoGenerator}, y no se guarda ya añadido en el catálogo de almacenes: así las
 * dos ramas que crecen hacen el mismo trabajo por solicitud, la concatenación del valor de
 * partida con el relleno que la política construyó una sola vez.
 */
public final class InventoryInfoGenerator {

    /** Catálogo de almacenes, calculado una sola vez al crear el generador. */
    private final String[] warehouses = PayloadSizePolicy.codes("Almacen-", 10);

    private final PayloadSizePolicy policy;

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
     * @param policy política de tamaño del nivel de payload
     */
    public InventoryInfoGenerator(PayloadSizePolicy policy) {
        this.policy = policy;
    }

    /**
     * @param productId identificador del producto
     * @return información de inventario correspondiente al identificador
     */
    public InventoryInfoDTO generate(long productId) {
        return new InventoryInfoDTO(
                productId,
                MIN_QUANTITY + Math.floorMod(productId, QUANTITY_RANGE),
                policy.grow(warehouses[Math.floorMod(productId, warehouses.length)]));
    }
}
