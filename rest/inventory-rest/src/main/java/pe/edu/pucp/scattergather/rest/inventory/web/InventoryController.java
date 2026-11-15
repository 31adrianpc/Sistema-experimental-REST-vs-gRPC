package pe.edu.pucp.scattergather.rest.inventory.web;

import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.generator.InventoryInfoGenerator;

/**
 * Expone inventory-service por HTTP/REST.
 *
 * <p>Retorna cantidad disponible y almacen.
 *
 * <p>Cascarón delgado, sin lógica propia: recibe la solicitud, delega en el generador de
 * {@code domain} y devuelve el resultado. Toda la lógica vive en el módulo compartido, de
 * modo que el worker gRPC equivalente ejecutará exactamente el mismo código y solo
 * cambiará la forma de exponerlo.
 *
 * <p>La ruta debe coincidir con la que usa el cliente del orquestador.
 */
@RestController
@RequestMapping("/api/inventory")
public class InventoryController {

    private final InventoryInfoGenerator generator;

    public InventoryController(InventoryInfoGenerator generator) {
        this.generator = generator;
    }

    @PostMapping(path = "/info",
            consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public InventoryInfoDTO info(@RequestBody ProductRequestDTO request) {
        return generator.generate(request.productId());
    }
}
