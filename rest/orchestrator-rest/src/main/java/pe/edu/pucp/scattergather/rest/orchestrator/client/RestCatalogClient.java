package pe.edu.pucp.scattergather.rest.orchestrator.client;

import org.springframework.http.MediaType;
import org.springframework.web.client.RestClient;

import pe.edu.pucp.scattergather.domain.client.CatalogClient;
import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;

/**
 * Implementación HTTP/REST de {@link CatalogClient}.
 *
 * <p>Cascarón delgado: traduce la operación del dominio a una llamada bloqueante y no
 * contiene lógica de negocio. La llamada es bloqueante a propósito; corre sobre un hilo
 * virtual, de modo que el bloqueo no consume un hilo de plataforma. Su equivalente en la
 * versión gRPC hará lo mismo con un stub bloqueante, y la única diferencia entre ambas
 * será el cuerpo de este método.
 */
public class RestCatalogClient implements CatalogClient {

    /** Ruta del recurso en el worker. La URL base viene de configuración. */
    static final String PATH = "/api/catalog/info";

    private final RestClient restClient;

    public RestCatalogClient(RestClient restClient) {
        this.restClient = restClient;
    }

    @Override
    public CatalogInfoDTO fetchCatalogInfo(ProductRequestDTO request) {
        return restClient.post()
                .uri(PATH)
                .contentType(MediaType.APPLICATION_JSON)
                .accept(MediaType.APPLICATION_JSON)
                .body(request)
                .retrieve()
                .body(CatalogInfoDTO.class);
    }
}
