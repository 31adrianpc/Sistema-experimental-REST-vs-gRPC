# Figuras del análisis (H.6.7): la desviación estándar frente a la media, el perfil de Box-Cox y
# las cinco pruebas visuales sobre los residuos. PNG con fondo blanco y coma decimal en los ejes,
# la del texto de la tesis; las tablas CSV llevan punto. Cada versión tiene su color y su forma
# de punto, y una leyenda, para que la identidad no dependa solo del color.

VERSION_COLORS <- c(rest = "#2a78d6", grpc = "#eb6834")
VERSION_PCH <- c(rest = 16, grpc = 17)
VERSION_NAMES <- c(rest = "REST", grpc = "gRPC")
INK <- "#0b0b0b"
INK_MUTED <- "#52514e"
GRID <- "#e4e3df"

VARIABLE_NAMES <- c(
  r_mediana_ms = "Mediana del tiempo de respuesta",
  r_p99_ms = "Percentil 99 del tiempo de respuesta",
  x_200_por_s = "Throughput",
  d_suma_servicios_ms = "Demanda de CPU del sistema",
  mem_media_suma_servicios_mib = "Memoria media del sistema",
  fanout_media_ms = "Tiempo medio del fan-out")
VARIABLE_UNITS <- c(r_mediana_ms = "ms", r_p99_ms = "ms", x_200_por_s = "solicitudes/s",
                    d_suma_servicios_ms = "ms de CPU por respuesta",
                    mem_media_suma_servicios_mib = "MiB", fanout_media_ms = "ms")
PAYLOAD_SHORT <- c(pequeno = "peq", mediano = "med", grande = "gra")

with_png <- function(path, draw, width = 8, height = 5.5) {
  png(path, width = width, height = height, units = "in", res = 200, type = "cairo", bg = "white")
  old <- options(OutDec = ",")
  on.exit({ options(old); dev.off() })
  par(mar = c(4.6, 5.2, 4.4, 1.2), mgp = c(3.2, 0.7, 0), las = 1, col.axis = INK_MUTED,
      col.lab = INK, fg = INK_MUTED, cex.axis = 0.85, tcl = -0.3)
  draw()
  invisible(path)
}

# Los límites del gráfico en coordenadas de los datos: par("usr") da log10 en un eje logarítmico.
usr_data <- function() {
  usr <- par("usr")
  c(if (par("xlog")) 10^usr[1:2] else usr[1:2], if (par("ylog")) 10^usr[3:4] else usr[3:4])
}

frame_plot <- function(xlim, ylim, xlab, ylab, main, sub = NULL, xaxis = TRUE, log = "") {
  plot.new()
  plot.window(xlim, ylim, log = log)
  usr <- usr_data()
  if (xaxis) abline(v = axTicks(1), col = GRID, lwd = 0.8)
  abline(h = axTicks(2), col = GRID, lwd = 0.8)
  if (xaxis) axis(1, col = INK_MUTED, lwd = 0, lwd.ticks = 0.8)
  axis(2, col = INK_MUTED, lwd = 0, lwd.ticks = 0.8)
  segments(usr[1], usr[3], usr[2], usr[3], col = INK_MUTED, lwd = 0.8)
  title(xlab = xlab, ylab = ylab)
  mtext(main, side = 3, line = 2.6, adj = 0, font = 2, cex = 1, col = INK)
  if (!is.null(sub)) mtext(sub, side = 3, line = 1.6, adj = 0, cex = 0.8, col = INK_MUTED)
}

version_legend <- function() {
  usr <- usr_data()
  legend(usr[2], usr[4], legend = VERSION_NAMES, col = VERSION_COLORS, pch = VERSION_PCH,
         horiz = TRUE, bty = "n", xjust = 1, yjust = 0, xpd = TRUE, cex = 0.85,
         text.col = INK, pt.cex = 1.1)
}

version_points <- function(x, y, version, cex = 0.9) {
  v <- as.character(version)
  points(x, y, col = VERSION_COLORS[v], pch = VERSION_PCH[v], cex = cex)
}

scale_text <- function(variable, lambda) {
  if (lambda == 1) return(VARIABLE_UNITS[[variable]])
  if (lambda == 0) return("escala logarítmica")
  paste0("escala de potencia, λ = ", format(lambda, decimal.mark = ","))
}

# (1) de H.6.7: desviación estándar de las réplicas de cada combinación frente a su media, en la
# escala original.
plot_sd_vs_mean <- function(desc, variable, path) {
  d <- desc[desc$variable == variable, ]
  unit <- VARIABLE_UNITS[[variable]]
  with_png(path, function() {
    frame_plot(range(0, d$media), range(0, d$de), paste0("Media de las réplicas (", unit, ")"),
               paste0("Desviación estándar (", unit, ")"), VARIABLE_NAMES[[variable]],
               "Desviación estándar frente a la media, por combinación (escala original)")
    version_points(d$media, d$de, d$version, cex = 1.1)
    version_legend()
  })
}

decimal <- function(x, digits = 2) formatC(x, format = "f", digits = digits, decimal.mark = ",")

# Nombre de la escala de un λ, para los subtítulos.
scale_name <- function(lambda) {
  names <- c("1" = "sin transformar", "0.5" = "raíz cuadrada", "0" = "logaritmo",
             "-0.5" = "potencia −0,5", "-1" = "inversa")
  key <- format(lambda)
  if (key %in% names(names)) names[[key]] else paste0("potencia ", format(lambda, decimal.mark = ","))
}

# El paso 1 de H.6.7 hecho cuantitativo: la misma relación en ejes logarítmicos, con la recta de
# la regresión de log(s) sobre log(media), b estimado, su intervalo y la escala elegida.
plot_sd_vs_mean_log <- function(desc, slope, choice, variable, path) {
  d <- desc[desc$variable == variable, ]
  unit <- VARIABLE_UNITS[[variable]]
  sub <- paste0("Escala log-log: b = ", decimal(slope$b), ", IC 95 % [", decimal(slope$lower),
                "; ", decimal(slope$upper), "]. ",
                if (is.na(choice$lambda)) paste0("Sin escala elegida: ", choice$reason)
                else paste0("Escala elegida: ", scale_name(choice$lambda)))
  with_png(path, function() {
    frame_plot(range(d$media), range(d$de), paste0("Media de las réplicas (", unit, ")"),
               paste0("Desviación estándar (", unit, ")"), VARIABLE_NAMES[[variable]], sub,
               log = "xy")
    x <- exp(seq(log(min(d$media)), log(max(d$media)), length.out = 100))
    lines(x, exp(slope$intercept + slope$b * log(x)), col = INK_MUTED, lwd = 1.5)
    version_points(d$media, d$de, d$version, cex = 1.1)
    version_legend()
  })
}

# (2) de H.6.7, que se informa: log-verosimilitud perfilada de Box-Cox, con su intervalo de
# confianza del 95 %, los λ de la Tabla 15.9 y el λ elegido por el paso 1.
plot_boxcox <- function(profile, lambda, variable, path) {
  lo <- if (is.na(profile$lower)) min(profile$grid) else max(min(profile$grid),
                                                             min(profile$lower, -1) - 0.5)
  hi <- if (is.na(profile$upper)) max(profile$grid) else min(max(profile$grid),
                                                             max(profile$upper, 1) + 0.5)
  keep <- profile$grid >= lo & profile$grid <= hi
  x <- profile$grid[keep]
  y <- profile$loglik[keep]
  with_png(path, function() {
    sub <- if (is.na(lambda)) "Sin escala elegida por el paso 1"
           else paste0("λ elegido por el paso 1 = ", format(lambda, decimal.mark = ","), " (",
                       scale_name(lambda), ")")
    frame_plot(range(x), range(y, profile$threshold, na.rm = TRUE), "λ",
               "Log-verosimilitud perfilada", VARIABLE_NAMES[[variable]],
               paste0("Box-Cox sobre el modelo factorial completo. ", sub))
    abline(v = 1 - SLOPE_CANDIDATES, col = INK_MUTED, lty = 3, lwd = 0.8)
    if (!is.na(profile$threshold)) abline(h = profile$threshold, col = INK_MUTED, lty = 2)
    ci <- c(profile$lower, profile$upper)
    abline(v = ci[!is.na(ci)], col = VERSION_COLORS[["rest"]], lty = 2, lwd = 1.2)
    lines(x, y, col = INK, lwd = 2)
    if (!is.na(profile$lambda)) {
      abline(v = profile$lambda, col = VERSION_COLORS[["rest"]], lwd = 1.5)
    }
    if (!is.na(lambda)) {
      points(lambda, par("usr")[3], pch = 25, bg = INK, col = INK, cex = 1.3, xpd = TRUE)
    }
    usr <- par("usr")
    legend(usr[2], usr[4], legend = c("λ estimado", "IC 95 %", "λ de la Tabla 15.9"),
           col = c(VERSION_COLORS[["rest"]], VERSION_COLORS[["rest"]], INK_MUTED),
           lty = c(1, 2, 3), lwd = c(1.5, 1.2, 0.8), horiz = TRUE, bty = "n", xjust = 1,
           yjust = 0, xpd = TRUE, cex = 0.8, text.col = INK)
  })
}

# Las cinco pruebas visuales de H.6.7 sobre los residuos del modelo factorial completo en la
# escala elegida. Escribe <prefijo>_1_ a <prefijo>_5_ en dir.
plot_diagnostics <- function(data, fit, variable, lambda, dir) {
  res <- residuals(fit)
  fitted <- fitted(fit)
  name <- VARIABLE_NAMES[[variable]]
  st <- scale_text(variable, lambda)
  rlab <- paste0("Residuo (", st, ")")
  file <- function(k, what) file.path(dir, sprintf("%s_%d_%s.png", variable, k, what))
  zero <- function() abline(h = 0, col = INK_MUTED, lwd = 1)

  with_png(file(1, "residuos_estimada"), function() {
    frame_plot(range(fitted), range(res), paste0("Respuesta estimada (", st, ")"), rlab, name,
               "Residuos frente a la respuesta estimada")
    zero()
    version_points(fitted, res, data$version)
    version_legend()
  })

  q <- qqnorm(res, plot.it = FALSE)
  with_png(file(2, "cuantiles_normales"), function() {
    frame_plot(range(q$x), range(q$y), "Cuantil teórico de la normal estándar", rlab, name,
               "Cuantil-cuantil normal de los residuos")
    qx <- qnorm(c(0.25, 0.75))
    qy <- quantile(res, c(0.25, 0.75), names = FALSE)
    slope <- diff(qy) / diff(qx)
    abline(qy[1] - slope * qx[1], slope, col = INK_MUTED, lwd = 1.2)
    version_points(q$x, q$y, data$version)
    version_legend()
  })

  # Posición de cada combinación en el eje: versión, concurrencia y payload, con huecos entre
  # concurrencias y entre versiones.
  combos <- term_levels(FACTORS, data)
  gap <- cumsum(c(0, ifelse(combos$version[-1] != combos$version[-nrow(combos)], 1.5,
                     ifelse(combos$concurrencia[-1] != combos$concurrencia[-nrow(combos)],
                            0.6, 0))))
  xpos <- seq_len(nrow(combos)) + gap
  key <- paste(combos$version, combos$concurrencia, combos$payload)
  x <- xpos[match(paste(data$version, data$concurrencia, data$payload), key)]
  with_png(file(3, "dispersion_combinacion"), function() {
    par(mar = c(6.4, 5.2, 4.4, 1.2))
    frame_plot(range(xpos) + c(-0.6, 0.6), range(res), "", rlab, name,
               "Dispersión de las réplicas por combinación (residuos)", xaxis = FALSE)
    zero()
    version_points(x, res, data$version)
    axis(1, at = xpos, labels = FALSE, lwd = 0, lwd.ticks = 0.8)
    mtext(PAYLOAD_SHORT[combos$payload], side = 1, line = 0.7, at = xpos, cex = 0.62,
          col = INK_MUTED)
    centers <- tapply(xpos, paste(combos$version, combos$concurrencia), mean)
    keys <- unique(paste(combos$version, combos$concurrencia))
    mtext(paste0("N = ", sub("^[a-z]+ ", "", keys)), side = 1, line = 2.0,
          at = centers[keys], cex = 0.75, col = INK_MUTED)
    vcenters <- tapply(xpos, combos$version, mean)
    mtext(VERSION_NAMES[names(vcenters)], side = 1, line = 3.4, at = vcenters, cex = 0.85,
          col = VERSION_COLORS[names(vcenters)], font = 2)
    version_legend()
  })

  boundaries <- vapply(split(data$posicion, data$sesion), range, numeric(2))
  with_png(file(4, "residuos_posicion"), function() {
    # Margen superior propio para las etiquetas de los bloques, sin tapar ningún punto.
    frame_plot(range(data$posicion), range(res) + c(0, 0.12 * diff(range(res))),
               "Posición en el orden de ejecución", rlab, name, "Residuos frente a la posición")
    zero()
    if (ncol(boundaries) > 1) {
      abline(v = (boundaries[2, -ncol(boundaries)] + boundaries[1, -1]) / 2, col = INK_MUTED,
             lty = 2)
    }
    usr <- par("usr")
    text(colMeans(boundaries), usr[4], paste("Bloque", seq_len(ncol(boundaries))), pos = 1,
         cex = 0.75, col = INK_MUTED)
    version_points(data$posicion, res, data$version)
    version_legend()
  })

  with_png(file(5, "residuos_sesion"), function() {
    sessions <- levels(data$sesion)
    k <- length(sessions)
    at <- as.vector(outer(c(-0.18, 0.18), seq_len(k), `+`))
    groups <- interaction(data$version, data$sesion, lex.order = FALSE)
    frame_plot(c(0.5, k + 0.5), range(res), "", rlab, name,
               "Residuos frente a la sesión (lista_sha256, un bloque cada una)", xaxis = FALSE)
    zero()
    boxplot(res ~ groups, at = at, add = TRUE, axes = FALSE, boxwex = 0.28, outline = FALSE,
            border = rep(VERSION_COLORS[levels(data$version)], k), col = NA, lwd = 0.9,
            staplewex = 0.4, whisklty = 1)
    version_points(at[as.integer(groups)], res, data$version, cex = 0.7)
    blocks <- tapply(data$bloque, data$sesion, function(b) b[1])
    axis(1, at = seq_len(k), labels = paste0("Bloque ", blocks[sessions], "\n",
                                             substr(sessions, 1, 8), "…"),
         lwd = 0, lwd.ticks = 0, cex.axis = 0.8, mgp = c(3, 1.6, 0))
    version_legend()
  })
  invisible(NULL)
}
