from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm

from caja import calcular_retorno_caja_mensual


RAIZ = Path(__file__).resolve().parents[1]
CARPETA_DATOS = RAIZ / "datos"
CARPETA_RESULTADOS = RAIZ / "resultados"
MESES_PRECIOS = pd.period_range("2001-12", "2025-12", freq="M")
MESES_RETORNOS = pd.period_range("2002-01", "2025-12", freq="M")
MERCADOS = {
    "IPSA": ("IPSA.csv", "CLP", None),
    "Bovespa": ("Bovespa.csv", "BRL", "BRL_por_USD"),
    "IPC": ("IPC.csv", "MXN", "MXN_por_USD"),
    "SP500": ("SP500.csv", "USD", "USD"),
}
MESES_HALLOWEEN = {11, 12, 1, 2, 3, 4}
ANOS_CRISIS = {2008, 2020}


def cargar_cierre(nombre_archivo: str) -> pd.Series:
    ruta = CARPETA_DATOS / nombre_archivo
    datos = pd.read_csv(ruta)
    if not {"Date", "Close"}.issubset(datos.columns):
        raise ValueError(f"{nombre_archivo} debe incluir Date y Close.")

    datos = datos[["Date", "Close"]].copy()
    datos["Date"] = pd.to_datetime(datos["Date"], errors="raise")
    datos["Close"] = pd.to_numeric(datos["Close"], errors="raise")
    if datos.empty or datos.isna().any().any():
        raise ValueError(f"{nombre_archivo} está vacío o contiene valores faltantes.")
    if not np.isfinite(datos["Close"].to_numpy()).all():
        raise ValueError(f"{nombre_archivo} contiene cierres no finitos.")
    datos["Periodo"] = datos["Date"].dt.to_period("M")
    if datos["Periodo"].duplicated().any():
        raise ValueError(f"{nombre_archivo} tiene más de un cierre en algún mes.")

    cierre = datos.set_index("Periodo")["Close"].reindex(MESES_PRECIOS)
    if cierre.isna().any():
        faltantes = cierre.index[cierre.isna()].astype(str).tolist()
        raise ValueError(f"Faltan meses en {nombre_archivo}: {faltantes}")
    if (cierre <= 0).any():
        raise ValueError(f"{nombre_archivo} contiene cierres no positivos.")
    return cierre


def cargar_tipos_cambio() -> pd.DataFrame:
    ruta = CARPETA_DATOS / "FX_USD_mensual.csv"
    datos = pd.read_csv(ruta, parse_dates=["Date"])
    columnas = {"Date", "CLP_por_USD", "BRL_por_USD", "MXN_por_USD"}
    if not columnas.issubset(datos.columns):
        raise ValueError("FX_USD_mensual.csv no tiene las columnas esperadas.")

    datos["Periodo"] = datos["Date"].dt.to_period("M")
    if datos["Periodo"].duplicated().any():
        raise ValueError("FX_USD_mensual.csv contiene meses duplicados.")
    tipos = datos.set_index("Periodo")[
        ["CLP_por_USD", "BRL_por_USD", "MXN_por_USD"]
    ].apply(pd.to_numeric, errors="raise")
    tipos = tipos.reindex(MESES_PRECIOS)
    if tipos.isna().any().any() or (tipos <= 0).any().any():
        raise ValueError("Los tipos de cambio faltan o no son positivos.")
    if not np.isfinite(tipos.to_numpy()).all():
        raise ValueError("Los tipos de cambio contienen valores no finitos.")
    return tipos


def estimar_regresion(
    retornos: pd.Series,
    halloween: pd.Series,
    mercado: str,
    moneda: str,
    muestra: str,
) -> dict:
    muestra_datos = pd.concat(
        [retornos.rename("Retorno"), halloween.rename("Halloween")], axis=1
    ).dropna()
    modelo = sm.OLS(
        muestra_datos["Retorno"],
        sm.add_constant(muestra_datos[["Halloween"]]),
    ).fit(cov_type="HC1")
    modelo_hac = sm.OLS(
        muestra_datos["Retorno"],
        sm.add_constant(muestra_datos[["Halloween"]]),
    ).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    intervalo = modelo.conf_int().loc["Halloween"]
    intervalo_hac = modelo_hac.conf_int().loc["Halloween"]
    media_mayo_octubre = modelo.params["const"]
    diferencia = modelo.params["Halloween"]

    return {
        "Mercado": mercado,
        "Moneda": moneda,
        "Muestra": muestra,
        "n": int(modelo.nobs),
        "Media_mayo_octubre_pct": media_mayo_octubre * 100,
        "Media_noviembre_abril_pct": (media_mayo_octubre + diferencia) * 100,
        "Diferencia_nov_abr_menos_may_oct_pp": diferencia * 100,
        "Error_robusto_HC1_pp": modelo.bse["Halloween"] * 100,
        "IC95_inferior_pp": intervalo.iloc[0] * 100,
        "IC95_superior_pp": intervalo.iloc[1] * 100,
        "p_valor": modelo.pvalues["Halloween"],
        "Error_robusto_HAC12_pp": modelo_hac.bse["Halloween"] * 100,
        "IC95_HAC12_inferior_pp": intervalo_hac.iloc[0] * 100,
        "IC95_HAC12_superior_pp": intervalo_hac.iloc[1] * 100,
        "p_valor_HAC12": modelo_hac.pvalues["Halloween"],
    }


def calcular_metricas(retornos: pd.Series, caja: pd.Series) -> dict:
    retornos = retornos.dropna()
    caja = caja.reindex(retornos.index)
    if caja.isna().any():
        raise ValueError("Faltan retornos de caja al calcular el Sharpe.")

    riqueza = pd.concat(
        [pd.Series([1.0]), (1 + retornos).cumprod().reset_index(drop=True)],
        ignore_index=True,
    )
    drawdown = riqueza / riqueza.cummax() - 1
    retorno_total = float(riqueza.iloc[-1] - 1)
    anios = len(retornos) / 12
    volatilidad_mensual = retornos.std(ddof=1)
    exceso_medio = (retornos - caja).mean()
    sharpe = (
        np.sqrt(12) * exceso_medio / volatilidad_mensual
        if volatilidad_mensual > 0
        else np.nan
    )

    return {
        "n_meses": len(retornos),
        "Retorno_total": retorno_total,
        "CAGR_anualizado": (1 + retorno_total) ** (1 / anios) - 1,
        "Volatilidad_anualizada": volatilidad_mensual * np.sqrt(12),
        "Sharpe_anualizado_vs_TPM": sharpe,
        "Caida_maxima": float(drawdown.min()),
    }


def guardar_figura_riqueza(retornos: pd.DataFrame) -> None:
    fig, ejes = plt.subplots(2, 2, figsize=(13, 9), sharex=True)
    for eje, mercado in zip(ejes.flat, MERCADOS):
        riqueza_compra = (1 + retornos[f"{mercado}_CLP"]).cumprod()
        riqueza_halloween = (1 + retornos[f"{mercado}_estrategia"]).cumprod()
        fechas = retornos.index.to_timestamp(how="end")
        eje.plot(fechas, riqueza_compra, label="Comprar y mantener")
        eje.plot(fechas, riqueza_halloween, label="Halloween")
        eje.set_title(mercado)
        eje.set_ylabel("Valor de $1 inicial en CLP")
        eje.grid(alpha=0.25)
        eje.legend()

    fig.suptitle("Crecimiento de $1 en CLP: Halloween vs. comprar y mantener")
    fig.tight_layout()
    fig.savefig(CARPETA_RESULTADOS / "riqueza_acumulada_clp.png", dpi=160)
    plt.close(fig)


def guardar_figura_estacional(regresiones: pd.DataFrame, moneda: str) -> None:
    datos_completos = regresiones[regresiones["Muestra"] == "Completa"]
    if moneda == "Local":
        filas = [
            datos_completos[
                (datos_completos["Mercado"] == mercado)
                & (datos_completos["Moneda"] == configuracion[1])
            ].iloc[0]
            for mercado, configuracion in MERCADOS.items()
        ]
    else:
        filas = [
            datos_completos[
                (datos_completos["Mercado"] == mercado)
                & (datos_completos["Moneda"] == moneda)
            ].iloc[0]
            for mercado in MERCADOS
        ]
    datos = pd.DataFrame(filas).set_index("Mercado").reindex(MERCADOS.keys())
    posiciones = np.arange(len(datos))
    inferior = datos["Diferencia_nov_abr_menos_may_oct_pp"] - datos["IC95_inferior_pp"]
    superior = datos["IC95_superior_pp"] - datos["Diferencia_nov_abr_menos_may_oct_pp"]

    fig, eje = plt.subplots(figsize=(9, 5))
    eje.errorbar(
        posiciones,
        datos["Diferencia_nov_abr_menos_may_oct_pp"],
        yerr=[inferior, superior],
        fmt="o",
        capsize=5,
    )
    eje.axhline(0, color="black", linewidth=1, linestyle="--")
    eje.set_xticks(posiciones, datos.index)
    eje.set_ylabel("Retorno extra Nov–Abr (puntos porcentuales mensuales)")
    eje.set_title(
        f"Efecto Halloween en {'CLP' if moneda == 'CLP' else 'moneda de cada índice'} "
        "(IC robusto HC1 95%)"
    )
    eje.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    sufijo = "clp" if moneda == "CLP" else "local"
    fig.savefig(CARPETA_RESULTADOS / f"efecto_halloween_{sufijo}.png", dpi=160)
    plt.close(fig)


def main() -> None:
    CARPETA_RESULTADOS.mkdir(parents=True, exist_ok=True)

    cierres = {mercado: cargar_cierre(config[0]) for mercado, config in MERCADOS.items()}
    tipos = cargar_tipos_cambio()
    caja_mensual = calcular_retorno_caja_mensual(CARPETA_DATOS / "TPM_Chile.csv")
    caja_mensual.to_csv(
        CARPETA_DATOS / "Retorno_caja_TPM_mensual.csv", index=False, date_format="%Y-%m-%d"
    )
    caja_mensual["Periodo"] = pd.to_datetime(caja_mensual["Date"]).dt.to_period("M")
    caja = caja_mensual.set_index("Periodo")["Retorno_caja_mensual"].reindex(
        MESES_RETORNOS
    )
    if caja.isna().any():
        raise ValueError("La serie de retorno de caja no cubre todo el período.")

    niveles_clp = {}
    for mercado, (_, moneda, columna_fx) in MERCADOS.items():
        if moneda == "CLP":
            niveles_clp[mercado] = cierres[mercado]
        elif moneda == "USD":
            niveles_clp[mercado] = cierres[mercado] * tipos["CLP_por_USD"]
        else:
            clp_por_moneda = tipos["CLP_por_USD"] / tipos[columna_fx]
            niveles_clp[mercado] = cierres[mercado] * clp_por_moneda

    retornos = pd.DataFrame(index=MESES_RETORNOS)
    for mercado in MERCADOS:
        retornos[f"{mercado}_local"] = cierres[mercado].pct_change().reindex(
            MESES_RETORNOS
        )
        retornos[f"{mercado}_CLP"] = niveles_clp[mercado].pct_change().reindex(
            MESES_RETORNOS
        )
    retornos["Retorno_caja_TPM"] = caja
    retornos["Halloween"] = retornos.index.month.isin(MESES_HALLOWEEN).astype(int)

    if retornos.isna().any().any():
        raise ValueError("Quedaron retornos faltantes al alinear precios, FX y TPM.")
    if not np.allclose(retornos["IPSA_local"], retornos["IPSA_CLP"]):
        raise ValueError("La conversión del IPSA a CLP debe conservar sus retornos.")

    resultados_regresion = []
    for mercado in MERCADOS:
        monedas = ("local",) if mercado == "IPSA" else ("local", "CLP")
        for moneda in monedas:
            serie = retornos[f"{mercado}_{moneda}"]
            moneda_reporte = MERCADOS[mercado][1] if moneda == "local" else "CLP"
            for muestra in ("Completa", "Sin_2008_2020"):
                serie_muestra = serie
                halloween_muestra = retornos["Halloween"]
                if muestra == "Sin_2008_2020":
                    conservar = ~retornos.index.year.isin(ANOS_CRISIS)
                    serie_muestra = serie.loc[conservar]
                    halloween_muestra = halloween_muestra.loc[conservar]
                resultados_regresion.append(
                    estimar_regresion(
                        serie_muestra,
                        halloween_muestra,
                        mercado,
                        moneda_reporte,
                        muestra,
                    )
                )

    regresiones = pd.DataFrame(resultados_regresion)
    regresiones.to_csv(
        CARPETA_RESULTADOS / "regresiones_estacionales.csv", index=False
    )

    resultados_estrategia = []
    for mercado in MERCADOS:
        retorno_activo = retornos[f"{mercado}_CLP"]
        retorno_halloween = retorno_activo.where(
            retornos["Halloween"].eq(1), retornos["Retorno_caja_TPM"]
        )
        retornos[f"{mercado}_estrategia"] = retorno_halloween
        for estrategia, serie in (
            ("Comprar_y_mantener", retorno_activo),
            ("Halloween", retorno_halloween),
        ):
            resultados_estrategia.append(
                {
                    "Mercado": mercado,
                    "Estrategia": estrategia,
                    **calcular_metricas(serie, caja),
                }
            )

    metricas = pd.DataFrame(resultados_estrategia)
    metricas.to_csv(
        CARPETA_RESULTADOS / "metricas_estrategias_clp.csv", index=False
    )

    fechas = retornos.index.to_timestamp(how="end").normalize()
    salida_retornos = retornos.copy()
    salida_retornos.insert(0, "Date", fechas.strftime("%Y-%m-%d"))
    salida_retornos.to_csv(
        CARPETA_RESULTADOS / "retornos_mensuales.csv", index=False
    )

    guardar_figura_riqueza(retornos)
    guardar_figura_estacional(regresiones, "CLP")
    guardar_figura_estacional(regresiones, "Local")

    print("Regresión estacional en CLP: diferencia Nov-Abr menos May-Oct")
    print(
        regresiones.loc[
            (regresiones["Moneda"] == "CLP")
            & (regresiones["Muestra"] == "Completa"),
            [
                "Mercado",
                "Diferencia_nov_abr_menos_may_oct_pp",
                "IC95_inferior_pp",
                "IC95_superior_pp",
                "p_valor",
            ],
        ].to_string(index=False)
    )
    print("\nMétricas de estrategia en CLP")
    print(
        metricas[
            [
                "Mercado",
                "Estrategia",
                "Retorno_total",
                "CAGR_anualizado",
                "Volatilidad_anualizada",
                "Sharpe_anualizado_vs_TPM",
                "Caida_maxima",
            ]
        ].to_string(index=False)
    )
    print(f"\nResultados guardados en: {CARPETA_RESULTADOS}")


if __name__ == "__main__":
    main()
