# caja.R - Retorno mensual de la caja a partir de la TPM diaria del Banco Central de Chile.
# Traduccion a R de caja.py (mismo metodo y mismas validaciones).
# Cada dia calendario rinde TPM/365; fines de semana y feriados mantienen la ultima TPM publicada.
# Retorno del mes = prod(1 + TPM_dia / 100 / 365) - 1.

FECHA_INICIO <- as.Date("2002-01-01")
FECHA_FIN    <- as.Date("2025-12-31")

calcular_retorno_caja_mensual <- function(ruta_tpm) {
  tpm <- data.table::fread(ruta_tpm)
  if (!all(c("Date", "TPM") %in% names(tpm)))
    stop("El archivo TPM debe incluir las columnas Date y TPM.")

  tpm <- tpm[, .(Date = as.Date(Date), TPM = as.numeric(TPM))]

  if (nrow(tpm) == 0L || anyNA(tpm))
    stop("El archivo TPM no debe estar vacio ni contener valores faltantes.")
  if (!all(is.finite(tpm$TPM)))
    stop("La TPM contiene valores no finitos.")
  if (anyDuplicated(tpm$Date))
    stop("El archivo TPM contiene fechas duplicadas.")
  if (any(tpm$TPM < 0))
    stop("La TPM no puede ser negativa.")

  data.table::setorder(tpm, Date)
  if (min(tpm$Date) > FECHA_INICIO)
    stop("La serie TPM debe comenzar a mas tardar el 1 de enero de 2002.")
  if (any(diff(tpm$Date) > 10))
    stop("La serie TPM tiene una brecha mayor a 10 dias.")
  if (as.numeric(FECHA_FIN - max(tpm$Date)) > 10)
    stop("La serie TPM no cubre suficientemente el final de diciembre de 2025.")

  # Serie diaria: cada dia toma la ultima TPM publicada (igual que reindex + ffill).
  dias <- seq(min(tpm$Date), FECHA_FIN, by = "day")
  idx  <- findInterval(as.numeric(dias), as.numeric(tpm$Date))
  tpm_diaria <- tpm$TPM[idx]
  if (anyNA(tpm_diaria))
    stop("No se pudo determinar una TPM vigente para todos los dias.")

  per <- format(dias, "%Y-%m")
  factores <- 1 + tpm_diaria / 100 / 365
  retorno_mensual <- tapply(factores, per, prod) - 1
  tpm_promedio    <- tapply(tpm_diaria, per, mean)

  meses <- format(seq(as.Date("2002-01-01"), as.Date("2025-12-01"), by = "month"), "%Y-%m")
  retorno_mensual <- unname(retorno_mensual[meses])
  tpm_promedio    <- unname(tpm_promedio[meses])
  if (anyNA(retorno_mensual))
    stop("Faltan meses de TPM para calcular los retornos de caja.")

  fin_de_mes <- seq(as.Date("2002-02-01"), by = "month", length.out = length(meses)) - 1
  data.table::data.table(
    Date = fin_de_mes,
    TPM_promedio_anual_pct = tpm_promedio,
    Retorno_caja_mensual = retorno_mensual
  )
}
