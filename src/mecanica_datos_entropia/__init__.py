"""Herramientas para análisis de ensayos de flamabilidad."""

from .config import RAW_DATA_DIR, PROCESSED_DATA_DIR, PROJECT_ROOT
from .data_pipeline import (
    RAW_DOCX_FILENAME,
    RAW_PDF_FILENAME,
    build_analytical_dataset,
    extract_pdf_scope_text,
    load_historico_docx,
    run_pipeline,
    save_processed_data,
    validate_dataset,
)
from .modeling import build_features, detect_outliers_iqr, train_regression_models

__all__ = [
    "PROJECT_ROOT",
    "RAW_DATA_DIR",
    "PROCESSED_DATA_DIR",
    "RAW_DOCX_FILENAME",
    "RAW_PDF_FILENAME",
    "build_analytical_dataset",
    "extract_pdf_scope_text",
    "load_historico_docx",
    "run_pipeline",
    "save_processed_data",
    "validate_dataset",
    "build_features",
    "detect_outliers_iqr",
    "train_regression_models",
]
