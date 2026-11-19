# Pruebas de extremo a extremo de analysis/run_all.R sobre datasets sintéticos, con Rscript.

rscript <- file.path(R.home("bin"), "Rscript")
run_all <- file.path(ANALYSIS_DIR, "run_all.R")
run <- function(...) {
  out <- suppressWarnings(system2(rscript, c(shQuote(run_all), ...), stdout = TRUE,
                                  stderr = TRUE))
  status <- attr(out, "status")
  list(status = if (is.null(status)) 0L else status, output = out)
}
read_out <- function(dir, file) {
  read.csv(file.path(dir, file), colClasses = "character", na.strings = "NA",
           encoding = "UTF-8")
}

section("Ejecución completa sobre un dataset sintético")
tmp <- tempfile("pipeline-")
dir.create(tmp)
good <- file.path(tmp, "good.csv")
# Semilla con la que las seis variables sintéticas dan la escala de su construcción. El intervalo
# del 95 % de b deja fuera el b verdadero en un 5 % de los casos (cobertura comprobada por
# simulación), de modo que con seis variables una semilla de cada cuatro no la daría; la 21, por
# ejemplo, deja fuera el 0 de la memoria.
sha <- make_synthetic_dataset(good, seed = 22)
out1 <- file.path(tmp, "out1")
r1 <- run(paste0("--dataset=", good), paste0("--sha256=", sha), paste0("--salida=", out1))
check("termina con código 0", r1$status == 0, paste(tail(r1$output, 3), collapse = " | "))

expected <- c("procedencia.csv", "descriptivo/respuesta_por_combinacion.csv",
              "descriptivo/complementarias_por_combinacion.csv", "escala/escala.csv",
              "escala/boxcox.csv",
              paste0("escala/", RESPONSE_VARIABLES, "_de_frente_a_media.png"),
              paste0("escala/", RESPONSE_VARIABLES, "_de_frente_a_media_log.png"),
              paste0("escala/", RESPONSE_VARIABLES, "_boxcox.png"),
              as.vector(outer(RESPONSE_VARIABLES,
                              c("_1_residuos_estimada", "_2_cuantiles_normales",
                                "_3_dispersion_combinacion", "_4_residuos_posicion",
                                "_5_residuos_sesion"),
                              function(v, s) paste0("diagnostico/", v, s, ".png"))),
              "inferencia/diferencias_por_escenario.csv", "inferencia/anova.csv",
              "inferencia/efectos.csv", "inferencia/comprobacion_efectos_lm.csv",
              "sensibilidad/exclusiones.csv", "sensibilidad/diferencias_por_escenario.csv",
              "sensibilidad/anova_tipo3.csv", "sensibilidad/efectos.csv",
              "sensibilidad/comparacion_diferencias.csv", "sensibilidad/comparacion_anova.csv",
              "memoria/pendientes.csv")
written <- sort(list.files(out1, recursive = TRUE), method = "radix")
check("escribe los 64 archivos esperados y el manifiesto",
      setequal(written, c(expected, "manifiesto.sha256")) && length(expected) == 64,
      paste(setdiff(union(written, expected), intersect(written, expected)), collapse = ", "))
manifest <- readLines(file.path(out1, "manifiesto.sha256"))
check("el manifiesto tiene las SHA-256 de los 64",
      length(manifest) == 64 &&
        all(sub("^[0-9a-f]{64}  ", "", manifest) == sort(expected, method = "radix")) &&
        all(substr(manifest, 1, 64) ==
              unname(tools::sha256sum(file.path(out1, sort(expected, method = "radix"))))))

desc <- read_out(out1, "descriptivo/respuesta_por_combinacion.csv")
check("H.6.4: 6 variables × 18 combinaciones, en el orden de la Tabla H.12",
      nrow(desc) == 108 && identical(unique(desc$variable), RESPONSE_VARIABLES))
comp <- read_out(out1, "descriptivo/complementarias_por_combinacion.csv")
check("descriptivas complementarias: 27 variables × 18 combinaciones",
      nrow(comp) == length(COMPLEMENTARY_VARIABLES) * 18 && length(COMPLEMENTARY_VARIABLES) == 27 &&
        identical(unique(comp$variable), COMPLEMENTARY_VARIABLES))
sc <- read_out(out1, "escala/escala.csv")
chosen <- setNames(as.numeric(sc$lambda_elegido), sc$variable)
check("escala por el paso 1: aditivas sin transformar, multiplicativas en logaritmo",
      all(chosen[c("x_200_por_s", "mem_media_suma_servicios_mib")] == 1) &&
        all(chosen[c("r_mediana_ms", "r_p99_ms", "d_suma_servicios_ms", "fanout_media_ms")] == 0),
      paste(names(chosen), chosen, collapse = ", "))
check("escala: b con 16 grados de libertad en las seis variables",
      nrow(sc) == 6 && all(sc$gl == "16") && identical(sc$variable, RESPONSE_VARIABLES))
bc <- read_out(out1, "escala/boxcox.csv")
check("Box-Cox informado: caída de la log-verosimilitud en el λ elegido, no negativa",
      nrow(bc) == 6 && identical(as.numeric(bc$lambda_elegido), unname(chosen)) &&
        all(as.numeric(bc$caida_loglik) >= -1e-9) &&
        all(abs(as.numeric(bc$loglik_max) - as.numeric(bc$loglik_elegido) -
                  as.numeric(bc$caida_loglik)) < 1e-9))
diffs <- read_out(out1, "inferencia/diferencias_por_escenario.csv")
check("H.6.5: 6 variables × 9 escenarios", nrow(diffs) == 54)
dx <- diffs[diffs$variable == "x_200_por_s", ]
check("throughput: diferencia de 200 en los 9 escenarios, significativa y favorable a rest",
      all(abs(as.numeric(dx$diferencia) - 200) < 15) && all(dx$significativa == "si") &&
        all(dx$favorable == "rest"))
dr <- diffs[diffs$variable == "r_mediana_ms", ]
check("mediana: razón de 1,2, favorable a grpc",
      all(abs(as.numeric(dr$razon) - 1.2) < 0.05) && all(dr$favorable == "grpc"))
an <- read_out(out1, "inferencia/anova.csv")
check("H.6.6: 6 variables × (7 efectos + error)", nrow(an) == 48)
check("H.6.6: los porcentajes de cada variable suman 100",
      all(abs(tapply(as.numeric(an$porcentaje), an$variable, sum) - 100) < 1e-9))
ef <- read_out(out1, "inferencia/efectos.csv")
check("H.6.6: 48 efectos por variable", nrow(ef) == 6 * 48)
ce <- read_out(out1, "inferencia/comprobacion_efectos_lm.csv")
check("Jain = lm en las seis variables",
      all(as.numeric(ce$max_dif_relativa_de_coeficientes) < 1e-9) &&
        all(as.numeric(ce$max_dif_relativa_de_efectos) < 1e-9) &&
        all(ce$coeficientes_comparados == "18") && all(ce$efectos_comparados == "48"))

ex <- read_out(out1, "sensibilidad/exclusiones.csv")
raw <- read.csv(good, colClasses = "character")
marks <- strsplit(raw$cribado_variables, ";", fixed = TRUE)
expected_ex <- unlist(lapply(RESPONSE_VARIABLES, function(v)
  paste(v, raw$id_corrida[vapply(marks, function(m) v %in% m, TRUE)])))
check("sensibilidad: excluye, por variable, exactamente las corridas marcadas en ella",
      setequal(paste(ex$variable, ex$id_corrida), expected_ex))
ds <- read_out(out1, "sensibilidad/diferencias_por_escenario.csv")
counts <- as.integer(ds$n_rest) + as.integer(ds$n_grpc)
lost <- tapply(counts, ds$variable, function(x) 162 - sum(x))
check("sensibilidad: las corridas que faltan en cada variable son las excluidas",
      all(lost[RESPONSE_VARIABLES] == table(factor(ex$variable, RESPONSE_VARIABLES))))
a3 <- read_out(out1, "sensibilidad/anova_tipo3.csv")
check("sensibilidad: tipo III, 6 × 8 filas", nrow(a3) == 48)
cd <- read_out(out1, "sensibilidad/comparacion_diferencias.csv")
check("comparación de diferencias: 54 filas con signo y significancia",
      nrow(cd) == 54 && all(cd$cambia_signo %in% c("si", "no")) &&
        all(cd$cambia_significancia %in% c("si", "no")))
ca <- read_out(out1, "sensibilidad/comparacion_anova.csv")
check("comparación del análisis de varianza: 48 filas", nrow(ca) == 48)
mem <- read_out(out1, "memoria/pendientes.csv")
check("memoria: 18 escenarios × 5 componentes", nrow(mem) == 90)
prov <- read_out(out1, "procedencia.csv")
check("procedencia: dataset, SHA-256, revisión y versiones",
      identical(prov$clave, c("dataset", "dataset_sha256", "revision", "arbol_limpio_al_empezar",
                              "r_version", "mass_version")) && prov$valor[2] == sha)

section("Reproducibilidad y salvaguardas")
out2 <- file.path(tmp, "out2")
r2 <- run(paste0("--dataset=", good), paste0("--sha256=", sha), paste0("--salida=", out2))
check("una segunda ejecución escribe los mismos bytes, figuras incluidas",
      r2$status == 0 && identical(readLines(file.path(out2, "manifiesto.sha256")), manifest))
r3 <- run(paste0("--dataset=", good), paste0("--sha256=", sha), paste0("--salida=", out1))
check("se niega a escribir en un directorio no vacío, sin tocarlo",
      r3$status != 0 && identical(readLines(file.path(out1, "manifiesto.sha256")), manifest))
out4 <- file.path(tmp, "out4")
r4 <- run(paste0("--dataset=", good), paste0("--sha256=", strrep("0", 64)),
          paste0("--salida=", out4))
check("se niega con una SHA-256 distinta, sin crear la salida", r4$status != 0 && !dir.exists(out4))
r5 <- run(paste0("--dataset=", good), paste0("--salida=", out4))
check("--dataset sin --sha256 es un error", r5$status != 0 && !dir.exists(out4))

section("Detención cuando la regla de escala no elige λ")
stopping <- file.path(tmp, "stop.csv")
sha_s <- make_synthetic_dataset(stopping, seed = 23, stop = TRUE)
out5 <- file.path(tmp, "out5")
r6 <- run(paste0("--dataset=", stopping), paste0("--sha256=", sha_s), paste0("--salida=", out5))
bc5 <- if (file.exists(file.path(out5, "escala/escala.csv"))) read_out(out5, "escala/escala.csv")
check("termina con código 2", r6$status == 2, paste(tail(r6$output, 2), collapse = " | "))
check("escribe la escala, con r_p99_ms sin escala elegida y su motivo",
      !is.null(bc5) && is.na(bc5$lambda_elegido[bc5$variable == "r_p99_ms"]) &&
        bc5$motivo[bc5$variable == "r_p99_ms"] == "ningún candidato dentro del intervalo de b",
      if (!is.null(bc5)) paste("b =", bc5$b[2], bc5$ic_inf[2], bc5$ic_sup[2]) else "")
check("escribe también Box-Cox", file.exists(file.path(out5, "escala/boxcox.csv")))
check("no ajusta el modelo: ni diagnósticos ni inferencia",
      !length(list.files(file.path(out5, "diagnostico"))) &&
        !length(list.files(file.path(out5, "inferencia"))))
unlink(tmp, recursive = TRUE)
