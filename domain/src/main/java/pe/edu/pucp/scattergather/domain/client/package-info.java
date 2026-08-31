/**
 * Interfaces de acceso a los workers desde el orquestador.
 *
 * <p>Cada interfaz declara una sola operación, que recibe un
 * {@link pe.edu.pucp.scattergather.domain.dto.ProductRequestDTO} y devuelve el DTO del
 * worker correspondiente. <b>Ninguna declara nada sobre cómo se hace la llamada</b>: ni
 * transporte, ni serialización, ni direcciones, ni excepciones propias de un protocolo.
 *
 * <p>Esta es la frontera exacta en la que las dos versiones del sistema divergen.
 * {@code orchestrator-rest} las implementa con {@code RestClient} y
 * {@code orchestrator-grpc} con stubs bloqueantes de gRPC; el algoritmo de
 * scatter-gather del paquete
 * {@link pe.edu.pucp.scattergather.domain.orchestration} depende únicamente de estas
 * tres interfaces y es idéntico en ambas versiones.
 */
package pe.edu.pucp.scattergather.domain.client;
