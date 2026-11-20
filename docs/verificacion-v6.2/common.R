# Funciones comunes de los guiones de la actividad V6.2 (docs/verificacion-v6.2.md).
#
# Los guiones solo leen: no escriben ningún archivo. Solo usan R base. Antes de leer nada
# comprueban la SHA-256 del dataset y la de cada archivo de results/r6/ frente a su manifiesto.
# Cada cifra se recalcula desde el valor completo del CSV y se redondea con round de R. El guion
# que carga este archivo define antes SCRIPT, su propia ruta.

REPO <- normalizePath(file.path(dirname(SCRIPT), "..", ".."))
RESULTS <- file.path(REPO, "results", "r6")
DATASET <- file.path(REPO, "dataset", "r6-dataset.csv")
DATASET_SHA256 <- "7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c"
MANIFEST_SHA256 <- "1ec84429f40e9870adcd6c483396dd30d0d0163de7ec810447a7386a6e84df37"

MINUS <- "−"
VARIABLES <- c("r_mediana_ms", "r_p99_ms", "x_200_por_s", "d_suma_servicios_ms",
               "mem_media_suma_servicios_mib", "fanout_media_ms")
PAYLOADS <- c(pequeno = "pequeño", mediano = "mediano", grande = "grande")
VERSIONS <- c(rest = "REST", grpc = "gRPC")

failures <- 0L

# Registra una comprobación y la escribe en la salida.
check <- function(label, ok, detail = "") {
  ok <- isTRUE(ok)
  if (!ok) failures <<- failures + 1L
  cat(if (ok) "OK   " else "FALLA", label, if (nzchar(detail)) paste("—", detail), "\n")
}

# Termina con código 0 si todas las comprobaciones se cumplen y con 1 si alguna falla.
finish <- function() {
  if (failures == 0L) cat("\nTodas las comprobaciones se cumplen.\n")
  else cat("\n", failures, " comprobaciones fallan.\n", sep = "")
  quit(status = if (failures == 0L) 0L else 1L)
}

sha256 <- function(path) unname(tools::sha256sum(path))

# Comprueba la SHA-256 del dataset, la del manifiesto y la de cada archivo de results/r6/.
check_inputs <- function() {
  check("SHA-256 de dataset/r6-dataset.csv", sha256(DATASET) == DATASET_SHA256)
  manifest <- file.path(RESULTS, "manifiesto.sha256")
  check("SHA-256 de results/r6/manifiesto.sha256", sha256(manifest) == MANIFEST_SHA256)
  lines <- readLines(manifest)
  digests <- sub("^([0-9a-f]{64})  .*$", "\\1", lines)
  paths <- sub("^[0-9a-f]{64}  ", "", lines)
  actual <- vapply(file.path(RESULTS, paths), sha256, "")
  check(sprintf("los %d archivos de results/r6/ cumplen el manifiesto", length(lines)),
        all(actual == digests))
}

read_result <- function(path) read.csv(file.path(RESULTS, path), stringsAsFactors = FALSE)

read_dataset <- function() read.csv(DATASET, stringsAsFactors = FALSE)

# Agrupa en miles con un espacio la parte entera de un número ya escrito con punto decimal.
group_thousands <- function(s) {
  negative <- startsWith(s, "-")
  parts <- strsplit(sub("^-", "", s), ".", fixed = TRUE)[[1]]
  integer <- parts[1]
  if (nchar(integer) >= 4) {
    integer <- gsub("(?<=\\d)(?=(\\d{3})+$)", " ", integer, perl = TRUE)
  }
  out <- if (length(parts) > 1) paste0(integer, ",", parts[2]) else integer
  paste0(if (negative) MINUS else "", out)
}

# Escribe x redondeado a d decimales, con coma decimal, signo menos tipográfico y, si plus, «+»
# delante de los positivos. Un valor que redondea a cero se escribe sin signo.
fmt <- function(x, d, plus = FALSE) {
  vapply(x, function(v) {
    r <- round(v, d)
    s <- sprintf("%.*f", max(d, 0), r)
    if (r == 0) s <- sub("^-", "", s)
    s <- group_thousands(s)
    if (plus && r > 0) s <- paste0("+", s)
    s
  }, "")
}

# Valor p: con tres decimales desde 0,001; por debajo, con dos cifras significativas y potencia de
# diez en superíndices.
fmt_p <- function(p) {
  superscript <- c("0" = "⁰", "1" = "¹", "2" = "²", "3" = "³",
                   "4" = "⁴", "5" = "⁵", "6" = "⁶", "7" = "⁷",
                   "8" = "⁸", "9" = "⁹", "-" = "⁻")
  vapply(p, function(v) {
    if (v >= 0.001) return(fmt(v, 3))
    e <- floor(log10(v))
    m <- round(v / 10^e, 1)
    if (m >= 10) { m <- m / 10; e <- e + 1 }
    paste0(sub(".", ",", sprintf("%.1f", m), fixed = TRUE), "·10",
           paste(superscript[strsplit(as.character(e), "")[[1]]], collapse = ""))
  }, "")
}

# Estadístico F: cuatro cifras significativas, con dos decimales como máximo.
fmt_f <- function(f) vapply(f, function(v) fmt(v, min(2, max(0, 3 - floor(log10(v))))), "")

# Lee un borrador en Markdown: sus líneas y su texto con los espacios y saltos de línea
# colapsados en un solo espacio, para buscar frases que el borrador parte en dos líneas.
read_draft <- function(path) {
  lines <- readLines(path, encoding = "UTF-8")
  list(lines = lines, text = gsub("\\s+", " ", paste(lines, collapse = " ")))
}

contains <- function(text, s) grepl(s, text, fixed = TRUE)

# Filas de datos de la tabla cuyo pie empieza por «**Tabla <id>.**», como listas de celdas.
table_rows <- function(lines, id) {
  i <- grep(paste0("^\\*\\*Tabla ", gsub(".", "\\.", id, fixed = TRUE), "\\.\\*\\*"), lines)
  if (length(i) != 1) stop("no se encuentra la Tabla ", id)
  j <- i + 1
  while (!startsWith(lines[j], "|")) j <- j + 1
  k <- j
  while (k <= length(lines) && startsWith(lines[k], "|")) k <- k + 1
  lapply(strsplit(lines[(j + 2):(k - 1)], "\\|"), function(z) trimws(z[-1]))
}

# Compara las filas de una tabla del borrador con las esperadas, celda a celda.
check_table <- function(lines, id, expected) {
  got <- table_rows(lines, id)
  ok <- length(got) == length(expected)
  for (i in seq_along(expected)) {
    e <- unname(expected[[i]])
    g <- if (i <= length(got)) got[[i]][seq_along(e)] else character(0)
    if (!identical(g, e)) {
      ok <- FALSE
      cat("      fila", i, "\n        borrador:", paste(g, collapse = " | "),
          "\n        esperado:", paste(e, collapse = " | "), "\n")
    }
  }
  check(sprintf("Tabla %s (%d filas)", id, length(expected)), ok)
}

# Comprueba que el borrador contiene una frase construida con las cifras recalculadas.
check_phrase <- function(text, phrase) check(paste0("«", phrase, "»"), contains(text, phrase))
