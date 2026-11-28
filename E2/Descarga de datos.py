from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf


RAIZ = Path(__file__).resolve().parent
CARPETA_DATOS = RAIZ / "datos"
MESES_ESPERADOS = pd.period_range("2001-12", "2025-12", freq="M")

tickers = {
    "Bovespa": "^BVSP",
    "IPC": "^MXX",
    "SP500": "^GSPC",
}

descargas = {}
for nombre, ticker in tickers.items():
    datos = yf.download(
        ticker,
        start="2001-12-01",
        end="2026-01-01",
        interval="1mo",
        auto_adjust=False,
        progress=False,
        threads=False,
    )
    if isinstance(datos.columns, pd.MultiIndex):
        datos.columns = datos.columns.get_level_values(0)
    if datos.empty or "Close" not in datos.columns:
        raise RuntimeError(f"Yahoo Finance no devolvió cierres mensuales para {ticker}.")

    cierres = datos["Close"]
    if isinstance(cierres, pd.DataFrame):
        if cierres.shape[1] != 1:
            raise RuntimeError(f"Yahoo Finance devolvió columnas inesperadas para {ticker}.")
        cierres = cierres.iloc[:, 0]
    cierres = pd.to_numeric(cierres, errors="coerce").dropna()
    cierres.index = pd.DatetimeIndex(cierres.index).to_period("M")
    if cierres.index.duplicated().any():
        raise ValueError(f"Yahoo Finance devolvió meses duplicados para {ticker}.")

    cierres = cierres.reindex(MESES_ESPERADOS)
    if cierres.isna().any() or not np.isfinite(cierres.to_numpy()).all():
        faltantes = cierres.index[cierres.isna()].astype(str).tolist()
        raise ValueError(f"{ticker} tiene cierres mensuales faltantes: {faltantes}")
    if (cierres <= 0).any():
        raise ValueError(f"{ticker} contiene cierres no positivos.")
    descargas[nombre] = cierres

CARPETA_DATOS.mkdir(parents=True, exist_ok=True)
for nombre, cierres in descargas.items():
    salida = pd.DataFrame(
        {
            "Date": MESES_ESPERADOS.to_timestamp(),
            "Close": cierres.to_numpy(),
        }
    )
    ruta_salida = CARPETA_DATOS / f"{nombre}.csv"
    salida.to_csv(ruta_salida, index=False, date_format="%Y-%m-%d")
    print(
        f"{nombre}: {len(salida)} cierres mensuales verificados, "
        f"desde {salida['Date'].iloc[0].date()} hasta {salida['Date'].iloc[-1].date()}."
    )