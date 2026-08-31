/**
 * Objetos de transferencia de datos del sistema experimental.
 *
 * <p>Los nombres de las clases y de sus campos provienen de las Tablas D.2 y D.3 del
 * Anexo D (documento de diseño aprobado) y se reproducen exactamente. No deben
 * renombrarse, reordenarse ni ampliarse.
 *
 * <p>Todos los DTOs son {@code record} de Java: inmutables y sin lógica. La planitud del
 * {@link pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO} es una decisión de
 * control experimental documentada en la sección D.5.2 del Anexo D: anidar objetos o
 * introducir campos repetidos favorecería estructuralmente a Protobuf frente a JSON e
 * introduciría una variable fuera de control.
 */
package pe.edu.pucp.scattergather.domain.dto;
