package pe.edu.pucp.scattergather.grpc.pricing.service;

import io.grpc.stub.StreamObserver;

import org.springframework.grpc.server.service.GrpcService;

import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.generator.PricingInfoGenerator;
import pe.edu.pucp.scattergather.grpc.proto.PricingInfo;
import pe.edu.pucp.scattergather.grpc.proto.PricingServiceGrpc;
import pe.edu.pucp.scattergather.grpc.proto.ProductRequest;
import pe.edu.pucp.scattergather.grpc.proto.conversion.ProtobufConverter;

/**
 * Expone pricing-service por gRPC.
 *
 * <p>Retorna precios: retorna precio base, descuento y precio final.
 *
 * <p>Cascarón delgado, sin lógica propia, con la forma de {@code PricingController} de la versión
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
public class PricingGrpcService extends PricingServiceGrpc.PricingServiceImplBase {

    @Override
    public void info(ProductRequest request, StreamObserver<PricingInfo> responseObserver) {
        ProductRequestDTO dto = ProtobufConverter.toDto(request);
        responseObserver.onNext(ProtobufConverter.toMessage(PricingInfoGenerator.generate(dto.productId())));
        responseObserver.onCompleted();
    }
}
