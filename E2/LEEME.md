# Efecto Halloween en mercados accionarios

## Pregunta

¿Los retornos entre noviembre y abril superan a los de mayo a octubre en Chile, Brasil y México, y supera la estrategia Halloween a comprar y mantener? El S&P 500 se usa como referencia.

## Datos

- IPSA mensual en CLP: Banco Central de Chile, serie `F013.IBC.IND.N.7.LAC.CL.CLP.BLO.M`, nivel nominal. `IPSA.csv` fue cotejado fila por fila con el Excel original.
- Bovespa (`^BVSP`), IPC (`^MXX`) y S&P 500 (`^GSPC`): Yahoo Finance, columna `Close`, niveles mensuales.
- TPM de Chile: serie diaria del Banco Central de Chile en `TPM_Chile.csv`.
- Tipos de cambio: CLP/USD mensual de fin de período hasta diciembre de 2023 (OECD/FRED, `CCUSSP02CLM650N`) y Yahoo Finance (`CLP=X`) desde enero de 2024; BRL/USD y MXN/USD diarios de Federal Reserve H.10/FRED (`DEXBZUS` y `DEXMXUS`), tomando el último dato disponible de cada mes.
- Los precios parten en diciembre de 2001 para calcular el primer retorno de enero de 2002. La muestra de retornos termina en diciembre de 2025.

Fuentes consultables: [Banco Central de Chile](https://www.bcentral.cl/), [Yahoo Finance](https://finance.yahoo.com/), [OECD/FRED CLP/USD](https://fred.stlouisfed.org/series/CCUSSP02CLM650N), [Federal Reserve/FRED BRL/USD](https://fred.stlouisfed.org/series/DEXBZUS) y [Federal Reserve/FRED MXN/USD](https://fred.stlouisfed.org/series/DEXMXUS).

Las series de índices son niveles de precio, no retornos totales ajustados por dividendos. La conversión a CLP usa tipos de cambio de fin de mes; para Bovespa e IPC se calcula CLP por moneda local como (CLP/USD) / (moneda local/USD). Las fechas de `FX_USD_mensual.csv` son etiquetas de fin de mes; el análisis alinea todos los datos por período mensual.

El descargador compara CLP/USD de FRED y Yahoo en diciembre de 2023; si la diferencia supera 1%, detiene la descarga para revisión. El archivo FX conserva columnas con la fuente de cada tipo de cambio.

## Ejecución

Desde la carpeta del proyecto:

```powershell
python codigo/main.py
```

Instala previamente las dependencias con `python -m pip install -r requirements.txt`. El análisis utiliza los archivos incluidos en `datos/` y no requiere conexión a internet. Para volver a descargar los tipos de cambio, ejecuta `python codigo/descargar_tipos_cambio.py`; las fuentes públicas podrían actualizar sus datos.

Para actualizar los cierres de Yahoo Finance, ejecuta `python "Descarga de datos.py"` desde cualquier carpeta. El script guarda los CSV en `datos/` junto a sí mismo y valida la cobertura mensual antes de reemplazarlos. El archivo IPSA y la TPM provienen de archivos descargados/proporcionados por el grupo y no se reemplazan por ese script.

## Método

Los retornos mensuales se calculan como cambio porcentual entre cierres consecutivos. Halloween vale 1 en noviembre-abril y 0 en mayo-octubre. Se estima por mercado una regresión OLS del retorno sobre la constante y esa variable. Se reportan errores robustos HC1 y, como sensibilidad para posible autocorrelación mensual, Newey-West HAC con 12 rezagos. La sensibilidad de crisis excluye todas las observaciones de 2008 y 2020.

La comparación de estrategias se mide en CLP. En noviembre-abril se invierte en el índice; en mayo-octubre, en caja aproximada por la TPM chilena. La TPM anual se convierte en tasa diaria nominal ACT/365 y se capitaliza diariamente, manteniendo cada tasa vigente entre observaciones. El Sharpe usa los retornos de caja mensuales como tasa libre de riesgo. Esta caja es una aproximación, no el rendimiento efectivo de un activo invertible.

Se reportan retorno total, CAGR, volatilidad anualizada, Sharpe anualizado y caída máxima. La incertidumbre de la regresión se informa con intervalos robustos de 95% y p-valores bilaterales.

## Resultados generados

El comando crea `resultados/` con:

- `regresiones_estacionales.csv`
- `metricas_estrategias_clp.csv`
- `retornos_mensuales.csv`
- `riqueza_acumulada_clp.png`
- `efecto_halloween_clp.png`
- `efecto_halloween_local.png`

## Pendientes para la entrega

El análisis reproducible está preparado, pero antes de entregar el grupo debe completar `informe.pdf` (máximo 10 páginas), agregar al menos 15 referencias Q1–Q2 reales y únicas verificadas en el foro, completar los responsables en `referencias_E2.csv` y acordar `contribuciones.md`. También debe subir estos archivos y el historial de trabajo al repositorio GitHub del grupo.
