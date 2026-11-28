from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf


RAIZ = Path(__file__).resolve().parents[1]
CARPETA_DATOS = RAIZ / "datos"
ARCHIVO_SALIDA = CARPETA_DATOS / "FX_USD_mensual.csv"
FECHA_INICIO = "2001-12-01"
FECHA_FIN = "2026-01-01"
MESES = pd.period_range("2001-12", "2025-12", freq="M")
MESES_YAHOO_CLP = pd.period_range("2023-12", "2025-12", freq="M")
SERIE_CLP_FRED = "CCUSSP02CLM650N"
TOLERANCIA_SOLAPAMIENTO_CLP = 0.01


def descargar_fred(serie: str) -> pd.DataFrame:
    respuesta = requests.get(
        "https://fred.stlouisfed.org/graph/fredgraph.csv",
        params={"id": serie, "cosd": FECHA_INICIO, "coed": FECHA_FIN},
        timeout=30,
    )
    respuesta.raise_for_status()
    datos = pd.read_csv(BytesIO(respuesta.content))
    if "observation_date" not in datos.columns or serie not in datos.columns:
        raise RuntimeError(f"FRED no devolvió la serie esperada {serie}.")

    datos["observation_date"] = pd.to_datetime(datos["observation_date"], errors="raise")
    datos[serie] = pd.to_numeric(datos[serie], errors="coerce")
    return datos.dropna(subset=[serie]).set_index("observation_date")[[serie]]


def ultimo_dato_mensual(datos: pd.DataFrame, columna: str) -> pd.Series:
    periodos = datos.index.to_period("M")
    serie = datos[columna].groupby(periodos).last()
    serie.index.name = "Periodo"
    return serie


def descargar_yahoo(ticker: str, inicio: str) -> pd.Series:
    datos = yf.download(
        ticker,
        start=inicio,
        end=FECHA_FIN,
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
    cierres.index.name = "Periodo"
    if cierres.index.duplicated().any() or not np.isfinite(cierres.to_numpy()).all():
        raise ValueError(f"Yahoo Finance devolvió datos inválidos para {ticker}.")
    if (cierres <= 0).any():
        raise ValueError(f"Yahoo Finance devolvió valores no positivos para {ticker}.")
    return cierres


def main() -> None:
    CARPETA_DATOS.mkdir(parents=True, exist_ok=True)

    clp_fred = ultimo_dato_mensual(descargar_fred(SERIE_CLP_FRED), SERIE_CLP_FRED)
    clp_yahoo = descargar_yahoo("CLP=X", "2023-12-01")
    clp_yahoo_control = clp_yahoo.reindex(MESES_YAHOO_CLP)
    if clp_yahoo_control.isna().any():
        faltantes = clp_yahoo_control.index[clp_yahoo_control.isna()].astype(str).tolist()
        raise ValueError(f"Yahoo Finance no devolvió CLP=X para estos meses: {faltantes}")

    mes_solapado = pd.Period("2023-12", freq="M")
    if mes_solapado not in clp_fred.index or mes_solapado not in clp_yahoo.index:
        raise ValueError("No se pudo comprobar el solapamiento FRED/Yahoo para CLP/USD.")
    diferencia_relativa = abs(
        clp_fred.loc[mes_solapado] / clp_yahoo.loc[mes_solapado] - 1
    )
    if diferencia_relativa > TOLERANCIA_SOLAPAMIENTO_CLP:
        raise ValueError(
            "Las fuentes CLP/USD difieren más de 1% en diciembre de 2023; "
            "revise los datos antes de continuar."
        )

    clp = pd.concat(
        [
            clp_fred.loc[clp_fred.index <= pd.Period("2023-12", freq="M")],
            clp_yahoo.loc[clp_yahoo.index >= pd.Period("2024-01", freq="M")],
        ]
    )

    brl = ultimo_dato_mensual(descargar_fred("DEXBZUS"), "DEXBZUS")
    mxn = ultimo_dato_mensual(descargar_fred("DEXMXUS"), "DEXMXUS")

    tipos = pd.DataFrame(
        {
            "CLP_por_USD": clp,
            "BRL_por_USD": brl,
            "MXN_por_USD": mxn,
        }
    ).reindex(MESES)

    if tipos.isna().any().any():
        faltantes = tipos.index[tipos.isna().any(axis=1)].astype(str).tolist()
        raise ValueError(f"Faltan tipos de cambio para estos meses: {faltantes}")
    if (tipos <= 0).any().any():
        raise ValueError("Los tipos de cambio deben ser positivos.")
    if not np.isfinite(tipos.to_numpy()).all():
        raise ValueError("Los tipos de cambio contienen valores no finitos.")

    tipos["Fuente_CLP_USD"] = [
        "OECD/FRED CCUSSP02CLM650N" if periodo <= pd.Period("2023-12", freq="M")
        else "Yahoo Finance CLP=X"
        for periodo in tipos.index
    ]
    tipos["Fuente_BRL_USD"] = "Federal Reserve H.10/FRED DEXBZUS"
    tipos["Fuente_MXN_USD"] = "Federal Reserve H.10/FRED DEXMXUS"
    tipos.index.name = "Periodo"
    tipos = tipos.reset_index()
    tipos["Date"] = tipos["Periodo"].dt.to_timestamp(how="end").dt.normalize()
    tipos = tipos[
        [
            "Date",
            "CLP_por_USD",
            "BRL_por_USD",
            "MXN_por_USD",
            "Fuente_CLP_USD",
            "Fuente_BRL_USD",
            "Fuente_MXN_USD",
        ]
    ]
    tipos.to_csv(ARCHIVO_SALIDA, index=False, date_format="%Y-%m-%d")
    print(
        f"Guardado {ARCHIVO_SALIDA.name}: {len(tipos)} meses, "
        f"desde {tipos['Date'].iloc[0].date()} hasta {tipos['Date'].iloc[-1].date()}; "
        f"solapamiento CLP/USD FRED-Yahoo: {diferencia_relativa:.3%}."
    )


if __name__ == "__main__":
    main()
