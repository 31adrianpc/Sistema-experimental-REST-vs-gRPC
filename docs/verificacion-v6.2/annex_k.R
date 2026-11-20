# Contraste del borrador del anexo K («Reporte de ejecución de la campaña experimental») con el
# repositorio (actividad V6.2).
#
# Solo lee. Comprueba:
# - la Tabla K.6, recalculada desde el dataset con la regla de cribado de H.6.8 (mediana del
#   escenario ± 3 MAD escaladas, mad de R con la constante 1,4826, intervalo cerrado): las
#   corridas, su versión, N y payload, y cada marca, con su lado y su distancia redondeada a dos
#   decimales; y los recuentos del texto;
# - la Tabla K.9, frente a las columnas del dataset;
# - la Tabla K.11 y las cifras de deriva del texto, frente a results/r6/memoria/pendientes.csv;
# - las duraciones de la Tabla K.3, desde sus horas;
# - las revisiones de la Tabla K.12 y las SHA-256 de la Tabla K.14, frente a git, a los archivos
#   versionados y a las verificaciones que las registran;
# - las cifras de control, frente al documento del repositorio que las registra.
# Termina con código 1 si alguna no coincide.
#
# Uso, desde la raíz del repositorio: Rscript docs/verificacion-v6.2/annex_k.R <anexo-k.md>

SCRIPT <- normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)))
source(file.path(dirname(SCRIPT), "common.R"), encoding = "UTF-8")

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("uso: Rscript docs/verificacion-v6.2/annex_k.R <anexo-k.md>")
draft <- read_draft(args[1])
K <- draft$lines
text <- draft$text
doc <- function(name) gsub("\\s+", " ", paste(readLines(file.path(REPO, name), encoding = "UTF-8"),
                                               collapse = " "))

check_inputs()
data <- read_dataset()

cat("\nK.5 Corridas marcadas\n")
ABBREVIATIONS <- c(X = "x_200_por_s", Rmed = "r_mediana_ms", R99 = "r_p99_ms",
                   D = "d_suma_servicios_ms", M = "mem_media_suma_servicios_mib",
                   F = "fanout_media_ms")
marks <- do.call(rbind, lapply(seq_len(nrow(data)), function(i) {
  same <- data$version == data$version[i] & data$concurrencia == data$concurrencia[i] &
    data$payload == data$payload[i]
  do.call(rbind, lapply(names(ABBREVIATIONS), function(a) {
    v <- ABBREVIATIONS[[a]]
    z <- (data[[v]][i] - median(data[[v]][same])) / mad(data[[v]][same])
    if (abs(z) > 3) data.frame(run = substr(data$id_corrida[i], 1, 8), row = i, abbr = a,
                               variable = v, z = z, order = match(a, names(ABBREVIATIONS)))
  }))
}))
side <- function(z) paste0(ifelse(z > 0, "↑", "↓"), " ", fmt(abs(z), 2))
expected <- lapply(split(marks, marks$run), function(x) {
  x <- x[order(x$order), ]
  r <- data[x$row[1], ]
  c(paste0("`", x$run[1], "`"), VERSIONS[[r$version]], as.character(r$concurrencia),
    PAYLOADS[[r$payload]], paste(paste(x$abbr, side(x$z)), collapse = "; "))
})
got <- table_rows(K, "K.6")
got_runs <- vapply(got, `[`, "", 1)
check_table(K, "K.6", unname(expected[match(gsub("`", "", got_runs), names(expected))]))
check("las corridas de la Tabla K.6 son las 35 que marca la regla",
      setequal(gsub("`", "", got_runs), names(expected)) && length(expected) == 35)
flagged <- data[data$cribado_marcada == "si", ]
dataset_marks <- unlist(Map(function(id, vars) paste(substr(id, 1, 8), strsplit(vars, ";")[[1]]),
                            flagged$id_corrida, flagged$cribado_variables))
check("las marcas recalculadas son las del dataset (cribado_marcada y cribado_variables)",
      setequal(dataset_marks, paste(marks$run, marks$variable)))
check_phrase(text, paste0("La regla marca ", length(expected), " corridas, con ", nrow(marks),
                          " marcas en ", 6 * nrow(data), " pares"))
by_variable <- table(factor(marks$abbr, levels = names(ABBREVIATIONS)))
check_phrase(text, paste0("las marcas son ", by_variable[["X"]], " en el *throughput*, ",
                          by_variable[["Rmed"]], " en la mediana del tiempo de respuesta, ",
                          by_variable[["F"]], " en el *fan-out*, ", by_variable[["D"]],
                          " en la demanda de CPU, ", by_variable[["R99"]], " en el percentil 99 y ",
                          by_variable[["M"]], " en la memoria"))
check_phrase(text, paste0("Hay ", sum(marks$z > 0), " marcas por encima de la mediana y ",
                          sum(marks$z < 0), " por debajo"))
scenario <- function(rows) unique(paste(data$version[rows], data$concurrencia[rows], data$payload[rows]))
with_marks <- scenario(unique(marks$row))
without <- setdiff(scenario(seq_len(nrow(data))), with_marks)
check("Catorce de los 18 escenarios tienen alguna marca; sin ninguna, gRPC 1 pequeño y REST 10 grande, 50 grande y 50 pequeño",
      length(with_marks) == 14 && contains(text, "Catorce de los 18 escenarios") &&
        setequal(without, c("grpc 1 pequeno", "rest 10 grande", "rest 50 grande", "rest 50 pequeno")))
check_phrase(text, paste0("P(|Z| > 3) ≈ ", fmt(100 * 2 * pnorm(-3), 2), " %, unas ",
                          fmt(6 * nrow(data) * 2 * pnorm(-3), 1), " marcas"))
check("r6-p0071 y r6-p0143, marcadas en las mismas tres variables y con los mismos lados",
      identical(marks[marks$run == "r6-p0071", c("abbr")], marks[marks$run == "r6-p0143", c("abbr")]) &&
        identical(sign(marks$z[marks$run == "r6-p0071"]), sign(marks$z[marks$run == "r6-p0143"])))

cat("\nK.5.3 Investigación\n")
investigation <- table_rows(K, "K.7")
counts <- as.integer(vapply(investigation[-length(investigation)], `[`, "", 3))
check("Tabla K.7: 32, 3, 9, 4, 48 y 2 comprobaciones, 98 en total, todas cumplidas",
      identical(counts, c(32L, 3L, 9L, 4L, 48L, 2L)) && sum(counts) == 98 &&
        all(vapply(investigation[-length(investigation)], function(r) r[4] == paste(r[3], "de", r[3]), TRUE)))
check_phrase(text, paste0("Se cumplen las ", group_thousands(as.character(35 * sum(counts))),
                          " comprobaciones"))
v622 <- doc("docs/verificacion-6.2.2.md")
check("verificacion-6.2.2.md registra 32/32, 3/3, 9/9, 4/4, 48/48 y 2/2, y 3 430 de 3 430",
      contains(v622, "32/32 | 3/3 | 9/9 | 4/4 | 48/48 | 2/2") &&
        contains(v622, "3 430 de 3 430 comprobaciones se cumplen"))

cat("\nK.6 Conjunto de datos\n")
groups <- table_rows(K, "K.9")
group_counts <- as.integer(vapply(groups, `[`, "", 2))
n <- names(data)
actual_groups <- c(
  10, sum(n %in% ABBREVIATIONS), sum(n %in% c("r_media_ms", "r_p90_ms", "r_p95_ms")),
  sum(grepl("^[ud]_(orquestador|catalogo|inventario|precios|k6|prometheus|lector)", n)),
  sum(grepl("^mem_(media|max)_(mib_|suma)", n) & n != "mem_media_suma_servicios_mib"),
  sum(grepl("^rama_", n)), sum(n %in% c("n_ef", "z_us")),
  sum(grepl("^(lecturas|pasadas)_excluidas", n)), sum(grepl("^mem_pendiente_", n)),
  sum(grepl("^cribado_", n)))
check("Tabla K.9: los grupos de columnas, frente al dataset",
      identical(group_counts, as.integer(actual_groups)) && sum(actual_groups) == ncol(data) &&
        identical(n[1:10], c("id_corrida", "version", "concurrencia", "payload", "replica",
                             "posicion", "bloque", "lista_sha256", "captura", "valida")),
      paste(actual_groups, collapse = " + "))
check_phrase(text, paste0(nrow(data), " filas, todas válidas y con captura, sin ningún valor ausente"))
check("162 válidas y con captura, sin NA ni celdas vacías",
      nrow(data) == 162 && all(data$valida == "si") && all(data$captura == "si") &&
        !anyNA(data) && !any(data == "", na.rm = TRUE))
check_phrase(text, paste0("Se comprobaron campo a campo: ",
                          group_thousands(as.character(nrow(data) * 57)), " campos"))

cat("\nK.7 Deriva de la memoria\n")
slopes <- read_result("memoria/pendientes.csv")
system <- slopes[slopes$componente == "sistema", ]
# Un mínimo negativo que redondea a cero se escribe con una cifra significativa, para conservar
# el signo (nota de la Tabla K.11).
signed <- function(x, d) if (x < 0 && round(x, d) == 0) fmt(x, -floor(log10(-x))) else fmt(x, d)
rows <- table_rows(K, "K.11")
check_table(K, "K.11", lapply(rows, function(r) {
  y <- system[VERSIONS[system$version] == r[1] & system$concurrencia == as.numeric(r[2]) &
                PAYLOADS[system$payload] == r[3], ]
  c(r[1:3], fmt(y$pendiente_mediana, 2),
    paste0("[", signed(y$pendiente_min, 2), "; ", fmt(y$pendiente_max, 2), "]"),
    fmt(y$pct_mediana, 3), paste0("[", signed(y$pct_min, 3), "; ", fmt(y$pct_max, 3), "]"))
}))
check("la Tabla K.11 cubre los 18 escenarios", length(rows) == 18)
check_phrase(text, "Los mínimos negativos se dan con más decimales para conservar el signo")
scenario_rows <- function(v, n, p) slopes$version == v & slopes$concurrencia == n & slopes$payload == p
three <- scenario_rows("grpc", 1, "pequeno") | scenario_rows("rest", 50, "grande") |
  scenario_rows("rest", 1, "mediano")
row_of <- function(v, n, p, c) slopes[scenario_rows(v, n, p) & slopes$componente == c, ]
g1 <- row_of("grpc", 1, "pequeno", "sistema")
check_phrase(text, paste0("con ", fmt(g1$pendiente_mediana, 1), " MiB/min (", fmt(g1$pct_mediana, 2),
                          " % por minuto)"))
workers <- slopes[scenario_rows("grpc", 1, "pequeno") & slopes$componente %in% c("catalogo", "inventario", "precios"), ]
check("los tres workers", nrow(workers) == 3)
check_phrase(text, paste0("de ", fmt(min(workers$pendiente_mediana), 2), " a ",
                          fmt(max(workers$pendiente_mediana), 2), " MiB/min cada uno (de un ",
                          fmt(min(workers$pct_mediana), 2), " % a un ",
                          fmt(max(workers$pct_mediana), 2), " % por minuto)"))
check_phrase(text, paste0("el orquestador aporta ", fmt(row_of("grpc", 1, "pequeno", "orquestador")$pendiente_mediana, 2),
                          " MiB/min"))
r50 <- row_of("rest", 50, "grande", "sistema")
o50 <- row_of("rest", 50, "grande", "orquestador")
check_phrase(text, paste0("con ", fmt(r50$pendiente_mediana, 1), " MiB/min (", fmt(r50$pct_mediana, 2),
                          " % por minuto). La aporta casi entera el orquestador, con ",
                          fmt(o50$pendiente_mediana, 1), " MiB/min (", fmt(o50$pct_mediana, 1),
                          " % por minuto)"))
r1 <- row_of("rest", 1, "mediano", "sistema")
p1 <- row_of("rest", 1, "mediano", "precios")
check_phrase(text, paste0("con ", fmt(r1$pendiente_mediana, 1), " MiB/min (", fmt(r1$pct_mediana, 2),
                          " % por minuto). La aporta pricing, con ", fmt(p1$pendiente_mediana, 1),
                          " MiB/min (", fmt(p1$pct_mediana, 1), " % por minuto)"))
rest15 <- slopes[!three & slopes$componente == "sistema", ]
check(paste0("en los otros 15, la mediana no llega al 0,2 % por minuto; la mayor, gRPC 50 grande, ",
             fmt(max(rest15$pct_mediana), 2), " %"),
      nrow(rest15) == 15 && max(rest15$pct_mediana) < 0.2 &&
        with(rest15[which.max(rest15$pct_mediana), ], version == "grpc" && concurrencia == 50 && payload == "grande") &&
        contains(text, paste0("*payload* grande, ", fmt(max(rest15$pct_mediana), 2), " %")))
top_run <- rest15[which.max(rest15$pct_max), ]
check_phrase(text, paste0("Algunas corridas sueltas llegan al ", fmt(top_run$pct_max, 2),
                          " % (gRPC con N = 1 y *payload* grande)"))
check("la corrida más alta de esos 15, gRPC con N = 1 y payload grande",
      top_run$version == "grpc" && top_run$concurrencia == 1 && top_run$payload == "grande")
services <- slopes[!three & slopes$componente != "sistema", ]
check_phrase(text, paste0("la mediana no pasa del ", fmt(max(services$pct_mediana), 2),
                          " % por minuto, y la corrida más alta llega al ", fmt(max(services$pct_max), 2), " %"))
check("REST con N = 50 y payload grande, la única no estacionaria",
      all(slopes$no_estacionaria[slopes$componente == "sistema"] ==
            ifelse(scenario_rows("rest", 50, "grande")[slopes$componente == "sistema"], "si", "no")))

cat("\nK.3 Sesiones\n")
plan <- doc("docs/plan-r6.md")
sessions <- table_rows(K, "K.3")
seconds <- function(s) sum(as.integer(strsplit(s, ":")[[1]]) * c(3600, 60, 1))
spans <- vapply(sessions, function(r) {
  seconds(sub(" .*", "", r[3])) - seconds(sub(" .*", "", r[2]))
}, 0)
written <- vapply(sessions, function(r) {
  p <- as.integer(regmatches(r[4], gregexpr("[0-9]+", r[4]))[[1]])
  sum(p * c(3600, 60, 1))
}, 0)
check("Tabla K.3: las duraciones, desde las horas", identical(spans, written),
      paste(spans, collapse = ", "))
check("Tabla K.3: horas, semillas y listas, las de plan-r6.md",
      all(vapply(sessions, function(r) contains(plan, paste0("| ", r[1], " | ", r[2], " | ", r[3])) &&
                   contains(plan, r[7]) && contains(plan, r[8]), TRUE)))
check(paste0("unas 12,1 h de máquina, unas 4 h 03 min por bloque (", fmt(sum(spans) / 3600, 2), " h; ",
             fmt(mean(spans) / 60, 1), " min)"),
      fmt(sum(spans) / 3600, 1) == "12,1" && round(mean(spans) / 60) == 243 &&
        contains(text, "unas 12,1 h de máquina, unas 4 h 03 min por bloque"))
overhead <- mean(spans) / 54 - 210
check(paste0("unos 60 s de sobrecarga media por corrida (", fmt(overhead, 1), " s)"),
      round(overhead, -1) == 60 && contains(text, "unos 60 s de sobrecarga media por corrida"))
check("R5: unas 11,3 h, con 40 s de sobrecarga por corrida, como registra plan-r6.md",
      contains(text, "R5 la había estimado en unas 11,3 h, con 40 s de sobrecarga") &&
        contains(plan, "Estimada en R5: unas 11,3 h de máquina, unas 3,75 h por bloque, con 40 s de sobrecarga por corrida"))

cat("\nK.8 Revisiones y sumas\n")
for (r in table_rows(K, "K.12")) {
  hash <- regmatches(r[1], regexpr("[0-9a-f]{7}", r[1]))
  status <- system2("git", c("-C", REPO, "cat-file", "-e", paste0(hash, "^{commit}")),
                    stdout = FALSE, stderr = FALSE)
  check(paste("la revisión", hash, "existe"), status == 0)
}
files <- c("`r6-block1.csv`" = "measurement/listas/r6-block1.csv",
           "`r6-block2.csv`" = "measurement/listas/r6-block2.csv",
           "`r6-block3.csv`" = "measurement/listas/r6-block3.csv",
           "Manifiesto de los datos crudos" = "docs/verificacion-6.2.1.sha256",
           "`dataset/r6-dataset.csv`" = "dataset/r6-dataset.csv",
           "`dataset/r6-diccionario.csv`" = "dataset/r6-diccionario.csv")
registered <- c(doc("docs/verificacion-6.2.1.md"), doc("docs/verificacion-6.2.3.md"))
for (r in table_rows(K, "K.14")) {
  digest <- gsub("`", "", r[2])
  if (r[1] %in% names(files)) {
    check(paste("SHA-256 de", files[[r[1]]]), sha256(file.path(REPO, files[[r[1]]])) == digest)
  } else {
    check(paste("SHA-256 de", r[1], "registrada en verificacion-6.2.1.md o 6.2.3.md"),
          any(contains(registered, digest)))
  }
}
manifest_lines <- length(readLines(file.path(REPO, "docs", "verificacion-6.2.1.sha256")))
check_phrase(text, paste0("manifiesto SHA-256 versionado de ", group_thousands(as.character(manifest_lines)),
                          " líneas"))
check("1 134 archivos: siete por corrida", 7 * nrow(data) == manifest_lines - 1 &&
        contains(text, "en 1 134 archivos: siete por corrida"))
check("12 partes, cuyas sumas MD5 se versionan",
      length(readLines(file.path(REPO, "docs", "verificacion-6.2.1.md5"))) == 12 &&
        contains(text, "se dividió en 12 partes"))

cat("\nCifras de control\n")
# Cada fila: la frase del borrador, el documento del repositorio y la frase de ese documento.
controls <- list(
  c("de 03:35 a 03:41", "docs/plan-r6.md", "03:35–03:41"),
  c("100 pruebas unitarias de `domain`", "docs/verificacion-6.1.1.md", "| Pruebas unitarias de `domain` | 100, 0 fallos | 100, 0 fallos | 100, 0 fallos |"),
  c("(`1cfd7398…`)", "docs/plan-r6.md", "jar `1cfd7398…`"),
  c("(`cc220afc…`)", "docs/plan-r6.md", "contenido `cc220afc…`"),
  c("1010 solicitudes por despliegue, todas con código 200", "docs/verificacion-6.1.1.md", "1010 solicitudes por despliegue, todas con 200"),
  c("mide 231, 20 231 y 200 231 B", "docs/verificacion-6.1.1.md", "mide 231, 20 231 y 200 231 B"),
  c("Las cinco capas de las dos imágenes son las mismas", "docs/verificacion-6.1.1.md", "las mismas 5, en el mismo orden"),
  c("Las diez imágenes", "docs/verificacion-6.1.1.md", "Las diez imágenes llevan la etiqueta de revisión"),
  c("(`c688445`)", "docs/plan-r6.md", "`domain` sin cambios desde `c688445`"),
  c("| 1 | 1–3 | 38 276 | 369,7 MiB | 8 |", "docs/plan-r6.md", "| 1 | 1–3 | 38 276 | 369,7 MiB | 8 |"),
  c("| 2 | 4–6 | 38 163 | 382,5 MiB | 1 |", "docs/plan-r6.md", "| 2 | 4–6 | 38 163 | 382,5 MiB | 1 |"),
  c("| 3 | 7–9 | 38 552 | 369,6 MiB | 4 |", "docs/plan-r6.md", "| 3 | 7–9 | 38 552 | 369,6 MiB | 4 |"),
  c("Mínimo de 38 163 (`r6-p0060`)", "docs/plan-r6.md", "Mínimo de 38 163 respuestas 200 en la fase de medición (`r6-p0060`)"),
  c("Margen mínimo de 369,6 MiB frente a 1 GiB, por `memory.current` (`r6-p0119`, orquestador)", "docs/plan-r6.md", "margen mínimo de memoria de 369,6 MiB respecto de 1 GiB, por `memory.current` (`r6-p0119`, orquestador)"),
  c("de 2,25 a 4,17 puntos porcentuales de utilización (`r6-p0023` y `r6-p0076`)", "docs/plan-r6.md", "de 2,25 a 4,17 puntos (`r6-p0023` y `r6-p0076`)"),
  c("excluye 13 lecturas, en 10 corridas: 3 del orquestador, 6 de catalog, 4 de inventory y ninguna de pricing", "docs/plan-r6.md", "13 en la serie, en 10 corridas —3 del orquestador, 6 de catalog, 4 de inventory y 0 de pricing—"),
  c("Solo 5 de ellas caen en la fase de medición, en 5 corridas distintas", "docs/plan-r6.md", "las lecturas de memoria excluidas en la fase, 5 en 5 corridas"),
  c("por encima de 55 s", "docs/plan-r6.md", "l_max − 5 = 55 s"),
  c("Las ocho comprobaciones de captura", "docs/verificacion-6.2.1.md", "sus ocho comprobaciones"),
  c("En una muestra de 18 corridas, una por escenario", "docs/verificacion-6.2.1.md", "En una muestra de 18 corridas La muestra tiene una corrida por celda"),
  c("escalada por 1,4826", "docs/verificacion-6.2.2.md", "1,4826"),
  c("Límite de memoria de catalog en 512 MiB", "docs/verificacion-6.2.2.md", "`memory.max` de catalog en 512 MiB"),
  c("k6 detenido, con código de salida 137", "docs/verificacion-6.2.2/negative_control.py", "137"),
  c("Una de cada 50 solicitudes con estado 500 (2 %)", "docs/verificacion-6.2.2.md", "Una de cada 50 solicitudes con estado 500 (2 %)"),
  c("se corrigió el origen de 21 filas", "docs/verificacion-6.2.3.md", "corrigió el origen de 21 filas"),
  c("Los 25 archivos que ya escribía el análisis de A2 no cambian", "docs/plan-r6.md", "los 25 archivos que escribía el análisis de A2 siguen idénticos byte a byte"),
  c("9 234 campos, ninguno distinto", "docs/verificacion-6.2.3.md", "162 × 57 = 9 234 campos"),
  c("Ocupan 22,5 GiB", "docs/plan-r6.md", "22,5 GiB exactos (24 180 551 680 B)"),
  c("Archivo completo de 12 480 303 787 B", "docs/verificacion-6.2.1.md", "12 480 303 787"),
  c("| Memoria USB | 18 nov 2026 |", "docs/verificacion-6.2.1.md", "USB | 18 nov 2026: las 12 partes"),
  c("cuenta institucional de la PUCP | 19 nov 2026 |", "docs/plan-r6.md", "se registró el 19 nov 2026"),
  c("error relativo máximo de 8,1·10⁻¹⁴", "docs/plan-r6.md", "error relativo máximo de 8,1·10⁻¹⁴"),
  c("con siete alteraciones deliberadas sobre una copia del conjunto de datos", "docs/plan-r6.md", "siete alteraciones deliberadas"),
  c("se aplicaron seis alteraciones deliberadas", "docs/plan-r6.md", "un control negativo de seis alteraciones"))
for (c in controls) {
  check(paste0("«", c[1], "» (", c[2], ")"), contains(text, c[1]) && contains(doc(c[2]), c[3]))
}
compose <- readLines(file.path(REPO, "deploy", "compose.common.yml"))
cpus <- function(set) { b <- as.integer(strsplit(set, "-")[[1]]); b[2] - b[1] + 1 }
cpusets <- sub('^\\s*cpuset: "(.*)"$', "\\1", grep("^\\s*cpuset:", compose, value = TRUE))
check("4 CPU en k6 (12-15) y en el orquestador (8-11), en compose.common.yml",
      all(c("8-11", "12-15") %in% cpusets) && cpus("8-11") == 4 && cpus("12-15") == 4 &&
        contains(text, "de 4 CPU tanto en k6 como en el orquestador"))

finish()
