package pe.edu.pucp.scattergather.grpc.proto.conversion;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.grpc.proto.CatalogInfo;
import pe.edu.pucp.scattergather.grpc.proto.InventoryInfo;
import pe.edu.pucp.scattergather.grpc.proto.PricingInfo;
import pe.edu.pucp.scattergather.grpc.proto.ProductRequest;

/**
 * Conversión entre los mensajes Protobuf del contrato y los DTOs del dominio.
 *
 * <p>Es la conversión que la versión REST no tiene, porque Jackson traduce directamente
 * entre JSON y los records. Existe porque el dominio es independiente del protocolo, y
 * se acepta en la entrada 4 de {@code docs/decisiones-pendientes.md}, que fija además su
 * forma: copia directa campo a campo, sin librerías de mapeo ni capas intermedias. Es
 * trabajo de CPU dentro de la ruta medida, en las dos fronteras de cada llamada.
 *
 * <p>Dos métodos por tipo, uno en cada sentido: {@code toMessage} hacia Protobuf y
 * {@code toDto} hacia el dominio. El orquestador usa {@code toMessage} para la solicitud y
 * {@code toDto} para las respuestas; cada worker, al revés.
 *
 * <p>Sin tratamiento de nulos, deliberadamente. Hacia Protobuf, un campo nulo hace fallar
 * la conversión con {@link NullPointerException}: los setters generados no admiten nulos.
 * Hacia el dominio nunca aparece un nulo: con presencia implícita, un campo no
 * transmitido se lee como su valor cero.
 */
public final class ProtobufConverter {

    private ProtobufConverter() {
    }

    public static ProductRequest toMessage(ProductRequestDTO dto) {
        return ProductRequest.newBuilder()
                .setProductId(dto.productId())
                .build();
    }

    public static ProductRequestDTO toDto(ProductRequest message) {
        return new ProductRequestDTO(message.getProductId());
    }

    public static CatalogInfo toMessage(CatalogInfoDTO dto) {
        return CatalogInfo.newBuilder()
                .setProductId(dto.productId())
                .setName(dto.name())
                .setDescription(dto.description())
                .setCategory(dto.category())
                .build();
    }

    public static CatalogInfoDTO toDto(CatalogInfo message) {
        return new CatalogInfoDTO(
                message.getProductId(),
                message.getName(),
                message.getDescription(),
                message.getCategory());
    }

    public static InventoryInfo toMessage(InventoryInfoDTO dto) {
        return InventoryInfo.newBuilder()
                .setProductId(dto.productId())
                .setAvailableQuantity(dto.availableQuantity())
                .setWarehouse(dto.warehouse())
                .build();
    }

    public static InventoryInfoDTO toDto(InventoryInfo message) {
        return new InventoryInfoDTO(
                message.getProductId(),
                message.getAvailableQuantity(),
                message.getWarehouse());
    }

    public static PricingInfo toMessage(PricingInfoDTO dto) {
        return PricingInfo.newBuilder()
                .setProductId(dto.productId())
                .setBasePrice(dto.basePrice())
                .setDiscount(dto.discount())
                .setFinalPrice(dto.finalPrice())
                .build();
    }

    public static PricingInfoDTO toDto(PricingInfo message) {
        return new PricingInfoDTO(
                message.getProductId(),
                message.getBasePrice(),
                message.getDiscount(),
                message.getFinalPrice());
    }
}
