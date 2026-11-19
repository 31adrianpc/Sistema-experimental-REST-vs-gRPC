# Entrada y salida del análisis: lectura del dataset, escritura de tablas CSV y procedencia.

TEXT_COLUMNS <- c("id_corrida", "version", "payload", "lista_sha256", "captura", "valida",
                  "cribado_marcada", "cribado_variables")

# Lee el dataset consolidado de una serie y comprueba su SHA-256, que todas las corridas sean
# válidas y que cada combinación tenga el mismo número de réplicas. Los factores quedan con sus
# niveles en el orden del diseño; sesion es la lista_sha256, en el orden de los bloques.
read_dataset <- function(path, expected_sha256) {
  digest <- unname(tools::sha256sum(path))
  if (!identical(digest, expected_sha256)) {
    stop("la SHA-256 de ", path, " es ", digest, ", no ", expected_sha256)
  }
  header <- names(read.csv(path, nrows = 1, check.names = FALSE))
  classes <- ifelse(header %in% TEXT_COLUMNS, "character", "numeric")
  data <- read.csv(path, colClasses = classes, check.names = FALSE, na.strings = "NA",
                   encoding = "UTF-8")
  if (any(data$valida != "si")) stop("el dataset tiene corridas no válidas")
  data$version <- factor(data$version, levels = VERSION_LEVELS)
  data$concurrencia <- factor(as.character(as.integer(data$concurrencia)),
                              levels = CONCURRENCY_LEVELS)
  data$payload <- factor(data$payload, levels = PAYLOAD_LEVELS)
  if (anyNA(data[FACTORS])) stop("niveles de factor fuera del diseño")
  counts <- table(data$version, data$concurrencia, data$payload)
  if (length(unique(as.vector(counts))) != 1 || any(counts == 0)) {
    stop("el diseño no es equilibrado y completo")
  }
  sessions <- unique(data[order(data$bloque), c("bloque", "lista_sha256")])
  if (anyDuplicated(sessions$lista_sha256) || anyDuplicated(sessions$bloque)) {
    stop("bloque y lista_sha256 no se corresponden uno a uno")
  }
  data$sesion <- factor(data$lista_sha256, levels = sessions$lista_sha256)
  data[order(data$posicion), ]
}

# Representación decimal de cada número, con punto, la más corta de 15, 16 o 17 cifras
# significativas que, leída de nuevo, da exactamente el mismo número de doble precisión.
format_full <- function(x) {
  out <- rep("NA", length(x))
  ok <- !is.na(x)
  v <- x[ok]
  s <- sprintf("%.15g", v)
  for (digits in 16:17) {
    redo <- as.numeric(s) != v
    s[redo] <- sprintf(paste0("%.", digits, "g"), v[redo])
  }
  out[ok] <- s
  out
}

# Escribe una tabla en CSV, UTF-8, fin de línea \n y punto decimal, con los números en
# precisión completa (format_full). Entrecomilla solo los campos con coma, comillas o fin de
# línea. No sobrescribe.
write_csv_full <- function(df, path) {
  if (file.exists(path)) stop("ya existe, no se sobrescribe: ", path)
  cols <- lapply(df, function(col) {
    if (is.double(col)) format_full(col)
    else ifelse(is.na(col), "NA", as.character(col))
  })
  quote <- function(s) {
    need <- grepl("[\",\n]", s)
    s[need] <- paste0("\"", gsub("\"", "\"\"", s[need], fixed = TRUE), "\"")
    s
  }
  lines <- c(paste(quote(names(df)), collapse = ","),
             if (nrow(df)) do.call(paste, c(lapply(cols, quote), sep = ",")))
  con <- file(path, open = "wb")
  on.exit(close(con))
  writeLines(enc2utf8(lines), con, sep = "\n", useBytes = TRUE)
  invisible(path)
}

# Crea el directorio de resultados. Se niega si existe y no está vacío: los resultados de una
# ejecución no se mezclan con los de otra.
prepare_output_dir <- function(path) {
  if (dir.exists(path) && length(list.files(path, all.files = TRUE, no.. = TRUE))) {
    stop("el directorio de resultados existe y no está vacío: ", path)
  }
  dir.create(path, recursive = TRUE, showWarnings = FALSE)
  for (sub in c("descriptivo", "escala", "diagnostico", "inferencia", "sensibilidad", "memoria")) {
    dir.create(file.path(path, sub), showWarnings = FALSE)
  }
  normalizePath(path)
}

git_output <- function(repo, args) {
  out <- tryCatch(system2("git", c("-C", shQuote(repo), args), stdout = TRUE, stderr = FALSE),
                  error = function(e) NA_character_, warning = function(w) NA_character_)
  out
}

# Procedencia de la ejecución, sin marcas de tiempo, para que dos ejecuciones sobre la misma
# revisión y el mismo dataset escriban los mismos archivos.
provenance <- function(repo, dataset_path, dataset_sha256) {
  head <- git_output(repo, c("rev-parse", "HEAD"))
  status <- git_output(repo, c("status", "--porcelain"))
  data.frame(
    clave = c("dataset", "dataset_sha256", "revision", "arbol_limpio_al_empezar",
              "r_version", "mass_version"),
    valor = c(dataset_path, dataset_sha256,
              if (length(head) == 1 && !is.na(head)) head else "no obtenida",
              if (length(status) && anyNA(status)) "no obtenido" else yes_no(!length(status)),
              R.version.string, as.character(packageVersion("MASS"))),
    stringsAsFactors = FALSE)
}

# Manifiesto de los archivos escritos, en el formato de sha256sum, con rutas relativas al
# directorio de resultados: se comprueba con «sha256sum -c manifiesto.sha256» desde él.
write_manifest <- function(out_dir, name = "manifiesto.sha256") {
  files <- sort(list.files(out_dir, recursive = TRUE), method = "radix")
  files <- files[files != name]
  sums <- tools::sha256sum(file.path(out_dir, files))
  con <- file(file.path(out_dir, name), open = "wb")
  on.exit(close(con))
  writeLines(paste0(unname(sums), "  ", files), con, sep = "\n")
  length(files)
}
