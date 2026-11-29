# main.R - Efecto Halloween (IPSA, Bovespa, IPC, S&P 500), retornos en CLP.
# Ejecutar desde la carpeta del proyecto:   Rscript codigo/main.R
# Usa solo los archivos de datos/ y escribe todo en resultados/.

suppressPackageStartupMessages({
  library(data.table)
  library(sandwich)
})

# ---- Rutas relativas a la carpeta del proyecto (sin rutas propias) ----------
args_all <- commandArgs(trailingOnly = FALSE)
arg_file <- sub("^--file=", "", args_all[grepl("^--file=", args_all)])
if (length(arg_file) == 1L) {
  RAIZ <- normalizePath(file.path(dirname(arg_file), ".."), mustWork = TRUE)
} else {                                  # source() o consola interactiva
  RAIZ <- normalizePath(getwd(), mustWork = TRUE)
  if (!dir.exists(file.path(RAIZ, "datos")) && dir.exists(file.path(RAIZ, "..", "datos")))
    RAIZ <- normalizePath(file.path(RAIZ, ".."))
}
# Acepta datos/ y codigo/ (estructura de entrega) o todo en una sola carpeta.
buscar <- function(archivo, carpeta) {
  cand <- c(file.path(RAIZ, carpeta, archivo), file.path(RAIZ, archivo))
  ok <- cand[file.exists(cand)]
  if (length(ok) == 0L) stop("No encuentro ", archivo, " en ", RAIZ)
  ok[1]
}
ruta_datos <- function(archivo) buscar(archivo, "datos")
CARPETA_RESULTADOS <- file.path(RAIZ, "resultados")
dir.create(CARPETA_RESULTADOS, showWarnings = FALSE, recursive = TRUE)
source(buscar("caja.R", "codigo"))

MESES_PRECIOS  <- format(seq(as.Date("2001-12-01"), as.Date("2025-12-01"), by = "month"), "%Y-%m")
MESES_RETORNOS <- MESES_PRECIOS[-1]
MERCADOS <- list(
  IPSA    = list(archivo = "IPSA.csv",    moneda = "CLP", fx = NA),
  Bovespa = list(archivo = "Bovespa.csv", moneda = "BRL", fx = "BRL_por_USD"),
  IPC     = list(archivo = "IPC.csv",     moneda = "MXN", fx = "MXN_por_USD"),
  SP500   = list(archivo = "SP500.csv",   moneda = "USD", fx = "USD")
)
MESES_HALLOWEEN <- c(11, 12, 1, 2, 3, 4)
ANOS_CRISIS     <- c(2008, 2020)

pct_change <- function(x) c(NA_real_, x[-1] / x[-length(x)] - 1)

cargar_cierre <- function(archivo) {
  d <- fread(ruta_datos(archivo), select = c("Date", "Close"))
  d[, Date := as.Date(Date)]
  d[, Close := as.numeric(Close)]
  if (nrow(d) == 0L || anyNA(d)) stop(archivo, " esta vacio o contiene valores faltantes.")
  if (!all(is.finite(d$Close))) stop(archivo, " contiene cierres no finitos.")
  d[, per := format(Date, "%Y-%m")]
  if (anyDuplicated(d$per)) stop(archivo, " tiene mas de un cierre en algun mes.")
  cierre <- d$Close[match(MESES_PRECIOS, d$per)]
  if (anyNA(cierre)) stop("Faltan meses en ", archivo, ": ",
                          paste(MESES_PRECIOS[is.na(cierre)], collapse = ", "))
  if (any(cierre <= 0)) stop(archivo, " contiene cierres no positivos.")
  cierre
}

cargar_tipos_cambio <- function() {
  d <- fread(ruta_datos("FX_USD_mensual.csv"))
  cols <- c("Date", "CLP_por_USD", "BRL_por_USD", "MXN_por_USD")
  if (!all(cols %in% names(d))) stop("FX_USD_mensual.csv no tiene las columnas esperadas.")
  d[, per := format(as.Date(Date), "%Y-%m")]
  if (anyDuplicated(d$per)) stop("FX_USD_mensual.csv contiene meses duplicados.")
  i <- match(MESES_PRECIOS, d$per)
  tipos <- data.table(CLP_por_USD = as.numeric(d$CLP_por_USD[i]),
                      BRL_por_USD = as.numeric(d$BRL_por_USD[i]),
                      MXN_por_USD = as.numeric(d$MXN_por_USD[i]))
  if (anyNA(tipos) || any(tipos <= 0)) stop("Los tipos de cambio faltan o no son positivos.")
  tipos
}

# ---- Regresion retorno ~ 1 + Halloween, errores HC1 y Newey-West (12 rezagos) --
# Ademas, Newey-West con la regla de la clase: L = floor(4 * (n/100)^(2/9)) (= 5 con n = 288).
# IC y p-valores con la normal (igual que statsmodels con errores robustos).
estimar_regresion <- function(ret, hal, mercado, moneda, muestra) {
  ok <- !is.na(ret) & !is.na(hal)
  y <- ret[ok]; h <- hal[ok]
  m <- lm(y ~ h)
  z <- qnorm(0.975)
  v1 <- vcovHC(m, type = "HC1")
  v2 <- NeweyWest(m, lag = 12, prewhite = FALSE, adjust = FALSE)
  L_regla <- floor(4 * (length(y) / 100)^(2 / 9))
  v3 <- NeweyWest(m, lag = L_regla, prewhite = FALSE, adjust = FALSE)
  b  <- coef(m)[["h"]]
  s1 <- sqrt(v1["h", "h"]); s2 <- sqrt(v2["h", "h"])
  data.table(
    Mercado = mercado, Moneda = moneda, Muestra = muestra, n = length(y),
    Media_mayo_octubre_pct = coef(m)[["(Intercept)"]] * 100,
    Media_noviembre_abril_pct = (coef(m)[["(Intercept)"]] + b) * 100,
    Diferencia_nov_abr_menos_may_oct_pp = b * 100,
    Error_robusto_HC1_pp = s1 * 100,
    IC95_inferior_pp = (b - z * s1) * 100, IC95_superior_pp = (b + z * s1) * 100,
    p_valor = 2 * pnorm(-abs(b / s1)),
    Error_robusto_HAC12_pp = s2 * 100,
    IC95_HAC12_inferior_pp = (b - z * s2) * 100, IC95_HAC12_superior_pp = (b + z * s2) * 100,
    p_valor_HAC12 = 2 * pnorm(-abs(b / s2)),
    Rezagos_regla = L_regla,
    p_valor_HAC_regla = 2 * pnorm(-abs(b / sqrt(v3["h", "h"])))
  )
}

calcular_metricas <- function(ret, caja) {
  if (anyNA(ret)) stop("Hay retornos faltantes en la estrategia.")
  if (anyNA(caja)) stop("Faltan retornos de caja al calcular el Sharpe.")
  riqueza <- c(1, cumprod(1 + ret))
  drawdown <- riqueza / cummax(riqueza) - 1
  total <- riqueza[length(riqueza)] - 1
  anios <- length(ret) / 12
  vol_m <- sd(ret)
  sharpe <- if (vol_m > 0) sqrt(12) * mean(ret - caja) / vol_m else NA_real_
  data.table(n_meses = length(ret), Retorno_total = total,
             CAGR_anualizado = (1 + total)^(1 / anios) - 1,
             Volatilidad_anualizada = vol_m * sqrt(12),
             Sharpe_anualizado_vs_TPM = sharpe, Caida_maxima = min(drawdown))
}

# ---- Datos -------------------------------------------------------------------
cierres <- lapply(MERCADOS, function(cfg) cargar_cierre(cfg$archivo))
tipos   <- cargar_tipos_cambio()
caja_mensual <- calcular_retorno_caja_mensual(ruta_datos("TPM_Chile.csv"))
fwrite(caja_mensual, file.path(dirname(ruta_datos("TPM_Chile.csv")), "Retorno_caja_TPM_mensual.csv"))
caja <- caja_mensual$Retorno_caja_mensual
if (length(caja) != length(MESES_RETORNOS)) stop("La caja no cubre todo el periodo.")

niveles_clp <- list()
for (mk in names(MERCADOS)) {
  cfg <- MERCADOS[[mk]]
  niveles_clp[[mk]] <-
    if (cfg$moneda == "CLP") cierres[[mk]]
    else if (cfg$moneda == "USD") cierres[[mk]] * tipos$CLP_por_USD
    else cierres[[mk]] * (tipos$CLP_por_USD / tipos[[cfg$fx]])
}

mes_num <- as.integer(substr(MESES_RETORNOS, 6, 7))
anio    <- as.integer(substr(MESES_RETORNOS, 1, 4))
lista <- list(per = MESES_RETORNOS)
for (mk in names(MERCADOS)) {
  lista[[paste0(mk, "_local")]] <- pct_change(cierres[[mk]])[-1]
  lista[[paste0(mk, "_CLP")]]   <- pct_change(niveles_clp[[mk]])[-1]
}
lista[["Retorno_caja_TPM"]] <- caja
lista[["Halloween"]] <- as.integer(mes_num %in% MESES_HALLOWEEN)
retornos <- as.data.table(lista)

if (anyNA(retornos[, -1])) stop("Quedaron retornos faltantes al alinear precios, FX y TPM.")
if (!isTRUE(all.equal(retornos$IPSA_local, retornos$IPSA_CLP)))
  stop("La conversion del IPSA a CLP debe conservar sus retornos.")

# ---- Regresiones ---------------------------------------------------------------
res_reg <- list()
for (mk in names(MERCADOS)) {
  monedas <- if (mk == "IPSA") "local" else c("local", "CLP")
  for (mon in monedas) {
    serie <- retornos[[paste0(mk, "_", mon)]]
    mon_rep <- if (mon == "local") MERCADOS[[mk]]$moneda else "CLP"
    for (muestra in c("Completa", "Sin_2008_2020")) {
      keep <- if (muestra == "Completa") rep(TRUE, length(serie)) else !(anio %in% ANOS_CRISIS)
      res_reg[[length(res_reg) + 1L]] <-
        estimar_regresion(serie[keep], retornos$Halloween[keep], mk, mon_rep, muestra)
    }
  }
}
regresiones <- rbindlist(res_reg)
fwrite(regresiones, file.path(CARPETA_RESULTADOS, "regresiones_estacionales.csv"))

# ---- Estrategias ---------------------------------------------------------------
res_est <- list()
for (mk in names(MERCADOS)) {
  activo <- retornos[[paste0(mk, "_CLP")]]
  hal    <- ifelse(retornos$Halloween == 1L, activo, retornos$Retorno_caja_TPM)
  retornos[, (paste0(mk, "_estrategia")) := hal]
  res_est[[length(res_est) + 1L]] <- cbind(Mercado = mk, Estrategia = "Comprar_y_mantener", calcular_metricas(activo, caja))
  res_est[[length(res_est) + 1L]] <- cbind(Mercado = mk, Estrategia = "Halloween",           calcular_metricas(hal, caja))
}
metricas <- rbindlist(res_est)
fwrite(metricas, file.path(CARPETA_RESULTADOS, "metricas_estrategias_clp.csv"))

fin_mes <- seq(as.Date("2002-02-01"), by = "month", length.out = length(MESES_RETORNOS)) - 1
salida <- copy(retornos)
salida[, per := NULL]
salida <- cbind(Date = format(fin_mes, "%Y-%m-%d"), salida)
fwrite(salida, file.path(CARPETA_RESULTADOS, "retornos_mensuales.csv"))

# ---- Figuras (graficos base de R) -------------------------------------------------
png(file.path(CARPETA_RESULTADOS, "riqueza_acumulada_clp.png"), width = 2080, height = 1440, res = 160)
par(mfrow = c(2, 2), mar = c(3, 4, 3, 1))
for (mk in names(MERCADOS)) {
  w1 <- cumprod(1 + retornos[[paste0(mk, "_CLP")]])
  w2 <- cumprod(1 + retornos[[paste0(mk, "_estrategia")]])
  plot(fin_mes, w1, type = "l", lwd = 2, col = "#1f77b4", ylim = range(w1, w2),
       main = mk, font.main = 1, xlab = "", ylab = "Valor de $1 inicial en CLP")
  lines(fin_mes, w2, lwd = 2, col = "#ff7f0e")
  grid(); legend("topleft", c("Comprar y mantener", "Halloween"),
                 col = c("#1f77b4", "#ff7f0e"), lwd = 2, bty = "n")
}
mtext("Crecimiento de $1 en CLP: Halloween vs. comprar y mantener", outer = TRUE, line = -1.5, font = 1)
dev.off()

figura_estacional <- function(moneda) {
  d <- regresiones[Muestra == "Completa"]
  filas <- rbindlist(lapply(names(MERCADOS), function(mk) {
    mon <- if (moneda == "CLP") "CLP" else MERCADOS[[mk]]$moneda
    d[Mercado == mk & Moneda == mon][1]
  }))
  png(file.path(CARPETA_RESULTADOS, paste0("efecto_halloween_", if (moneda == "CLP") "clp" else "local", ".png")),
      width = 1440, height = 800, res = 160)
  x <- seq_len(nrow(filas))
  plot(x, filas$Diferencia_nov_abr_menos_may_oct_pp, pch = 19, xaxt = "n", xlim = c(0.5, nrow(filas) + 0.5),
       ylim = range(filas$IC95_inferior_pp, filas$IC95_superior_pp, 0),
       xlab = "", ylab = "Retorno extra Nov\u2013Abr (puntos porcentuales mensuales)",
       col = "#1f77b4", font.main = 1,
       main = paste0("Efecto Halloween en ", if (moneda == "CLP") "CLP" else "moneda de cada \u00edndice", " (IC robusto HC1 95%)"))
  grid(nx = NA, ny = NULL)
  arrows(x, filas$IC95_inferior_pp, x, filas$IC95_superior_pp, angle = 90, code = 3, length = 0.06, col = "#1f77b4", lwd = 1.5)
  abline(h = 0, lty = 2, lwd = 1.2)
  axis(1, at = x, labels = filas$Mercado)
  dev.off()
}
figura_estacional("CLP"); figura_estacional("Local")

# ---- Salida por consola ------------------------------------------------------------
cat("Regresion estacional en CLP: diferencia Nov-Abr menos May-Oct\n")
print(as.data.frame(regresiones[Moneda == "CLP" & Muestra == "Completa",
                  .(Mercado, Diferencia_nov_abr_menos_may_oct_pp, IC95_inferior_pp, IC95_superior_pp, p_valor)]),
      row.names = FALSE)
cat("\nMetricas de estrategia en CLP\n")
print(as.data.frame(metricas[, .(Mercado, Estrategia, Retorno_total, CAGR_anualizado, Volatilidad_anualizada,
                   Sharpe_anualizado_vs_TPM, Caida_maxima)]), row.names = FALSE)
cat("\nResultados guardados en: ", CARPETA_RESULTADOS, "\n", sep = "")
