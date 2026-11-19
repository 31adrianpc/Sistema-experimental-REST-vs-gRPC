# Pruebas de los métodos de analysis/methods.R con datos sintéticos de efectos conocidos.

section("Intervalo de confianza de la media (H.6.4)")
m <- mean_ci(1:5)
check_equal("media y desviación estándar de 1:5", c(m$mean, m$sd), c(3, sqrt(2.5)))
# t(0,975; 4) = 2,776445: 3 ± 2,776445 · √2,5 / √5.
check_equal("extremos de 1:5 frente al cálculo a mano", c(m$lower, m$upper),
            c(1.0367568, 4.9632432), tol = 1e-7)
check_equal("extremos de 1:5 frente a t.test", c(m$lower, m$upper), t.test(1:5)$conf.int)
set.seed(20261119)
x <- rnorm(9, 50, 7)
check_equal("9 réplicas frente a t.test", c(mean_ci(x)$lower, mean_ci(x)$upper),
            t.test(x)$conf.int)
check_equal("grados de libertad r − 1 = 8", mean_ci(x)$t, qt(0.975, 8))

section("Observaciones no pareadas: ν de Jain (H.6.5)")
# A mano: x = 2, 4, …, 12 e y = 1, …, 5. s_x²/n_x = 14/6 = 7/3 y s_y²/n_y = 2,5/5 = 1/2, de modo que
# ν = (17/6)² / [(7/3)²/7 + (1/2)²/6] − 2 = 578/59 − 2 = 460/59 = 7,797, que se usa como 7, con
# t[0,975; 7] = 2,365; diferencia 7 − 3 = 4 y s = √(17/6).
u <- unpaired_ci(c(2, 4, 6, 8, 10, 12), 1:5)
check_equal("ν = 460/59", u$df, 460 / 59)
check("ν redondeado hacia abajo, 7, y t = 2,365", u$df_used == 7 && u$t == 2.365)
check_equal("diferencia de Welch, 4, y error estándar de Welch, √(17/6)", c(u$diff, u$se),
            c(4, sqrt(17 / 6)))
check_equal("intervalo 4 ∓ 2,365 · √(17/6)", c(u$lower, u$upper), 4 + c(-1, 1) * 2.365 * sqrt(17 / 6))
v9 <- as.numeric(1:9)
check("ν exactamente entero (18, con varianzas iguales y 9 frente a 9): no pierde un grado",
      unpaired_ci(v9 + 10, v9)$df_used == 18)
check("ν > 30: se usa 30, con nota", unpaired_ci(rnorm(40), rnorm(40))$df_used == 30 &&
        !is.na(unpaired_ci(rnorm(40), rnorm(40))$note))
check("varianzas nulas: intervalo de un punto, sin ν",
      is.na(unpaired_ci(c(1, 1), c(2, 2))$df) && unpaired_ci(c(1, 1), c(2, 2))$lower == -1)

section("ν e intervalo frente a unpaired_ci de measurement/analyze_series.py (D-410)")
# Los mismos datos sintéticos, escritos con precisión completa, pasan por la función de R4 en
# Python. Allí unpaired_ci(a, b) da media(b) − media(a); aquí unpaired_ci(x, y), media(x) − media(y).
measurement_dir <- file.path(dirname(ANALYSIS_DIR), "measurement")
python_unpaired <- function(cases) {
  data_file <- tempfile(fileext = ".txt")
  code_file <- tempfile(fileext = ".py")
  writeLines(unlist(lapply(cases, function(cs) vapply(cs, function(v)
    paste(format_full(v), collapse = ","), character(1)))), data_file)
  writeLines(c(
    "import sys",
    "import analyze_series as a",
    "print(','.join(repr(a.T_975[i]) for i in range(1, 31)))",
    "lines = open(sys.argv[1]).read().split()",
    "for i in range(0, len(lines), 2):",
    "    x = [float(v) for v in lines[i].split(',')]",
    "    y = [float(v) for v in lines[i + 1].split(',')]",
    "    r = a.unpaired_ci(y, x)",
    "    print(','.join(repr(float(r[k])) for k in",
    "                   ('diferencia', 's', 'nu', 'nu_usado', 't', 'inferior', 'superior')))"),
    code_file)
  out <- system2("python3", c("-B", shQuote(code_file), shQuote(data_file)), stdout = TRUE,
                 env = paste0("PYTHONPATH=", shQuote(measurement_dir)))
  unlink(c(data_file, code_file))
  lapply(strsplit(out, ",", fixed = TRUE), as.numeric)
}
cases <- list(list(rnorm(9, 10, 1), rnorm(9, 12, 4)), list(rnorm(9, 5, 0.1), rnorm(6, 5.2, 2)),
              list(rnorm(7, 100, 30), rnorm(9, 80, 3)), list(rnorm(9, 50, 5), rnorm(9, 48, 5)),
              list(c(2, 4, 6, 8, 10, 12), 1:5), list(v9 + 10, v9), list(rnorm(40), rnorm(40)))
py <- python_unpaired(cases)
check("la tabla t[0,975] de R es la de analyze_series.py", identical(py[[1]], T_975))
for (k in seq_along(cases)) {
  u <- unpaired_ci(cases[[k]][[1]], cases[[k]][[2]])
  ref <- py[[k + 1]]
  label <- sprintf("caso %d (%d frente a %d)", k, length(cases[[k]][[1]]), length(cases[[k]][[2]]))
  check_equal(paste(label, "ν"), u$df, ref[3], tol = 1e-12)
  check(paste(label, "ν usado y t"), u$df_used == ref[4] && u$t == ref[5],
        sprintf("%g y %g", ref[4], ref[5]))
  check_equal(paste(label, "diferencia y error estándar"), c(u$diff, u$se), ref[1:2], tol = 1e-12)
  check_equal(paste(label, "intervalo"), c(u$lower, u$upper), ref[6:7], tol = 1e-12)
}

section("Versión favorable según la clase de utilidad (H.2.2, H.6.5)")
check("REST − gRPC > 0, mayor es mejor: rest", favorable_version(1, 2, TRUE) == "rest")
check("REST − gRPC < 0, mayor es mejor: grpc", favorable_version(-2, -1, TRUE) == "grpc")
check("REST − gRPC > 0, menor es mejor: grpc", favorable_version(1, 2, FALSE) == "grpc")
check("REST − gRPC < 0, menor es mejor: rest", favorable_version(-2, -1, FALSE) == "rest")
check("intervalo con 0: ninguna", favorable_version(-1, 1, TRUE) == "ninguna" &&
        favorable_version(0, 1, FALSE) == "ninguna")
check("clase de utilidad: solo el throughput es mayor-es-mejor",
      identical(names(HIGHER_IS_BETTER)[HIGHER_IS_BETTER], "x_200_por_s") &&
        setequal(names(HIGHER_IS_BETTER), RESPONSE_VARIABLES))
check("las seis variables, en el orden de la Tabla H.12",
      identical(RESPONSE_VARIABLES, c("r_mediana_ms", "r_p99_ms", "x_200_por_s",
                                      "d_suma_servicios_ms", "mem_media_suma_servicios_mib",
                                      "fanout_media_ms")))

section("Diferencias por escenario: razón de medias geométricas y versión favorable")
d <- make_design()
set.seed(7)
base <- 1000 * as.integer(d$concurrencia) * c(pequeno = 1, mediano = 0.8, grande = 0.3)[as.character(d$payload)]
d$x_200_por_s <- base * ifelse(d$version == "rest", 1.1, 1) * exp(rnorm(nrow(d), 0, 0.01))
d$r_mediana_ms <- 5 * ifelse(d$version == "rest", 1.2, 1) * exp(rnorm(nrow(d), 0, 0.01))
d$r_p99_ms <- 7 * exp(rnorm(nrow(d), 0, 0.01))
sx <- scenario_differences(d, "x_200_por_s", 0)
check("9 escenarios", nrow(sx) == 9)
check("throughput 10 % mayor en REST: significativa y favorable a rest",
      all(sx$significativa == "si") && all(sx$favorable == "rest"))
gm <- function(v) exp(mean(log(v)))
cell <- d$concurrencia == "1" & d$payload == "pequeno"
check_equal("razón = cociente de medias geométricas REST / gRPC", sx$razon[1],
            gm(d$x_200_por_s[cell & d$version == "rest"]) /
              gm(d$x_200_por_s[cell & d$version == "grpc"]))
check_equal("extremos de la razón = antilogaritmo de los de la diferencia",
            c(sx$razon_ic_inf, sx$razon_ic_sup), exp(c(sx$ic_inf, sx$ic_sup)))
sr <- scenario_differences(d, "r_mediana_ms", 0)
check("mediana 20 % mayor en REST: favorable a grpc", all(sr$favorable == "grpc"))
d2 <- d
d2$r_p99_ms[d2$version == "grpc"] <- d2$r_p99_ms[d2$version == "rest"]
sp <- scenario_differences(d2, "r_p99_ms", 1)
check("mismos valores en las dos versiones: no significativa, ninguna, sin razón",
      all(sp$significativa == "no") && all(sp$favorable == "ninguna") && all(is.na(sp$razon)))

section("Transformación de Box-Cox")
y <- c(0.5, 1, 2, 10, 1000)
check_equal("λ = 0 es el logaritmo", bc_transform(y, 0), log(y))
check_equal("λ = 1 es y − 1", bc_transform(y, 1), y - 1)
check("creciente en y con λ = −1, −0,5, 0,5 y 2",
      all(vapply(c(-1, -0.5, 0.5, 2), function(l) all(diff(bc_transform(y, l)) > 0), TRUE)))

section("Porcentaje de variación en un diseño equilibrado (H.6.6)")
# y = 100 + α + β + γ + (αβ) + e, con e = −4, …, 4 en cada combinación, de modo que las medias de
# celda son exactas y SSE = 18 · 60. Sumas de cuadrados esperadas: SS_A = bcr · Σα² = 648,
# SS_B = acr · Σβ² = 108, SS_C = abr · Σγ² = 756, SS_AB = cr · ΣΣ(αβ)² = 324, y 0 en AC, BC y ABC.
d <- make_design()
alpha <- c(rest = 2, grpc = -2)
beta <- c("1" = -1, "10" = 0, "50" = 1)
gamma <- c(pequeno = -3, mediano = 1, grande = 2)
ab <- rbind(rest = c("1" = 1, "10" = -2, "50" = 1), grpc = c("1" = -1, "10" = 2, "50" = -1))
v <- as.character(d$version)
n <- as.character(d$concurrencia)
p <- as.character(d$payload)
y <- 100 + alpha[v] + beta[n] + gamma[p] + ab[cbind(v, n)] + (d$replica - 5)
fit <- fit_factorial(d, y)
at <- anova_table(fit)
expected_ss <- c(A = 648, B = 108, C = 756, AB = 324, AC = 0, BC = 0, ABC = 0, error = 1080)
check_equal("sumas de cuadrados", at$ss, expected_ss, tol = 1e-9)
check_equal("porcentajes = SS / SST, con SST = 2916", at$porcentaje,
            100 * expected_ss / 2916, tol = 1e-9)
check_equal("los porcentajes suman 100", sum(at$porcentaje), 100)
check_equal("F de A = 648 / (1080 / 144) = 86,4", at$f[1], 86.4)
check("grados de libertad 1, 2, 2, 2, 2, 4, 4 y 144",
      identical(as.numeric(at$gl), c(1, 2, 2, 2, 2, 4, 4, 144)))
ej <- effects_jain(d, y)
get <- function(term, level) ej$estimacion[ej$termino == term & ej$nivel == level]
check_equal("μ = 100", get("mu", ""), 100)
check_equal("efectos de la versión", c(get("A", "rest"), get("A", "grpc")), alpha)
check_equal("efectos de la concurrencia", c(get("B", "1"), get("B", "10"), get("B", "50")), beta)
check_equal("efectos del payload",
            c(get("C", "pequeno"), get("C", "mediano"), get("C", "grande")), gamma)
check_equal("interacción versión × concurrencia",
            c(get("AB", "rest:1"), get("AB", "rest:10"), get("AB", "grpc:50")), c(1, -2, -1))
check("AC, BC y ABC nulos", all(abs(ej$estimacion[ej$termino %in% c("AC", "BC", "ABC")]) < 1e-9))
check("48 efectos: 1 + 2 + 3 + 3 + 6 + 6 + 9 + 18", nrow(ej) == 48)

section("Desviación típica de los efectos: Jain frente a lm con contr.sum (H.6.6)")
set.seed(11)
y <- 50 + 3 * alpha[v] + 2 * beta[n] + gamma[p] + ab[cbind(v, n)] + rnorm(nrow(d), 0, 3)
fit <- fit_factorial(d, y)
ej <- effects_jain(d, y)
se <- sqrt(deviance(fit) / 144)
check_equal("s_e² = cuadrado medio del error, 144 grados de libertad",
            se, summary(fit)$sigma)
check_equal("de(μ) = s_e / √162", ej$de[ej$termino == "mu"], se / sqrt(162))
check_equal("de(AB) = s_e · √(1 · 2 / 162)", unique(ej$de[ej$termino == "AB"]), se * sqrt(2 / 162))
check_equal("de(ABC) = s_e · √(1 · 2 · 2 / 162)", unique(ej$de[ej$termino == "ABC"]),
            se * sqrt(4 / 162))
ce <- coefficient_effects(fit, d)
check("18 coeficientes de lm emparejados con efectos", nrow(ce) == 18 && !anyNA(ce$termino))
cmp <- compare_effects(ej, ce)
check("18 coeficientes comparados", cmp[["n"]] == 18)
check("estimaciones de Jain = coeficientes de lm", cmp[["max_dif_estimacion"]] < 1e-10,
      sprintf("%.3g", cmp[["max_dif_estimacion"]]))
check("desviación típica de Jain = error estándar de lm", cmp[["max_dif_relativa_de"]] < 1e-10,
      sprintf("%.3g", cmp[["max_dif_relativa_de"]]))
cmp <- compare_effects(ej, effects_lm(fit, d))
check("los 48 efectos, también los de los últimos niveles, frente a L·β y L·V·L'",
      cmp[["n"]] == 48 && cmp[["max_dif_estimacion"]] < 1e-10 && cmp[["max_dif_relativa_de"]] < 1e-10,
      sprintf("%.3g y %.3g", cmp[["max_dif_estimacion"]], cmp[["max_dif_relativa_de"]]))
check_equal("intervalo con t de 144 grados de libertad", ej$ic_sup - ej$estimacion,
            qt(0.975, 144) * ej$de)
check("significativo si el intervalo no incluye 0",
      all((ej$significativo == "si") == (ej$ic_inf > 0 | ej$ic_sup < 0)))

section("Regla de escala del paso 1 de H.6.7 (Jain, Tabla 15.9)")
rule <- function(b, lo, hi) choose_scale(b, lo, hi)
check("λ = 1 − b para los cinco candidatos: 1, 0,5, 0, −0,5 y −1",
      identical(vapply(SLOPE_CANDIDATES, function(b) choose_scale(b, b - 0.01, b + 0.01)$lambda,
                       numeric(1)), c(1, 0.5, 0, -0.5, -1)))
check("intervalo de b con 1: logaritmo, aunque 1,5 esté más cerca de b",
      rule(1.4, 0.9, 1.9)$lambda == 0 && rule(1.4, 0.9, 1.9)$b == 1)
check("extremo del intervalo en 1: logaritmo", rule(0.7, 0.4, 1)$lambda == 0)
check("intervalo enorme que incluye 1 (b = 6,1 [−1,0; 13,2]): logaritmo",
      rule(6.1, -1.02, 13.24)$lambda == 0)
check("[1,1; 1,6] con b = 1,38: b = 1,5, λ = −0,5", rule(1.38, 1.1, 1.6)$lambda == -0.5)
check("[0,4; 0,8] con b = 0,6: raíz, λ = 0,5", rule(0.6, 0.4, 0.8)$lambda == 0.5)
check("[−0,2; 0,3] con b = 0,1: sin transformar, λ = 1", rule(0.1, -0.2, 0.3)$lambda == 1)
check("[1,8; 2,4] con b = 2,1: inversa, λ = −1", rule(2.1, 1.8, 2.4)$lambda == -1)
check("[0,6; 0,9]: ningún candidato dentro, NA",
      is.na(rule(0.75, 0.6, 0.9)$lambda) &&
        rule(0.75, 0.6, 0.9)$reason == "ningún candidato dentro del intervalo de b")
check("[2,2; 3,0]: ningún candidato dentro, NA", is.na(rule(2.6, 2.2, 3)$lambda))
check("b = 0,25 equidistante de 0 y 0,5, los dos dentro: empate, NA",
      is.na(rule(0.25, -0.1, 0.6)$lambda) && rule(0.25, -0.1, 0.6)$reason == "empate entre dos candidatos")

section("Relación entre la desviación estándar y la media en datos sintéticos (H.6.7, paso 1)")
# 18 combinaciones con medias de 10 a 1000 y 9 réplicas normales cada una, con s ∝ media^b
# conocido. La desviación de 9 réplicas varía alrededor de un 25 % de la verdadera, de modo que
# b estimado se aleja algo de b, y su intervalo debe contenerlo.
d <- make_design()
cell <- as.integer(interaction(d$version, d$concurrencia, d$payload))
m <- exp(seq(log(10), log(1000), length.out = 18))
synthetic_slope <- function(target_sd, seed) {
  set.seed(seed)
  dd <- d
  dd$x <- m[cell] + target_sd[cell] * rnorm(nrow(d))
  desc <- describe_by_cell(dd, "x", ci = FALSE)
  slope <- sd_mean_slope(desc$media, desc$de)
  list(desc = desc, slope = slope, choice = choose_scale(slope$b, slope$lower, slope$upper))
}
for (case in list(list(b = 1, sd = 0.05 * m, lambda = 0, name = "s ∝ media: logaritmo"),
                  list(b = 0, sd = rep(1, 18), lambda = 1, name = "s constante: sin transformar"),
                  list(b = 2, sd = 1e-4 * m^2, lambda = -1, name = "s ∝ media²: inversa"))) {
  r <- synthetic_slope(case$sd, 30 + case$b)
  check(paste0(case$name, ", el intervalo de b contiene ", case$b),
        r$slope$lower <= case$b && case$b <= r$slope$upper,
        sprintf("b = %.3f [%.3f, %.3f]", r$slope$b, r$slope$lower, r$slope$upper))
  check(paste0(case$name, ", λ = ", case$lambda), identical(r$choice$lambda, case$lambda),
        r$choice$reason)
}
r <- synthetic_slope(0.05 * m, 31)
f <- lm(log(de) ~ log(media), data = r$desc)
check_equal("b y su intervalo = los de lm y confint, con 16 grados de libertad",
            c(r$slope$b, r$slope$lower, r$slope$upper), c(coef(f)[2], confint(f)[2, ]))
check("16 grados de libertad con 18 combinaciones", r$slope$df == 16 && r$slope$n == 18)
check_error("una desviación estándar nula es un error", sd_mean_slope(c(1, 2, 3), c(1, 0, 2)))

section("Box-Cox sobre datos sintéticos de escala conocida (H.6.7, paso 2, que se informa)")
cellmean <- exp(seq(log(10), log(1000), length.out = 18))[as.integer(interaction(
  d$version, d$concurrencia, d$payload))]
set.seed(5)
ylog <- exp(log(cellmean) + rnorm(nrow(d), 0, 0.05))
prof <- boxcox_profile(fit_factorial(d, ylog))
check("multiplicativo (lognormal): el intervalo incluye 0 y excluye 1",
      prof$lower <= 0 && prof$upper >= 0 && prof$upper < 1,
      sprintf("λ = %.3f [%.3f, %.3f]", prof$lambda, prof$lower, prof$upper))
check_equal("boxcox_loglik en λ estimado = máximo", boxcox_loglik(fit_factorial(d, ylog), prof$lambda),
            prof$loglik_max)
grid_ll <- MASS::boxcox(fit_factorial(d, ylog), lambda = prof$grid, plotit = FALSE)$y
check("el máximo refinado está a menos de un paso de rejilla del de MASS::boxcox",
      abs(prof$lambda - prof$grid[which.max(grid_ll)]) <= 0.01)
ll_at <- MASS::boxcox(fit_factorial(d, ylog), lambda = c(prof$lower, prof$upper),
                      plotit = FALSE)$y
check_equal("log-verosimilitud en los extremos = máximo − qchisq(0,95; 1) / 2", ll_at,
            rep(prof$loglik_max - qchisq(0.95, 1) / 2, 2), tol = 1e-8)
yadd <- 100 * seq(1, 10, length.out = 18)[as.integer(interaction(
  d$version, d$concurrencia, d$payload))] + rnorm(nrow(d), 0, 5)
prof <- boxcox_profile(fit_factorial(d, yadd))
check("aditivo con varianza constante: el intervalo incluye 1",
      prof$lower <= 1 && 1 <= prof$upper,
      sprintf("λ = %.3f [%.3f, %.3f]", prof$lambda, prof$lower, prof$upper))
yinv <- 1 / (seq(0.001, 0.01, length.out = 18)[as.integer(interaction(
  d$version, d$concurrencia, d$payload))] + rnorm(nrow(d), 0, 0.00005))
prof <- boxcox_profile(fit_factorial(d, yinv))
check("inverso normal: el intervalo incluye −1 y excluye 0",
      prof$lower <= -1 && -1 <= prof$upper && prof$upper < 0,
      sprintf("λ = %.3f [%.3f, %.3f]", prof$lambda, prof$lower, prof$upper))

section("Exclusión por variable (H.6.8)")
e <- data.frame(id = letters[1:6], cribado_variables = c(
  "ninguna", "r_p99_ms", "x_200_por_s;r_mediana_ms", "r_mediana_ms;r_p99_ms;fanout_media_ms",
  "mem_media_suma_servicios_mib", "d_suma_servicios_ms"), stringsAsFactors = FALSE)
kept <- function(variable) exclude_marked(e, variable)$id
check("r_p99_ms excluye b y d", identical(kept("r_p99_ms"), c("a", "c", "e", "f")))
check("r_mediana_ms excluye c y d", identical(kept("r_mediana_ms"), c("a", "b", "e", "f")))
check("x_200_por_s excluye solo c", identical(kept("x_200_por_s"), c("a", "b", "d", "e", "f")))
check("memoria excluye solo e", identical(kept("mem_media_suma_servicios_mib"),
                                          c("a", "b", "c", "d", "f")))
check("demanda excluye solo f", identical(kept("d_suma_servicios_ms"), c("a", "b", "c", "d", "e")))
check("fan-out excluye solo d", identical(kept("fanout_media_ms"), c("a", "b", "c", "e", "f")))
check("«ninguna» no excluye nada", "a" %in% kept("r_p99_ms"))
check_error("un nombre que no es variable de respuesta es un error", exclude_marked(e, "r_p99"))
e2 <- e
e2$cribado_variables[2] <- "r_p99"
check_error("una marca desconocida es un error", exclude_marked(e2, "r_p99_ms"))
e2$cribado_variables[2] <- NA
check_error("una marca NA es un error", exclude_marked(e2, "r_p99_ms"))

section("Tipo III en el diseño desequilibrado (H.6.8)")
set.seed(13)
y <- 50 + 3 * alpha[v] + 2 * beta[n] + gamma[p] + ab[cbind(v, n)] + rnorm(nrow(d), 0, 3)
fit <- fit_factorial(d, y)
check_equal("diseño equilibrado: tipo III = secuencial", anova_type3_table(fit)$ss,
            anova_table(fit)$ss, tol = 1e-9)
drop <- c(1, 2, 3, 10, 19, 40, 41, 100, 101, 102, 150)
du <- d[-drop, ]
yu <- y[-drop]
fu <- fit_factorial(du, yu)
t3 <- anova_type3_table(fu)
beta_u <- coef(fu)
assign <- attr(model.matrix(fu), "assign")
sigma2 <- deviance(fu) / df.residual(fu)
wald <- vapply(seq_along(TERMS), function(k) {
  idx <- which(assign == k)
  drop(t(beta_u[idx]) %*% solve(vcov(fu)[idx, idx]) %*% beta_u[idx]) * sigma2
}, numeric(1))
check_equal("SS de tipo III de drop1 = forma cuadrática de Wald de cada término",
            t3$ss[1:7], wald, tol = 1e-8)
check_equal("porcentaje = SS de tipo III / SST", t3$porcentaje,
            100 * t3$ss / sum((yu - mean(yu))^2))
check_equal("F de tipo III = (SS / gl) / cuadrado medio del error", t3$f[1:7],
            (t3$ss[1:7] / t3$gl[1:7]) / sigma2)
check("los siete términos y el error", identical(t3$termino, c(names(TERMS), "error")))

section("Efectos en el diseño desequilibrado: medias no ponderadas")
eu <- effects_lm(fu, du)
cells <- aggregate(yu, du[FACTORS], mean)
names(cells)[4] <- "y"
twice <- rbind(cells, cells)
ref <- effects_jain(twice, twice$y)
cmp <- compare_effects(ref, eu)
check("los 48 efectos de lm = los de las medias de celda no ponderadas",
      cmp[["n"]] == 48 && cmp[["max_dif_estimacion"]] < 1e-9,
      sprintf("%.3g", cmp[["max_dif_estimacion"]]))
check("grados de libertad del error = 162 − 11 − 18", unique(eu$gl) == 162 - 11 - 18)

section("Pendientes de la memoria por escenario")
dm <- make_design()
dm$mem_media_suma_servicios_mib <- 2000
dm$mem_pendiente_mib_min_suma_servicios <- dm$replica
for (s in SERVICES) {
  dm[[paste0("mem_media_mib_", s)]] <- 500
  dm[[paste0("mem_pendiente_mib_min_", s)]] <- dm$replica / 4
}
ms <- memory_slopes(dm)
check("18 escenarios × 5 componentes", nrow(ms) == 90)
row <- ms[ms$componente == "sistema", ][1, ]
check_equal("mediana, mínimo y máximo de 1, …, 9", c(row$pendiente_mediana, row$pendiente_min,
                                                     row$pendiente_max), c(5, 1, 9))
check_equal("porcentaje por minuto de la media de cada corrida",
            c(row$pct_mediana, row$pct_min, row$pct_max), 100 * c(5, 1, 9) / 2000)
flagged <- ms[ms$no_estacionaria == "si", ]
check("solo REST con N = 50 y payload grande, no estacionaria, en sus 5 componentes",
      nrow(flagged) == 5 && all(flagged$version == "rest") && all(flagged$concurrencia == "50") &&
        all(flagged$payload == "grande"))
