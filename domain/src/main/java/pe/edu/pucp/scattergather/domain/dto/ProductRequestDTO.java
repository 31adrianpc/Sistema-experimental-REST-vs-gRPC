package pe.edu.pucp.scattergather.domain.dto;

/**
 * Solicitud de entrada al sistema.
 *
 * <p>El generador de carga la envía al orquestador, y el orquestador la reenvía sin
 * cambios a los tres workers, dado que los tres requieren únicamente el identificador
 * del producto.
 *
 * @param productId identificador del producto solicitado
 */
public record ProductRequestDTO(Long productId) {
}
