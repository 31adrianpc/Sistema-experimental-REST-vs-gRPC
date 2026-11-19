#!/usr/bin/env Rscript
# Guion principal del análisis estadístico de una serie (tareas 6.3.1 a 6.3.3; anexo H, H.6).
#
# Uso, desde la raíz del repositorio:
#   Rscript analysis/run_all.R [--dataset=<csv> --sha256=<hex>] [--salida=<directorio>]
#
# Sin argumentos, analiza dataset/r6-dataset.csv, con su SHA-256, y escribe en results/r6/.
# Con --dataset hay que dar también su --sha256. El directorio de salida debe no existir o
# estar vacío: no sobrescribe. Escribe tablas CSV, con punto decimal y precisión completa, y
# figuras PNG, en este orden:
#   procedencia.csv               el dataset, su SHA-256, la revisión y las versiones de R y MASS
#   descriptivo/                  6.3.1: H.6.4 y las descriptivas complementarias
#   escala/                       6.3.2: la escala elegida por la relación entre la desviación
#                                 estándar y la media (paso 1 de H.6.7) y Box-Cox (paso 2)
#   diagnostico/                  6.3.2: las cinco pruebas visuales en la escala elegida
#   inferencia/                   6.3.3: H.6.5 por escenario y H.6.6 por variable
#   sensibilidad/                 H.6.8: H.6.5 y H.6.6 sin las corridas marcadas, por variable
#   memoria/                      la pendiente de la memoria por escenario (H.5.2)
#   manifiesto.sha256             las SHA-256 de todo lo anterior
# Si la regla de escala no elige escala para alguna variable, escribe la escala y se detiene con
# código 2, sin ajustar el modelo.

script <- sub("^--file=", "", grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE))
if (length(script) != 1) stop("ejecútese con Rscript")
ANALYSIS_DIR <- dirname(normalizePath(script))
REPO <- dirname(ANALYSIS_DIR)
for (f in c("methods.R", "io.R", "plots.R")) source(file.path(ANALYSIS_DIR, f), encoding = "UTF-8")

R6_DATASET <- "dataset/r6-dataset.csv"
R6_SHA256 <- "7143103b3a7f7d13c2e204198fa309ad2308d9b09082fb30eaef44cfecb55c5c"
R6_OUTPUT <- "results/r6"

parse_args <- function(args) {
  opts <- list()
  for (a in args) {
    m <- regmatches(a, regexec("^--(dataset|sha256|salida)=(.+)$", a))[[1]]
    if (!length(m)) stop("argumento desconocido: ", a)
    opts[[m[2]]] <- m[3]
  }
  if (!is.null(opts$dataset) && is.null(opts$sha256)) stop("--dataset exige --sha256")
  if (is.null(opts$dataset)) {
    opts$dataset <- file.path(REPO, R6_DATASET)
    opts$sha256 <- R6_SHA256
    opts$label <- R6_DATASET
  } else {
    opts$label <- opts$dataset
  }
  if (is.null(opts$salida)) opts$salida <- file.path(REPO, R6_OUTPUT)
  opts
}

tag <- function(df, variable, lambda) {
  cbind(data.frame(variable = variable, escala = scale_label(lambda), lambda = lambda,
                   stringsAsFactors = FALSE), df)
}

main <- function() {
  opts <- parse_args(commandArgs(trailingOnly = TRUE))
  data <- read_dataset(opts$dataset, opts$sha256)
  prov <- provenance(REPO, opts$label, opts$sha256)
  out <- prepare_output_dir(opts$salida)
  path <- function(...) file.path(out, ...)
  write_csv_full(prov, path("procedencia.csv"))
  cat("Dataset:", opts$label, "-", nrow(data), "corridas; revisión", prov$valor[3],
      "; árbol limpio al empezar:", prov$valor[4], "\n")
  if (prov$valor[4] != "si") cat("AVISO: el árbol de trabajo no estaba limpio\n")

  # 6.3.1: análisis descriptivo (H.6.4 y descriptivas complementarias).
  desc <- describe_by_cell(data, RESPONSE_VARIABLES, ci = TRUE)
  write_csv_full(desc, path("descriptivo", "respuesta_por_combinacion.csv"))
  write_csv_full(describe_by_cell(data, COMPLEMENTARY_VARIABLES, ci = FALSE),
                 path("descriptivo", "complementarias_por_combinacion.csv"))

  # 6.3.2: escala (H.6.7), antes de ajustar el modelo en ella. El paso 1, la relación entre la
  # desviación estándar y la media de las combinaciones, elige; el paso 2, Box-Cox, se informa.
  scale_rows <- list()
  boxcox_rows <- list()
  lambdas <- c()
  for (v in RESPONSE_VARIABLES) {
    dv <- desc[desc$variable == v, ]
    slope <- sd_mean_slope(dv$media, dv$de)
    choice <- choose_scale(slope$b, slope$lower, slope$upper)
    lambdas[v] <- choice$lambda
    scale_rows[[v]] <- data.frame(
      variable = v, combinaciones = slope$n, b = slope$b, ee = slope$se, gl = slope$df,
      t = slope$t, ic_inf = slope$lower, ic_sup = slope$upper,
      incluye_1 = yes_no(slope$lower <= 1 && 1 <= slope$upper), b_elegido = choice$b,
      lambda_elegido = choice$lambda, escala = scale_label(choice$lambda),
      motivo = choice$reason, stringsAsFactors = FALSE)
    fit0 <- fit_factorial(data, data[[v]])
    prof <- boxcox_profile(fit0)
    ll_chosen <- if (is.na(choice$lambda)) NA_real_ else boxcox_loglik(fit0, choice$lambda)
    boxcox_rows[[v]] <- data.frame(
      variable = v, lambda_estimado = prof$lambda, ic_inf = prof$lower, ic_sup = prof$upper,
      loglik_max = prof$loglik_max, umbral = qchisq(CONFIDENCE, 1) / 2,
      lambda_elegido = choice$lambda, loglik_elegido = ll_chosen,
      caida_loglik = prof$loglik_max - ll_chosen,
      elegido_en_ic = yes_no(ll_chosen >= prof$threshold), stringsAsFactors = FALSE)
    plot_sd_vs_mean(desc, v, path("escala", paste0(v, "_de_frente_a_media.png")))
    plot_sd_vs_mean_log(desc, slope, choice, v,
                        path("escala", paste0(v, "_de_frente_a_media_log.png")))
    plot_boxcox(prof, choice$lambda, v, path("escala", paste0(v, "_boxcox.png")))
    cat(sprintf("Escala de %s: b = %.4f [%.4f, %.4f] -> %s; Box-Cox: lambda = %.4f [%.4f, %.4f]\n",
                v, slope$b, slope$lower, slope$upper,
                if (is.na(choice$lambda)) choice$reason else scale_label(choice$lambda),
                prof$lambda, prof$lower, prof$upper))
  }
  write_csv_full(do.call(rbind, scale_rows), path("escala", "escala.csv"))
  write_csv_full(do.call(rbind, boxcox_rows), path("escala", "boxcox.csv"))
  if (anyNA(lambdas)) {
    write_manifest(out)
    cat("DETENIDO: la regla de escala no elige escala para",
        paste(names(lambdas)[is.na(lambdas)], collapse = ", "), "\n")
    quit(status = 2)
  }

  fits <- list()
  for (v in RESPONSE_VARIABLES) {
    fits[[v]] <- fit_factorial(data, bc_transform(data[[v]], lambdas[[v]]))
    plot_diagnostics(data, fits[[v]], v, lambdas[[v]], path("diagnostico"))
  }

  # 6.3.3: diferencias por escenario (H.6.5) y análisis de varianza (H.6.6).
  diffs <- do.call(rbind, lapply(RESPONSE_VARIABLES, function(v)
    scenario_differences(data, v, lambdas[[v]])))
  anovas <- do.call(rbind, lapply(RESPONSE_VARIABLES, function(v)
    tag(anova_table(fits[[v]]), v, lambdas[[v]])))
  effects <- list()
  checks <- list()
  for (v in RESPONSE_VARIABLES) {
    jain <- effects_jain(data, bc_transform(data[[v]], lambdas[[v]]))
    effects[[v]] <- tag(jain, v, lambdas[[v]])
    vs_coef <- compare_effects(jain, coefficient_effects(fits[[v]], data))
    vs_lm <- compare_effects(jain, effects_lm(fits[[v]], data))
    checks[[v]] <- data.frame(
      variable = v, coeficientes_comparados = vs_coef[["n"]],
      max_dif_estimacion_coeficientes = vs_coef[["max_dif_estimacion"]],
      max_dif_relativa_de_coeficientes = vs_coef[["max_dif_relativa_de"]],
      efectos_comparados = vs_lm[["n"]],
      max_dif_estimacion_efectos = vs_lm[["max_dif_estimacion"]],
      max_dif_relativa_de_efectos = vs_lm[["max_dif_relativa_de"]], stringsAsFactors = FALSE)
    if (vs_coef[["max_dif_relativa_de"]] > 1e-9 || vs_lm[["max_dif_relativa_de"]] > 1e-9) {
      stop("la desviación típica de Jain no coincide con lm para ", v)
    }
  }
  write_csv_full(diffs, path("inferencia", "diferencias_por_escenario.csv"))
  write_csv_full(anovas, path("inferencia", "anova.csv"))
  write_csv_full(do.call(rbind, effects), path("inferencia", "efectos.csv"))
  write_csv_full(do.call(rbind, checks), path("inferencia", "comprobacion_efectos_lm.csv"))

  # Sensibilidad (H.6.8): sin las corridas marcadas en cada variable, en la misma escala.
  excluded <- list()
  diffs_s <- list()
  anovas_s <- list()
  effects_s <- list()
  for (v in RESPONSE_VARIABLES) {
    reduced <- exclude_marked(data, v)
    gone <- data[!data$id_corrida %in% reduced$id_corrida, ]
    excluded[[v]] <- data.frame(variable = rep(v, nrow(gone)), id_corrida = gone$id_corrida,
                                version = as.character(gone$version),
                                concurrencia = as.character(gone$concurrencia),
                                payload = as.character(gone$payload), replica = gone$replica,
                                stringsAsFactors = FALSE)
    fit_s <- fit_factorial(reduced, bc_transform(reduced[[v]], lambdas[[v]]))
    diffs_s[[v]] <- scenario_differences(reduced, v, lambdas[[v]])
    anovas_s[[v]] <- tag(anova_type3_table(fit_s), v, lambdas[[v]])
    effects_s[[v]] <- tag(effects_lm(fit_s, reduced), v, lambdas[[v]])
  }
  diffs_s <- do.call(rbind, diffs_s)
  anovas_s <- do.call(rbind, anovas_s)
  write_csv_full(do.call(rbind, excluded), path("sensibilidad", "exclusiones.csv"))
  write_csv_full(diffs_s, path("sensibilidad", "diferencias_por_escenario.csv"))
  write_csv_full(anovas_s, path("sensibilidad", "anova_tipo3.csv"))
  write_csv_full(do.call(rbind, effects_s), path("sensibilidad", "efectos.csv"))

  key <- c("variable", "concurrencia", "payload")
  cd <- merge(diffs[c(key, "diferencia", "ic_inf", "ic_sup", "significativa", "favorable")],
              diffs_s[c(key, "n_rest", "n_grpc", "diferencia", "ic_inf", "ic_sup",
                        "significativa", "favorable")],
              by = key, suffixes = c("_completo", "_sin"), sort = FALSE)
  cd$cambia_signo <- yes_no(sign(cd$diferencia_completo) != sign(cd$diferencia_sin))
  cd$cambia_significancia <- yes_no(cd$significativa_completo != cd$significativa_sin)
  cd$cambia_favorable <- yes_no(cd$favorable_completo != cd$favorable_sin)
  cd <- cd[order(match(cd$variable, RESPONSE_VARIABLES),
                 match(cd$concurrencia, CONCURRENCY_LEVELS),
                 match(cd$payload, PAYLOAD_LEVELS)), ]
  write_csv_full(cd, path("sensibilidad", "comparacion_diferencias.csv"))

  key <- c("variable", "termino", "factores")
  ca <- merge(anovas[c(key, "porcentaje", "f", "p", "significativo")],
              anovas_s[c(key, "porcentaje", "f", "p", "significativo")],
              by = key, suffixes = c("_completo", "_sin"), sort = FALSE)
  ca$dif_porcentaje_pp <- ca$porcentaje_sin - ca$porcentaje_completo
  ca$cambia_significancia <- ifelse(ca$termino == "error", NA,
                                    yes_no(ca$significativo_completo != ca$significativo_sin))
  ca <- ca[order(match(ca$variable, RESPONSE_VARIABLES),
                 match(ca$termino, c(names(TERMS), "error"))), ]
  write_csv_full(ca, path("sensibilidad", "comparacion_anova.csv"))

  # Memoria: pendientes por escenario (H.5.2).
  write_csv_full(memory_slopes(data), path("memoria", "pendientes.csv"))

  n <- write_manifest(out)
  cat("Escritos", n, "archivos en", out, "y su manifiesto\n")
}

main()
