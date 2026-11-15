package pe.edu.pucp.scattergather.grpc.inventory.service;

import io.grpc.stub.StreamObserver;

import org.springframework.grpc.server.service.GrpcService;

import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.generator.InventoryInfoGenerator;
import pe.edu.pucp.scattergather.grpc.proto.InventoryInfo;
import pe.edu.pucp.scattergather.grpc.proto.InventoryServiceGrpc;
import pe.edu.pucp.scattergather.grpc.proto.ProductRequest;
import pe.edu.pucp.scattergather.grpc.proto.conversion.ProtobufConverter;

/**
 * Expone inventory-service por gRPC.
 *
 * <p>Retorna inventario: retorna cantidad disponible y almacén.
 *
 * <p>Cascarón delgado, sin lógica propia, con la forma de {@code InventoryController} de la versión
 * REST: convierte la solicitud a DTO, delega en el generador de {@code domain} y convierte el
 * resultado a mensaje. Las dos conversiones son las que en la versión REST hace Jackson, de
 * modo que las dos versiones materializan los mismos DTO en cada frontera.
 *
 * <p>Sin validación del {@code productId} y sin logging en la ruta de la solicitud, igual que
 * en REST.
 *
 * <p><b>Sin comprobaciones de cancelación, deliberadamente.</b> gRPC propaga el deadline del
 * cliente al servidor, y el worker podría consultar si la llamada fue cancelada para abandonar
 * el trabajo. No lo hace, para que en las dos versiones el worker complete su trabajo aunque el
 * cliente ya se haya rendido: en REST no hay forma de enterarse. Si la llamada fue cancelada,
 * grpc-java descarta en silencio la respuesta de una llamada unaria. Ver la entrada 16 de
 * {@code docs/decisiones-pendientes.md}.
 */
@GrpcService
public class InventoryGrpcService extends InventoryServiceGrpc.InventoryServiceImplBase {

    private final InventoryInfoGenerator generator;

    public InventoryGrpcService(InventoryInfoGenerator generator) {
        this.generator = generator;
    }

    @Override
    public void info(ProductRequest request, StreamObserver<InventoryInfo> responseObserver) {
        ProductRequestDTO dto = ProtobufConverter.toDto(request);
        responseObserver.onNext(ProtobufConverter.toMessage(generator.generate(dto.productId())));
        responseObserver.onCompleted();
    }
}
