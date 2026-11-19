# Métodos estadísticos del análisis de una serie (anexo H, H.6; tareas 6.3.1 a 6.3.3).
#
# Funciones puras: reciben vectores o tablas y devuelven tablas, sin leer ni escribir archivos.
# Las usan run_all.R y las pruebas de tests/run_tests.R. Solo dependen de R base y de MASS.
#
# Diseño (H.6.1): la unidad de observación es la corrida. Tres factores, todos como factores:
# A, la versión (protocolo), con a = 2 niveles; B, la concurrencia, con b = 3; C, el payload,
# con c = 3; y r réplicas por combinación. El modelo es el factorial completo,
# y = μ + A + B + C + AB + AC + BC + ABC + e (H.6.6).

# Las seis variables de respuesta (H.6.3), en el orden de la Tabla H.12.
RESPONSE_VARIABLES <- c("r_mediana_ms", "r_p99_ms", "x_200_por_s", "d_suma_servicios_ms",
                        "mem_media_suma_servicios_mib", "fanout_media_ms")

# Clase de utilidad (H.2.2): el throughput, mayor es mejor; las otras cinco, menor es mejor.
HIGHER_IS_BETTER <- c(r_mediana_ms = FALSE, r_p99_ms = FALSE, x_200_por_s = TRUE,
                      d_suma_servicios_ms = FALSE, mem_media_suma_servicios_mib = FALSE,
                      fanout_media_ms = FALSE)

FACTORS <- c("version", "concurrencia", "payload")
VERSION_LEVELS <- c("rest", "grpc")
CONCURRENCY_LEVELS <- c("1", "10", "50")
PAYLOAD_LEVELS <- c("pequeno", "mediano", "grande")

# Términos del modelo: la letra de H.6.6 y la etiqueta de R.
TERMS <- c(A = "version", B = "concurrencia", C = "payload", AB = "version:concurrencia",
           AC = "version:payload", BC = "concurrencia:payload",
           ABC = "version:concurrencia:payload")

# Exponentes b de la relación s ∝ media^b de la Tabla 15.9 de Jain (1991, p. 262), con la
# transformación que corresponde a cada uno, λ = 1 − b: b = 0, sin transformar (λ = 1); 0,5, raíz
# (λ = 0,5); 1, logaritmo (λ = 0); 1,5, λ = −0,5; 2, inversa (λ = −1). Regla de escala de H.6.7,
# paso 1 (decisión del autor del 19 nov 2026).
SLOPE_CANDIDATES <- c(0, 0.5, 1, 1.5, 2)

CONFIDENCE <- 0.95

FACTORIAL_FORMULA <- y ~ version * concurrencia * payload
SUM_CONTRASTS <- list(version = "contr.sum", concurrencia = "contr.sum", payload = "contr.sum")

yes_no <- function(x) ifelse(x, "si", "no")


# --- H.6.4: media, desviación estándar e intervalo de confianza de la media ------------------

# Intervalo de confianza de la media con t de n − 1 grados de libertad.
mean_ci <- function(x, level = CONFIDENCE) {
  n <- length(x)
  m <- mean(x)
  s <- sd(x)
  t <- qt(1 - (1 - level) / 2, n - 1)
  half <- t * s / sqrt(n)
  list(n = n, mean = m, sd = s, t = t, lower = m - half, upper = m + half)
}


# Variables descriptivas de la tarea 6.3.1, además de las de respuesta: los percentiles 90 y 95,
# la media del tiempo de respuesta, la utilización y la demanda de cada contenedor, el máximo de
# memoria de cada servicio y del sistema, el tiempo de cada rama, N_ef y Z.
CONTAINERS <- c("orquestador", "catalogo", "inventario", "precios", "k6", "prometheus", "lector")
SERVICES <- c("orquestador", "catalogo", "inventario", "precios")
BRANCHES <- c("catalogo", "inventario", "precios")
COMPLEMENTARY_VARIABLES <- c(
  "r_p90_ms", "r_p95_ms", "r_media_ms",
  as.vector(rbind(paste0("u_", CONTAINERS), paste0("d_", CONTAINERS, "_ms"))),
  paste0("mem_max_mib_", SERVICES), "mem_max_suma_servicios_mib",
  paste0("rama_media_ms_", BRANCHES), "n_ef", "z_us")

# Por variable y combinación de versión, concurrencia y payload: n, media y desviación estándar,
# y con ci = TRUE, el intervalo de confianza de la media de H.6.4.
describe_by_cell <- function(data, variables, ci = TRUE) {
  rows <- list()
  for (variable in variables) for (v in levels(data$version))
    for (n in levels(data$concurrencia)) for (p in levels(data$payload)) {
      x <- data[[variable]][data$version == v & data$concurrencia == n & data$payload == p]
      m <- mean_ci(x)
      row <- data.frame(variable = variable, version = v, concurrencia = n, payload = p,
                        n = m$n, media = m$mean, de = m$sd, stringsAsFactors = FALSE)
      if (ci) {
        row$t <- m$t
        row$ic_inf <- m$lower
        row$ic_sup <- m$upper
      }
      rows[[length(rows) + 1]] <- row
    }
  do.call(rbind, rows)
}


# --- H.6.5: diferencia de medias para observaciones no pareadas -------------------------------

# Cuantiles t[0,975; ν] para ν = 1, …, 30: la tabla de measurement/analyze_series.py (D-410). Los
# grados no enteros se redondean hacia abajo, con la convención de la entrada 5 de
# docs/decisiones-pendientes.md (D-394), la conservadora; ν > 30 se trata como 30 y ν < 1 como 1,
# con nota.
T_975 <- c(12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179,
           2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064,
           2.060, 2.056, 2.052, 2.048, 2.045, 2.042)

# ν usado, t de la tabla y nota. R calcula ν en coma flotante, y un ν que vale exactamente un
# entero puede quedar justo por debajo por el redondeo binario y perder un grado al redondearlo
# hacia abajo; analyze_series.py lo evita con fracciones exactas, y aquí, con una tolerancia de
# 1e-9 antes de redondear.
t_table_975 <- function(nu) {
  used <- floor(nu + 1e-9)
  note <- NA_character_
  if (used < 1) {
    note <- sprintf("ν = %.3f < 1: se usa ν = 1", nu)
    used <- 1
  } else if (used > length(T_975)) {
    note <- sprintf("ν = %.3f > 30: se usa ν = 30", nu)
    used <- length(T_975)
  }
  list(used = used, t = T_975[used], note = note)
}

# Intervalo de confianza del 95 % de mean(x) − mean(y) para observaciones no pareadas, con el
# procedimiento que fija H.6.5: Jain (1991, §13.4.2, pp. 209–210). La diferencia de medias y su
# error estándar, s = √(s_x²/n_x + s_y²/n_y), son los de Welch; el número efectivo de grados de
# libertad es el de Jain,
#   ν = (s_x²/n_x + s_y²/n_y)² / [(1/(n_x+1))·(s_x²/n_x)² + (1/(n_y+1))·(s_y²/n_y)²] − 2,
# con t[0,975; ν] de T_975. Es el cálculo de unpaired_ci de measurement/analyze_series.py, que
# da media(b) − media(a): unpaired_ci(x, y) aquí es unpaired_ci(y, x) allí.
unpaired_ci <- function(x, y) {
  nx <- length(x)
  ny <- length(y)
  vx <- var(x) / nx
  vy <- var(y) / ny
  se <- sqrt(vx + vy)
  diff <- mean(x) - mean(y)
  out <- list(nx = nx, ny = ny, mean_x = mean(x), mean_y = mean(y), sd_x = sd(x), sd_y = sd(y),
              diff = diff, se = se)
  denominator <- vx^2 / (nx + 1) + vy^2 / (ny + 1)
  if (denominator == 0) {
    return(c(out, list(df = NA_real_, df_used = NA_real_, t = NA_real_, note = "varianzas nulas",
                       lower = diff, upper = diff)))
  }
  df <- (vx + vy)^2 / denominator - 2
  tt <- t_table_975(df)
  c(out, list(df = df, df_used = tt$used, t = tt$t, note = tt$note, lower = diff - tt$t * se,
              upper = diff + tt$t * se))
}

# Versión favorable según la clase de utilidad, para una diferencia REST − gRPC en una escala
# creciente con la variable. «ninguna» si el intervalo incluye 0.
favorable_version <- function(lower, upper, higher_is_better) {
  ifelse(lower <= 0 & upper >= 0, "ninguna",
         ifelse((lower > 0) == higher_is_better, "rest", "grpc"))
}


# --- H.6.7: escala ----------------------------------------------------------------------------

# Transformación de Box-Cox, (y^λ − 1) / λ, o log(y) con λ = 0. Es creciente en y para todo λ,
# de modo que una diferencia positiva en la escala transformada conserva su sentido. Con λ = 1
# es y − 1: la diferencia de medias, sus intervalos, los porcentajes y las F son los de la
# escala original.
bc_transform <- function(y, lambda) {
  if (lambda == 0) log(y) else (y^lambda - 1) / lambda
}

scale_label <- function(lambda) {
  if (is.na(lambda)) return(NA_character_)
  if (lambda == 1) return("original")
  if (lambda == 0) return("logaritmo")
  paste0("potencia ", format(lambda))
}

# El modelo factorial completo con contrastes de suma sobre la tabla data, con la respuesta y.
fit_factorial <- function(data, y) {
  d <- data.frame(y = y, version = data$version, concurrencia = data$concurrencia,
                  payload = data$payload)
  lm(FACTORIAL_FORMULA, data = d, contrasts = SUM_CONTRASTS, y = TRUE, qr = TRUE)
}

# Paso 2 de H.6.7, que se informa y no elige: la verosimilitud perfilada de Box-Cox (MASS::boxcox)
# del modelo fit, con λ estimado y su intervalo de confianza: los λ cuya log-verosimilitud no baja más de qchisq(level, 1) / 2 del
# máximo. Busca en una rejilla sobre range, refina el máximo con optimize y los extremos con
# uniroot. Un extremo que la rejilla no alcanza queda NA.
boxcox_profile <- function(fit, range = c(-10, 10), step = 0.01, level = CONFIDENCE) {
  loglik <- function(lambda) MASS::boxcox(fit, lambda = lambda, plotit = FALSE)$y
  grid <- seq(range[1], range[2], by = step)
  ll <- loglik(grid)
  i <- which.max(ll)
  if (i == 1 || i == length(grid)) {
    return(list(lambda = NA_real_, lower = NA_real_, upper = NA_real_, loglik_max = ll[i],
                threshold = NA_real_, grid = grid, loglik = ll))
  }
  opt <- optimize(loglik, c(grid[i - 1], grid[i + 1]), maximum = TRUE, tol = 1e-10)
  threshold <- opt$objective - qchisq(level, 1) / 2
  f <- function(lambda) loglik(lambda) - threshold
  below <- which(ll < threshold)
  left <- below[below < i]
  right <- below[below > i]
  lower <- if (length(left)) {
    j <- max(left)
    uniroot(f, c(grid[j], grid[j + 1]), tol = 1e-10)$root
  } else NA_real_
  upper <- if (length(right)) {
    j <- min(right)
    uniroot(f, c(grid[j - 1], grid[j]), tol = 1e-10)$root
  } else NA_real_
  list(lambda = opt$maximum, lower = lower, upper = upper, loglik_max = opt$objective,
       threshold = threshold, grid = grid, loglik = ll)
}

# Paso 1 de H.6.7, hecho cuantitativo: regresión de log(s) sobre log(media) en las combinaciones de
# una variable, s ∝ media^b, con b estimado y su intervalo de confianza del 95 %, con t de
# (combinaciones − 2) grados de libertad: 16 con las 18 combinaciones del diseño.
sd_mean_slope <- function(means, sds) {
  if (any(means <= 0) || any(sds <= 0)) stop("la media y la desviación estándar deben ser positivas")
  fit <- lm(log(sds) ~ log(means))
  cf <- summary(fit)$coefficients
  df <- df.residual(fit)
  t <- qt(1 - (1 - CONFIDENCE) / 2, df)
  b <- cf[2, "Estimate"]
  se <- cf[2, "Std. Error"]
  list(n = length(means), b = b, se = se, df = df, t = t, lower = b - t * se, upper = b + t * se,
       intercept = cf[1, "Estimate"])
}

# Regla de escala (H.6.7, paso 1): si el intervalo de b incluye 1, logaritmo; si no, el candidato
# de SLOPE_CANDIDATES dentro del intervalo más cercano a b estimado, con λ = 1 − b. Sin ninguno
# dentro, o con un empate entre dos, devuelve NA con el motivo: el análisis se detiene y se reporta.
choose_scale <- function(b, lower, upper, candidates = SLOPE_CANDIDATES) {
  none <- function(reason) list(b = NA_real_, lambda = NA_real_, reason = reason)
  if (lower <= 1 && 1 <= upper) {
    return(list(b = 1, lambda = 0, reason = "el intervalo de b incluye 1"))
  }
  inside <- candidates[candidates >= lower & candidates <= upper]
  if (!length(inside)) return(none("ningún candidato dentro del intervalo de b"))
  d <- abs(inside - b)
  if (sum(d == min(d)) > 1) return(none("empate entre dos candidatos"))
  chosen <- inside[which.min(d)]
  list(b = chosen, lambda = 1 - chosen,
       reason = "candidato dentro del intervalo más cercano a b estimado")
}

# Log-verosimilitud perfilada de Box-Cox del modelo fit en un λ.
boxcox_loglik <- function(fit, lambda) MASS::boxcox(fit, lambda = lambda, plotit = FALSE)$y


# --- H.6.6: análisis de varianza --------------------------------------------------------------

term_letter <- function(label) names(TERMS)[match(label, TERMS)]

# Tabla del análisis de varianza de un diseño equilibrado: para cada efecto, la suma de
# cuadrados, el porcentaje de la variación total que explica (SS del efecto / SST, con
# SST = Σ(y − ȳ)²), el cuadrado medio, F y su p. Con el diseño equilibrado, las sumas
# secuenciales de anova() son las de cada efecto, y suman SST.
anova_table <- function(fit) {
  a <- anova(fit)
  y <- fit$y
  sst <- sum((y - mean(y))^2)
  labels <- trimws(rownames(a))
  is_error <- labels == "Residuals"
  data.frame(
    termino = ifelse(is_error, "error", term_letter(labels)),
    factores = ifelse(is_error, "error", labels),
    gl = a$Df, ss = a$`Sum Sq`, porcentaje = 100 * a$`Sum Sq` / sst, cm = a$`Mean Sq`,
    f = a$`F value`, p = a$`Pr(>F)`,
    significativo = ifelse(is_error, NA, yes_no(a$`Pr(>F)` < 1 - CONFIDENCE)),
    stringsAsFactors = FALSE)
}

# Lo mismo con sumas de cuadrados de tipo III, para el diseño desequilibrado de la sensibilidad
# (H.6.8): contrastes de suma (fit_factorial) y drop1 con todos los términos. El porcentaje es
# la SS de tipo III del efecto entre SST; en el diseño desequilibrado, esas sumas no suman SST.
anova_type3_table <- function(fit) {
  d <- drop1(fit, scope = ~ ., test = "F")
  y <- fit$y
  sst <- sum((y - mean(y))^2)
  labels <- trimws(rownames(d))[-1]
  d <- d[-1, ]
  sse <- deviance(fit)
  dfe <- df.residual(fit)
  rbind(
    data.frame(termino = term_letter(labels), factores = labels, gl = d$Df,
               ss = d$`Sum of Sq`, porcentaje = 100 * d$`Sum of Sq` / sst,
               cm = d$`Sum of Sq` / d$Df, f = d$`F value`, p = d$`Pr(>F)`,
               significativo = yes_no(d$`Pr(>F)` < 1 - CONFIDENCE), stringsAsFactors = FALSE),
    data.frame(termino = "error", factores = "error", gl = dfe, ss = sse,
               porcentaje = 100 * sse / sst, cm = sse / dfe, f = NA, p = NA,
               significativo = NA, stringsAsFactors = FALSE))
}

# Combinaciones de niveles de los factores de un término, con el primer factor como el más
# lento, en el orden de sus niveles.
term_levels <- function(factors, data) {
  lv <- lapply(factors, function(f) levels(data[[f]]))
  names(lv) <- factors
  expand.grid(rev(lv), stringsAsFactors = FALSE)[, factors, drop = FALSE]
}

# Efectos del modelo factorial de un diseño equilibrado, con su desviación típica por la
# fórmula de Jain: Var = s_e² · ∏(niveles − 1 de los factores del término) / (a·b·c·r), con
# s_e² el cuadrado medio del error y a·b·c·(r − 1) grados de libertad. Cada efecto se calcula
# de las medias marginales por inclusión-exclusión: el de un término con factores S en la
# combinación l es Σ_{T ⊆ S} (−1)^{|S| − |T|} ȳ_T(l), con ȳ_∅ la media general. μ es la media
# general, con Var = s_e² / (a·b·c·r).
effects_jain <- function(data, y) {
  cells <- interaction(data$version, data$concurrencia, data$payload, drop = TRUE)
  counts <- table(cells)
  if (length(counts) != length(VERSION_LEVELS) * length(CONCURRENCY_LEVELS) *
      length(PAYLOAD_LEVELS) || length(unique(as.vector(counts))) != 1) {
    stop("effects_jain exige un diseño equilibrado y completo")
  }
  r <- as.vector(counts)[1]
  nlev <- c(version = nlevels(data$version), concurrencia = nlevels(data$concurrencia),
            payload = nlevels(data$payload))
  abc <- prod(nlev)
  sse <- sum((y - ave(y, cells))^2)
  dfe <- abc * (r - 1)
  se2 <- sse / dfe
  t <- qt(1 - (1 - CONFIDENCE) / 2, dfe)
  marginal <- function(fs, combo) {
    if (!length(fs)) return(mean(y))
    keep <- Reduce(`&`, lapply(fs, function(f) data[[f]] == combo[[f]]))
    mean(y[keep])
  }
  rows <- list(data.frame(termino = "mu", factores = "media general", nivel = "",
                          estimacion = mean(y), de = sqrt(se2 / (abc * r)),
                          stringsAsFactors = FALSE))
  for (letter in names(TERMS)) {
    fs <- strsplit(TERMS[[letter]], ":", fixed = TRUE)[[1]]
    combos <- term_levels(fs, data)
    subsets <- unlist(lapply(0:length(fs), function(k) combn(fs, k, simplify = FALSE)),
                      recursive = FALSE)
    est <- vapply(seq_len(nrow(combos)), function(i) {
      combo <- as.list(combos[i, , drop = FALSE])
      sum(vapply(subsets, function(s) (-1)^(length(fs) - length(s)) * marginal(s, combo),
                 numeric(1)))
    }, numeric(1))
    rows[[letter]] <- data.frame(
      termino = letter, factores = TERMS[[letter]],
      nivel = do.call(paste, c(unname(as.list(combos)), sep = ":")), estimacion = est,
      de = sqrt(se2 * prod(nlev[fs] - 1) / (abc * r)), stringsAsFactors = FALSE)
  }
  out <- do.call(rbind, rows)
  rownames(out) <- NULL
  out$gl <- dfe
  out$ic_inf <- out$estimacion - t * out$de
  out$ic_sup <- out$estimacion + t * out$de
  out$significativo <- yes_no(out$ic_inf > 0 | out$ic_sup < 0)
  out
}

# Los mismos efectos a partir de los coeficientes de lm con contrastes de suma (fit_factorial),
# con su error estándar por la matriz de covarianzas: el efecto de un término en una combinación
# es L·β, con L la fila de la matriz del modelo de esa combinación restringida a las columnas del
# término, y su varianza, L·V·L'. Son los parámetros del modelo con restricciones de suma cero,
# los de las medias no ponderadas: sirve también para el diseño desequilibrado.
effects_lm <- function(fit, data) {
  beta <- coef(fit)
  if (anyNA(beta)) stop("effects_lm exige que todas las combinaciones tengan observaciones")
  v <- vcov(fit)
  dfe <- df.residual(fit)
  t <- qt(1 - (1 - CONFIDENCE) / 2, dfe)
  grid <- term_levels(FACTORS, data)
  for (f in FACTORS) grid[[f]] <- factor(grid[[f]], levels = levels(data[[f]]))
  grid$y <- 0
  mm <- model.matrix(FACTORIAL_FORMULA, grid, contrasts.arg = SUM_CONTRASTS)
  assign <- attr(mm, "assign")
  labels <- attr(terms(FACTORIAL_FORMULA), "term.labels")
  one <- function(L) c(sum(L * beta), sqrt(drop(t(L) %*% v %*% L)))
  L0 <- as.numeric(assign == 0)
  rows <- list(data.frame(termino = "mu", factores = "media general", nivel = "",
                          estimacion = one(L0)[1], de = one(L0)[2], stringsAsFactors = FALSE))
  for (letter in names(TERMS)) {
    fs <- strsplit(TERMS[[letter]], ":", fixed = TRUE)[[1]]
    combos <- term_levels(fs, data)
    k <- match(TERMS[[letter]], labels)
    res <- t(vapply(seq_len(nrow(combos)), function(i) {
      row <- which(Reduce(`&`, lapply(fs, function(f) grid[[f]] == combos[i, f])))[1]
      one(ifelse(assign == k, mm[row, ], 0))
    }, numeric(2)))
    rows[[letter]] <- data.frame(
      termino = letter, factores = TERMS[[letter]],
      nivel = do.call(paste, c(unname(as.list(combos)), sep = ":")), estimacion = res[, 1],
      de = res[, 2], stringsAsFactors = FALSE)
  }
  out <- do.call(rbind, rows)
  rownames(out) <- NULL
  out$gl <- dfe
  out$ic_inf <- out$estimacion - t * out$de
  out$ic_sup <- out$estimacion + t * out$de
  out$significativo <- yes_no(out$ic_inf > 0 | out$ic_sup < 0)
  out
}


# Los coeficientes de lm con contrastes de suma, con su error estándar de summary(), como
# efectos: el coeficiente «concurrencia2» es el efecto del segundo nivel de la concurrencia, y
# «version1:concurrencia2», el de (primera versión, segundo nivel). Con contr.sum, el último
# nivel de cada factor no tiene coeficiente propio.
coefficient_effects <- function(fit, data) {
  cf <- summary(fit)$coefficients
  names <- rownames(cf)
  parse <- function(name) {
    if (name == "(Intercept)") return(c("mu", ""))
    parts <- strsplit(name, ":", fixed = TRUE)[[1]]
    fs <- sub("[0-9]+$", "", parts)
    idx <- as.integer(sub("^[^0-9]+", "", parts))
    lv <- mapply(function(f, i) levels(data[[f]])[i], fs, idx)
    c(term_letter(paste(fs, collapse = ":")), paste(lv, collapse = ":"))
  }
  key <- t(vapply(names, parse, character(2)))
  data.frame(termino = key[, 1], nivel = key[, 2], estimacion = cf[, "Estimate"],
             de = cf[, "Std. Error"], row.names = NULL, stringsAsFactors = FALSE)
}

# Compara dos tablas de efectos por (termino, nivel): número de efectos comparados y las
# máximas diferencias absoluta de la estimación y relativa de la desviación típica.
compare_effects <- function(reference, other) {
  m <- merge(reference[c("termino", "nivel", "estimacion", "de")],
             other[c("termino", "nivel", "estimacion", "de")], by = c("termino", "nivel"))
  c(n = nrow(m), max_dif_estimacion = max(abs(m$estimacion.x - m$estimacion.y)),
    max_dif_relativa_de = max(abs(m$de.x - m$de.y) / m$de.x))
}

# --- H.6.5 por escenario ----------------------------------------------------------------------

# Intervalo de la diferencia REST − gRPC en cada escenario (combinación de concurrencia y
# payload) de la variable, en la escala de λ, con unpaired_ci. En escala logarítmica, el antilogaritmo de la
# estimación y de los extremos es la razón de medias geométricas REST / gRPC.
scenario_differences <- function(data, variable, lambda) {
  y <- bc_transform(data[[variable]], lambda)
  rows <- list()
  for (n in levels(data$concurrencia)) for (p in levels(data$payload)) {
    cell <- data$concurrencia == n & data$payload == p
    w <- unpaired_ci(y[cell & data$version == "rest"], y[cell & data$version == "grpc"])
    rows[[length(rows) + 1]] <- data.frame(
      variable = variable, escala = scale_label(lambda), lambda = lambda,
      concurrencia = n, payload = p, n_rest = w$nx, n_grpc = w$ny,
      media_rest = w$mean_x, media_grpc = w$mean_y, de_rest = w$sd_x, de_grpc = w$sd_y,
      diferencia = w$diff, ee = w$se, gl = w$df, gl_usado = w$df_used, t = w$t, nota = w$note,
      ic_inf = w$lower, ic_sup = w$upper,
      razon = if (lambda == 0) exp(w$diff) else NA_real_,
      razon_ic_inf = if (lambda == 0) exp(w$lower) else NA_real_,
      razon_ic_sup = if (lambda == 0) exp(w$upper) else NA_real_,
      significativa = yes_no(w$lower > 0 | w$upper < 0),
      favorable = favorable_version(w$lower, w$upper, HIGHER_IS_BETTER[[variable]]),
      stringsAsFactors = FALSE)
  }
  do.call(rbind, rows)
}


# --- H.6.8: sensibilidad ----------------------------------------------------------------------

# Las corridas sin las marcadas en la variable: las que tienen la variable entre las de su
# cribado_variables, separadas por «;». Coincidencia exacta de cada nombre, no de subcadenas.
exclude_marked <- function(data, variable) {
  if (!variable %in% RESPONSE_VARIABLES) stop("no es una variable de respuesta: ", variable)
  marks <- data$cribado_variables
  if (anyNA(marks)) stop("cribado_variables tiene NA: solo se analizan corridas válidas")
  tokens <- strsplit(marks, ";", fixed = TRUE)
  known <- c(RESPONSE_VARIABLES, "ninguna")
  bad <- setdiff(unique(unlist(tokens)), known)
  if (length(bad)) stop("cribado_variables con valores desconocidos: ", paste(bad, collapse = ", "))
  data[!vapply(tokens, function(t) variable %in% t, logical(1)), , drop = FALSE]
}


# --- Memoria: deriva (H.5.2) ------------------------------------------------------------------

MEMORY_COMPONENTS <- c(sistema = "suma_servicios", orquestador = "orquestador",
                       catalogo = "catalogo", inventario = "inventario", precios = "precios")

# Pendiente de la memoria del sistema y de cada servicio por escenario: la mediana, el mínimo y
# el máximo de las réplicas, en MiB/min y en porcentaje por minuto de la media de cada corrida.
# REST con N = 50 y payload grande es la trayectoria no estacionaria de H.5.2.
memory_slopes <- function(data) {
  rows <- list()
  for (v in levels(data$version)) for (n in levels(data$concurrencia))
    for (p in levels(data$payload)) {
      cell <- data$version == v & data$concurrencia == n & data$payload == p
      for (component in names(MEMORY_COMPONENTS)) {
        suffix <- MEMORY_COMPONENTS[[component]]
        slope <- data[[paste0("mem_pendiente_mib_min_", suffix)]][cell]
        mean_col <- if (component == "sistema") "mem_media_suma_servicios_mib"
                    else paste0("mem_media_mib_", suffix)
        pct <- 100 * slope / data[[mean_col]][cell]
        rows[[length(rows) + 1]] <- data.frame(
          version = v, concurrencia = n, payload = p, componente = component,
          n = length(slope), pendiente_mediana = median(slope), pendiente_min = min(slope),
          pendiente_max = max(slope), pct_mediana = median(pct), pct_min = min(pct),
          pct_max = max(pct),
          no_estacionaria = yes_no(v == "rest" && n == "50" && p == "grande"),
          stringsAsFactors = FALSE)
      }
    }
  do.call(rbind, rows)
}
