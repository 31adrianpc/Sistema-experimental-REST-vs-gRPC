package pe.edu.pucp.scattergather.measurement.sizes;

import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import com.google.protobuf.MessageLite;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

import pe.edu.pucp.scattergather.domain.dto.CatalogInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.InventoryInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.PricingInfoDTO;
import pe.edu.pucp.scattergather.domain.dto.ProductSummaryDTO;
import pe.edu.pucp.scattergather.domain.generator.CatalogInfoGenerator;
import pe.edu.pucp.scattergather.domain.generator.InventoryInfoGenerator;
import pe.edu.pucp.scattergather.domain.generator.PayloadSizePolicy;
import pe.edu.pucp.scattergather.domain.generator.PricingInfoGenerator;
import pe.edu.pucp.scattergather.grpc.proto.CatalogInfo;
import pe.edu.pucp.scattergather.grpc.proto.InventoryInfo;
import pe.edu.pucp.scattergather.grpc.proto.PricingInfo;
import pe.edu.pucp.scattergather.grpc.proto.conversion.ProtobufConverter;

/**
 * Tamaño exacto del cuerpo de cada mensaje interno, en los dos formatos (tarea 5.3.1).
 *
 * <p>Para cada nivel de payload y cada uno de los diez identificadores del conjunto de referencia
 * de e2e, genera las tres respuestas de los workers con los generadores de {@code domain} y las
 * serializa como lo hace cada versión: con Jackson, como los workers REST, y con Protobuf, a
 * través de {@link ProtobufConverter}, como los workers gRPC. Escribe dos archivos en
 * {@code tamanos.salida} ({@code measurement/message-sizes/target/tamanos-mensajes/}):
 *
 * <ul>
 *   <li>{@code tamanos_mensajes.csv}: el tamaño de cada mensaje, por nivel, identificador, DTO y
 *       formato.</li>
 *   <li>{@code tamanos_mensajes_resumen.csv}: mínimo, media y máximo sobre los diez
 *       identificadores, por DTO, formato y nivel.</li>
 * </ul>
 *
 * <p><b>Qué se mide: el cuerpo del mensaje, nada más.</b> En JSON, los bytes UTF-8 que escribe
 * Jackson; en Protobuf, los del mensaje serializado. No incluye lo que añade cada transporte: en
 * REST, las cabeceras HTTP/1.1 y el troceado de {@code Transfer-Encoding: chunked} (entrada 8);
 * en gRPC, el prefijo de cinco bytes de cada mensaje, las cabeceras y tráileres comprimidos de
 * HTTP/2 y sus marcos. Sustituye a {@code data_received} de k6 para comparar las versiones:
 * {@code data_received} mide el tramo del orquestador a k6, que es HTTP/REST en las dos.
 *
 * <p>El mapeador es el {@code JsonMapper} por defecto de Jackson 3, el de la misma versión que
 * usan los workers REST. Que coincida con lo que escriben los workers desplegados se comprueba
 * aparte, contra sus respuestas (verificación de la tarea 5.3.1).
 */
class MessageSizesTest {

    private static final String[] LEVELS = {"pequeno", "mediano", "grande"};
    private static final String JSON = "json";
    private static final String PROTOBUF = "protobuf";

    private static final ObjectMapper MAPPER = JsonMapper.builder().build();

    /** Una medida: un mensaje de un DTO, en un formato, de un identificador y un nivel. */
    private record Size(String level, long productId, String dto, String format, int bytes) {
    }

    @Test
    @DisplayName("Calcula y escribe el tamaño de los mensajes internos en los dos formatos y los tres niveles")
    void calculaLosTamanos() throws IOException {
        Map<Long, ProductSummaryDTO> reference = reference();
        assertEquals(10, reference.size(), "el conjunto de referencia tiene diez identificadores");

        List<Size> sizes = new ArrayList<>();
        for (String level : LEVELS) {
            PayloadSizePolicy policy = PayloadSizePolicy.forLevel(level);
            CatalogInfoGenerator catalog = new CatalogInfoGenerator(policy);
            InventoryInfoGenerator inventory = new InventoryInfoGenerator(policy);
            for (long productId : reference.keySet()) {
                CatalogInfoDTO c = catalog.generate(productId);
                InventoryInfoDTO i = inventory.generate(productId);
                PricingInfoDTO p = PricingInfoGenerator.generate(productId);
                if (policy.delta() == 0) {
                    assertMatchesReference(reference.get(productId), c, i, p);
                }
                sizes.add(json(level, productId, "CatalogInfoDTO", c, CatalogInfoDTO.class));
                sizes.add(json(level, productId, "InventoryInfoDTO", i, InventoryInfoDTO.class));
                sizes.add(json(level, productId, "PricingInfoDTO", p, PricingInfoDTO.class));
                CatalogInfo cm = ProtobufConverter.toMessage(c);
                InventoryInfo im = ProtobufConverter.toMessage(i);
                PricingInfo pm = ProtobufConverter.toMessage(p);
                assertAll(
                        () -> assertEquals(c, ProtobufConverter.toDto(CatalogInfo.parseFrom(cm.toByteArray()))),
                        () -> assertEquals(i, ProtobufConverter.toDto(InventoryInfo.parseFrom(im.toByteArray()))),
                        () -> assertEquals(p, ProtobufConverter.toDto(PricingInfo.parseFrom(pm.toByteArray()))));
                sizes.add(protobuf(level, productId, "CatalogInfoDTO", cm));
                sizes.add(protobuf(level, productId, "InventoryInfoDTO", im));
                sizes.add(protobuf(level, productId, "PricingInfoDTO", pm));
            }
        }

        Path out = Path.of(System.getProperty("tamanos.salida", "target/tamanos-mensajes"));
        Files.createDirectories(out);
        writeDetail(out.resolve("tamanos_mensajes.csv"), sizes);
        writeSummary(out.resolve("tamanos_mensajes_resumen.csv"), sizes);
        System.out.println("Tamaños de los mensajes internos escritos en " + out.toAbsolutePath());
    }

    /** Con el nivel pequeno, los DTO generados son los del conjunto de referencia de R2. */
    private static void assertMatchesReference(ProductSummaryDTO expected, CatalogInfoDTO c,
            InventoryInfoDTO i, PricingInfoDTO p) {
        assertNotNull(expected);
        assertEquals(expected, new ProductSummaryDTO(c.productId(), c.name(), c.description(),
                c.category(), i.availableQuantity(), i.warehouse(), p.basePrice(), p.discount(),
                p.finalPrice()));
    }

    private static <T> Size json(String level, long productId, String dto, T value, Class<T> type) {
        byte[] bytes = MAPPER.writeValueAsBytes(value);
        assertEquals(value, MAPPER.readValue(bytes, type), "ida y vuelta en JSON, " + dto);
        return new Size(level, productId, dto, JSON, bytes.length);
    }

    private static Size protobuf(String level, long productId, String dto, MessageLite message) {
        int bytes = message.toByteArray().length;
        assertEquals(message.getSerializedSize(), bytes);
        return new Size(level, productId, dto, PROTOBUF, bytes);
    }

    /** Identificadores del conjunto de referencia de e2e, en su orden, con su resumen. */
    private static Map<Long, ProductSummaryDTO> reference() throws IOException {
        String path = System.getProperty("tamanos.referencia");
        assertNotNull(path, "falta tamanos.referencia, la ruta del conjunto de referencia de e2e");
        JsonNode root = MAPPER.readTree(Files.readString(Path.of(path)));
        Map<Long, ProductSummaryDTO> byId = new LinkedHashMap<>();
        for (JsonNode node : root.get("responses")) {
            ProductSummaryDTO dto = MAPPER.treeToValue(node, ProductSummaryDTO.class);
            byId.put(dto.productId(), dto);
        }
        return byId;
    }

    private static void writeDetail(Path path, List<Size> sizes) throws IOException {
        StringBuilder csv = new StringBuilder("payload,product_id,dto,formato,bytes\n");
        for (Size s : sizes) {
            csv.append(s.level()).append(',').append(s.productId()).append(',').append(s.dto())
                    .append(',').append(s.format()).append(',').append(s.bytes()).append('\n');
        }
        Files.writeString(path, csv, StandardCharsets.US_ASCII);
    }

    private static void writeSummary(Path path, List<Size> sizes) throws IOException {
        StringBuilder csv = new StringBuilder("dto,formato,payload,n,bytes_min,bytes_media,bytes_max\n");
        for (String dto : new String[] {"CatalogInfoDTO", "InventoryInfoDTO", "PricingInfoDTO"}) {
            for (String format : new String[] {JSON, PROTOBUF}) {
                for (String level : LEVELS) {
                    int[] values = sizes.stream()
                            .filter(s -> s.dto().equals(dto) && s.format().equals(format)
                                    && s.level().equals(level))
                            .mapToInt(Size::bytes).toArray();
                    long sum = 0;
                    int min = Integer.MAX_VALUE;
                    int max = Integer.MIN_VALUE;
                    for (int v : values) {
                        sum += v;
                        min = Math.min(min, v);
                        max = Math.max(max, v);
                    }
                    csv.append(String.format(Locale.ROOT, "%s,%s,%s,%d,%d,%.1f,%d%n", dto, format,
                            level, values.length, min, (double) sum / values.length, max));
                }
            }
        }
        Files.writeString(path, csv.toString().replace(System.lineSeparator(), "\n"),
                StandardCharsets.US_ASCII);
    }
}
