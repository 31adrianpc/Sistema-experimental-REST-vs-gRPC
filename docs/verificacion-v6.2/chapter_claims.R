# Contraste de las once afirmaciones del capítulo 6 con results/r6/ y el dataset (actividad V6.2).
#
# Solo lee. Las cifras de cada afirmación son las del texto final del capítulo, que vive fuera del
# repositorio y se transcribe en docs/verificacion-v6.2.md, sección 2; aquí se recalculan desde el
# valor completo de los CSV, se redondean con round de R al número de decimales del texto y se
# comparan. Termina con código 1 si alguna no coincide.
#
# Uso, desde la raíz del repositorio: Rscript docs/verificacion-v6.2/chapter_claims.R

SCRIPT <- normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)))
source(file.path(dirname(SCRIPT), "common.R"), encoding = "UTF-8")

check_inputs()
diffs <- read_result("inferencia/diferencias_por_escenario.csv")
anova <- read_result("inferencia/anova.csv")
descriptive <- read_result("descriptivo/respuesta_por_combinacion.csv")
descriptive$cv <- 100 * descriptive$de / descriptive$media
ratio <- function(v, n, p) diffs$razon[diffs$variable == v & diffs$concurrencia == n &
                                         diffs$payload == p]

cat("\na) Significancia de las diferencias por escenario\n")
significant <- diffs$significativa == "si"
not_significant <- diffs[!significant, ]
check("52 de 54 pares significativos", sum(significant) == 52 && nrow(diffs) == 54)
check("los 52, favorables a gRPC", all(diffs$favorable[significant] == "grpc"))
check("los dos no significativos: memoria con N = 10, pequeño y mediano",
      all(not_significant$variable == "mem_media_suma_servicios_mib") &&
        all(not_significant$concurrencia == 10) &&
        setequal(not_significant$payload, c("pequeno", "mediano")))

cat("\nb) Memoria en los escenarios significativos: entre un 0,5 % y un 4 % más en REST\n")
memory <- diffs[diffs$variable == "mem_media_suma_servicios_mib" & significant, ]
excess <- 100 * (range(memory$razon) - 1)
check("mínimo 0,5 %", fmt(excess[1], 1) == "0,5", fmt(excess[1], 2))
check("máximo 4 %", fmt(excess[2], 0) == "4", fmt(excess[2], 2))

cat("\nc) Demanda de CPU: razón entre 1,49 y 3,17\n")
cpu <- range(diffs$razon[diffs$variable == "d_suma_servicios_ms"])
check("rango 1,49 a 3,17", identical(unname(fmt(cpu, 2)), c("1,49", "3,17")),
      paste(fmt(cpu, 3), collapse = " a "))

cat("\nd) Razones citadas\n")
cited <- list(
  list("mediana, N = 1, pequeño", "r_mediana_ms", 1, "pequeno", "1,74"),
  list("mediana, N = 50, pequeño", "r_mediana_ms", 50, "pequeno", "3,29"),
  list("fan-out, N = 1, pequeño", "fanout_media_ms", 1, "pequeno", "2,16"),
  list("fan-out, N = 50, pequeño", "fanout_media_ms", 50, "pequeno", "5,78"),
  list("mediana, N = 50, grande", "r_mediana_ms", 50, "grande", "1,58"),
  list("p99, N = 50, pequeño", "r_p99_ms", 50, "pequeno", "1,19"))
for (c in cited) {
  value <- ratio(c[[2]], c[[3]], c[[4]])
  check(paste(c[[1]], c[[5]]), fmt(value, 2) == c[[5]], fmt(value, 3))
}

cat("\ne) Alejamiento de 1 al crecer N\n")
four <- c("r_mediana_ms", "x_200_por_s", "d_suma_servicios_ms", "fanout_media_ms")
away <- function(v, p) all(diff(abs(log(sapply(c(1, 10, 50), function(n) ratio(v, n, p))))) > 0)
check("pequeño y mediano: las cuatro se alejan de 1 al crecer N",
      all(sapply(four, function(v) away(v, "pequeno") && away(v, "mediano"))))
check("grande: la CPU y el fan-out no son monótonos",
      !away("d_suma_servicios_ms", "grande") && !away("fanout_media_ms", "grande"))
closest <- sapply(four, function(v) sapply(c(1, 10, 50), function(n) {
  a <- abs(log(sapply(names(PAYLOADS), function(p) ratio(v, n, p))))
  a[["grande"]] < min(a[["pequeno"]], a[["mediano"]])
}))
check("con cada N, las cuatro más cerca de 1 con el grande", all(closest))

cat("\nf) Análisis de varianza\n")
protocol <- anova[anova$termino == "A", ]
check("el protocolo explica entre el 1,9 % y el 23,5 %",
      identical(unname(fmt(range(protocol$porcentaje), 1)), c("1,9", "23,5")))
check("el máximo, en la CPU",
      protocol$variable[which.max(protocol$porcentaje)] == "d_suma_servicios_ms")
effects <- anova[anova$termino != "error", ]
not_sig <- effects[effects$significativo != "si", ]
check("todos significativos al 5 % salvo ABC en la memoria",
      nrow(not_sig) == 1 && not_sig$termino == "ABC" &&
        not_sig$variable == "mem_media_suma_servicios_mib", fmt_p(not_sig$p))
check("AB y AC significativos en las seis variables",
      all(effects$significativo[effects$termino %in% c("AB", "AC")] == "si") &&
        sum(effects$termino %in% c("AB", "AC")) == 12)

cat("\ng) Coeficiente de variación de las réplicas\n")
wide <- descriptive[descriptive$version == "grpc" & descriptive$payload == "grande" &
                      descriptive$concurrencia %in% c(10, 50), ]
check("gRPC, grande, N = 10 o 50: hasta el 28 %, en el fan-out",
      fmt(max(wide$cv), 0) == "28" && wide$variable[which.max(wide$cv)] == "fanout_media_ms",
      fmt(max(wide$cv), 2))
rest_fanout <- max(descriptive$cv[descriptive$version == "rest" &
                                    descriptive$variable == "fanout_media_ms"])
check("REST, fan-out: máximo del 1,3 %", fmt(rest_fanout, 1) == "1,3", fmt(rest_fanout, 2))

cat("\nh) Sensibilidad\n")
sens <- read_result("sensibilidad/diferencias_por_escenario.csv")
sens_ratio <- sens$razon[sens$variable == "fanout_media_ms" & sens$concurrencia == 50 &
                           sens$payload == "grande"]
check("fan-out, N = 50, grande: de 1,71 a 2,00",
      fmt(ratio("fanout_media_ms", 50, "grande"), 2) == "1,71" && fmt(sens_ratio, 2) == "2,00")
anova_cmp <- read_result("sensibilidad/comparacion_anova.csv")
largest <- max(abs(anova_cmp$dif_porcentaje_pp))
check("el mayor cambio de un porcentaje es de 3,1 puntos", fmt(largest, 1) == "3,1",
      fmt(largest, 3))
changed <- anova_cmp[which(anova_cmp$cambia_significancia == "si"), ]
diffs_cmp <- read_result("sensibilidad/comparacion_diferencias.csv")
check("solo cambia la significancia de ABC en la memoria",
      nrow(changed) == 1 && changed$termino == "ABC" &&
        changed$variable == "mem_media_suma_servicios_mib" &&
        all(diffs_cmp$cambia_significancia == "no"))

cat("\ni) Escala\n")
cv_median <- tapply(descriptive$cv, descriptive$variable, median)
check("CV de alrededor del 1 %: mediana del CV de cada variable entre 0,5 % y 1,5 %",
      all(cv_median > 0.5 & cv_median < 1.5), paste(fmt(range(cv_median), 2), collapse = " a "))
spread <- tapply(descriptive$media, descriptive$variable, function(m) max(m) / min(m))
orders <- log10(spread[names(spread) != "mem_media_suma_servicios_mib"])
check("medias que varían de uno a dos órdenes de magnitud",
      identical(unname(fmt(range(orders), 0)), c("1", "2")),
      paste(fmt(range(orders), 2), collapse = " a "))
check("memoria, un 7 %", fmt(100 * (spread[["mem_media_suma_servicios_mib"]] - 1), 0) == "7",
      fmt(100 * (spread[["mem_media_suma_servicios_mib"]] - 1), 2))
boxcox <- read_result("escala/boxcox.csv")
simple <- c(-1, -0.5, 0, 0.5, 1, 2)
none_inside <- boxcox$variable[mapply(function(lo, hi) {
  lo <- if (is.na(lo)) -Inf else lo
  hi <- if (is.na(hi)) Inf else hi
  !any(simple >= lo & simple <= hi)
}, boxcox$ic_inf, boxcox$ic_sup)]
check("Box-Cox: ningún valor simple en el IC en cuatro variables",
      setequal(none_inside, c("r_mediana_ms", "r_p99_ms", "d_suma_servicios_ms",
                              "fanout_media_ms")))

cat("\nj) Deriva de la memoria del sistema\n")
slopes <- read_result("memoria/pendientes.csv")
system <- slopes[slopes$componente == "sistema", ]
top <- system[which.max(system$pct_mediana), ]
check("el mayor crecimiento, gRPC con N = 1 y payload pequeño: 1,44 % por minuto",
      top$version == "grpc" && top$concurrencia == 1 && top$payload == "pequeno" &&
        fmt(top$pct_mediana, 2) == "1,44", fmt(top$pct_mediana, 4))

cat("\nk) Recuentos\n")
data <- read_dataset()
check("35 corridas marcadas", sum(data$cribado_marcada == "si") == 35)
check("59 campos", ncol(data) == 59)
plan <- gsub("\\s+", " ", paste(readLines(file.path(REPO, "docs", "plan-r6.md"),
                                          encoding = "UTF-8"), collapse = " "))
check("22,5 GiB de datos crudos (plan-r6.md, observación g)", contains(plan, "22,5 GiB exactos"))
check("sesiones de unas 4 h frente a 3,75 h estimadas (plan-r6.md)",
      contains(plan, "unas 4 h 03 min por bloque") && contains(plan, "unas 3,75 h"))

finish()
