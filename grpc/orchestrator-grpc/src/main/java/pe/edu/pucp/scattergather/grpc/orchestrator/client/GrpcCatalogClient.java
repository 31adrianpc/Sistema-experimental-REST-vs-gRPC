package pe.edu.pucp.scattergather.grpc.orchestrator.client;

import pe.edu.pucp.scattergather.domain.client.CatalogClient;
import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.grpc.proto.CatalogServiceGrpc.CatalogServiceBlockingStub;
import pe.edu.pucp.scattergather.grpc.proto.conversion.ProtobufConverter;

/**
 * Implementación gRPC de {@link CatalogClient}.
 *
 * <p>Cascarón delgado, con la misma forma que {@code RestCatalogClient} de la versión REST:
 * traduce la operación del dominio a una llamada bloqueante y no contiene lógica de
 * negocio. Convierte la solicitud a mensaje, llama con el stub bloqueante y convierte la
 * respuesta a DTO. La llamada corre sobre el hilo virtual del fan-out, de modo que el
 * bloqueo no consume un hilo de plataforma.
 *
 * <p>El deadline no se fija aquí. Lo añade, en cada llamada, el interceptor que el soporte
 * gRPC de Spring Boot registra en el canal a partir de
 * {@code spring.grpc.client.channel.catalog.default.deadline}.
 *
 * <p>Las excepciones del stub no se capturan: igual que en la versión REST, las traduce
 * {@code ScatterGatherOrchestrator#awaitAll} a {@code OrchestrationException}, conservando
 * la causa.
 */
public class GrpcCatalogClient implements CatalogClient {

    private final CatalogServiceBlockingStub stub;

    public GrpcCatalogClient(CatalogServiceBlockingStub stub) {
        this.stub = stub;
    }

    @Override
    public CatalogInfoDTO fetchCatalogInfo(ProductRequestDTO request) {
        return ProtobufConverter.toDto(stub.info(ProtobufConverter.toMessage(request)));
    }
}
