# Pruebas de analysis/io.R: precisión completa de las tablas y lectura del dataset.

section("Tablas CSV con precisión completa")
tmp <- tempfile("io-")
dir.create(tmp)
values <- c(0.1, 1 / 3, pi * 1e-20, 1e300, -2.5, 123456789.123456789, 2^-1074, NA, 0,
            0.1 + 0.2)
df <- data.frame(x = values, s = c("a,b", "q\"t", "ninguna", rep("t", 7)),
                 n = seq_along(values), stringsAsFactors = FALSE)
path <- file.path(tmp, "t.csv")
write_csv_full(df, path)
back <- read.csv(path, colClasses = c("numeric", "character", "integer"), na.strings = "NA")
check("cada número vuelve idéntico al leerlo", identical(back$x, values))
check("los textos con coma o comillas vuelven idénticos", identical(back$s, df$s))
text <- readLines(path)
check("punto decimal y la representación más corta: 0.1 y 0.30000000000000004",
      any(startsWith(text, "0.1,")) && any(startsWith(text, "0.30000000000000004,")))
check("NA se escribe NA", any(grepl("^NA,", text)))
check_error("no sobrescribe un archivo existente", write_csv_full(df, path))
check("format_full: 15 cifras si bastan, 16 o 17 si no",
      format_full(0.1) == "0.1" && format_full(1 / 3) == "0.3333333333333333" &&
        format_full(0.1 + 0.2) == "0.30000000000000004")

section("Lectura del dataset")
good <- file.path(tmp, "good.csv")
sha <- make_synthetic_dataset(good, seed = 3)
data <- read_dataset(good, sha)
check("162 corridas, en orden de posición", nrow(data) == 162 && !is.unsorted(data$posicion))
check("factores con los niveles del diseño",
      identical(levels(data$version), VERSION_LEVELS) &&
        identical(levels(data$concurrencia), CONCURRENCY_LEVELS) &&
        identical(levels(data$payload), PAYLOAD_LEVELS))
check("sesion: tres niveles, en el orden de los bloques",
      nlevels(data$sesion) == 3 &&
        identical(levels(data$sesion), strrep(c("a", "b", "c"), 64)))
check_error("una SHA-256 distinta es un error", read_dataset(good, strrep("0", 64)))
raw <- read.csv(good, colClasses = "character", check.names = FALSE)
bad <- raw
bad$valida[5] <- "no"
p2 <- file.path(tmp, "invalid.csv")
write.csv(bad, p2, row.names = FALSE, quote = FALSE)
check_error("una corrida no válida es un error", read_dataset(p2, unname(tools::sha256sum(p2))))
p3 <- file.path(tmp, "unbalanced.csv")
write.csv(raw[-7, ], p3, row.names = FALSE, quote = FALSE)
check_error("un diseño desequilibrado es un error", read_dataset(p3, unname(tools::sha256sum(p3))))
check_error("un directorio de salida no vacío es un error", prepare_output_dir(tmp))
unlink(tmp, recursive = TRUE)
