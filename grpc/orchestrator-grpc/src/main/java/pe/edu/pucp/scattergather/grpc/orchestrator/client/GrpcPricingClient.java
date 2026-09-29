package pe.edu.pucp.scattergather.grpc.orchestrator.client;

import pe.edu.pucp.scattergather.domain.client.PricingClient;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.grpc.proto.PricingServiceGrpc.PricingServiceBlockingStub;
import pe.edu.pucp.scattergather.grpc.proto.conversion.ProtobufConverter;

/**
 * Implementación gRPC de {@link PricingClient}. Ver
 * {@link GrpcCatalogClient} para las notas de diseño, que aplican por igual.
 */
public class GrpcPricingClient implements PricingClient {

    private final PricingServiceBlockingStub stub;

    public GrpcPricingClient(PricingServiceBlockingStub stub) {
        this.stub = stub;
    }

    @Override
    public PricingInfoDTO fetchPricingInfo(ProductRequestDTO request) {
        return ProtobufConverter.toDto(stub.info(ProtobufConverter.toMessage(request)));
    }
}
