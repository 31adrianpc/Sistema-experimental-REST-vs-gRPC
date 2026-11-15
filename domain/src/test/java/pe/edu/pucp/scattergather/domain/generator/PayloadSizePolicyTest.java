package pe.edu.pucp.scattergather.domain.generator;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.HUELLA_ANTERIOR_A_5_2_2;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.assertAsciiImprimible;
import static pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport.huellaDeLaSalida;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.FieldSource;
import org.junit.jupiter.params.provider.ValueSource;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;

class PayloadSizePolicyTest {

    @ParameterizedTest(name = "{0} → Δ = {1}")
    @CsvSource({"pequeno, 0", "mediano, 10000", "grande, 100000"})
    @DisplayName("La tabla de niveles es la de la tarea 5.2.2")
    void laTablaDeNivelesEsLaDecidida(String nivel, int delta) {
        // Prueba deliberadamente frágil, como la de la longitud de partida: los tres Δ son
        // parámetros del experimento (entrada 3 de docs/decisiones-pendientes.md), y cambiarlos
        // tiene que ser deliberado y visible.
        PayloadSizePolicy politica = PayloadSizePolicy.forLevel(nivel);
        assertAll(
                () -> assertEquals(nivel, politica.level()),
                () -> assertEquals(delta, politica.delta()));
    }

    @Test
    @DisplayName("Con el nivel pequeno, catálogo e inventario producen la misma salida que antes de la tarea 5.2.2")
    void elNivelPequenoNoCambiaNada() {
        PayloadSizePolicy pequeno = PayloadSizePolicy.forLevel("pequeno");
        assertEquals(HUELLA_ANTERIOR_A_5_2_2,
                huellaDeLaSalida(new CatalogInfoGenerator(pequeno), new InventoryInfoGenerator(pequeno)));
    }

    @Test
    @DisplayName("Con Δ = 0, los valores conocidos de dos identificadores son los de antes")
    void valoresConocidosConDeltaCero() {
        // Copiados de la salida de la revisión 8023451: complementan la huella con algo legible.
        PayloadSizePolicy cero = new PayloadSizePolicy(0);
        CatalogInfoDTO catalogo = new CatalogInfoGenerator(cero).generate(42L);
        InventoryInfoDTO inventario = new InventoryInfoGenerator(cero).generate(Long.MAX_VALUE);
        assertAll(
                () -> assertEquals(new CatalogInfoDTO(42L, "Producto 42 relleno determinista",
                        "Descripcion del producto 42 rell", "Categoria-02"), catalogo),
                () -> assertEquals(new InventoryInfoDTO(Long.MAX_VALUE, 107, "Almacen-7"), inventario));
    }

    @ParameterizedTest(name = "Δ = {0}")
    @FieldSource("pe.edu.pucp.scattergather.domain.generator.GeneratorTestSupport#DELTAS")
    @DisplayName("grow añade exactamente Δ caracteres ASCII al final, sin tocar el valor")
    void growAnadeDeltaCaracteres(int delta) {
        PayloadSizePolicy politica = new PayloadSizePolicy(delta);
        for (String valor : new String[] {"Almacen-3", "Descripcion del producto 7 relle", ""}) {
            String crecido = politica.grow(valor);
            assertAll(
                    () -> assertEquals(valor.length() + delta, crecido.length()),
                    () -> assertTrue(crecido.startsWith(valor)),
                    () -> assertAsciiImprimible("relleno", crecido.substring(valor.length())));
        }
    }

    @Test
    @DisplayName("El relleno es el mismo para cualquier valor: el contenido añadido no depende del campo")
    void elRellenoEsElMismoParaTodosLosValores() {
        PayloadSizePolicy politica = new PayloadSizePolicy(10_000);
        assertEquals(politica.grow("Almacen-0").substring(9),
                politica.grow("Descripcion del producto 1 relle").substring(32));
    }

    @Test
    @DisplayName("Con Δ = 0, grow devuelve el mismo valor")
    void growConDeltaCeroNoCambiaElValor() {
        String valor = "Almacen-4";
        assertSame(valor, new PayloadSizePolicy(0).grow(valor));
    }

    @Test
    @DisplayName("Un Δ negativo se rechaza")
    void rechazaUnDeltaNegativo() {
        assertThrows(IllegalArgumentException.class, () -> new PayloadSizePolicy(-1));
    }

    @ParameterizedTest(name = "«{0}»")
    @ValueSource(strings = {"", "base", "Mediano", "GRANDE", " pequeno", "pequeno ", "pequeño", "10000"})
    @DisplayName("Una etiqueta que no es un nivel se rechaza")
    void rechazaUnaEtiquetaInvalida(String etiqueta) {
        assertAll(
                () -> assertThrows(IllegalArgumentException.class, () -> PayloadSizePolicy.forLevel(etiqueta)),
                () -> assertThrows(IllegalStateException.class, () -> PayloadSizePolicy.fromValue(etiqueta)));
    }

    @Test
    @DisplayName("Sin la variable de entorno, la política no se crea: el servicio no arranca")
    void sinLaVariableNoHayPolitica() {
        IllegalStateException e = assertThrows(IllegalStateException.class, () -> PayloadSizePolicy.fromValue(null));
        assertTrue(e.getMessage().contains(PayloadSizePolicy.LEVEL_VARIABLE), e.getMessage());
    }

    @Test
    @DisplayName("fromEnvironment falla si la variable falta en el entorno de la prueba")
    void fromEnvironmentFallaSinLaVariable() {
        assumeTrue(System.getenv(PayloadSizePolicy.LEVEL_VARIABLE) == null,
                "la variable está definida en el entorno de la prueba");
        assertThrows(IllegalStateException.class, PayloadSizePolicy::fromEnvironment);
    }

    @Test
    @DisplayName("La variable se llama SCATTERGATHER_PAYLOAD y se lee con su valor exacto")
    void nombreDeLaVariable() {
        assertAll(
                () -> assertEquals("SCATTERGATHER_PAYLOAD", PayloadSizePolicy.LEVEL_VARIABLE),
                () -> assertEquals(10_000, PayloadSizePolicy.fromValue("mediano").delta()));
    }

    @Test
    @DisplayName("La línea de arranque tiene el formato fijo que lee el registro de ejecución")
    void lineaDeArranque() {
        assertAll(
                () -> assertEquals("Nivel de payload: etiqueta=pequeno delta=0",
                        PayloadSizePolicy.forLevel("pequeno").startupLine()),
                () -> assertEquals("Nivel de payload: etiqueta=grande delta=100000",
                        PayloadSizePolicy.forLevel("grande").startupLine()));
    }
}
