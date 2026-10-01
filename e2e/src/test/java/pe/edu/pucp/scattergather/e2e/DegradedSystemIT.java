package pe.edu.pucp.scattergather.e2e;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.time.Duration;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * Casos 3 y 4: el sistema degradado falla de forma limpia.
 *
 * <p>Los 502 que estas pruebas esperan <b>son el comportamiento correcto</b>, no errores. Un
 * fallo de un worker debe hacer fallar la solicitud completa: sin reintentos, sin respuestas
 * parciales y sin valores por defecto.
 *
 * <p>Ambas pruebas degradan el despliegue y lo restauran después. Si una falla a mitad, el
 * método de limpieza deja igualmente el sistema operativo, para no arrastrar el daño a las
 * pruebas siguientes.
 */
class DegradedSystemIT {

    private static final String WORKER = "catalog-service";

    /** Debe superar el timeout de 10 s del orquestador, más el arranque de un contenedor. */
    private static final Duration LIMITE_RESTAURACION = Duration.ofSeconds(90);

    @BeforeAll
    static void comprobarDespliegue() {
        DeployedSystem.exigirSistemaLevantado();
    }

    @AfterEach
    void restaurarElDespliegue() {
        DockerCompose.descongelarSiHaceFalta(WORKER);
        DockerCompose.arrancar(WORKER);
        DeployedSystem.esperarDisponible(LIMITE_RESTAURACION);
    }

    @Test
    @DisplayName("Caso 3: con un worker detenido, el orquestador responde 502")
    void workerDetenido() {
        DockerCompose.detener(WORKER);

        // El orquestador no puede completar el fan-out y falla entero. No hay conexión
        // rechazada: en la red de Compose, el nombre de un servicio detenido deja de
        // resolver y su dirección anterior queda sin nadie que responda. Medido sobre
        // 1061a27, la versión REST espera el timeout completo antes del 502 y la gRPC falla
        // en unos 30 ms (entrada 30 de docs/decisiones-pendientes.md, escenario C). La
        // prueba solo exige el 502, que es lo que las dos versiones deben producir.
        DeployedSystem.exigirEstado(42L, 502);
    }

    @Test
    @DisplayName("Caso 4: con un worker congelado, el orquestador corta por timeout y responde 502")
    void workerCongelado() {
        // docker pause congela los procesos del contenedor, no su pila de red: la conexión
        // se establece y queda colgada sin respuesta. Es el escenario que ejercita el
        // timeout de lectura. En la versión REST, el caso 3 llega también al 502 por el
        // timeout, pero porque la conexión no llega a establecerse; aquí se establece.
        DockerCompose.congelar(WORKER);

        long inicio = System.nanoTime();
        DeployedSystem.exigirEstado(42L, 502);
        Duration transcurrido = Duration.ofNanos(System.nanoTime() - inicio);

        // La cota inferior es la que demuestra que fue el timeout configurado el que cortó,
        // y no un fallo inmediato: la solicitud tuvo que esperar cerca de los 10 s
        // declarados en scattergather.timeout. La cota superior demuestra que el orquestador
        // efectivamente corta y no se queda colgado indefinidamente.
        assertTrue(transcurrido.toMillis() >= 8_000,
                () -> "Respondió 502 en " + transcurrido.toMillis()
                        + " ms, demasiado pronto para venir del timeout de 10 s");
        assertTrue(transcurrido.toMillis() <= 25_000,
                () -> "Tardó " + transcurrido.toMillis() + " ms en cortar");

        System.out.println("Caso 4: el orquestador cortó a los " + transcurrido.toMillis() + " ms");
    }
}
