package pe.edu.pucp.scattergather.domain.orchestration;

/**
 * Destino de las medidas del punto de medición interno del fan-out.
 *
 * <p>Esta interfaz recibe las medidas; no es quien mide. El reloj se lee en
 * {@link ScatterGatherOrchestrator}, que se compila una sola vez para las dos versiones del
 * sistema, de modo que la lectura es idéntica en ambas por construcción. Lo que cada versión
 * aporta es solo dónde se acumula lo medido.
 *
 * <p>Existe para que {@code domain} no dependa de Micrometer. {@code domain} está también en
 * el classpath de los workers, y la autoconfiguración de Spring Boot es condicional a lo que
 * hay en el classpath: una dependencia de medición añadida aquí llegaría a los ocho servicios
 * y podría activar en cada uno componentes que nadie pidió (corrección C1 de
 * {@code docs/decisiones-pendientes.md}). Cada orquestador implementa esta interfaz en su
 * propio módulo.
 *
 * <p><b>Contrato de las implementaciones.</b> Los tres métodos se invocan en la ruta de cada
 * solicitud, por lo que una implementación debe:
 *
 * <ul>
 *   <li>acumular en memoria, sin entrada/salida y sin logging;</li>
 *   <li>no lanzar excepciones: una excepción lanzada aquí sustituiría al resultado de la
 *       solicitud o a la excepción del cliente que se estaba registrando;</li>
 *   <li>admitir invocaciones concurrentes: {@link #recordBranchFailure} puede llegar desde el
 *       hilo de cada rama, y los otros dos métodos, desde el hilo de cada solicitud.</li>
 * </ul>
 *
 * <p><b>Qué se registra.</b>
 *
 * <ul>
 *   <li>Una solicitud servida correctamente, con {@link #recordSuccess}: una sola llamada con
 *       los cuatro tiempos.</li>
 *   <li>Una rama fallida, con {@link #recordBranchFailure}, por rama y causa:
 *       {@link FailureCause#TIMEOUT}, vencimiento de plazo de la llamada;
 *       {@link FailureCause#ERROR}, cualquier otro fallo de la llamada;
 *       {@link FailureCause#INVALID_RESPONSE}, respuesta nula o con otro
 *       {@code productId}.</li>
 *   <li>Una solicitud sin {@code productId}, con {@link #recordRejectedRequest}: no llega a
 *       emitir ninguna llamada, de modo que no es el fallo de ninguna rama.</li>
 * </ul>
 */
public interface ScatterGatherRecorder {

    /**
     * Registrador que no hace nada.
     */
    ScatterGatherRecorder NO_OP = new ScatterGatherRecorder() {

        @Override
        public void recordSuccess(long fanOutNanos, long catalogNanos, long inventoryNanos, long pricingNanos) {
        }

        @Override
        public void recordBranchFailure(Branch branch, FailureCause cause) {
        }

        @Override
        public void recordRejectedRequest() {
        }
    };

    /**
     * Registra los tiempos de una solicitud servida correctamente.
     *
     * @param fanOutNanos    duración del fan-out completo, en nanosegundos
     * @param catalogNanos   duración de la rama de catalog, en nanosegundos
     * @param inventoryNanos duración de la rama de inventory, en nanosegundos
     * @param pricingNanos   duración de la rama de pricing, en nanosegundos
     */
    void recordSuccess(long fanOutNanos, long catalogNanos, long inventoryNanos, long pricingNanos);

    /**
     * Registra el fallo de una rama. Cuenta ramas, no solicitudes: una solicitud en la que
     * fallan dos llamadas produce dos registros.
     *
     * @param branch rama que falló
     * @param cause  causa del fallo
     */
    void recordBranchFailure(Branch branch, FailureCause cause);

    /**
     * Registra una solicitud rechazada por no traer {@code productId}.
     */
    void recordRejectedRequest();
}
