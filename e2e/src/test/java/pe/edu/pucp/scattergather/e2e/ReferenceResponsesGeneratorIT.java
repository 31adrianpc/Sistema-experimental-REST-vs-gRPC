package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;

import tools.jackson.databind.node.ArrayNode;
import tools.jackson.databind.node.ObjectNode;

import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Caso 5: regenera el conjunto de respuestas de referencia a partir del sistema desplegado.
 *
 * <p>Desactivada salvo que se pida explícitamente con {@code -De2e.regenerate=true}. No es
 * una verificación, es la producción de un artefacto: dejarla activa haría que el archivo de
 * referencia se reescribiera en cada ejecución y que la prueba que lo valida se comparase
 * contra sí misma, que es justo lo contrario de lo que debe hacer.
 *
 * <p><b>Se genera desde la versión REST y no se regenera nunca desde la gRPC.</b> La versión
 * REST se construye y verifica primero, conforme al orden de trabajo de R2, y es la que fija
 * la referencia; la versión gRPC tiene que reproducirla, no redefinirla.
 *
 * <p>El archivo no lleva marca de tiempo, a propósito: así regenerarlo sobre un sistema que
 * no ha cambiado no produce ninguna diferencia en el control de versiones, y cualquier
 * cambio que aparezca es un cambio real de comportamiento.
 */
class ReferenceResponsesGeneratorIT {

    private static final Path SALIDA = Path.of(System.getProperty(
            "e2e.reference.out", "src/test/resources/reference/product-summary-reference.json"));

    @BeforeAll
    static void comprobarDespliegue() {
        DeployedSystem.exigirSistemaLevantado();
    }

    @Test
    @EnabledIfSystemProperty(named = "e2e.regenerate", matches = "true")
    @DisplayName("Regenera el conjunto de respuestas de referencia desde el sistema desplegado")
    void regenerar() throws IOException {
        // El archivo es el del nivel pequeno, el de R2. Con otro nivel se reescribiría con
        // respuestas de varios cientos de kilobytes que ReferenceResponsesIT no compara.
        assertTrue(DeployedPayload.esPequeno(),
                "El conjunto de referencia solo se regenera con -De2e.payload=pequeno");
        List<ProductSummaryDTO> respuestas = new ArrayList<>();
        for (long productId : ReferenceSet.IDENTIFICADORES) {
            respuestas.add(DeployedSystem.resumenDe(productId));
        }

        ObjectNode raiz = DeployedSystem.json().createObjectNode();
        raiz.put("generatedFrom", "rest");
        raiz.put("note", "Conjunto de respuestas de referencia del sistema experimental. "
                + "Generado desde la version REST y valido para las dos versiones: la version "
                + "gRPC debe reproducirlo campo por campo. La justificacion de los diez "
                + "identificadores esta en ReferenceSet.IDENTIFICADORES.");
        ArrayNode lista = raiz.putArray("responses");
        respuestas.forEach(r -> lista.add(DeployedSystem.json().valueToTree(r)));

        Files.createDirectories(SALIDA.getParent());
        Files.writeString(SALIDA,
                DeployedSystem.json().writerWithDefaultPrettyPrinter().writeValueAsString(raiz)
                        + System.lineSeparator());

        System.out.println("Conjunto de referencia escrito en " + SALIDA.toAbsolutePath()
                + " con " + respuestas.size() + " respuestas");
    }
}
