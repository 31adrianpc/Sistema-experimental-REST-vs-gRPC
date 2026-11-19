#!/usr/bin/env Rscript
# Pruebas del análisis estadístico, con datos sintéticos de efectos conocidos. Solo R base y MASS.
#
# Uso, desde la raíz del repositorio: Rscript analysis/tests/run_tests.R
# Ejecuta los test_*.R de este directorio, en orden alfabético, y termina con código 1 si alguna
# comprobación falla.

script <- sub("^--file=", "", grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE))
TESTS_DIR <- dirname(normalizePath(script))
ANALYSIS_DIR <- dirname(TESTS_DIR)
for (f in c("methods.R", "io.R")) source(file.path(ANALYSIS_DIR, f), encoding = "UTF-8")
source(file.path(TESTS_DIR, "synthetic.R"), encoding = "UTF-8")

.results <- new.env()
.results$passed <- 0L
.results$failed <- character()
.results$section <- ""

section <- function(name) {
  .results$section <- name
  cat("\n==", name, "\n")
}

check <- function(name, ok, detail = "") {
  ok <- isTRUE(ok)
  if (ok) .results$passed <- .results$passed + 1L
  else .results$failed <- c(.results$failed, paste0(.results$section, ": ", name))
  cat(sprintf("[%s] %s%s\n", if (ok) "OK" else "FALLA", name,
              if (nzchar(detail)) paste0(" (", detail, ")") else ""))
}

# Igualdad numérica con tolerancia relativa.
check_equal <- function(name, actual, expected, tol = 1e-10) {
  ok <- length(actual) == length(expected) &&
    isTRUE(all.equal(as.numeric(actual), as.numeric(expected), tolerance = tol,
                     check.attributes = FALSE))
  worst <- if (length(actual) == length(expected)) {
    d <- abs(as.numeric(actual) - as.numeric(expected))
    sprintf("dif. máx. %.3g", max(d, na.rm = TRUE))
  } else "longitudes distintas"
  check(name, ok, worst)
}

check_error <- function(name, expr) {
  res <- tryCatch({ force(expr); FALSE }, error = function(e) TRUE)
  check(name, res)
}

# Diseño sintético de r réplicas por combinación, con los niveles del diseño real.
make_design <- function(r = 9) {
  g <- expand.grid(replica = seq_len(r), payload = PAYLOAD_LEVELS,
                   concurrencia = CONCURRENCY_LEVELS, version = VERSION_LEVELS,
                   stringsAsFactors = FALSE)
  g <- g[c("version", "concurrencia", "payload", "replica")]
  g$version <- factor(g$version, levels = VERSION_LEVELS)
  g$concurrencia <- factor(g$concurrencia, levels = CONCURRENCY_LEVELS)
  g$payload <- factor(g$payload, levels = PAYLOAD_LEVELS)
  g$cribado_variables <- "ninguna"
  g
}

for (f in sort(list.files(TESTS_DIR, pattern = "^test_.*\\.R$"), method = "radix")) {
  source(file.path(TESTS_DIR, f), encoding = "UTF-8", local = new.env())
}

cat(sprintf("\n%d comprobaciones correctas, %d fallidas\n", .results$passed,
            length(.results$failed)))
if (length(.results$failed)) {
  cat(paste0("  - ", .results$failed, "\n"), sep = "")
  quit(status = 1)
}
