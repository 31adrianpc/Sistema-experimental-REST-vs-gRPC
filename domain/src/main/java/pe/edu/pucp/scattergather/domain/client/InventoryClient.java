package pe.edu.pucp.scattergather.domain.client;

import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;

/**
 * Acceso al worker de inventario.
 */
public interface InventoryClient {

    /**
     * Obtiene la información de inventario del producto indicado en la solicitud.
     *
     * @param request solicitud con el identificador del producto
     * @return información de inventario del producto
     */
    InventoryInfoDTO fetchInventoryInfo(ProductRequestDTO request);
}
