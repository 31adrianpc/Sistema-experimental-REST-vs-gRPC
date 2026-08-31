package pe.edu.pucp.scattergather.domain.client;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;

/**
 * Acceso al worker de catálogo.
 */
public interface CatalogClient {

    /**
     * Obtiene la información de catálogo del producto indicado en la solicitud.
     *
     * @param request solicitud con el identificador del producto
     * @return información de catálogo del producto
     */
    CatalogInfoDTO fetchCatalogInfo(ProductRequestDTO request);
}
