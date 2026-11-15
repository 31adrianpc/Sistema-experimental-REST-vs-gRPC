package pe.edu.pucp.scattergather.rest.catalog.web;

import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.generator.CatalogInfoGenerator;

/**
 * Expone catalog-service por HTTP/REST.
 *
 * <p>Retorna nombre, descripcion y categoria del producto.
 *
 * <p>Cascarón delgado, sin lógica propia: recibe la solicitud, delega en el generador de
 * {@code domain} y devuelve el resultado. Toda la lógica vive en el módulo compartido, de
 * modo que el worker gRPC equivalente ejecutará exactamente el mismo código y solo
 * cambiará la forma de exponerlo.
 *
 * <p>La ruta debe coincidir con la que usa el cliente del orquestador.
 */
@RestController
@RequestMapping("/api/catalog")
public class CatalogController {

    private final CatalogInfoGenerator generator;

    public CatalogController(CatalogInfoGenerator generator) {
        this.generator = generator;
    }

    @PostMapping(path = "/info",
            consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public CatalogInfoDTO info(@RequestBody ProductRequestDTO request) {
        return generator.generate(request.productId());
    }
}
