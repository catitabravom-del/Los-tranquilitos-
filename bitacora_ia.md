# Bitácora de uso de IA – E2 Los tranquilitos

Qué herramientas de IA usamos, para qué, los prompts principales (resumidos) y qué verificamos de lo que produjo la IA.

## Isidora Chávez – GitHub Copilot y Gemini

| Tarea | Prompt principal (resumido) | Qué verificamos |
| --- | --- | --- |
| Programar el análisis en Python | "Ayúdame con el código del análisis y a revisar posibles errores" | Que los datos estuvieran completos y que los valores del IPSA coincidieran con el Excel original del Banco Central. Ejecutamos el análisis para confirmar que generara sus tablas y gráficos. |

## Martín Muñoz – Claude

| Tarea | Prompt principal (resumido) | Qué verificamos |
| --- | --- | --- |
| Pasar el código a R | "Pasa el código de Python a R con el mismo método" | `main.R` y `caja.R` reemplazan a la versión en Python con el mismo método: regresión con variable noviembre–abril, errores HC1 y Newey–West, estrategia contra comprar y mantener en CLP y muestra sin 2008 ni 2020. |
| Corregir errores | "Revisa el código y corrige los errores que aparecen al ejecutarlo" | Se corrigieron un error de ruta que impedía abrir `caja.R` y el armado de la tabla de retornos con data.table. Hoy corre sin errores ni advertencias, con las carpetas `codigo/` y `datos/` o con todo en una sola carpeta. |
| Revisar las bases | "Revisa las bases de datos" | IPSA, Bovespa, IPC, S&P 500, tipos de cambio y TPM: meses completos, valores positivos, sin duplicados y la conversión a CLP. El código se detiene con un mensaje si algo falta. |
| Ejecutar y comparar con Python | (ejecución en RStudio) | Genera sus tablas (regresiones, métricas, retornos) y sus gráficos. Los resultados coinciden con la versión en Python, con diferencias del orden de 1e-14; con eso quedó una sola versión común de `main.R`. |
| Referencias | "Ayúdame a verificar las referencias" | En cada PDF, la página que respalda lo que afirmamos, y los DOI. |

## Claus Tapia – Claude

| Tarea | Prompt principal (resumido) | Qué verificamos |
| --- | --- | --- |
| Entender el enunciado | "Explícame el enunciado del E2 y la rúbrica aplicados a nuestra pregunta y método" | Faltaba definir el aporte propio y resolver el uso de la TPM chilena como caja para índices en otras monedas; quedó resuelto al convertir todo a CLP. |
| Verificar el código | "Ayúdame a comprobar que el código corre en otro computador y que las cifras son correctas" | `main.R` corre desde otra carpeta, sin rutas propias, en menos de 1 segundo, y reproduce exactamente `resultados/` (diferencias del orden de 1e-13). Recalculé de forma independiente las regresiones (HC1 y Newey–West de 12 rezagos) y las métricas: coinciden al 1e-15. |
| Revisar las bases | "Revisa si las series son cierres de fin de mes" | Comparé el IPSA con cierres publicados en la prensa: es un promedio mensual y no el cierre (dic-2008: 2.334 contra un cierre de 2.371,35; dic-2009: 3.448 contra 3.581). Bovespa, IPC y S&P 500 sí son cierres de fin de mes. Dedujimos la fórmula exacta de la caja: TPM diaria capitalizada en base 365. |
| Referencias | "Busca artículos que respalden el método y la validación" | Que no estuvieran en el foro ni entre las de mis compañeros, y en cada PDF las páginas que respaldan lo que afirmamos. Elegí Newey y West (1987), White (1980) y Rosenberg y Houglet (1974). |

## Catalina Bravo – Claude

| Tarea | Prompt principal (resumido) | Qué verificamos |
| --- | --- | --- |
| Buscar referencias | "Dame artículos Q1–Q2 sobre el efecto Halloween que pueda encontrar en la biblioteca de la UAI" | El DOI de cada artículo en su página (RePEc) y en el PDF; el cuartil en JCR 2025; que nadie los tuviera en el foro antes de registrarlos. Se descartaron Newey y West (1987) y Haggard y Witte (2010) porque no se pudo bajar el PDF. |
| Leer los artículos | "Resume qué hace y qué encuentra el artículo, y en qué página" | Cada cifra contra el PDF (por ejemplo, Zhang y Jacobsen 2021, Tabla 4, p. 18). |
| Revisar el código y los datos del grupo | "Revisa el código, los datos y los resultados del grupo" | Se corrió el código en otro computador y se compararon los CSV. La IA advirtió que el IPSA parece ser un promedio mensual; lo comprobamos con la correlación con el S&P 500 del mes anterior (0,23 en el IPSA contra 0,01 y 0,03 en el IPC y el Ibovespa). |
| Reemplazar el IPSA | "¿Dónde encuentro el cierre de cada mes del IPSA, en vez del promedio del Banco Central?" | Bajamos el cierre mensual de Investing.com (dic-2001 a dic-2025). Calza con la prensa (dic-2009: 3.581,42) y vale 1.000 en dic-2002, la fecha base del índice. Con él, la correlación del IPSA con el S&P 500 del mes anterior baja de 0,23 a 0,00, como en el IPC y el Ibovespa. |
| Escribir el informe | "Arma el informe con pregunta, datos, método, resultados, aporte, validación y conclusiones" | Cada cifra del informe contra `resultados/` y cada cita contra su PDF. |
| Armar la bitácora y las contribuciones | "Ordena lo que mandó cada integrante en la bitácora y las contribuciones" | Que cada integrante revisara y confirmara su parte. |

## Josefa López – Codex (OpenAI)

| Tarea | Prompt principal (resumido) | Qué verificamos |
| --- | --- | --- |
| Revisar el trabajo y armar la presentación para la defensa | "Revisa el trabajo de la evaluación 2 considerando las instrucciones y todos los archivos enviados por mis compañeros"; "En base a todos los archivos y al trabajo realizado, haz el PPT del E2 considerando lo que exige el enunciado" | Josefa revisó una por una las cifras de la presentación contra los resultados, y que la presentación se leyera bien. |
| Buscar y verificar referencias | "Dame tres referencias que no se repitan con las de mi grupo ni con las registradas por otros compañeros de la sección, sus PDF y un Excel con el mismo formato"; "¿Estás seguro de que las referencias están bien y aplican al E2?" | El DOI, la revista y el cuartil de cada artículo (Q1 en JCR 2024), y en cada PDF las páginas que respaldan lo que se afirma. Quedó anotado que la copia de Sullivan et al. es el borrador de 1998 y la de Carrazedo et al., la versión del repositorio. |
