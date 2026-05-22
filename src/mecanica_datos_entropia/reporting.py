from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as PdfImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .config import PROJECT_ROOT
from .data_pipeline import run_pipeline
from .modeling import build_features, detect_outliers_iqr, train_regression_models


REPORTS_DIR = PROJECT_ROOT / "reports"
REPORT_ASSETS_DIR = REPORTS_DIR / "assets"


@dataclass(frozen=True)
class ReportArtifacts:
    dataset: pd.DataFrame
    modeled_dataset: pd.DataFrame
    metrics: pd.DataFrame
    feature_importances: pd.DataFrame
    summary: dict[str, object]
    figures: dict[str, Path]


def _ensure_data() -> pd.DataFrame:
    csv_path = PROJECT_ROOT / "data" / "processed" / "historico_ensayos_material_referencia.csv"
    if not csv_path.exists():
        run_pipeline()
    return pd.read_csv(csv_path, parse_dates=["fecha_periodo"])


def _format_number(value: float, digits: int = 2) -> str:
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _build_summary(df: pd.DataFrame, modeled_df: pd.DataFrame, metrics_df: pd.DataFrame) -> dict[str, object]:
    best_row = metrics_df.iloc[0]
    return {
        "n_ensayos": int(len(df)),
        "n_variables": int(df.shape[1]),
        "n_periodos": int(df["periodo_texto"].nunique()),
        "fecha_min": df["fecha_periodo"].min().strftime("%Y-%m-%d"),
        "fecha_max": df["fecha_periodo"].max().strftime("%Y-%m-%d"),
        "investigadores": df["investigador"].value_counts().to_dict(),
        "anios": df["anio"].value_counts().sort_index().to_dict(),
        "distancia_media": float(df["distancia_mm"].mean()),
        "tiempo_medio": float(df["tiempo_s"].mean()),
        "tasa_media": float(df["tasa_mm_min"].mean()),
        "temperatura_media": float(df["temperatura_c"].mean()),
        "humedad_media": float(df["humedad_relativa_pct"].mean()),
        "coherencia_formula": int(df["coherencia_formula"].sum()),
        "outliers_iqr": int(modeled_df["outlier_iqr_tiempo"].sum()),
        "outliers_isolation": int(modeled_df["outlier_isolation"].sum()),
        "mejor_modelo": str(best_row["modelo"]),
        "mejor_rmse": float(best_row["rmse"]),
        "mejor_mae": float(best_row["mae"]),
        "mejor_r2": float(best_row["r2"]),
    }


def _table_from_dataframe(df: pd.DataFrame) -> list[list[str]]:
    rows = [list(df.columns)]
    for _, row in df.iterrows():
        rows.append(
            [
                _format_number(value, 4) if isinstance(value, float) else str(value)
                for value in row.tolist()
            ]
        )
    return rows


def generate_report_figures(df: pd.DataFrame, importance_df: pd.DataFrame, best_model_name: str) -> dict[str, Path]:
    REPORT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    figures: dict[str, Path] = {}

    summary = (
        df.groupby(["fecha_periodo", "investigador"], as_index=False)["tasa_mm_min"].mean()
        .sort_values("fecha_periodo")
    )
    plt.figure(figsize=(10, 5))
    for investigador, chunk in summary.groupby("investigador"):
        plt.plot(chunk["fecha_periodo"], chunk["tasa_mm_min"], marker="o", label=investigador)
    plt.title("Evolución temporal de la tasa de combustión")
    plt.xlabel("Periodo")
    plt.ylabel("Tasa de combustión (mm/min)")
    plt.legend()
    plt.tight_layout()
    path = REPORT_ASSETS_DIR / "serie_tasa_combustion.png"
    plt.savefig(path, dpi=200)
    plt.close()
    figures["serie_tasa_combustion"] = path

    plt.figure(figsize=(8, 5))
    investigators = list(df["investigador"].unique())
    values = [df.loc[df["investigador"] == name, "tiempo_s"] for name in investigators]
    plt.boxplot(values, tick_labels=investigators)
    plt.title("Distribución del tiempo corregido por investigador")
    plt.ylabel("Tiempo corregido (s)")
    plt.xticks(rotation=10)
    plt.tight_layout()
    path = REPORT_ASSETS_DIR / "boxplot_tiempo.png"
    plt.savefig(path, dpi=200)
    plt.close()
    figures["boxplot_tiempo"] = path

    plt.figure(figsize=(8, 5))
    plt.hist(df["tasa_mm_min"], bins=20, color="#4472C4", edgecolor="black")
    plt.title("Distribución general de la tasa de combustión")
    plt.xlabel("Tasa de combustión (mm/min)")
    plt.ylabel("Frecuencia")
    plt.tight_layout()
    path = REPORT_ASSETS_DIR / "histograma_tasa.png"
    plt.savefig(path, dpi=200)
    plt.close()
    figures["histograma_tasa"] = path

    filtered = (
        importance_df[importance_df["modelo"] == best_model_name]
        .head(10)
        .sort_values("importance", ascending=True)
    )
    plt.figure(figsize=(9, 5))
    plt.barh(filtered["feature"], filtered["importance"], color="#70AD47")
    plt.title(f"Importancia de variables - {best_model_name}")
    plt.xlabel("Importancia")
    plt.tight_layout()
    path = REPORT_ASSETS_DIR / "importancia_variables.png"
    plt.savefig(path, dpi=200)
    plt.close()
    figures["importancia_variables"] = path

    return figures


def collect_report_artifacts() -> ReportArtifacts:
    df = _ensure_data()
    modeled_df = detect_outliers_iqr(df)
    X, y, metadata = build_features(modeled_df)
    model_results = train_regression_models(X, y, metadata)
    summary = _build_summary(df, modeled_df, model_results["metrics"])
    figures = generate_report_figures(df, model_results["feature_importances"], model_results["best_model_name"])
    return ReportArtifacts(
        dataset=df,
        modeled_dataset=modeled_df,
        metrics=model_results["metrics"],
        feature_importances=model_results["feature_importances"],
        summary=summary,
        figures=figures,
    )


def _add_table_to_doc(document: Document, dataframe: pd.DataFrame) -> None:
    table = document.add_table(rows=1, cols=len(dataframe.columns))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    header_cells = table.rows[0].cells
    for idx, col_name in enumerate(dataframe.columns):
        header_cells[idx].text = str(col_name)
    for _, row in dataframe.iterrows():
        cells = table.add_row().cells
        for idx, value in enumerate(row.tolist()):
            cells[idx].text = _format_number(value, 4) if isinstance(value, float) else str(value)


def export_report_docx(artifacts: ReportArtifacts, output_path: str | Path) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    normal_style = document.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(11)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Informe técnico detallado de ensayos de flamabilidad")
    run.bold = True
    run.font.size = Pt(18)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run(
        "Proyecto: Evaluación del desempeño en flamabilidad de materiales ignífugos"
    ).italic = True

    document.add_paragraph(
        "Este informe resume la tabulación, validación, análisis exploratorio, modelización "
        "y hallazgos principales obtenidos a partir del histórico de ensayos de material de referencia."
    )

    document.add_heading("1. Alcance y fuente de datos", level=1)
    document.add_paragraph(
        "La base se construyó a partir del archivo DOCX histórico entregado dentro del proyecto. "
        "El pipeline reconstruye automáticamente cada ensayo a partir de bloques por periodo e investigador."
    )

    summary = artifacts.summary
    bullets = [
        f"Ensayos procesados: {summary['n_ensayos']}",
        f"Variables disponibles en dataset final: {summary['n_variables']}",
        f"Periodos cubiertos: {summary['n_periodos']}",
        f"Rango temporal: {summary['fecha_min']} a {summary['fecha_max']}",
        f"Validaciones de fórmula correctas: {summary['coherencia_formula']} de {summary['n_ensayos']}",
    ]
    for item in bullets:
        document.add_paragraph(item, style="List Bullet")

    document.add_heading("2. Resumen estadístico general", level=1)
    general_stats = pd.DataFrame(
        [
            ["Distancia media (mm)", summary["distancia_media"]],
            ["Tiempo medio (s)", summary["tiempo_medio"]],
            ["Tasa media (mm/min)", summary["tasa_media"]],
            ["Temperatura media (°C)", summary["temperatura_media"]],
            ["Humedad relativa media (%)", summary["humedad_media"]],
            ["Outliers por IQR", summary["outliers_iqr"]],
            ["Outliers por Isolation Forest", summary["outliers_isolation"]],
        ],
        columns=["Indicador", "Valor"],
    )
    _add_table_to_doc(document, general_stats)

    document.add_heading("3. Distribución por investigador y por año", level=1)
    by_investigator = (
        artifacts.dataset.groupby("investigador")[["distancia_mm", "tiempo_s", "tasa_mm_min", "temperatura_c", "humedad_relativa_pct"]]
        .agg(["count", "mean", "std", "min", "max"])
        .round(3)
        .reset_index()
    )
    by_investigator.columns = ["_".join([part for part in col if part]).strip("_") for col in by_investigator.columns.to_flat_index()]
    _add_table_to_doc(document, by_investigator)

    document.add_paragraph()
    by_year = (
        artifacts.dataset.groupby("anio")[["tiempo_s", "tasa_mm_min", "temperatura_c", "humedad_relativa_pct"]]
        .agg(["count", "mean", "std"])
        .round(3)
        .reset_index()
    )
    by_year.columns = ["_".join([part for part in col if part]).strip("_") for col in by_year.columns.to_flat_index()]
    _add_table_to_doc(document, by_year)

    document.add_heading("4. Visualizaciones principales", level=1)
    for caption, key in [
        ("Figura 1. Evolución temporal de la tasa de combustión.", "serie_tasa_combustion"),
        ("Figura 2. Distribución del tiempo corregido por investigador.", "boxplot_tiempo"),
        ("Figura 3. Distribución global de la tasa de combustión.", "histograma_tasa"),
        ("Figura 4. Importancia de variables del mejor modelo.", "importancia_variables"),
    ]:
        document.add_paragraph(caption)
        document.add_picture(str(artifacts.figures[key]), width=Inches(6.3))

    document.add_heading("5. Resultados de modelado", level=1)
    document.add_paragraph(
        "Se modeló el tiempo corregido del ensayo evitando fuga de información respecto a la tasa de combustión, "
        "debido a que esta última se deriva directamente de distancia y tiempo."
    )
    _add_table_to_doc(document, artifacts.metrics.round(4))

    document.add_paragraph(
        f"El mejor desempeño se obtuvo con {summary['mejor_modelo']}, con RMSE = "
        f"{_format_number(summary['mejor_rmse'], 4)}, MAE = {_format_number(summary['mejor_mae'], 4)} "
        f"y R² = {_format_number(summary['mejor_r2'], 4)}."
    )

    top_importance = (
        artifacts.feature_importances.query("modelo == @summary['mejor_modelo']")
        .head(10)
        .reset_index(drop=True)
        .round(4)
    )
    _add_table_to_doc(document, top_importance)

    document.add_heading("6. Interpretación técnica", level=1)
    for text in [
        "La variable con mayor peso explicativo es la distancia corregida, lo que confirma que la geometría del ensayo domina la predicción del tiempo corregido.",
        "Las variables ambientales y temporales aportan ajustes de segundo orden y ayudan a explicar variaciones pequeñas en la respuesta del ensayo.",
        "La tasa promedio desciende en 2023 respecto de 2021 y 2022, acompañada de un aumento del tiempo medio, lo que sugiere una combustión comparativamente más lenta en registros recientes.",
        "Las diferencias entre investigadores son bajas en la tasa media, lo que sugiere consistencia operativa general entre ambos conjuntos de ensayos.",
    ]:
        document.add_paragraph(text, style="List Bullet")

    document.add_heading("7. Conclusiones y recomendaciones", level=1)
    for text in [
        "El histórico fue convertido exitosamente en una base de datos reproducible y consistente para análisis técnico y futuras ampliaciones.",
        "La validación de fórmula confirma integridad tabular adecuada bajo una tolerancia pequeña asociada a redondeos del histórico.",
        "El modelo predictivo puede usarse como herramienta de apoyo para estimar tiempo corregido y derivar tasas estimadas en escenarios comparables.",
        "Se recomienda incorporar futuras variables de tipo de material, condición de envejecimiento y régimen de uso para enriquecer la interpretación causal.",
    ]:
        document.add_paragraph(text, style="List Bullet")

    document.add_section(WD_SECTION.NEW_PAGE)
    annex_title = document.add_paragraph()
    annex_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    annex_title.add_run("Anexo: resumen descriptivo completo").bold = True
    describe_df = (
        artifacts.dataset[["distancia_mm", "tiempo_s", "tasa_mm_min", "temperatura_c", "humedad_relativa_pct", "error_tasa"]]
        .describe()
        .round(4)
        .reset_index()
    )
    _add_table_to_doc(document, describe_df)

    document.save(output)
    return output


def export_report_pdf(artifacts: ReportArtifacts, output_path: str | Path) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=9, leading=12))
    doc = SimpleDocTemplate(str(output), pagesize=A4, rightMargin=1.6 * cm, leftMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm)
    elements = []

    def add_paragraph(text: str, style_name: str = "BodyText") -> None:
        elements.append(Paragraph(text, styles[style_name]))
        elements.append(Spacer(1, 0.25 * cm))

    def add_table(df: pd.DataFrame) -> None:
        table = Table(_table_from_dataframe(df), repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E2F3")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 0.35 * cm))

    elements.append(Paragraph("Informe técnico detallado de ensayos de flamabilidad", styles["Title"]))
    add_paragraph(
        "Proyecto: Evaluación del desempeño en flamabilidad de materiales ignífugos bajo condiciones de envejecimiento acelerado."
    )

    summary = artifacts.summary
    add_paragraph("<b>1. Alcance y fuente de datos</b>", "Heading1")
    add_paragraph(
        "La base de datos fue generada automáticamente desde el histórico en formato DOCX, identificando bloques por periodo e investigador y transformándolos en registros tabulares."
    )
    add_table(
        pd.DataFrame(
            [
                ["Ensayos procesados", summary["n_ensayos"]],
                ["Variables finales", summary["n_variables"]],
                ["Periodos cubiertos", summary["n_periodos"]],
                ["Fecha inicial", summary["fecha_min"]],
                ["Fecha final", summary["fecha_max"]],
                ["Validaciones correctas", f"{summary['coherencia_formula']} de {summary['n_ensayos']}"],
            ],
            columns=["Indicador", "Valor"],
        )
    )

    add_paragraph("<b>2. Resumen estadístico general</b>", "Heading1")
    add_table(
        pd.DataFrame(
            [
                ["Distancia media (mm)", _format_number(summary["distancia_media"])],
                ["Tiempo medio (s)", _format_number(summary["tiempo_medio"])],
                ["Tasa media (mm/min)", _format_number(summary["tasa_media"])],
                ["Temperatura media (°C)", _format_number(summary["temperatura_media"])],
                ["Humedad relativa media (%)", _format_number(summary["humedad_media"])],
                ["Outliers IQR", summary["outliers_iqr"]],
                ["Outliers Isolation Forest", summary["outliers_isolation"]],
            ],
            columns=["Indicador", "Valor"],
        )
    )

    for key in ["serie_tasa_combustion", "boxplot_tiempo"]:
        elements.append(PdfImage(str(artifacts.figures[key]), width=17 * cm, height=9 * cm))
        elements.append(Spacer(1, 0.3 * cm))

    elements.append(PageBreak())
    add_paragraph("<b>3. Resultados de modelado</b>", "Heading1")
    add_paragraph(
        "El problema de modelado se formuló para estimar el tiempo corregido del ensayo y derivar una tasa estimada a partir de variables geométricas, ambientales, temporales y del investigador."
    )
    add_table(artifacts.metrics.round(4))
    add_paragraph(
        f"El mejor modelo fue <b>{summary['mejor_modelo']}</b>, con RMSE = {_format_number(summary['mejor_rmse'], 4)}, "
        f"MAE = {_format_number(summary['mejor_mae'], 4)} y R² = {_format_number(summary['mejor_r2'], 4)}."
    )
    add_table(
        artifacts.feature_importances.query("modelo == @summary['mejor_modelo']").head(10).round(4)
    )

    for key in ["histograma_tasa", "importancia_variables"]:
        elements.append(PdfImage(str(artifacts.figures[key]), width=17 * cm, height=9 * cm))
        elements.append(Spacer(1, 0.3 * cm))

    add_paragraph("<b>4. Conclusiones</b>", "Heading1")
    for bullet in [
        "La tabulación automática del histórico permite reproducibilidad y trazabilidad del análisis.",
        "La validación de fórmula confirma consistencia del dataset bajo tolerancia pequeña de redondeo.",
        "La distancia corregida es el principal factor explicativo del tiempo corregido en el modelo.",
        "Se recomienda ampliar el sistema con variables de material, envejecimiento y severidad de uso para futuras iteraciones.",
    ]:
        add_paragraph(f"• {bullet}", "Small")

    doc.build(elements)
    return output


def generate_reports(output_dir: str | Path = REPORTS_DIR) -> dict[str, Path]:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    artifacts = collect_report_artifacts()
    docx_path = export_report_docx(
        artifacts,
        destination / "Informe tecnico detallado de ensayos de flamabilidad.docx",
    )
    pdf_path = export_report_pdf(
        artifacts,
        destination / "Informe tecnico detallado de ensayos de flamabilidad.pdf",
    )
    return {"docx": docx_path, "pdf": pdf_path}
