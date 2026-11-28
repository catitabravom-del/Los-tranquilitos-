# Bitácora de uso de IA

## Herramientas utilizadas

- Asistente de IA en VS Code: apoyo para revisar la estructura de datos, diseñar la conversión de la TPM a retorno mensual, implementar y depurar el análisis reproducible.
- Python 3.11 con pandas, NumPy, statsmodels, matplotlib, requests y yfinance para validación, descarga de tipos de cambio y análisis.

## Prompts principales

- «¿Puedes llamar las bases de datos directamente desde Python?» y «Entonces parte sacando los datos directamente desde Python».
- «¿Puedes revisar el archivo TPM?» y «Ahora subí el del IPSA, revísalo por favor».
- «Esto [convertir la TPM a retorno de caja mensual] lo puedes hacer desde el código?».
- «Ahora con todos los datos, ¿qué hacemos para poder cumplir con esto?».

## Trabajo asistido

- Se revisaron las fechas, frecuencia, columnas, valores faltantes y duplicados de los CSV de índices y TPM.
- Se cotejaron los 289 valores mensuales de `IPSA.csv` con la serie del Excel original del Banco Central de Chile; no se encontraron diferencias.
- Se volvieron a descargar desde Yahoo los cierres de Bovespa, IPC y S&P 500: los 289 meses coincidieron con los CSV guardados (diferencia máxima de redondeo del S&P 500: menos de `2.3e-13`).
- Se implementó el retorno mensual de caja usando la TPM diaria, ACT/365 y capitalización diaria.
- Se descargaron tipos de cambio para expresar las comparaciones de cartera en CLP.
- Se implementaron las regresiones estacionales con errores robustos HC1 y Newey-West HAC(12), la prueba excluyendo 2008 y 2020, y las métricas de estrategia frente a comprar y mantener.

## Verificaciones realizadas

- Los índices tienen 289 niveles de cierre entre diciembre de 2001 y diciembre de 2025; se obtienen 288 retornos mensuales entre enero de 2002 y diciembre de 2025.
- La TPM cubre todos los meses requeridos y genera 288 retornos mensuales de caja.
- Los tipos de cambio cubren diciembre de 2001 a diciembre de 2025 sin valores faltantes; las dos fuentes de CLP/USD difieren 0,124% en el mes de solapamiento (diciembre de 2023).
- `python codigo/main.py` se ejecutó correctamente desde la carpeta del proyecto y desde otra carpeta; generó las tablas y figuras de `resultados/`.
- Se comprobó que la muestra sin 2008 y 2020 contiene 264 retornos mensuales.

## Pendiente de revisión del grupo

El CSV diario de TPM fue revisado por fechas, valores faltantes, duplicados y brechas, pero no se cotejó fila por fila con el archivo original del Banco Central, que no está guardado en `datos/`. Los integrantes deben revisar las fuentes y convenciones, interpretar los resultados, comprobar que el uso de tipos de cambio y TPM sea adecuado para la pregunta y poder explicar el código y cada cifra en la defensa. Las referencias académicas deben verificarse individualmente y registrarse en el foro del curso antes de incluirlas.
