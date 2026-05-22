from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mecanica_datos_entropia import RAW_DATA_DIR, load_historico_docx, validate_dataset
from mecanica_datos_entropia.modeling import build_features, train_regression_models


def test_parser_extracts_expected_rows() -> None:
    df = load_historico_docx(RAW_DATA_DIR / "HISTORICO ENSAYOS MATERIAL DE REFERENCIA.docx")
    assert len(df) == 195


def test_dataset_has_expected_columns_and_no_critical_nulls() -> None:
    df = load_historico_docx(RAW_DATA_DIR / "HISTORICO ENSAYOS MATERIAL DE REFERENCIA.docx")
    validated, summary = validate_dataset(df)
    required = {
        "periodo_texto",
        "mes",
        "mes_num",
        "anio",
        "fecha_periodo",
        "investigador",
        "distancia_mm",
        "tiempo_s",
        "tasa_mm_min",
        "temperatura_c",
        "humedad_relativa_pct",
        "tasa_recalculada_mm_min",
        "error_tasa",
        "es_distancia_estandar",
        "lote_serie",
        "coherencia_formula",
    }
    assert required.issubset(validated.columns)
    assert summary["nulos_criticos"] == 0
    assert summary["duplicados_clave"] == 0


def test_formula_validation_is_consistent() -> None:
    df = load_historico_docx(RAW_DATA_DIR / "HISTORICO ENSAYOS MATERIAL DE REFERENCIA.docx")
    validated, summary = validate_dataset(df)
    assert summary["coherentes_formula"] == len(validated)
    assert summary["incoherentes_formula"] == 0


def test_model_training_returns_expected_models() -> None:
    df = load_historico_docx(RAW_DATA_DIR / "HISTORICO ENSAYOS MATERIAL DE REFERENCIA.docx")
    X, y, metadata = build_features(df)
    results = train_regression_models(X, y, metadata)
    assert {"LinearRegression", "RandomForestRegressor"} == set(results["models"].keys())
    assert len(results["metrics"]) == 2
    assert results["best_model_name"] in {"LinearRegression", "RandomForestRegressor"}
