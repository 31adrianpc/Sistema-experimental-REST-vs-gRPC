package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.fail;

import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import pe.edu.pucp.scattergather.domain.generator.PayloadSizePolicy;

/**
 * Nivel de payload con el que se invocó la suite, y comprobación de que es el desplegado.
 *
 * <p>La suite se ejecuta contra un nivel por vez, el de {@code -De2e.payload}, sin valor por
 * defecto, igual que la variable de entorno de los workers. Sin la comprobación, la suite podría
 * verificar un nivel distinto del pedido sin advertirlo: la respuesta del orquestador no dice con
 * qué nivel se generó.
 *
 * <p>El nivel desplegado se lee en la línea de arranque que escriben catalog-service e
 * inventory-service, {@link PayloadSizePolicy#startupLine}, la misma que comprueba el registro de
 * ejecución. Un servicio reiniciado por {@link DegradedSystemIT} la escribe otra vez, de modo que
 * puede aparecer más de una: todas tienen que ser la esperada.
 */
final class DeployedPayload {

    static final String PROPIEDAD = "e2e.payload";

    /** Servicios que leen el nivel y escriben la línea de arranque. pricing no la lee. */
    private static final List<String> SERVICIOS = List.of("catalog-service", "inventory-service");

    private static final Pattern LINEA = Pattern.compile("Nivel de payload: etiqueta=(\\S*) delta=(\\S*)$",
            Pattern.MULTILINE);

    private static PayloadSizePolicy politica;

    private DeployedPayload() {
    }

    /**
     * Política del nivel pedido, ya comprobado contra el despliegue. Falla si falta la propiedad,
     * si no es un nivel o si el despliegue tiene otro.
     */
    static synchronized PayloadSizePolicy politica() {
        if (politica == null) {
            PayloadSizePolicy pedida = pedida();
            exigirQueSeaElDesplegado(pedida);
            politica = pedida;
        }
        return politica;
    }

    static boolean esPequeno() {
        return politica().delta() == 0;
    }

    private static PayloadSizePolicy pedida() {
        String nivel = System.getProperty(PROPIEDAD);
        if (nivel == null) {
            fail("""
                    Falta -D%s, sin valor por defecto: el nivel de payload del despliegue que se
                    verifica (pequeno, mediano o grande). Por ejemplo:
                      ./mvnw -B -Pe2e verify -D%s=pequeno
                    """.formatted(PROPIEDAD, PROPIEDAD));
        }
        try {
            return PayloadSizePolicy.forLevel(nivel);
        } catch (IllegalArgumentException e) {
            fail("-D" + PROPIEDAD + ": " + e.getMessage());
            throw e;
        }
    }

    private static void exigirQueSeaElDesplegado(PayloadSizePolicy pedida) {
        for (String servicio : SERVICIOS) {
            String registro = DockerCompose.registroDe(servicio);
            Matcher m = LINEA.matcher(registro);
            int lineas = 0;
            while (m.find()) {
                lineas++;
                if (!m.group().equals(pedida.startupLine())) {
                    fail("""
                            %s declara «%s», y la suite se invocó con -D%s=%s, que esperaba «%s».
                            Levanta el despliegue con ese nivel:
                              SCATTERGATHER_PAYLOAD=%s docker compose -f %s up -d --force-recreate
                            """.formatted(servicio, m.group(), PROPIEDAD, pedida.level(),
                            pedida.startupLine(), pedida.level(), DockerCompose.rutaDelArchivo()));
                }
            }
            if (lineas == 0) {
                fail(servicio + " no escribió la línea del nivel de payload en su registro");
            }
        }
    }
}
