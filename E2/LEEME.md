# Efecto Halloween en las bolsas de Chile, Brasil y México

Grupo Los tranquilitos · Programación en Finanzas (FIN443), UAI

El código, los datos y los resultados están en la carpeta `E2/`, junto con lo que subió cada integrante durante el trabajo.

## Pregunta

¿Rinden más las acciones de noviembre a abril que de mayo a octubre en Chile, Brasil y México, y le gana a comprar y mantener una estrategia que invierte en el índice solo de noviembre a abril? El S&P 500 se usa como referencia.

## Cómo se ejecuta

Desde la carpeta principal del repositorio:

```
Rscript E2/codigo/main.R
```

Requiere R con los paquetes `data.table` y `sandwich`. Las versiones usadas están en `E2/renv.lock`; para instalarlas se puede ejecutar `renv::restore()` dentro de la carpeta `E2`. El código usa solo los archivos de `E2/datos/`, no necesita internet y se demora alrededor de un segundo.

## Datos (`E2/datos/`)

- **IPSA (Chile):** cierre de cada mes, de Investing.com (S&P CLX IPSA; desde 2026, MSCI IPSA). Reemplaza a la serie mensual del Banco Central de Chile, que es el promedio de los días del mes y no el cierre.
- **Ibovespa (`^BVSP`), IPC (`^MXX`) y S&P 500 (`^GSPC`):** cierre mensual de Yahoo Finance.
- **TPM de Chile:** serie diaria del Banco Central de Chile, para el retorno de la caja.
- **Tipos de cambio:** CLP/USD de OECD/FRED hasta diciembre de 2023 y de Yahoo Finance (`CLP=X`) desde enero de 2024; BRL/USD y MXN/USD de Federal Reserve H.10/FRED, último dato de cada mes.
- **Período:** cierres de diciembre de 2001 a diciembre de 2025, es decir, 288 retornos mensuales.

## Qué produce (`E2/resultados/`)

- `regresiones_estacionales.csv`: diferencia entre el retorno medio de noviembre a abril y el de mayo a octubre, por mercado, moneda y muestra (completa y sin 2008 ni 2020), con errores robustos HC1 y Newey–West.
- `metricas_estrategias_clp.csv`: retorno total, crecimiento anual, volatilidad, Sharpe y caída máxima de la estrategia Halloween y de comprar y mantener, en pesos chilenos.
- `retornos_mensuales.csv`: los retornos mensuales usados.
- `riqueza_acumulada_clp.png`, `efecto_halloween_clp.png` y `efecto_halloween_local.png`: figuras.

Además, guarda el retorno mensual de la caja en `E2/datos/Retorno_caja_TPM_mensual.csv`.

## Otros archivos

- `informe.pdf`, `bitacora_ia.md`, `referencias_E2.csv` y `contribuciones.md`.
- `E2/codigo/main.py` y `E2/codigo/caja.py`: primera versión del análisis, en Python, que da los mismos resultados.
