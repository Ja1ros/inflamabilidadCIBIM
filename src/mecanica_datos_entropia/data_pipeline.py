from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree as ET

import numpy as np
import pandas as pd
from pypdf import PdfReader

from .config import PROCESSED_DATA_DIR, RAW_DATA_DIR


RAW_DOCX_FILENAME = "HISTORICO ENSAYOS MATERIAL DE REFERENCIA.docx"
RAW_PDF_FILENAME = "Solicitud de horas proyecto investigacion.pdf"
MONTH_TO_NUMBER = {
    "ENERO": 1,
    "FEBRERO": 2,
    "MARZO": 3,
    "ABRIL": 4,
    "MAYO": 5,
    "JUNIO": 6,
    "JULIO": 7,
    "AGOSTO": 8,
    "SEPTIEMBRE": 9,
    "OCTUBRE": 10,
    "NOVIEMBRE": 11,
    "DICIEMBRE": 12,
}
MONTH_PATTERN = re.compile(
    rf"^({'|'.join(MONTH_TO_NUMBER)})\s+(\d{{4}})\s+(.+)$"
)
NUMBER_PATTERN = re.compile(r"^\d+(?:,\d+)?$")
STANDARD_DISTANCE_MM = 254.6
FORMULA_TOLERANCE = 0.2


@dataclass(frozen=True)
class PipelineArtifacts:
    dataset: pd.DataFrame
    validation: pd.DataFrame
    validation_summary: dict[str, object]
    scope_text: str


def _read_docx_paragraphs(docx_path: str | Path) -> list[str]:
    path = Path(docx_path)
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml")
    root = ET.fromstring(xml)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs: list[str] = []
    for paragraph in root.findall(".//w:p", ns):
        texts = [node.text for node in paragraph.findall(".//w:t", ns) if node.text]
        if texts:
            content = "".join(texts).strip()
            if content:
                paragraphs.append(content)
    return paragraphs


def _normalize_numeric(value: str) -> float:
    return float(value.replace(",", "."))


def _iter_measurements(items: Iterable[str]) -> Iterable[dict[str, object]]:
    current_period: tuple[str, str, str] | None = None
    buffer: list[float] = []
    sequence = 0

    for item in items:
        month_match = MONTH_PATTERN.match(item)
        if month_match:
            current_period = month_match.groups()
            sequence = 0
            buffer = []
            continue

        if current_period is None or not NUMBER_PATTERN.match(item):
            continue

        buffer.append(_normalize_numeric(item))
        if len(buffer) == 5:
            month_name, year, investigator = current_period
            sequence += 1
            yield {
                "periodo_texto": f"{month_name.title()} {year}",
                "mes": month_name.title(),
                "mes_num": MONTH_TO_NUMBER[month_name],
                "anio": int(year),
                "fecha_periodo": pd.Timestamp(int(year), MONTH_TO_NUMBER[month_name], 1),
                "investigador": investigator.title(),
                "distancia_mm": buffer[0],
                "tiempo_s": buffer[1],
                "tasa_mm_min": buffer[2],
                "temperatura_c": buffer[3],
                "humedad_relativa_pct": buffer[4],
                "lote_serie": sequence,
            }
            buffer = []


def load_historico_docx(path: str | Path) -> pd.DataFrame:
    paragraphs = _read_docx_paragraphs(path)
    if len(paragraphs) < 6:
        raise ValueError("El archivo DOCX no contiene la estructura esperada.")

    records = list(_iter_measurements(paragraphs[5:]))
    if not records:
        raise ValueError("No se pudieron extraer mediciones del histórico.")

    df = pd.DataFrame.from_records(records)
    df = build_analytical_dataset(df)
    return df


def build_analytical_dataset(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    data["fuente"] = RAW_DOCX_FILENAME
    data["tasa_recalculada_mm_min"] = (60.0 * data["distancia_mm"]) / data["tiempo_s"]
    data["error_tasa"] = data["tasa_mm_min"] - data["tasa_recalculada_mm_min"]
    data["error_tasa_abs"] = data["error_tasa"].abs()
    data["es_distancia_estandar"] = np.isclose(
        data["distancia_mm"], STANDARD_DISTANCE_MM, atol=0.11
    )
    data["investigador_codigo"] = data["investigador"].str.lower().str.replace(" ", "_")
    data["trimestre"] = pd.PeriodIndex(data["fecha_periodo"], freq="Q").astype(str)
    data["anio_mes"] = data["fecha_periodo"].dt.strftime("%Y-%m")
    data["indice_periodo"] = (
        (data["anio"] - data["anio"].min()) * 12 + data["mes_num"] - data["mes_num"].min()
    )
    return data.sort_values(["fecha_periodo", "investigador", "lote_serie"]).reset_index(
        drop=True
    )


def validate_dataset(
    df: pd.DataFrame, tolerance: float = FORMULA_TOLERANCE
) -> tuple[pd.DataFrame, dict[str, object]]:
    data = df.copy()
    data["coherencia_formula"] = data["error_tasa_abs"] <= tolerance
    duplicates = int(data.duplicated(subset=["fecha_periodo", "investigador", "lote_serie"]).sum())
    critical_columns = [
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
    ]
    summary = {
        "n_filas": int(len(data)),
        "n_columnas": int(data.shape[1]),
        "nulos_criticos": int(data[critical_columns].isna().sum().sum()),
        "duplicados_clave": duplicates,
        "coherentes_formula": int(data["coherencia_formula"].sum()),
        "incoherentes_formula": int((~data["coherencia_formula"]).sum()),
        "tolerancia_formula": tolerance,
        "n_investigadores": int(data["investigador"].nunique()),
        "rango_fechas": (
            data["fecha_periodo"].min().strftime("%Y-%m-%d"),
            data["fecha_periodo"].max().strftime("%Y-%m-%d"),
        ),
    }
    return data, summary


def extract_pdf_scope_text(path: str | Path) -> str:
    reader = PdfReader(str(path))
    page_texts = [page.extract_text() or "" for page in reader.pages]
    cleaned = "\n\n".join(text.strip() for text in page_texts if text.strip())
    return cleaned


def save_processed_data(df: pd.DataFrame, out_dir: str | Path = PROCESSED_DATA_DIR) -> dict[str, Path]:
    destination = Path(out_dir) if out_dir is not None else PROCESSED_DATA_DIR
    destination.mkdir(parents=True, exist_ok=True)
    csv_path = destination / "historico_ensayos_material_referencia.csv"
    parquet_path = destination / "historico_ensayos_material_referencia.parquet"
    df.to_csv(csv_path, index=False, encoding="utf-8")
    df.to_parquet(parquet_path, index=False, engine="fastparquet")
    return {"csv": csv_path, "parquet": parquet_path}


def run_pipeline(
    docx_path: str | Path | None = None,
    pdf_path: str | Path | None = None,
    out_dir: str | Path = PROCESSED_DATA_DIR,
) -> PipelineArtifacts:
    docx_file = Path(docx_path) if docx_path else RAW_DATA_DIR / RAW_DOCX_FILENAME
    pdf_file = Path(pdf_path) if pdf_path else RAW_DATA_DIR / RAW_PDF_FILENAME
    dataset = load_historico_docx(docx_file)
    validated_df, validation_summary = validate_dataset(dataset)
    save_processed_data(validated_df, out_dir or PROCESSED_DATA_DIR)
    scope_text = extract_pdf_scope_text(pdf_file)
    return PipelineArtifacts(
        dataset=validated_df,
        validation=validated_df,
        validation_summary=validation_summary,
        scope_text=scope_text,
    )
