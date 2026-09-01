package pe.edu.pucp.scattergather.domain.orchestration;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Ensambla el {@link ProductSummaryDTO} a partir de las tres respuestas de los workers.
 *
 * <p>Copia de campos, y nada más. No hay lógica de negocio aquí: en particular
 * {@code finalPrice} se copia tal como lo calculó pricing-service y <b>no se recalcula</b>,
 * conforme a la sección D.5.3 del Anexo D. Cualquier cómputo que se agregara en este punto
 * se sumaría por igual a las dos versiones del sistema, pero sería trabajo ajeno al
 * protocolo dentro de la ruta medida.
 *
 * <p>El origen de cada campo está fijado en la Tabla D.3: {@code productId} proviene de la
 * solicitud entrante, no de ninguna de las respuestas.
 */
public final class ProductSummaryAssembler {

    private ProductSummaryAssembler() {
    }

    /**
     * Construye el resumen del producto copiando los campos de las tres respuestas.
     *
     * @param request   solicitud original, de la que se toma el {@code productId}
     * @param catalog   respuesta del worker de catálogo
     * @param inventory respuesta del worker de inventario
     * @param pricing   respuesta del worker de precios
     * @return resumen consolidado del producto
     */
    public static ProductSummaryDTO assemble(
            ProductRequestDTO request,
            CatalogInfoDTO catalog,
            InventoryInfoDTO inventory,
            PricingInfoDTO pricing) {

        return new ProductSummaryDTO(
                request.productId(),
                catalog.name(),
                catalog.description(),
                catalog.category(),
                inventory.availableQuantity(),
                inventory.warehouse(),
                pricing.basePrice(),
                pricing.discount(),
                pricing.finalPrice());
    }
}
