package pe.edu.pucp.scattergather.domain.orchestration;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.verifyNoMoreInteractions;
import static org.mockito.Mockito.when;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Executor;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import pe.edu.pucp.scattergather.domain.client.CatalogClient;
import pe.edu.pucp.scattergather.domain.client.InventoryClient;
import pe.edu.pucp.scattergather.domain.client.PricingClient;
import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;

/**
 * Pruebas del algoritmo scatter-gather con los tres clientes simulados.
 *
 * <p>Estas pruebas verifican el contrato del orquestador, no su concurrencia. Con mocks no
 * hay entrada/salida real: las tres llamadas retornan de inmediato, de modo que un executor
 * de verdad no demostraría paralelismo y sí introduciría no determinismo. El solapamiento
 * real de las tres llamadas se verifica contra los servicios en ejecución, en la segunda
 * parte de WP 2.2.
 */
@ExtendWith(MockitoExtension.class)
class ScatterGatherOrchestratorTest {

    private static final long PRODUCT_ID = 42L;
    private static final ProductRequestDTO SOLICITUD = new ProductRequestDTO(PRODUCT_ID);

    private static final CatalogInfoDTO CATALOGO =
            new CatalogInfoDTO(PRODUCT_ID, "Nombre del producto", "Descripcion larga", "Categoria-02");
    private static final InventoryInfoDTO INVENTARIO =
            new InventoryInfoDTO(PRODUCT_ID, 142, "Almacen-2");
    private static final PricingInfoDTO PRECIO =
            new PricingInfoDTO(PRODUCT_ID, 200.0, 0.25, 150.0);

    /**
     * Executor que ejecuta en el hilo llamante. Hace que el orden de las invocaciones sea
     * determinista y que un fallo de aserción apunte a la prueba y no a una carrera.
     */
    private static final Executor MISMO_HILO = Runnable::run;

    @Mock
    private CatalogClient catalogClient;
    @Mock
    private InventoryClient inventoryClient;
    @Mock
    private PricingClient pricingClient;

    private ScatterGatherOrchestrator orchestrator;

    @BeforeEach
    void construirOrquestador() {
        orchestrator = new ScatterGatherOrchestrator(
                catalogClient, inventoryClient, pricingClient, MISMO_HILO,
                ScatterGatherRecorder.NO_OP, t -> false);
    }

    private void simularRespuestasCorrectas() {
        when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
        when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
        when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);
    }

    /**
     * Aserción central de todo este archivo: cada cliente se invocó <b>exactamente una
     * vez</b> y no hubo ninguna otra interacción con los mocks.
     *
     * <p>{@code times(1)} se escribe de forma explícita, aunque sea el valor por defecto de
     * {@code verify}, porque es lo que demuestra que <b>no hay reintentos</b>. CLAUDE.md los
     * prohíbe: un reintento silencioso enmascararía la tasa de error, que es criterio de
     * validez de las corridas. Dejarlo implícito haría que la propiedad más importante que
     * verifica esta clase quedara escrita como un descuido.
     *
     * <p>{@code verifyNoMoreInteractions} cierra el otro flanco: no basta con que no haya una
     * segunda llamada al mismo método, tampoco puede haberla a ningún otro.
     */
    private void verificarUnaSolaInvocacionPorCliente() {
        verify(catalogClient, times(1)).fetchCatalogInfo(SOLICITUD);
        verify(inventoryClient, times(1)).fetchInventoryInfo(SOLICITUD);
        verify(pricingClient, times(1)).fetchPricingInfo(SOLICITUD);
        verifyNoMoreInteractions(catalogClient, inventoryClient, pricingClient);
    }

    @Nested
    @DisplayName("Camino feliz")
    class CaminoFeliz {

        @Test
        @DisplayName("El resumen copia los nueve campos de la Tabla D.3")
        void copiaLosNueveCampos() {
            simularRespuestasCorrectas();

            ProductSummaryDTO resumen = orchestrator.aggregate(SOLICITUD);

            assertAll(
                    () -> assertEquals(PRODUCT_ID, resumen.productId()),
                    () -> assertEquals(CATALOGO.name(), resumen.name()),
                    () -> assertEquals(CATALOGO.description(), resumen.description()),
                    () -> assertEquals(CATALOGO.category(), resumen.category()),
                    () -> assertEquals(INVENTARIO.availableQuantity(), resumen.availableQuantity()),
                    () -> assertEquals(INVENTARIO.warehouse(), resumen.warehouse()),
                    () -> assertEquals(PRECIO.basePrice(), resumen.basePrice()),
                    () -> assertEquals(PRECIO.discount(), resumen.discount()),
                    () -> assertEquals(PRECIO.finalPrice(), resumen.finalPrice()));
        }

        @Test
        @DisplayName("Cada cliente se invoca exactamente una vez: no hay reintentos")
        void invocaCadaClienteExactamenteUnaVez() {
            simularRespuestasCorrectas();

            orchestrator.aggregate(SOLICITUD);

            verificarUnaSolaInvocacionPorCliente();
        }

        @Test
        @DisplayName("El resumen conserva el finalPrice recibido, aunque sea incoherente")
        void noRecalculaFinalPrice() {
            // 200,00 × (1 − 0,25) daría 150,00. Se entrega 999,99 a propósito: si el
            // orquestador recalculara, aquí aparecería 150,00. El cálculo pertenece a
            // pricing-service y a nadie más, conforme a la sección D.5.3 del Anexo D.
            PricingInfoDTO incoherente = new PricingInfoDTO(PRODUCT_ID, 200.0, 0.25, 999.99);
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(incoherente);

            ProductSummaryDTO resumen = orchestrator.aggregate(SOLICITUD);

            assertAll(
                    () -> assertEquals(999.99, resumen.finalPrice()),
                    () -> assertEquals(200.0, resumen.basePrice()),
                    () -> assertEquals(0.25, resumen.discount()));
        }
    }

    @Nested
    @DisplayName("Casos de fallo: la operación completa falla, sin respuestas parciales")
    class CasosDeFallo {

        @Test
        @DisplayName("Un cliente lanza excepción")
        void unClienteLanzaExcepcion() {
            RuntimeException fallo = new IllegalStateException("fallo de transporte simulado");
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenThrow(fallo);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            OrchestrationException ex = assertThrows(OrchestrationException.class,
                    () -> orchestrator.aggregate(SOLICITUD));

            // La causa original se conserva, en lugar de perderse al traducir el fallo.
            assertInstanceOf(IllegalStateException.class, ex.getCause());
            verificarUnaSolaInvocacionPorCliente();
        }

        @Test
        @DisplayName("Un cliente devuelve null, y no se sustituye por un valor por defecto")
        void unClienteDevuelveNull() {
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(null);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            assertThrows(OrchestrationException.class, () -> orchestrator.aggregate(SOLICITUD));

            verificarUnaSolaInvocacionPorCliente();
        }

        @Test
        @DisplayName("Un cliente responde con un productId distinto al solicitado")
        void unClienteRespondeConOtroProductId() {
            // Verificación de correspondencia exigida por la sección D.5.3 del Anexo D: la
            // respuesta es válida en sí misma, pero no corresponde a esta solicitud.
            InventoryInfoDTO deOtroProducto = new InventoryInfoDTO(PRODUCT_ID + 1, 142, "Almacen-2");
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(deOtroProducto);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            assertThrows(OrchestrationException.class, () -> orchestrator.aggregate(SOLICITUD));

            verificarUnaSolaInvocacionPorCliente();
        }

        @Test
        @DisplayName("Una solicitud sin productId falla antes de emitir ninguna llamada")
        void solicitudSinProductId() {
            assertThrows(OrchestrationException.class,
                    () -> orchestrator.aggregate(new ProductRequestDTO(null)));

            // Ni una sola llamada: el fallo ocurre antes del fan-out.
            verifyNoInteractions(catalogClient, inventoryClient, pricingClient);
        }
    }

    /**
     * Qué entrega el orquestador a {@link ScatterGatherRecorder} en cada desenlace.
     *
     * <p>Las pruebas de arriba usan el registrador vacío y siguen verificando lo mismo que
     * antes de instrumentar. Estas construyen un orquestador aparte, con un registrador que
     * anota cada llamada y un predicado que solo reconoce como vencimiento a
     * {@link VencimientoSimulado}. Con el executor del mismo hilo las ramas se ejecutan en
     * orden, de modo que también el orden de los fallos anotados es determinista.
     */
    @Nested
    @DisplayName("Punto de medición del fan-out: qué se entrega al registrador")
    class PuntoDeMedicion {

        /** Excepción que el predicado de estas pruebas reconoce como vencimiento de plazo. */
        private static final class VencimientoSimulado extends RuntimeException {

            private static final long serialVersionUID = 1L;

            VencimientoSimulado() {
                super("vencimiento de plazo simulado");
            }
        }

        /**
         * Registrador escrito a mano: anota cada llamada en el orden en que llega. No es
         * seguro entre hilos, y no lo necesita, porque estas pruebas corren en un solo hilo.
         */
        private static final class RegistradorDePrueba implements ScatterGatherRecorder {

            record Exito(long fanOut, long catalog, long inventory, long pricing) {
            }

            record FalloDeRama(Branch rama, FailureCause causa) {
            }

            final List<Exito> exitos = new ArrayList<>();
            final List<FalloDeRama> fallos = new ArrayList<>();
            int rechazadas;

            @Override
            public void recordSuccess(long fanOutNanos, long catalogNanos, long inventoryNanos, long pricingNanos) {
                exitos.add(new Exito(fanOutNanos, catalogNanos, inventoryNanos, pricingNanos));
            }

            @Override
            public void recordBranchFailure(Branch branch, FailureCause cause) {
                fallos.add(new FalloDeRama(branch, cause));
            }

            @Override
            public void recordRejectedRequest() {
                rechazadas++;
            }
        }

        private RegistradorDePrueba registrador;
        private ScatterGatherOrchestrator medido;

        @BeforeEach
        void construirOrquestadorMedido() {
            registrador = new RegistradorDePrueba();
            medido = new ScatterGatherOrchestrator(
                    catalogClient, inventoryClient, pricingClient, MISMO_HILO,
                    registrador, t -> t instanceof VencimientoSimulado);
        }

        @Test
        @DisplayName("Éxito: una sola entrega, con los cuatro tiempos")
        void exitoEntregaLosCuatroTiempos() {
            simularRespuestasCorrectas();

            medido.aggregate(SOLICITUD);

            assertEquals(1, registrador.exitos.size());
            assertTrue(registrador.fallos.isEmpty());
            assertEquals(0, registrador.rechazadas);

            RegistradorDePrueba.Exito exito = registrador.exitos.get(0);
            assertAll(
                    () -> assertTrue(exito.fanOut() > 0),
                    () -> assertTrue(exito.catalog() > 0),
                    () -> assertTrue(exito.inventory() > 0),
                    () -> assertTrue(exito.pricing() > 0),
                    // Cada rama transcurre entera entre las dos lecturas del fan-out.
                    () -> assertTrue(exito.fanOut() >= exito.catalog()),
                    () -> assertTrue(exito.fanOut() >= exito.inventory()),
                    () -> assertTrue(exito.fanOut() >= exito.pricing()));
        }

        @Test
        @DisplayName("La duración de una rama cubre lo que tarda su cliente")
        void laDuracionDeLaRamaCubreLoQueTardaSuCliente() {
            long veinteMilisegundos = TimeUnit.MILLISECONDS.toNanos(20);
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenAnswer(invocacion -> {
                // La espera se mide con el mismo reloj que lee el orquestador, en lugar de
                // confiar en que una sola pausa dure lo pedido: así el mínimo es exacto.
                long inicio = System.nanoTime();
                while (System.nanoTime() - inicio < veinteMilisegundos) {
                    Thread.sleep(1);
                }
                return INVENTARIO;
            });
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            medido.aggregate(SOLICITUD);

            RegistradorDePrueba.Exito exito = registrador.exitos.get(0);
            assertAll(
                    () -> assertTrue(exito.inventory() >= veinteMilisegundos),
                    () -> assertTrue(exito.fanOut() >= veinteMilisegundos));
        }

        @Test
        @DisplayName("Una excepción que el predicado reconoce se cuenta como TIMEOUT de su rama")
        void vencimientoSeCuentaComoTimeout() {
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenThrow(new VencimientoSimulado());

            assertThrows(OrchestrationException.class, () -> medido.aggregate(SOLICITUD));

            assertEquals(
                    List.of(new RegistradorDePrueba.FalloDeRama(Branch.PRICING, FailureCause.TIMEOUT)),
                    registrador.fallos);
            assertTrue(registrador.exitos.isEmpty());
            assertEquals(0, registrador.rechazadas);
        }

        @Test
        @DisplayName("Una excepción que el predicado no reconoce se cuenta como ERROR de su rama")
        void otroFalloSeCuentaComoError() {
            when(catalogClient.fetchCatalogInfo(SOLICITUD))
                    .thenThrow(new IllegalStateException("fallo de transporte simulado"));
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            assertThrows(OrchestrationException.class, () -> medido.aggregate(SOLICITUD));

            assertEquals(
                    List.of(new RegistradorDePrueba.FalloDeRama(Branch.CATALOG, FailureCause.ERROR)),
                    registrador.fallos);
            assertTrue(registrador.exitos.isEmpty());
            assertEquals(0, registrador.rechazadas);
        }

        @Test
        @DisplayName("Una respuesta nula se cuenta como INVALID_RESPONSE de su rama")
        void respuestaNulaSeCuentaComoRespuestaInvalida() {
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(null);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            assertThrows(OrchestrationException.class, () -> medido.aggregate(SOLICITUD));

            assertEquals(
                    List.of(new RegistradorDePrueba.FalloDeRama(Branch.INVENTORY, FailureCause.INVALID_RESPONSE)),
                    registrador.fallos);
            assertTrue(registrador.exitos.isEmpty());
            assertEquals(0, registrador.rechazadas);
        }

        @Test
        @DisplayName("Otro productId se cuenta como INVALID_RESPONSE de su rama")
        void otroProductIdSeCuentaComoRespuestaInvalida() {
            PricingInfoDTO deOtroProducto = new PricingInfoDTO(PRODUCT_ID + 1, 200.0, 0.25, 150.0);
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(deOtroProducto);

            assertThrows(OrchestrationException.class, () -> medido.aggregate(SOLICITUD));

            assertEquals(
                    List.of(new RegistradorDePrueba.FalloDeRama(Branch.PRICING, FailureCause.INVALID_RESPONSE)),
                    registrador.fallos);
            assertTrue(registrador.exitos.isEmpty());
            assertEquals(0, registrador.rechazadas);
        }

        @Test
        @DisplayName("Una solicitud sin productId se cuenta como rechazada, sin invocar a ningún cliente")
        void solicitudSinProductIdSeCuentaComoRechazada() {
            assertThrows(OrchestrationException.class,
                    () -> medido.aggregate(new ProductRequestDTO(null)));

            assertEquals(1, registrador.rechazadas);
            assertTrue(registrador.fallos.isEmpty());
            assertTrue(registrador.exitos.isEmpty());
            verifyNoInteractions(catalogClient, inventoryClient, pricingClient);
        }

        @Test
        @DisplayName("Si fallan dos clientes se cuentan dos fallos, uno por rama")
        void dosClientesFallanSeCuentanDosFallos() {
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenThrow(new VencimientoSimulado());
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenReturn(INVENTARIO);
            when(pricingClient.fetchPricingInfo(SOLICITUD))
                    .thenThrow(new IllegalStateException("fallo de transporte simulado"));

            assertThrows(OrchestrationException.class, () -> medido.aggregate(SOLICITUD));

            assertEquals(
                    List.of(
                            new RegistradorDePrueba.FalloDeRama(Branch.CATALOG, FailureCause.TIMEOUT),
                            new RegistradorDePrueba.FalloDeRama(Branch.PRICING, FailureCause.ERROR)),
                    registrador.fallos);
            assertTrue(registrador.exitos.isEmpty());
        }

        @Test
        @DisplayName("La rama relanza la misma excepción que lanzó el cliente, sin envolverla")
        void laRamaRelanzaLaMismaExcepcion() {
            RuntimeException fallo = new IllegalStateException("fallo de transporte simulado");
            when(catalogClient.fetchCatalogInfo(SOLICITUD)).thenReturn(CATALOGO);
            when(inventoryClient.fetchInventoryInfo(SOLICITUD)).thenThrow(fallo);
            when(pricingClient.fetchPricingInfo(SOLICITUD)).thenReturn(PRECIO);

            OrchestrationException ex = assertThrows(OrchestrationException.class,
                    () -> medido.aggregate(SOLICITUD));

            // Misma instancia, no una copia ni un envoltorio: registrar el fallo no altera lo
            // que awaitAll recibe y traduce.
            assertSame(fallo, ex.getCause());
        }
    }
}
