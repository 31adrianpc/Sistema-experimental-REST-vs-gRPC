package pe.edu.pucp.scattergather.domain.generator;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;

/**
 * Genera la respuesta de catalog-service.
 *
 * <p>Función pura del {@code productId}: sin aleatoriedad, sin reloj y sin estado entre
 * invocaciones. El mismo identificador produce exactamente la misma respuesta en cualquier
 * ejecución y en cualquiera de las dos versiones del sistema.
 *
 * <p>Todos los valores de texto provienen de {@link PayloadSizePolicy}, que es el único
 * punto donde se decide el tamaño de la respuesta.
 */
public final class CatalogInfoGenerator {

    private CatalogInfoGenerator() {
    }

    /** Catálogo de categorías, calculado una sola vez al cargar la clase. */
    private static final String[] CATEGORIES = PayloadSizePolicy.codes("Categoria-", 20);

    /**
     * @param productId identificador del producto
     * @return información de catálogo correspondiente al identificador
     */
    public static CatalogInfoDTO generate(long productId) {
        return new CatalogInfoDTO(
                productId,
                PayloadSizePolicy.text("Producto", productId),
                PayloadSizePolicy.text("Descripcion del producto", productId),
                CATEGORIES[Math.floorMod(productId, CATEGORIES.length)]);
    }
}
