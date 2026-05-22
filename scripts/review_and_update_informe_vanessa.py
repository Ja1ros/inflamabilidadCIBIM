from __future__ import annotations

from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

PROJECT_ROOT = Path(r"D:\Proyectos\Mecanica datos Entropia")
SOURCE_REPORT = Path(r"D:\Congreso 2026 - Scopus\Proyecto inflamabilidad Robson\Informe_Vanessa.docx")
OUTPUT_REPORT = Path(r"D:\Congreso 2026 - Scopus\Proyecto inflamabilidad Robson\Informe_Vanessa_revisado_con_capturas.docx")
ASSETS = PROJECT_ROOT / "reports" / "assets"


def load_data() -> pd.DataFrame:
    df = pd.read_csv(
        PROJECT_ROOT / "data" / "processed" / "historico_ensayos_material_referencia.csv",
        parse_dates=["fecha_periodo"],
    )
    return df


def load_model_results() -> tuple[pd.DataFrame, pd.DataFrame]:
    import sys

    sys.path.insert(0, str(PROJECT_ROOT / "src"))
    from mecanica_datos_entropia.modeling import build_features, detect_outliers_iqr, train_regression_models

    df = load_data()
    modeled = detect_outliers_iqr(df)
    X, y, metadata = build_features(modeled)
    results = train_regression_models(X, y, metadata)
    return modeled, results["metrics"], results["feature_importances"]


def add_heading(document: Document, text: str, level: int = 1) -> None:
    document.add_heading(text, level=level)


def add_paragraph(document: Document, text: str, bold: bool = False, italic: bool = False) -> None:
    p = document.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic


def add_bullets(document: Document, items: list[str]) -> None:
    for item in items:
        document.add_paragraph(item, style="List Bullet")


def add_table(document: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for idx, header in enumerate(headers):
        table.rows[0].cells[idx].text = header
    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].text = str(value)


def fmt(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def build_document() -> Document:
    df = load_data()
    modeled_df, metrics, importance = load_model_results()

    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    style = document.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("Informe técnico revisado y conciliado con los datos del proyecto")
    run.bold = True
    run.font.size = Pt(16)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("Revisión de concordancia de ").italic = True
    subtitle.add_run("Informe_Vanessa.docx").italic = True
    subtitle.add_run(" frente a los resultados reales obtenidos en el proyecto.").italic = True

    add_paragraph(
        document,
        "Este documento se elaboró para verificar si el contenido del informe previo concuerda con el dataset realmente procesado y con los resultados actuales del proyecto implementado en Python. "
        "Además, amplía la explicación técnica, documenta las limitaciones de evidencia y agrega capturas reales del sistema ejecutado.",
    )

    add_heading(document, "1. Resultado de la revisión de concordancia", level=1)
    add_paragraph(
        document,
        "La revisión mostró que el informe original mezcla afirmaciones que sí coinciden con el dataset histórico con otras que no están sustentadas por el proyecto actualmente ejecutado. "
        "Por ello, el informe debe distinguir con claridad entre hallazgos efectivamente demostrados con los datos disponibles y afirmaciones que requerirían una base experimental adicional.",
    )

    concordance_rows = [
        ["195 ensayos históricos", "Sí concuerda", "El dataset procesado contiene exactamente 195 registros."],
        ["Periodo mayo 2021 a septiembre 2023", "Sí concuerda", "El rango temporal real del archivo procesado va de 2021-05-01 a 2023-09-01."],
        ["Tres técnicos", "No concuerda", "El dataset real solo contiene dos investigadores/técnicos: Gonzalo Naranjo y Christian Perez Gavilanez."],
        ["Análisis por secciones de 25 mm", "No sustentado", "El dataset disponible no contiene datos por segmento ni velocidades instantáneas por tramo; solo incluye valores corregidos globales por ensayo."],
        ["Punto de cambio a 70 mm con PELT", "No sustentado", "Ese resultado no puede verificarse con el archivo actual porque faltan los datos seccionales de propagación."],
        ["Efecto del técnico no significativo (p > 0,05)", "No sustentado", "El proyecto actual no ejecuta pruebas inferenciales de significancia ni ANOVA/GLM para reportar p-valores."],
        ["Comparación interlaboratorio con 15 muestras", "No sustentado", "No existe en el proyecto actual un dataset adicional con las 15 muestras a ciego."],
        ["Red neuronal con R² ≈ 0,99", "No concuerda con el proyecto actual", "El proyecto implementado actualmente solo compara regresión lineal y Random Forest, no redes neuronales."],
        ["Humedad como variable más influyente", "No concuerda con el modelo actual", "En el modelo ejecutado, la distancia corregida domina ampliamente la predicción del tiempo corregido."],
    ]
    add_table(document, ["Afirmación del informe", "Estado", "Comentario técnico"], concordance_rows)

    add_heading(document, "2. Datos reales obtenidos en el proyecto", level=1)
    add_paragraph(
        document,
        "El dataset procesado en el proyecto contiene 195 ensayos y 22 columnas derivadas, incluyendo variables originales y variables de validación. "
        "Las variables base disponibles son: distancia corregida, tiempo corregido, tasa de combustión corregida, temperatura de acondicionamiento, humedad relativa, investigador y fecha del periodo.",
    )

    add_bullets(
        document,
        [
            f"Ensayos procesados: {len(df)}.",
            f"Periodos únicos: {df['periodo_texto'].nunique()}.",
            f"Rango temporal: {df['fecha_periodo'].min().date()} a {df['fecha_periodo'].max().date()}.",
            f"Investigadores presentes: {', '.join(df['investigador'].value_counts().index.tolist())}.",
            f"Validación de fórmula CR = 60·d/t: {int(df['coherencia_formula'].sum())} de {len(df)} registros dentro de tolerancia.",
        ],
    )

    stats_rows = [
        ["Distancia corregida (mm)", fmt(df["distancia_mm"].mean()), fmt(df["distancia_mm"].std()), fmt(df["distancia_mm"].min()), fmt(df["distancia_mm"].max())],
        ["Tiempo corregido (s)", fmt(df["tiempo_s"].mean()), fmt(df["tiempo_s"].std()), fmt(df["tiempo_s"].min()), fmt(df["tiempo_s"].max())],
        ["Tasa de combustión (mm/min)", fmt(df["tasa_mm_min"].mean()), fmt(df["tasa_mm_min"].std()), fmt(df["tasa_mm_min"].min()), fmt(df["tasa_mm_min"].max())],
        ["Temperatura (°C)", fmt(df["temperatura_c"].mean()), fmt(df["temperatura_c"].std()), fmt(df["temperatura_c"].min()), fmt(df["temperatura_c"].max())],
        ["Humedad relativa (%)", fmt(df["humedad_relativa_pct"].mean()), fmt(df["humedad_relativa_pct"].std()), fmt(df["humedad_relativa_pct"].min()), fmt(df["humedad_relativa_pct"].max())],
    ]
    add_table(document, ["Variable", "Media", "Desv. estándar", "Mínimo", "Máximo"], stats_rows)

    add_heading(document, "3. Resultados reales del modelado ejecutado", level=1)
    add_paragraph(
        document,
        "El proyecto actual no predice directamente la velocidad de combustión por secciones ni utiliza una red neuronal. "
        "Lo que sí hace es modelar el tiempo corregido del ensayo a partir de variables geométricas, ambientales, temporales y del investigador, evitando fuga de información respecto a la tasa.",
    )

    add_table(
        document,
        ["Modelo", "MAE", "RMSE", "R²", "CV MAE", "CV RMSE", "CV R²"],
        [
            [
                row["modelo"],
                fmt(row["mae"], 4),
                fmt(row["rmse"], 4),
                fmt(row["r2"], 4),
                fmt(row["cv_mae"], 4),
                fmt(row["cv_rmse"], 4),
                fmt(row["cv_r2"], 4),
            ]
            for _, row in metrics.iterrows()
        ],
    )

    best_model = metrics.iloc[0]["modelo"]
    best_importance = importance.query("modelo == @best_model").head(8)
    add_paragraph(
        document,
        f"El mejor modelo del proyecto fue {best_model}, con RMSE = {fmt(metrics.iloc[0]['rmse'], 4)} y R² = {fmt(metrics.iloc[0]['r2'], 4)}. "
        "Esto representa un ajuste muy alto para la predicción del tiempo corregido, pero no debe confundirse con una validación directa del modelo de red neuronal descrito en el informe original.",
    )

    add_table(
        document,
        ["Variable del modelo", "Importancia / peso relativo"],
        [[row["feature"], fmt(row["importance"], 4)] for _, row in best_importance.iterrows()],
    )

    add_paragraph(
        document,
        "El resultado más importante de esta tabla es que la distancia corregida domina ampliamente el modelo actual. "
        "La humedad relativa sí aporta información, pero su contribución es marginal dentro de este esquema específico. "
        "Por tanto, la afirmación de que la humedad es la variable más influyente no se sostiene con el pipeline actual y solo debería mantenerse si existe un segundo análisis independiente sobre velocidad por secciones o sobre una red neuronal distinta a la aquí implementada.",
    )

    add_heading(document, "4. Qué debe corregirse en el informe técnico", level=1)
    add_bullets(
        document,
        [
            "Cambiar “tres técnicos” por “dos investigadores/técnicos”, salvo que exista otra base de datos no incorporada al proyecto.",
            "No reportar análisis por secciones de 25 mm ni el punto de cambio PELT como hallazgos confirmados si esos datos segmentados no están adjuntos.",
            "No presentar p-valores ni afirmar “no significativo” para el técnico sin una prueba estadística explícita y documentada.",
            "No reportar la red neuronal con R² ≈ 0,99 como resultado del proyecto actual, porque esa arquitectura no está implementada en el repositorio revisado.",
            "No afirmar comparación interlaboratorio de 15 muestras si esos datos no están disponibles dentro del proyecto o anexados como evidencia.",
            "Diferenciar entre resultados demostrados con el dataset actual y propuesta metodológica futura o resultados de otro laboratorio/documento.",
        ],
    )

    add_heading(document, "5. Redacción técnica recomendada para mejorar el informe", level=1)
    add_paragraph(
        document,
        "Una forma más sólida de presentar el trabajo es declarar explícitamente el alcance de la evidencia disponible. "
        "Con los datos actuales sí puede afirmarse que el laboratorio dispone de un histórico consistente, que la fórmula de la tasa corregida fue validada, "
        "que la variación entre investigadores es pequeña en términos descriptivos y que un modelo de aprendizaje no lineal (Random Forest) "
        "predice el tiempo corregido con alta precisión. También puede describirse que existe una disminución de la tasa promedio en 2023 respecto de 2021-2022, "
        "acompañada por un aumento del tiempo medio, lo que sugiere una combustión más lenta en los registros más recientes.",
    )
    add_paragraph(
        document,
        "Si se desea sostener el discurso del comportamiento bimodal por secciones, la red neuronal y la comparación interlaboratorio, el informe técnico debe incluir como anexos la base segmentada por tramos de 25 mm, "
        "el código de entrenamiento de la red neuronal, las métricas completas de validación temporal y el dataset de las 15 muestras a ciego. "
        "Sin ese respaldo, lo metodológicamente correcto es presentar esas partes como una línea de desarrollo propuesta o como resultados provenientes de otro estudio complementario.",
    )

    add_heading(document, "6. Capturas del proyecto ejecutado", level=1)
    add_paragraph(
        document,
        "A continuación se incluyen capturas reales obtenidas tras ejecutar el proyecto, el dashboard Streamlit y la interfaz gráfica de escritorio. "
        "Estas evidencias sirven para documentar la trazabilidad del análisis y apoyar la presentación del informe.",
    )

    images_with_captions = [
        ("captura_dashboard.png", "Figura 1. Captura del dashboard principal en Streamlit."),
        ("captura_gui_escritorio.png", "Figura 2. Captura del visor de escritorio del proyecto."),
        ("serie_tasa_combustion.png", "Figura 3. Evolución temporal de la tasa de combustión."),
        ("importancia_variables.png", "Figura 4. Importancia relativa de variables del mejor modelo actual."),
    ]
    for image_name, caption in images_with_captions:
        image_path = ASSETS / image_name
        if image_path.exists():
            p = document.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(image_path), width=Inches(6.2))
            cap = document.add_paragraph(caption)
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER

    add_heading(document, "7. Conclusión revisada", level=1)
    add_paragraph(
        document,
        "El informe original sí coincide con el dataset en aspectos esenciales como el número de ensayos, el rango temporal general y la estabilidad ambiental del laboratorio. "
        "Sin embargo, no concuerda plenamente con el proyecto realmente ejecutado en varios puntos clave: número de técnicos, existencia de análisis por secciones, uso de PELT, red neuronal, significancia del técnico e intercomparación con 15 muestras. "
        "La versión técnica más defendible es aquella que separa claramente los hallazgos ya demostrados por el pipeline actual de las hipótesis o resultados que requieren evidencia adicional. "
        "Con esa corrección, el informe gana rigor, trazabilidad y credibilidad para presentaciones técnicas o académicas.",
    )

    document.add_section(WD_SECTION.NEW_PAGE)
    add_heading(document, "Anexo A. Referencia del archivo revisado", level=1)
    add_paragraph(document, f"Archivo original revisado: {SOURCE_REPORT}")
    add_paragraph(document, f"Archivo revisado generado: {OUTPUT_REPORT}")

    return document


def main() -> None:
    document = build_document()
    OUTPUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT_REPORT)
    print(OUTPUT_REPORT)


if __name__ == "__main__":
    main()
