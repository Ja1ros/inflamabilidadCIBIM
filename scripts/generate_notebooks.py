from __future__ import annotations

import json
import textwrap
from pathlib import Path
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS_DIR = ROOT / "notebooks"


def markdown_cell(text: str) -> dict:
    normalized = textwrap.dedent(text).strip()
    return {
        "cell_type": "markdown",
        "id": uuid4().hex[:8],
        "metadata": {},
        "source": [line + "\n" for line in normalized.splitlines()],
    }


def code_cell(code: str) -> dict:
    normalized = textwrap.dedent(code).strip()
    return {
        "cell_type": "code",
        "id": uuid4().hex[:8],
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in normalized.splitlines()],
    }


def notebook(cells: list[dict]) -> dict:
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.x"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


COMMON_IMPORTS = """
from pathlib import Path
import sys

PROJECT_ROOT = Path.cwd().resolve().parent if Path.cwd().name == "notebooks" else Path.cwd().resolve()
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
"""


NOTEBOOK_SPECS = {
    "01_ingesta_y_tabulado.ipynb": [
        markdown_cell(
            """
            # 01. Ingesta y tabulado

            Este notebook ejecuta la lectura del histórico desde el `.docx`, reconstruye el dataset tabular y exporta los datos procesados.
            """
        ),
        code_cell(
            COMMON_IMPORTS
            + """
import pandas as pd

from mecanica_datos_entropia import RAW_DATA_DIR, run_pipeline
"""
        ),
        code_cell(
            """
            artifacts = run_pipeline()
            df = artifacts.dataset.copy()
            pd.DataFrame([artifacts.validation_summary])
            """
        ),
        code_cell(
            """
            df.head(10)
            """
        ),
        code_cell(
            """
            df.dtypes.to_frame("dtype")
            """
        ),
        code_cell(
            """
            df.groupby(["anio", "investigador"]).size().reset_index(name="n_ensayos")
            """
        ),
    ],
    "02_calidad_y_analisis_exploratorio.ipynb": [
        markdown_cell(
            """
            # 02. Calidad y análisis exploratorio

            Revisión de estructura, nulos, duplicados, coherencia física y estadísticos descriptivos del histórico.
            """
        ),
        code_cell(
            COMMON_IMPORTS
            + """
import pandas as pd

from mecanica_datos_entropia import PROCESSED_DATA_DIR, run_pipeline
from mecanica_datos_entropia.modeling import detect_outliers_iqr
"""
        ),
        code_cell(
            """
            csv_path = PROCESSED_DATA_DIR / "historico_ensayos_material_referencia.csv"
            if not csv_path.exists():
                run_pipeline()
            df = pd.read_csv(csv_path, parse_dates=["fecha_periodo"])
            df = detect_outliers_iqr(df)
            df.head()
            """
        ),
        code_cell(
            """
            resumen = {
                "nulos": int(df.isna().sum().sum()),
                "duplicados_totales": int(df.duplicated().sum()),
                "incoherencias_formula": int((~df["coherencia_formula"]).sum()),
                "outliers_iqr_tiempo": int(df["outlier_iqr_tiempo"].sum()),
                "outliers_isolation": int(df["outlier_isolation"].sum()),
            }
            pd.DataFrame([resumen])
            """
        ),
        code_cell(
            """
            df[["distancia_mm", "tiempo_s", "tasa_mm_min", "temperatura_c", "humedad_relativa_pct"]].describe().T
            """
        ),
        code_cell(
            """
            df.groupby("investigador")[["tiempo_s", "tasa_mm_min"]].agg(["mean", "std", "min", "max"]).round(2)
            """
        ),
    ],
    "03_visualizacion_analitica.ipynb": [
        markdown_cell(
            """
            # 03. Visualización analítica

            Exploración visual de tendencias temporales, dispersión ambiental y correlaciones entre variables.
            """
        ),
        code_cell(
            COMMON_IMPORTS
            + """
import pandas as pd

from mecanica_datos_entropia import PROCESSED_DATA_DIR, run_pipeline
from mecanica_datos_entropia.visualization import (
    make_boxplot,
    make_correlation_heatmap,
    make_environment_scatter,
    make_histogram,
    make_time_series,
)
"""
        ),
        code_cell(
            """
            csv_path = PROCESSED_DATA_DIR / "historico_ensayos_material_referencia.csv"
            if not csv_path.exists():
                run_pipeline()
            df = pd.read_csv(csv_path, parse_dates=["fecha_periodo"])
            df.head()
            """
        ),
        code_cell("make_time_series(df)"),
        code_cell("make_boxplot(df)"),
        code_cell("make_histogram(df)"),
        code_cell("make_environment_scatter(df)"),
        code_cell("make_correlation_heatmap(df)"),
    ],
    "04_modelizacion_del_ensayo.ipynb": [
        markdown_cell(
            """
            # 04. Modelización del ensayo

            Se estima `tiempo_s` a partir de variables de ensayo evitando fuga de información sobre la tasa.
            """
        ),
        code_cell(
            COMMON_IMPORTS
            + """
import pandas as pd

from mecanica_datos_entropia import PROCESSED_DATA_DIR, run_pipeline
from mecanica_datos_entropia.modeling import build_features, train_regression_models
from mecanica_datos_entropia.visualization import make_importance_chart, make_residuals_plot
"""
        ),
        code_cell(
            """
            csv_path = PROCESSED_DATA_DIR / "historico_ensayos_material_referencia.csv"
            if not csv_path.exists():
                run_pipeline()
            df = pd.read_csv(csv_path, parse_dates=["fecha_periodo"])
            X, y, metadata = build_features(df)
            results = train_regression_models(X, y, metadata)
            results["metrics"]
            """
        ),
        code_cell(
            """
            make_residuals_plot(results["residuals"])
            """
        ),
        code_cell(
            """
            make_importance_chart(results["feature_importances"], results["best_model_name"])
            """
        ),
        code_cell(
            """
            results["predictions_full"].head()
            """
        ),
    ],
    "05_conclusiones_y_reporte_tecnico.ipynb": [
        markdown_cell(
            """
            # 05. Conclusiones y reporte técnico

            Notebook de cierre con texto técnico reutilizable para la documentación del proyecto.
            """
        ),
        code_cell(
            COMMON_IMPORTS
            + """
import pandas as pd

from mecanica_datos_entropia import PROCESSED_DATA_DIR, run_pipeline
from mecanica_datos_entropia.modeling import build_features, train_regression_models
"""
        ),
        code_cell(
            """
            csv_path = PROCESSED_DATA_DIR / "historico_ensayos_material_referencia.csv"
            if not csv_path.exists():
                run_pipeline()
            df = pd.read_csv(csv_path, parse_dates=["fecha_periodo"])
            X, y, metadata = build_features(df)
            model_results = train_regression_models(X, y, metadata)
            model_results["metrics"]
            """
        ),
        markdown_cell(
            """
            ## Texto sugerido para el documento técnico

            - Se tabularon 195 ensayos de flamabilidad entre mayo de 2021 y septiembre de 2023.
            - La estructura del histórico permitió reconstruir un dataset reproducible con variables geométricas, temporales y ambientales.
            - La validación física mediante la relación `60 * distancia / tiempo` confirmó consistencia en la tasa corregida dentro de una tolerancia pequeña.
            - El modelo principal se formuló para estimar el tiempo corregido y derivar una tasa estimada interpretable para análisis técnico.
            - La comparación entre una regresión lineal y un bosque aleatorio permitió balancear explicabilidad y capacidad predictiva.
            """
        ),
        code_cell(
            """
            cierre = pd.DataFrame(
                {
                    "indicador": [
                        "Ensayos",
                        "Investigadores",
                        "Periodos",
                        "Mejor modelo",
                        "RMSE mejor modelo",
                    ],
                    "valor": [
                        len(df),
                        df["investigador"].nunique(),
                        df["periodo_texto"].nunique(),
                        model_results["best_model_name"],
                        round(float(model_results["metrics"].iloc[0]["rmse"]), 4),
                    ],
                }
            )
            cierre
            """
        ),
    ],
}


def main() -> None:
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    for name, cells in NOTEBOOK_SPECS.items():
        path = NOTEBOOKS_DIR / name
        path.write_text(
            json.dumps(notebook(cells), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Notebook generado: {path}")


if __name__ == "__main__":
    main()
