package pe.edu.pucp.scattergather.rest.orchestrator.client;

import org.springframework.http.MediaType;
import org.springframework.web.client.RestClient;

import pe.edu.pucp.scattergather.domain.client.PricingClient;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;

/**
 * Implementación HTTP/REST de {@link PricingClient}. Ver
 * {@link RestCatalogClient} para las notas de diseño, que aplican por igual.
 */
public class RestPricingClient implements PricingClient {

    /** Ruta del recurso en el worker. La URL base viene de configuración. */
    static final String PATH = "/api/pricing/info";

    private final RestClient restClient;

    public RestPricingClient(RestClient restClient) {
        this.restClient = restClient;
    }

    @Override
    public PricingInfoDTO fetchPricingInfo(ProductRequestDTO request) {
        return restClient.post()
                .uri(PATH)
                .contentType(MediaType.APPLICATION_JSON)
                .accept(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(PricingInfoDTO.class);
    }
}
