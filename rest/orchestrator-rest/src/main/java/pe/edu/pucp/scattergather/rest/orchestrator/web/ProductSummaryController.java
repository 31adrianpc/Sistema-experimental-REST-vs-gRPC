package pe.edu.pucp.scattergather.rest.orchestrator.web;

import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;
import pe.edu.pucp.scattergather.domain.orchestration.OrchestrationException;
import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherOrchestrator;

/**
 * Interfaz externa del sistema: el punto por el que entra la carga generada por k6.
 *
 * <p>Es HTTP/REST en las dos versiones del sistema, conforme a la sección D.3.4 del
 * Anexo D. Solo la comunicación interna con los workers cambia de protocolo.
 *
 * <p><b>La versión gRPC tiene una copia de esta clase, y debe seguir siéndolo.</b> No puede
 * compartirse: depende de Spring Web, y {@code domain} no puede depender de él. Es la parte
 * del camino que las dos versiones tienen que recorrer igual, de modo que cualquier cambio
 * en una de las dos clases debe aplicarse también a la otra.
 */
@RestController
@RequestMapping("/api/products")
public class ProductSummaryController {

    private final ScatterGatherOrchestrator orchestrator;

    public ProductSummaryController(ScatterGatherOrchestrator orchestrator) {
        this.orchestrator = orchestrator;
    }

    /**
     * Ejecuta el flujo scatter-gather para el producto solicitado.
     *
     * <p>El fallo se traduce a 502 aquí mismo, con un {@code try}/{@code catch} explícito,
     * en lugar de dejar escapar la excepción hacia el manejador de errores de Spring. La
     * razón no es de estilo: si la excepción escapara, el framework la registraría en el
     * log una vez por cada solicitud fallida, y eso es logging dentro de la ruta caliente.
     * Bajo carga, y justamente cuando empiezan los fallos, ese logging distorsionaría las
     * mediciones de CPU y de tiempo de respuesta.
     *
     * <p>La respuesta de error no lleva cuerpo. El detalle del fallo no le sirve al
     * generador de carga, que solo contabiliza el código de estado, y serializarlo sería
     * trabajo adicional en la ruta medida.
     *
     * @param request solicitud con el identificador del producto
     * @return 200 con el resumen consolidado, o 502 sin cuerpo si la orquestación falla
     */
    @PostMapping(path = "/summary",
            consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<ProductSummaryDTO> summarize(@RequestBody ProductRequestDTO request) {
        try {
            return ResponseEntity.ok(orchestrator.aggregate(request));
        } catch (OrchestrationException ex) {
            return ResponseEntity.status(HttpStatus.BAD_GATEWAY).build();
        }
    }
}
