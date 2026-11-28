from pathlib import Path

import numpy as np
import pandas as pd


FECHA_INICIO = pd.Timestamp("2002-01-01")
FECHA_FIN = pd.Timestamp("2025-12-31")


def calcular_retorno_caja_mensual(ruta_tpm: Path) -> pd.DataFrame:
    tpm = pd.read_csv(ruta_tpm)
    if not {"Date", "TPM"}.issubset(tpm.columns):
        raise ValueError("El archivo TPM debe incluir las columnas Date y TPM.")

    tpm = tpm[["Date", "TPM"]].copy()
    tpm["Date"] = pd.to_datetime(tpm["Date"], errors="raise").dt.normalize()
    tpm["TPM"] = pd.to_numeric(tpm["TPM"], errors="raise")

    if tpm.empty or tpm.isna().any().any():
        raise ValueError("El archivo TPM no debe estar vacío ni contener valores faltantes.")
    if not np.isfinite(tpm["TPM"].to_numpy()).all():
        raise ValueError("La TPM contiene valores no finitos.")
    if tpm["Date"].duplicated().any():
        raise ValueError("El archivo TPM contiene fechas duplicadas.")
    if (tpm["TPM"] < 0).any():
        raise ValueError("La TPM no puede ser negativa.")

    tpm = tpm.sort_values("Date").set_index("Date")["TPM"]
    if tpm.index.min() > FECHA_INICIO:
        raise ValueError("La serie TPM debe comenzar a más tardar el 1 de enero de 2002.")
    if (tpm.index.to_series().diff().dt.days.dropna() > 10).any():
        raise ValueError("La serie TPM tiene una brecha mayor a 10 días.")
    if (FECHA_FIN - tpm.index.max()).days > 10:
        raise ValueError("La serie TPM no cubre suficientemente el final de diciembre de 2025.")

    fechas_diarias = pd.date_range(tpm.index.min(), FECHA_FIN, freq="D")
    tpm_diaria = tpm.reindex(fechas_diarias).ffill()
    if tpm_diaria.isna().any():
        raise ValueError("No se pudo determinar una TPM vigente para todos los días.")

    factores_diarios = 1 + tpm_diaria / 100 / 365
    periodos = factores_diarios.index.to_period("M")
    retorno_mensual = factores_diarios.groupby(periodos).prod() - 1
    tpm_promedio = tpm_diaria.groupby(periodos).mean()

    meses = pd.period_range("2002-01", "2025-12", freq="M")
    retorno_mensual = retorno_mensual.reindex(meses)
    tpm_promedio = tpm_promedio.reindex(meses)
    if retorno_mensual.isna().any():
        raise ValueError("Faltan meses de TPM para calcular los retornos de caja.")

    return pd.DataFrame(
        {
            "Date": meses.to_timestamp(how="end").normalize(),
            "TPM_promedio_anual_pct": tpm_promedio.to_numpy(),
            "Retorno_caja_mensual": retorno_mensual.to_numpy(),
        }
    )
