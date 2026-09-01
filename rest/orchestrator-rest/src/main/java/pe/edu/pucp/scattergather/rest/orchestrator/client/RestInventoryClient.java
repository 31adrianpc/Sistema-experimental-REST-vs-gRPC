package pe.edu.pucp.scattergather.rest.orchestrator.client;

import org.springframework.http.MediaType;
import org.springframework.web.client.RestClient;

import pe.edu.pucp.scattergather.domain.client.InventoryClient;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;

/**
 * Implementación HTTP/REST de {@link InventoryClient}. Ver
 * {@link RestCatalogClient} para las notas de diseño, que aplican por igual.
 */
public class RestInventoryClient implements InventoryClient {

    /** Ruta del recurso en el worker. La URL base viene de configuración. */
    static final String PATH = "/api/inventory/info";

    private final RestClient restClient;

    public RestInventoryClient(RestClient restClient) {
        this.restClient = restClient;
    }

    @Override
    public InventoryInfoDTO fetchInventoryInfo(ProductRequestDTO request) {
        return restClient.post()
                .uri(PATH)
                .contentType(MediaType.APPLICATION_JSON)
                .accept(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(InventoryInfoDTO.class);
    }
}
