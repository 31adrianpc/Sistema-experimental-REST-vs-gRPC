package pe.edu.pucp.scattergather.metrics;

import java.lang.management.ManagementFactory;
import java.lang.management.MemoryMXBean;
import java.util.Locale;
import java.util.Objects;
import java.util.concurrent.TimeUnit;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.Gauge;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import io.micrometer.core.instrument.binder.BaseUnits;

import pe.edu.pucp.scattergather.domain.orchestration.Branch;
import pe.edu.pucp.scattergather.domain.orchestration.FailureCause;
import pe.edu.pucp.scattergather.domain.orchestration.ScatterGatherRecorder;

/**
 * Implementación de {@link ScatterGatherRecorder} con Micrometer: acumula las medidas del
 * punto de medición interno del fan-out (P2) en un registro de medidores.
 *
 * <p><b>Medidores.</b> Son exactamente estos, y ninguno más:
 *
 * <ul>
 *   <li>{@code scattergather.fanout}, temporizador: duración del fan-out de cada solicitud
 *       servida correctamente, desde antes de emitir la primera llamada hasta que terminan
 *       las tres.</li>
 *   <li>{@code scattergather.branch}, temporizador con la etiqueta {@code branch}
 *       ({@code catalog}, {@code inventory}, {@code pricing}): duración de cada rama de esas
 *       mismas solicitudes, desde que su tarea empieza a ejecutarse hasta que el cliente
 *       retorna.</li>
 *   <li>{@code scattergather.failures}, contador con las etiquetas {@code branch} y
 *       {@code cause} ({@code timeout}, {@code error}, {@code invalid_response}): ramas
 *       fallidas. Cuenta ramas, no solicitudes.</li>
 *   <li>{@code scattergather.rejected}, contador: solicitudes rechazadas por no traer
 *       {@code productId}, que no llegan a emitir ninguna llamada.</li>
 *   <li>{@code scattergather.heap.used} y {@code scattergather.heap.committed}, indicadores
 *       en bytes: memoria del heap en uso y reservada, leídas de
 *       {@link MemoryMXBean#getHeapMemoryUsage()} en el momento de cada lectura del
 *       registro, no por solicitud. Cada indicador hace su propia lectura, de modo que los dos
 *       valores de una misma exposición pueden corresponder a instantes ligeramente
 *       distintos.</li>
 * </ul>
 *
 * <p>Los temporizadores no publican histogramas ni percentiles: la media sale de la suma y el
 * recuento acumulados, y los percentiles, del generador de carga. Exponen además el máximo
 * reciente, que Micrometer calcula sobre una ventana deslizante.
 *
 * <p><b>Todo se registra en el constructor</b>, antes de la primera solicitud, y con valor
 * cero. La regla de registros esperados de la sección H.5.4 del anexo H exige que cada serie
 * tenga una lectura en cada muestreo: un contador que se creara con el primer fallo tendría
 * menos lecturas que las esperadas, y uno que nunca se incrementara no tendría ninguna.
 * Registrar todo al construir es lo que hace que el conjunto de series sea fijo y conocido de
 * antemano.
 *
 * <p><b>Ruta caliente.</b> Los tres métodos de registro se invocan en cada solicitud. Solo
 * consultan tablas que el constructor dejó llenas y actualizan medidores de Micrometer, que
 * acumulan en memoria y admiten invocaciones concurrentes. No hay entrada/salida, ni logging,
 * ni creación de medidores, ni excepciones.
 */
public final class MicrometerScatterGatherRecorder implements ScatterGatherRecorder {

    static final String FANOUT = "scattergather.fanout";
    static final String BRANCH = "scattergather.branch";
    static final String FAILURES = "scattergather.failures";
    static final String REJECTED = "scattergather.rejected";
    static final String HEAP_USED = "scattergather.heap.used";
    static final String HEAP_COMMITTED = "scattergather.heap.committed";

    static final String BRANCH_TAG = "branch";
    static final String CAUSE_TAG = "cause";

    private final Timer fanOutTimer;

    /** Temporizador de cada rama, indexado por {@link Branch#ordinal()}. */
    private final Timer[] branchTimers;

    /**
     * Contador de cada combinación de rama y causa, indexado por {@link Branch#ordinal()} y
     * {@link FailureCause#ordinal()}. Se llena entero en el constructor y no cambia después.
     */
    private final Counter[][] failureCounters;

    private final Counter rejectedCounter;

    public MicrometerScatterGatherRecorder(MeterRegistry registry) {
        Objects.requireNonNull(registry, "registry");

        this.fanOutTimer = Timer.builder(FANOUT)
                .description("Duración del fan-out de las solicitudes servidas")
                .register(registry);

        Branch[] branches = Branch.values();
        FailureCause[] causes = FailureCause.values();

        this.branchTimers = new Timer[branches.length];
        this.failureCounters = new Counter[branches.length][causes.length];
        for (Branch branch : branches) {
            branchTimers[branch.ordinal()] = Timer.builder(BRANCH)
                    .description("Duración de cada rama del fan-out en las solicitudes servidas")
                    .tag(BRANCH_TAG, tagValue(branch))
                    .register(registry);
            for (FailureCause cause : causes) {
                failureCounters[branch.ordinal()][cause.ordinal()] = Counter.builder(FAILURES)
                        .description("Ramas fallidas, por rama y causa")
                        .tag(BRANCH_TAG, tagValue(branch))
                        .tag(CAUSE_TAG, tagValue(cause))
                        .register(registry);
            }
        }

        this.rejectedCounter = Counter.builder(REJECTED)
                .description("Solicitudes rechazadas por no traer productId")
                .register(registry);

        // El MemoryMXBean es único en la JVM. La referencia fuerte evita que el indicador
        // dependa de que otro objeto lo mantenga vivo: con la débil, que es la opción por
        // defecto de Micrometer, el indicador pasaría a valer NaN si se recolectara.
        MemoryMXBean memory = ManagementFactory.getMemoryMXBean();
        Gauge.builder(HEAP_USED, memory, m -> m.getHeapMemoryUsage().getUsed())
                .description("Memoria del heap en uso")
                .baseUnit(BaseUnits.BYTES)
                .strongReference(true)
                .register(registry);
        Gauge.builder(HEAP_COMMITTED, memory, m -> m.getHeapMemoryUsage().getCommitted())
                .description("Memoria del heap reservada")
                .baseUnit(BaseUnits.BYTES)
                .strongReference(true)
                .register(registry);
    }

    @Override
    public void recordSuccess(long fanOutNanos, long catalogNanos, long inventoryNanos, long pricingNanos) {
        fanOutTimer.record(fanOutNanos, TimeUnit.NANOSECONDS);
        branchTimers[Branch.CATALOG.ordinal()].record(catalogNanos, TimeUnit.NANOSECONDS);
        branchTimers[Branch.INVENTORY.ordinal()].record(inventoryNanos, TimeUnit.NANOSECONDS);
        branchTimers[Branch.PRICING.ordinal()].record(pricingNanos, TimeUnit.NANOSECONDS);
    }

    @Override
    public void recordBranchFailure(Branch branch, FailureCause cause) {
        failureCounters[branch.ordinal()][cause.ordinal()].increment();
    }

    @Override
    public void recordRejectedRequest() {
        rejectedCounter.increment();
    }

    /**
     * Valor de etiqueta de una constante: su nombre en minúsculas, como {@code catalog} o
     * {@code invalid_response}. Se calcula solo en el constructor.
     */
    private static String tagValue(Enum<?> constant) {
        return constant.name().toLowerCase(Locale.ROOT);
    }
}
