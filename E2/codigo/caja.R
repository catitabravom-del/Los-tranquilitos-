# caja.R - Retorno mensual de la "caja" a partir de la TPM de Chile.
# TPM anual (%) -> tasa diaria nominal ACT/365, capitalizada dia a dia
# (la tasa vigente se mantiene entre observaciones). Se compone dentro de cada mes.

FECHA_INICIO <- as.Date("2002-01-01")
FECHA_FIN    <- as.Date("2025-12-31")

calcular_retorno_caja_mensual <- function(ruta_tpm) {
  tpm <- data.table::fread(ruta_tpm, select = c("Date", "TPM"), data.table = TRUE)
  if (ncol(tpm) != 2L) stop("El archivo TPM debe incluir las columnas Date y TPM.")
  tpm[, Date := as.Date(Date)]
  tpm[, TPM := as.numeric(TPM)]

  if (nrow(tpm) == 0L || anyNA(tpm$Date) || anyNA(tpm$TPM))
    stop("El archivo TPM no debe estar vacio ni contener valores faltantes.")
  if (!all(is.finite(tpm$TPM))) stop("La TPM contiene valores no finitos.")
  if (anyDuplicated(tpm$Date)) stop("El archivo TPM contiene fechas duplicadas.")
  if (any(tpm$TPM < 0)) stop("La TPM no puede ser negativa.")

  data.table::setorder(tpm, Date)
  if (min(tpm$Date) > FECHA_INICIO)
    stop("La serie TPM debe comenzar a mas tardar el 1 de enero de 2002.")
  if (any(diff(as.numeric(tpm$Date)) > 10)) stop("La serie TPM tiene una brecha mayor a 10 dias.")
  if (as.numeric(FECHA_FIN - max(tpm$Date)) > 10)
    stop("La serie TPM no cubre suficientemente el final de diciembre de 2025.")

  fechas <- seq(min(tpm$Date), FECHA_FIN, by = "day")
  idx <- findInterval(as.numeric(fechas), as.numeric(tpm$Date))   # ultima TPM vigente
  if (any(idx == 0L)) stop("No se pudo determinar una TPM vigente para todos los dias.")
  diaria <- data.table::data.table(
    mes = format(fechas, "%Y-%m"),
    tpm = tpm$TPM[idx]
  )
  diaria[, factor := 1 + tpm / 100 / 365]
  mensual <- diaria[, .(Retorno_caja_mensual = prod(factor) - 1,
                        TPM_promedio_anual_pct = mean(tpm)), by = mes]

  meses <- format(seq(as.Date("2002-01-01"), as.Date("2025-12-01"), by = "month"), "%Y-%m")
  mensual <- mensual[match(meses, mes)]
  if (anyNA(mensual$Retorno_caja_mensual)) stop("Faltan meses de TPM para calcular los retornos de caja.")

  fin_mes <- seq(as.Date("2002-02-01"), by = "month", length.out = length(meses)) - 1
  data.table::data.table(
    Date = format(fin_mes, "%Y-%m-%d"),
    TPM_promedio_anual_pct = mensual$TPM_promedio_anual_pct,
    Retorno_caja_mensual = mensual$Retorno_caja_mensual
  )
}
