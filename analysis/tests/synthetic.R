# Dataset sintético con las 59 columnas del dataset de una serie, para las pruebas de entrada y
# salida y de extremo a extremo. Toma de dataset/r6-diccionario.csv solo los nombres de las
# columnas; los valores son sintéticos, con efectos conocidos:
# - x_200_por_s, aditivo con varianza constante: REST, 200 solicitudes/s más que gRPC;
# - mem_media_suma_servicios_mib, aditivo con varianza constante;
# - las otras cuatro, multiplicativas (lognormales), con un 20 % más en REST;
# - con stop = TRUE, r_p99_ms es la cuarta potencia de una normal: su desviación estándar crece
#   como la media elevada a 0,75, entre dos candidatos de la regla de escala, que no puede elegir.
# Marca 12 corridas en una o dos variables. Escribe el CSV en path y devuelve su SHA-256.

synthetic_columns <- function() {
  dict <- file.path(dirname(ANALYSIS_DIR), "dataset", "r6-diccionario.csv")
  read.csv(dict, colClasses = "character", encoding = "UTF-8")$columna
}

make_synthetic_dataset <- function(path, seed = 1, stop = FALSE, r = 9) {
  set.seed(seed)
  d <- make_design(r)
  k <- nrow(d)
  cell <- as.integer(interaction(d$concurrencia, d$payload))
  rest <- d$version == "rest"
  lognormal <- function(low, high, sdlog = 0.05) {
    m <- exp(seq(log(low), log(high), length.out = 9))[cell] * ifelse(rest, 1.2, 1)
    exp(log(m) + rnorm(k, 0, sdlog))
  }
  out <- list()
  for (col in synthetic_columns()) out[[col]] <- rep(0, k)
  out <- as.data.frame(out, check.names = FALSE)
  out$version <- as.character(d$version)
  out$concurrencia <- as.integer(as.character(d$concurrencia))
  out$payload <- as.character(d$payload)
  out$replica <- d$replica
  out$posicion <- sample(k)
  out$bloque <- ceiling(out$posicion / (k / 3))
  out$lista_sha256 <- strrep(c("a", "b", "c"), 64)[out$bloque]
  out$id_corrida <- sprintf("syn-p%04d-%s-c%d-%s-r%d", out$posicion, out$version,
                            out$concurrencia, out$payload, out$replica)
  out$captura <- "si"
  out$valida <- "si"
  out$r_mediana_ms <- lognormal(1, 100)
  out$r_p99_ms <- if (stop) (seq(3, 30, length.out = 9)[cell] + rnorm(k, 0, 0.02))^4
                  else lognormal(2, 300)
  out$x_200_por_s <- seq(1000, 10000, length.out = 9)[cell] + ifelse(rest, 200, 0) +
    rnorm(k, 0, 5)
  out$d_suma_servicios_ms <- lognormal(0.2, 20)
  out$mem_media_suma_servicios_mib <- seq(200, 2000, length.out = 9)[cell] + rnorm(k, 0, 2)
  out$fanout_media_ms <- lognormal(0.5, 50)
  numeric <- setdiff(names(out), c("id_corrida", "version", "concurrencia", "payload",
                                   "replica", "posicion", "bloque", "lista_sha256", "captura",
                                   "valida", RESPONSE_VARIABLES, "cribado_marcada",
                                   "cribado_variables"))
  for (col in numeric) {
    out[[col]] <- if (startsWith(col, "u_")) runif(k, 0.01, 0.99)
                  else if (startsWith(col, "lecturas_") || startsWith(col, "pasadas_")) 0
                  else exp(rnorm(k, 1, 0.5))
  }
  marks <- rep("ninguna", k)
  marked <- sample(k, 12)
  marks[marked] <- vapply(marked, function(i)
    paste(sample(RESPONSE_VARIABLES, sample(1:2, 1)), collapse = ";"), character(1))
  out$cribado_variables <- marks
  out$cribado_marcada <- ifelse(marks == "ninguna", "no", "si")
  out <- out[order(out$posicion), ]
  write.csv(out, path, row.names = FALSE, quote = FALSE)
  unname(tools::sha256sum(path))
}
