package pe.edu.pucp.scattergather.domain.generator;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;

/**
 * Genera la respuesta de catalog-service.
 *
 * <p>Función pura del {@code productId} para la política de tamaño que recibe: sin
 * aleatoriedad, sin reloj y sin estado entre invocaciones. El mismo identificador produce
 * exactamente la misma respuesta en cualquier ejecución y en cualquiera de las dos versiones del
 * sistema, con el mismo nivel de payload.
 *
 * <p>Todos los valores de texto provienen de {@link PayloadSizePolicy}, que es el único punto
 * donde se decide el tamaño de la respuesta. De los tres campos de texto, solo
 * {@code description} crece con el nivel de payload.
 */
public final class CatalogInfoGenerator {

    /** Catálogo de categorías, calculado una sola vez al crear el generador. */
    private final String[] categories = PayloadSizePolicy.codes("Categoria-", 20);

    private final PayloadSizePolicy policy;

    /**
     * @param policy política de tamaño del nivel de payload
     */
    public CatalogInfoGenerator(PayloadSizePolicy policy) {
        this.policy = policy;
    }

    /**
     * @param productId identificador del producto
     * @return información de catálogo correspondiente al identificador
     */
    public CatalogInfoDTO generate(long productId) {
        return new CatalogInfoDTO(
                productId,
                PayloadSizePolicy.text("Producto", productId),
                policy.grow(PayloadSizePolicy.text("Descripcion del producto", productId)),
                categories[Math.floorMod(productId, categories.length)]);
    }
}
