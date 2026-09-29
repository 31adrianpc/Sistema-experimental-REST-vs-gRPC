package pe.edu.pucp.scattergather.grpc.orchestrator.client;

import pe.edu.pucp.scattergather.domain.client.InventoryClient;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.grpc.proto.InventoryServiceGrpc.InventoryServiceBlockingStub;
import pe.edu.pucp.scattergather.grpc.proto.conversion.ProtobufConverter;

/**
 * Implementación gRPC de {@link InventoryClient}. Ver
 * {@link GrpcCatalogClient} para las notas de diseño, que aplican por igual.
 */
public class GrpcInventoryClient implements InventoryClient {

    private final InventoryServiceBlockingStub stub;

    public GrpcInventoryClient(InventoryServiceBlockingStub stub) {
        this.stub = stub;
    }

    @Override
    public InventoryInfoDTO fetchInventoryInfo(ProductRequestDTO request) {
        return ProtobufConverter.toDto(stub.info(ProtobufConverter.toMessage(request)));
    }
}
