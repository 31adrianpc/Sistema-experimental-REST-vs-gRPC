package pe.edu.pucp.scattergather.domain.client;

import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;

/**
 * Acceso al worker de precios.
 */
public interface PricingClient {

    /**
     * Obtiene la información de precio del producto indicado en la solicitud.
     *
     * @param request solicitud con el identificador del producto
     * @return información de precio del producto
     */
    PricingInfoDTO fetchPricingInfo(ProductRequestDTO request);
}
