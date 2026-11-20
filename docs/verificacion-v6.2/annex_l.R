# Contraste del borrador del anexo L («Resultados del análisis estadístico») con results/r6/
# (actividad V6.2).
#
# Solo lee. Regenera desde results/r6/ las filas de las Tablas L.1 a L.26, con el redondeo de cada
# tabla, y las compara celda a celda con las del borrador. Después construye con las cifras
# recalculadas las frases del texto que llevan cifras y comprueba que el borrador las contiene.
# Termina con código 1 si alguna no coincide.
#
# Redondeos: L.1 y L.2, tres decimales, y la caída de la log-verosimilitud, uno; L.3 a L.8, los
# decimales con que la desviación estándar conserva dos cifras significativas, sin bajar de cero;
# L.9 a L.14, tres decimales, y cuatro en la memoria; L.15 a L.21, dos decimales en el porcentaje,
# cuatro cifras significativas en F, con dos decimales como máximo, y dos cifras significativas
# en p; L.22, cuatro decimales, y exp(2α) con dos, o tres en la memoria; L.25, un decimal, «0» si
# el escenario no pierde corridas y «0,0» si el cambio es menor que 0,05 %; L.26, dos decimales.
#
# Uso, desde la raíz del repositorio: Rscript docs/verificacion-v6.2/annex_l.R <anexo-l.md>

SCRIPT <- normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)))
source(file.path(dirname(SCRIPT), "common.R"), encoding = "UTF-8")

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("uso: Rscript docs/verificacion-v6.2/annex_l.R <anexo-l.md>")
draft <- read_draft(args[1])
L <- draft$lines
text <- draft$text

check_inputs()
scale <- read_result("escala/escala.csv")
boxcox <- read_result("escala/boxcox.csv")
descriptive <- read_result("descriptivo/respuesta_por_combinacion.csv")
diffs <- read_result("inferencia/diferencias_por_escenario.csv")
anova <- read_result("inferencia/anova.csv")
effects <- read_result("inferencia/efectos.csv")
lm_check <- read_result("inferencia/comprobacion_efectos_lm.csv")
exclusions <- read_result("sensibilidad/exclusiones.csv")
diffs_cmp <- read_result("sensibilidad/comparacion_diferencias.csv")
anova_cmp <- read_result("sensibilidad/comparacion_anova.csv")
TERMS <- c("A", "B", "C", "AB", "AC", "BC", "ABC", "error")
interval <- function(lo, hi, d, plus = FALSE) paste0("[", fmt(lo, d, plus), "; ", fmt(hi, d, plus), "]")
# Primera celda de cada fila del borrador: el nombre de la variable o del término, que no se
# recalcula.
labels <- function(id) vapply(table_rows(L, id), `[`, "", 1)

cat("\nL.1 Elección de la escala\n")
check_table(L, "L.1", Map(function(label, v) {
  x <- scale[scale$variable == v, ]
  c(label, fmt(x$b, 3), interval(x$ic_inf, x$ic_sup, 3), x$escala)
}, labels("L.1"), VARIABLES))
check_table(L, "L.2", Map(function(label, v) {
  x <- boxcox[boxcox$variable == v, ]
  lower <- if (is.na(x$ic_inf)) paste0("< ", MINUS, "10") else fmt(x$ic_inf, 3)
  c(label, fmt(x$lambda_estimado, 3), paste0("[", lower, "; ", fmt(x$ic_sup, 3), "]"),
    fmt(x$caida_loglik, 1), if (x$elegido_en_ic == "si") "sí" else "no")
}, labels("L.2"), VARIABLES))
memory <- descriptive$media[descriptive$variable == "mem_media_suma_servicios_mib"]
check_phrase(text, paste0("varían un ", fmt(100 * (max(memory) / min(memory) - 1), 1),
                          " % entre combinaciones, de ", fmt(min(memory), 0), " a ",
                          fmt(max(memory), 0), " MiB"))
check_phrase(text, paste0("El umbral del intervalo es ", fmt(boxcox$umbral[1], 2)))
spread <- tapply(descriptive$media, descriptive$variable, function(m) max(m) / min(m))
spread <- spread[names(spread) != "mem_media_suma_servicios_mib"]
check_phrase(text, paste0("de unas ", fmt(min(spread), 0), " a unas ", fmt(max(spread), -1),
                          " veces"))
peaked <- boxcox[boxcox$variable != "mem_media_suma_servicios_mib", ]
half <- c(peaked$lambda_estimado - peaked$ic_inf, peaked$ic_sup - peaked$lambda_estimado)
check_phrase(text, paste0("a más de ", fmt(min(half), 2), " a ", fmt(max(half), 2), " del máximo"))
stopped <- peaked[peaked$variable != "x_200_por_s", ]
half4 <- c(stopped$lambda_estimado - stopped$ic_inf, stopped$ic_sup - stopped$lambda_estimado)
check_phrase(text, paste0("intervalos de ±", fmt(min(half4), 2), " a ±",
                          fmt(max(half4), 2)))
for (v in VARIABLES[VARIABLES != "mem_media_suma_servicios_mib"]) {
  check_phrase(text, paste0("b = ", fmt(scale$b[scale$variable == v], 2)))
}
mem_scale <- scale[scale$variable == "mem_media_suma_servicios_mib", ]
check_phrase(text, paste0("b = ", fmt(mem_scale$b, 2), ", con un intervalo de ",
                          fmt(mem_scale$ic_inf, 2), " a ", fmt(mem_scale$ic_sup, 2)))
wide_cpu <- descriptive$media[descriptive$variable == "d_suma_servicios_ms" &
                                descriptive$version == "grpc" & descriptive$payload == "grande" &
                                descriptive$concurrencia %in% c(10, 50)]
check_phrase(text, paste0("medias cercanas a ", fmt(mean(wide_cpu), 1), " ms"))
check("los dos, a menos de 0,05 ms de esa media", all(abs(wide_cpu - 2.7) < 0.05))
check_phrase(text, paste0("de unos ", fmt(min(memory), -2), " a ", fmt(max(memory), -1), " MiB"))

cat("\nL.2 Descriptivo\n")
decimals <- function(s) {
  d <- 1 - floor(log10(s))
  if (round(s, d) >= 10^(2 - d)) d <- d - 1
  max(0, d)
}
for (k in seq_along(VARIABLES)) {
  x <- descriptive[descriptive$variable == VARIABLES[k], ]
  x <- x[order(x$version != "rest", x$concurrencia, match(x$payload, names(PAYLOADS))), ]
  check_table(L, paste0("L.", k + 2), lapply(seq_len(nrow(x)), function(i) {
    d <- decimals(x$de[i])
    unname(c(VERSIONS[x$version[i]], as.character(x$concurrencia[i]), PAYLOADS[x$payload[i]],
             fmt(x$media[i], d), fmt(x$de[i], d), interval(x$ic_inf[i], x$ic_sup[i], d)))
  }))
}
descriptive$cv <- 100 * descriptive$de / descriptive$media
cv_max <- function(version, v) max(descriptive$cv[descriptive$version == version &
                                                    descriptive$variable == v])
rest_no_p99 <- max(descriptive$cv[descriptive$version == "rest" &
                                    descriptive$variable != "r_p99_ms"])
check(paste0("REST: el CV no llega al 1,6 % salvo en el p99 (máximo ", fmt(rest_no_p99, 2), " %)"),
      rest_no_p99 < 1.6 && contains(text, "no llega al 1,6 %"))
check_phrase(text, paste0("donde llega al ", fmt(cv_max("rest", "r_p99_ms"), 1), " %"))
check_phrase(text, paste0("llega al ", fmt(cv_max("grpc", "r_mediana_ms"), 1),
                          " % en la mediana de R, al ", fmt(cv_max("grpc", "x_200_por_s"), 1),
                          " % en el *throughput*, al ", fmt(cv_max("grpc", "d_suma_servicios_ms"), 1),
                          " % en la demanda de CPU y al ", fmt(cv_max("grpc", "fanout_media_ms"), 1),
                          " % en el *fan-out*"))
check("la memoria varía menos del 1 % entre réplicas",
      max(descriptive$cv[descriptive$variable == "mem_media_suma_servicios_mib"]) < 1 &&
        contains(text, "La memoria varía menos del 1 % entre réplicas"))

cat("\nL.3 Diferencias por escenario\n")
for (k in seq_along(VARIABLES)) {
  x <- diffs[diffs$variable == VARIABLES[k], ]
  x <- x[order(x$concurrencia, match(x$payload, names(PAYLOADS))), ]
  d <- if (VARIABLES[k] == "mem_media_suma_servicios_mib") 4 else 3
  check_table(L, paste0("L.", k + 8), lapply(seq_len(nrow(x)), function(i) {
    unname(c(as.character(x$concurrencia[i]), PAYLOADS[x$payload[i]], fmt(x$razon[i], d),
             interval(x$razon_ic_inf[i], x$razon_ic_sup[i], d), as.character(x$gl_usado[i]),
             if (x$significativa[i] == "si") paste("favorable a", VERSIONS[x$favorable[i]])
             else "no significativa"))
  }))
}
check_phrase(text, paste0("ν usado va de ", min(diffs$gl_usado), " a ", max(diffs$gl_usado)))
odd <- diffs[diffs$variable == "x_200_por_s" & diffs$concurrencia == 1 &
               diffs$payload == "mediano", ]
check_phrase(text, paste0("ν = ", fmt(odd$gl, 3), " se usa como ", odd$gl_usado))
check_phrase(text, paste0("De los 54 pares de escenario y variable, ",
                          sum(diffs$significativa == "si"), " son significativos"))

cat("\nL.4 Análisis de varianza\n")
check_table(L, "L.15", Map(function(label, t) {
  c(label, vapply(VARIABLES, function(v) fmt(anova$porcentaje[anova$variable == v &
                                                                 anova$termino == t], 2), ""))
}, labels("L.15"), TERMS))
for (k in seq_along(VARIABLES)) {
  x <- anova[anova$variable == VARIABLES[k], ]
  id <- paste0("L.", k + 15)
  check_table(L, id, Map(function(label, t) {
    y <- x[x$termino == t, ]
    tail <- if (t == "error") rep("—", 3) else
      c(fmt_f(y$f), fmt_p(y$p), if (y$significativo == "si") "significativo" else "no significativo")
    unname(c(label, as.character(y$gl), fmt(y$porcentaje, 2), tail))
  }, labels(id), TERMS))
}
term_p <- function(v, t) anova$p[anova$variable == v & anova$termino == t]
check_phrase(text, paste0("con p = ", fmt_p(term_p("mem_media_suma_servicios_mib", "ABC"))))
check_phrase(text, paste0("(p = ", fmt_p(term_p("d_suma_servicios_ms", "B")), ")"))
check_phrase(text, paste0("(p = ", fmt_p(term_p("mem_media_suma_servicios_mib", "AC")), ")"))
others <- anova[anova$termino != "error" &
                  !(anova$variable == "mem_media_suma_servicios_mib" & anova$termino %in% c("ABC", "AC")) &
                  !(anova$variable == "d_suma_servicios_ms" & anova$termino == "B"), ]
check("los demás valores p, menores que 10⁻¹⁰", all(others$p < 1e-10))
check_table(L, "L.22", Map(function(label, v) {
  y <- effects[effects$variable == v & effects$termino == "A" & effects$nivel == "rest", ]
  c(label, fmt(y$estimacion, 4, TRUE), interval(y$ic_inf, y$ic_sup, 4, TRUE),
    fmt(exp(2 * y$estimacion), if (v == "mem_media_suma_servicios_mib") 3 else 2))
}, labels("L.22"), VARIABLES))
main <- effects[effects$termino %in% c("B", "C"), ]
not_sig <- main[main$significativo != "si", ]
check("efectos principales de B y C no significativos: N = 1 en la CPU y N = 10 en el fan-out",
      nrow(not_sig) == 2 && setequal(paste(not_sig$variable, not_sig$nivel),
                                     c("d_suma_servicios_ms 1", "fanout_media_ms 10")))
for (i in seq_len(nrow(not_sig))) {
  check_phrase(text, paste(fmt(not_sig$estimacion[i], 4, TRUE),
                           interval(not_sig$ic_inf[i], not_sig$ic_sup[i], 4, TRUE)))
}
check_table(L, "L.23", Map(function(label, v) {
  c(label, vapply(c("A", "B", "C", "AB", "AC", "BC", "ABC"), function(t) {
    y <- effects[effects$variable == v & effects$termino == t, ]
    paste0(sum(y$significativo == "si"), "/", nrow(y))
  }, ""))
}, labels("L.23"), VARIABLES))
relative <- max(lm_check$max_dif_relativa_de_coeficientes, lm_check$max_dif_relativa_de_efectos)
check_phrase(text, paste0("La diferencia relativa máxima es de ", fmt_p(relative)))

cat("\nL.6 Sensibilidad\n")
check_table(L, "L.24", Map(function(label, v) {
  y <- exclusions[exclusions$variable == v, ]
  c(label, as.character(nrow(y)), as.character(sum(y$version == "rest")),
    as.character(sum(y$version == "grpc")))
}, labels("L.24"), VARIABLES))
check("ningún cambio de signo, significancia ni versión favorable en los 54 pares",
      nrow(diffs_cmp) == 54 && all(diffs_cmp$cambia_signo == "no") &&
        all(diffs_cmp$cambia_significancia == "no") && all(diffs_cmp$cambia_favorable == "no"))
diffs_cmp$cambio <- 100 * (exp(diffs_cmp$diferencia_sin - diffs_cmp$diferencia_completo) - 1)
scenarios <- expand.grid(p = names(PAYLOADS), n = c(1, 10, 50), stringsAsFactors = FALSE)
check_table(L, "L.25", lapply(seq_len(nrow(scenarios)), function(i) {
  unname(c(as.character(scenarios$n[i]), PAYLOADS[[scenarios$p[i]]], vapply(VARIABLES, function(v) {
    y <- diffs_cmp[diffs_cmp$variable == v & diffs_cmp$concurrencia == scenarios$n[i] &
                     diffs_cmp$payload == scenarios$p[i], ]
    if (y$n_rest == 9 && y$n_grpc == 9) "0" else if (abs(y$cambio) < 0.05) "0,0"
    else fmt(y$cambio, 1, TRUE)
  }, "")))
}))
sens <- read_result("sensibilidad/diferencias_por_escenario.csv")
cell <- function(table, v) table$razon[table$variable == v & table$concurrencia == 50 &
                                         table$payload == "grande"]
change <- function(v) diffs_cmp$cambio[diffs_cmp$variable == v & diffs_cmp$concurrencia == 50 &
                                         diffs_cmp$payload == "grande"]
check_phrase(text, paste0("la razón del *fan-out* pasa de ", fmt(cell(diffs, "fanout_media_ms"), 3),
                          " a ", fmt(cell(sens, "fanout_media_ms"), 3), " (",
                          fmt(change("fanout_media_ms"), 1, TRUE), " %)"))
check_phrase(text, paste0("la de la mediana de R, de ", fmt(cell(diffs, "r_mediana_ms"), 3), " a ",
                          fmt(cell(sens, "r_mediana_ms"), 3), " (",
                          fmt(change("r_mediana_ms"), 1, TRUE), " %)"))
check_phrase(text, paste0("la del *throughput*, de ", fmt(cell(diffs, "x_200_por_s"), 3), " a ",
                          fmt(cell(sens, "x_200_por_s"), 3), " (",
                          fmt(change("x_200_por_s"), 1), " %)"))
rest_change <- sort(abs(diffs_cmp$cambio), decreasing = TRUE)[4]
check_phrase(text, paste0("El resto cambia un ", fmt(rest_change, 1), " % o menos"))
check_table(L, "L.26", Map(function(label, t) {
  c(label, vapply(VARIABLES, function(v) fmt(anova_cmp$dif_porcentaje_pp[anova_cmp$variable == v &
                                                                          anova_cmp$termino == t],
                                             2, TRUE), ""))
}, labels("L.26"), TERMS))
by_variable <- tapply(abs(anova_cmp$dif_porcentaje_pp), anova_cmp$variable, max)
largest <- anova_cmp[which.max(abs(anova_cmp$dif_porcentaje_pp)), ]
check("el mayor cambio, la concurrencia en la mediana de R",
      largest$variable == "r_mediana_ms" && largest$termino == "B")
check_phrase(text, paste0("El mayor cambio del porcentaje de un efecto es de ",
                          fmt(abs(largest$dif_porcentaje_pp), 1), " puntos"))
check_phrase(text, paste0("de ", fmt(largest$porcentaje_completo, 1), " a ",
                          fmt(largest$porcentaje_sin, 1)))
second <- sort(by_variable, decreasing = TRUE)[2]
check(paste0("en las demás variables, el cambio no llega a 2,6 puntos (máximo ", fmt(second, 3), ")"),
      second < 2.6 && contains(text, "el cambio no llega a 2,6 puntos"))
abc <- anova_cmp[anova_cmp$variable == "mem_media_suma_servicios_mib" & anova_cmp$termino == "ABC", ]
check("la única significancia que cambia, ABC en la memoria",
      sum(anova_cmp$cambia_significancia == "si", na.rm = TRUE) == 1 && abc$cambia_significancia == "si")
check_phrase(text, paste0("Pasa de p = ", fmt_p(abc$p_completo), " a p = ", fmt_p(abc$p_sin),
                          ", y del ", fmt(abc$porcentaje_completo, 2), " % al ",
                          fmt(abc$porcentaje_sin, 2), " %"))
check_phrase(text, paste0("Sin las ", sum(exclusions$variable == "mem_media_suma_servicios_mib"),
                          " corridas marcadas en la memoria"))

cat("\nL.7 Reproducción\n")
provenance <- read_result("procedencia.csv")
value <- function(key) provenance$valor[provenance$clave == key]
check_phrase(text, paste0("`", substr(value("revision"), 1, 7), "`, con el árbol limpio al empezar"))
check("árbol limpio al empezar, en procedencia.csv", value("arbol_limpio_al_empezar") == "si")
check_phrase(text, sub("R version ", "R ", value("r_version")))
check_phrase(text, paste0("MASS ", sub("^(\\d+\\.\\d+)\\.(\\d+)$", "\\1-\\2", value("mass_version"))))
check_phrase(text, value("dataset_sha256"))
check_phrase(text, MANIFEST_SHA256)
check_phrase(text, paste0("`results/r6/`: ", length(readLines(file.path(RESULTS, "manifiesto.sha256"))),
                          " archivos y su manifiesto"))
verification <- gsub("\\s+", " ", paste(readLines(file.path(REPO, "docs", "verificacion-6.3.md"),
                                                  encoding = "UTF-8"), collapse = " "))
check("170 comprobaciones, como en verificacion-6.3.md",
      contains(text, "170 comprobaciones") && contains(verification, "170 comprobaciones correctas, 0"))
check("63 archivos byte a byte, como en verificacion-6.3.md",
      contains(text, "mismos 63 archivos byte a byte") &&
        contains(verification, "mismos 63 archivos byte a byte"))

finish()
