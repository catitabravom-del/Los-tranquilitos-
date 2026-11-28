from pathlib import Path
import sys


RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "codigo"))

from caja import calcular_retorno_caja_mensual


CARPETA_DATOS = RAIZ / "datos"
ARCHIVO_SALIDA = CARPETA_DATOS / "Retorno_caja_TPM_mensual.csv"


def main() -> None:
    resultado = calcular_retorno_caja_mensual(CARPETA_DATOS / "TPM_Chile.csv")
    resultado.to_csv(ARCHIVO_SALIDA, index=False, date_format="%Y-%m-%d")
    print(
        f"Guardado {ARCHIVO_SALIDA.name}: {len(resultado)} meses, "
        f"desde {resultado['Date'].iloc[0].date()} hasta {resultado['Date'].iloc[-1].date()}"
    )


if __name__ == "__main__":
    main()
