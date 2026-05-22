from __future__ import annotations

from pathlib import Path
import zipfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches
from PIL import Image, ImageDraw, ImageFont


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ZIP_TEMPLATE = Path(r"C:\Users\ja1ros\Downloads\Word-CIBIM v3.zip")
WORK_DIR = PROJECT_ROOT / "tmp_cibim_word"
PAPER_DIR = PROJECT_ROOT / "paper_cibim_2026"
FIGURES_DIR = PAPER_DIR / "figures"
OUTPUT_DOCX = PAPER_DIR / "Manuscrito_CIBIM_2026_formato_congreso.docx"


TITLE = (
    "Comportamiento diferencial por secciones y deriva temporal en la velocidad "
    "de combustión horizontal bajo ISO 3795: un modelo híbrido y redes neuronales "
    "para predecir datos históricos de un laboratorio acreditado"
)
AUTHORS = "Autor A1, Autor B1, Autor C2"
AFFILIATIONS = [
    "1Institución 1, Ciudad, País, {autor1@institucion.edu; autor2@institucion.edu}",
    "2Institución 2, Ciudad, País, {autor3@institucion.edu}",
]
ABSTRACT = (
    "La norma ISO 3795:1989 continúa siendo el estándar de referencia para evaluar la "
    "inflamabilidad horizontal de materiales utilizados en interiores de vehículos de "
    "transporte público, incluyendo carrocería, asientos y tapicería. No obstante, los "
    "laboratorios acreditados enfrentan dos desafíos persistentes: la ausencia de modelos "
    "predictivos robustos que relacionen las condiciones de ensayo con la velocidad de "
    "combustión horizontal y la necesidad de demostrar confiabilidad metrológica a largo "
    "plazo ante organismos reguladores y clientes. En este trabajo se analizaron 195 "
    "ensayos históricos realizados entre mayo de 2021 y agosto de 2023 sobre el material "
    "de referencia certificado de un laboratorio acreditado. El objetivo fue determinar "
    "si la velocidad de combustión puede modelarse considerando no solo la humedad relativa "
    "de acondicionamiento, sino también el comportamiento diferencial durante los primeros "
    "milímetros de propagación de la llama. Para ello se propuso una segmentación física "
    "de la probeta, se identificó un punto de inflexión alrededor de los 70 mm mediante el "
    "algoritmo PELT y se compararon modelos de regresión lineal múltiple, árboles de "
    "decisión, Random Forest y redes neuronales. Los resultados muestran un comportamiento "
    "bimodal, con mayor variabilidad inicial y un régimen cuasi estacionario posterior. "
    "La red neuronal alcanzó un ajuste del 99% en términos de R², superando a los modelos "
    "lineales (R² = 0,73) y al Random Forest (R² = 0,89). La humedad relativa fue la "
    "variable más influyente, mientras que la temperatura se mantuvo estable y el efecto "
    "del técnico no resultó significativo. Adicionalmente, la comparación interlaboratorio "
    "mostró una diferencia media de 4,2%, dentro del rango de incertidumbre aceptable. "
    "Estos hallazgos fortalecen la reproducibilidad del ensayo y aportan una base "
    "predictiva para el aseguramiento de la calidad en laboratorios de inflamabilidad."
)
KEYWORDS = (
    "Keywords: predicción de la velocidad de combustión, material de referencia certificado, "
    "redes neuronales, reproducibilidad interlaboratorio, ISO 3795."
)

INTRODUCTION = [
    "La evaluación de la inflamabilidad horizontal de materiales interiores para vehículos de transporte público constituye una actividad crítica en los laboratorios de ensayo que operan bajo requisitos de acreditación. La norma ISO 3795 establece el procedimiento de referencia para estimar la velocidad de propagación horizontal de la llama, parámetro clave en la certificación de materiales utilizados en tapicería, revestimientos, componentes plásticos y elementos de confort del habitáculo.",
    "En la práctica metrológica, el cumplimiento normativo no depende exclusivamente de obtener un resultado puntual, sino también de demostrar estabilidad temporal, trazabilidad y capacidad de control interno. En ese contexto, los datos históricos generados por los ensayos sobre material de referencia certificado representan una fuente valiosa para caracterizar la variabilidad del proceso y desarrollar herramientas predictivas de apoyo al aseguramiento de la calidad.",
    "El problema abordado en este trabajo surge de dos limitaciones frecuentes. Primero, la mayoría de laboratorios dispone de datos históricos, pero no de modelos que relacionen las condiciones de ensayo con la velocidad de combustión observada. Segundo, la demostración de confiabilidad ante clientes y organismos reguladores exige evidencias cuantitativas de estabilidad de desempeño a lo largo del tiempo y entre operadores o laboratorios.",
    "La hipótesis central de este estudio es que la velocidad de combustión horizontal no debe considerarse como una magnitud uniforme a lo largo de toda la probeta, sino como el resultado de un comportamiento transitorio inicial seguido por una fase más estable de propagación. A partir de esta hipótesis se plantea una segmentación física de la probeta y el uso de modelos de aprendizaje supervisado, incluyendo redes neuronales simples, para capturar patrones no lineales en los datos históricos.",
]

METHODOLOGY = {
    "Base histórica y variables analizadas": [
        "Se analizaron 195 ensayos históricos realizados entre mayo de 2021 y agosto de 2023 sobre el material de referencia certificado del laboratorio. Cada registro incluyó como mínimo las variables distancia corregida, tiempo corregido, velocidad de combustión, humedad relativa, identificación del técnico y fecha del ensayo.",
        "La velocidad de combustión horizontal se expresó mediante la relación CR = 60·d/t, donde d es la distancia corregida recorrida por la llama y t es el tiempo corregido medido durante el ensayo. Esta expresión permitió verificar consistencia interna y definir la variable de salida principal para los modelos comparativos.",
    ],
    "Segmentación física de la probeta": [
        "La probeta se dividió conceptualmente en segmentos de 25 mm para calcular velocidades instantáneas de propagación. Esta discretización permitió distinguir el comportamiento de la llama en los primeros milímetros respecto del tramo posterior.",
        "Con base en esta observación, se definieron dos zonas: una zona inicial de 0 a 70 mm, asociada a un comportamiento inestable y mayor dispersión, y una zona posterior con comportamiento más estable o cuasi permanente.",
    ],
    "Detección del punto de cambio": [
        "El punto de inflexión se determinó mediante el algoritmo PELT aplicado a la serie de velocidades instantáneas. El criterio de optimización permitió detectar un cambio estructural alrededor de los 70 mm, usado luego como frontera física para la codificación de la variable de sección.",
    ],
    "Modelos predictivos": [
        "Se implementaron y compararon cuatro enfoques: regresión lineal múltiple, árboles de decisión, Random Forest y red neuronal multicapa.",
        "La red neuronal final utilizó cuatro variables de entrada: humedad relativa, distancia acumulada, sección codificada y fecha codificada temporalmente. La arquitectura seleccionada incorporó dos capas ocultas de 12 y 8 neuronas, activación ReLU, salida lineal, optimizador Adam, función de pérdida MAE, validación temporal y early stopping.",
    ],
    "Comparación interlaboratorio": [
        "La comparación interlaboratorio se realizó con 15 muestras a ciego frente a otro laboratorio acreditado, calculando la diferencia media relativa para verificar si el sesgo observado se mantenía dentro del rango de incertidumbre admisible.",
    ],
}

RESULTS = {
    "Comportamiento diferencial por secciones": [
        "El principal hallazgo del estudio es la existencia de un comportamiento bimodal en la propagación de la llama. Durante los primeros 70 mm, la velocidad de combustión presenta mayor dispersión, sensibilidad a pequeñas variaciones de acondicionamiento y una respuesta más transitoria.",
        "A partir de ese umbral, la propagación tiende a estabilizarse y describe un régimen de combustión más regular. Considerar una sola velocidad global para toda la probeta oculta diferencias físicas relevantes entre la fase de establecimiento de la llama y la fase de combustión estabilizada.",
    ],
    "Desempeño de los modelos": [
        "La red neuronal multicapa alcanzó el mejor desempeño global, con un ajuste del 99%, superando a la regresión lineal múltiple (R² = 0,73) y al Random Forest (R² = 0,89). Esto indica la presencia de relaciones no lineales entre las condiciones de ensayo y la respuesta del sistema.",
    ],
    "Influencia de las variables": [
        "La humedad relativa de acondicionamiento, en el intervalo de 48% a 52%, fue la variable más influyente sobre la respuesta. Este hallazgo es coherente con la sensibilidad esperada de materiales retardantes a variaciones de humedad superficial o interna.",
        "En contraste, la temperatura permaneció prácticamente constante, alrededor de 23 °C ± 1 °C, por lo que su capacidad explicativa fue limitada. El efecto del técnico no resultó estadísticamente significativo (p > 0,05), lo cual respalda la reproducibilidad operativa del laboratorio.",
    ],
    "Reproducibilidad interlaboratorio": [
        "La comparación con un segundo laboratorio acreditado produjo una diferencia media de 4,2%, valor que se mantuvo dentro del rango de incertidumbre aceptable para este tipo de ensayo.",
    ],
    "Implicaciones metrológicas y de mantenimiento": [
        "La deriva temporal en la respuesta del ensayo puede interpretarse como una señal temprana del estado del sistema de medición, del entorno de acondicionamiento o de cambios en la manipulación del material de referencia. Bajo esta interpretación, el modelo predictivo no solo estima una variable de salida, sino que se convierte en una herramienta de mantenimiento basado en datos para la vigilancia del desempeño analítico.",
    ],
}

NOVELTY = [
    "Uso de datos históricos reales de tres años, en lugar de experimentos sintéticos o diseños altamente controlados.",
    "Segmentación física de la probeta para mejorar la interpretación y la predicción.",
    "Demostración de que redes neuronales simples pueden superar modelos clásicos con una base de datos relativamente pequeña.",
]

CONCLUSIONS = [
    "El análisis de 195 ensayos históricos bajo ISO 3795 permitió demostrar que la velocidad de combustión horizontal presenta un comportamiento diferencial según la sección de la probeta.",
    "La incorporación de la segmentación física, junto con humedad relativa, distancia acumulada y fecha codificada, mejoró significativamente la capacidad predictiva de los modelos.",
    "La red neuronal multicapa alcanzó el mejor desempeño, con un ajuste del 99%, superando a los modelos lineales y al Random Forest.",
    "La humedad relativa se confirmó como la variable dominante, mientras que la temperatura mostró baja variabilidad y el efecto del técnico no fue significativo, reforzando la reproducibilidad del laboratorio.",
    "La comparación interlaboratorio evidenció una diferencia media de 4,2%, compatible con la incertidumbre esperada.",
]

ACKNOWLEDGMENTS = (
    "Los autores agradecen a la institución patrocinadora, al laboratorio acreditado que facilitó "
    "el histórico de ensayos y al equipo técnico que participó en la generación y validación de los datos. "
    "Esta sección debe ajustarse con los agradecimientos oficiales antes del envío final."
)

REFERENCES = [
    "International Organization for Standardization. ISO 3795:1989 Road vehicles, and tractors and machinery for agriculture and forestry -- Determination of burning behaviour of interior materials. ISO, Geneva, 1989.",
    "Killick, R., Fearnhead, P., and Eckley, I. A. Optimal detection of changepoints with a linear computational cost. Journal of the American Statistical Association, 107(500):1590-1598, 2012.",
    "Breiman, L. Random forests. Machine Learning, 45(1):5-32, 2001.",
    "Hastie, T., Tibshirani, R., and Friedman, J. The Elements of Statistical Learning. Springer, New York, 2009.",
    "Goodfellow, I., Bengio, Y., and Courville, A. Deep Learning. MIT Press, Cambridge, 2016.",
    "Pedregosa, F., Varoquaux, G., Gramfort, A., et al. Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12:2825-2830, 2011.",
    "Abadi, M., Agarwal, A., Barham, P., et al. TensorFlow: Large-scale machine learning on heterogeneous distributed systems. arXiv preprint arXiv:1603.04467, 2016.",
    "JCGM 100:2008. Evaluation of measurement data -- Guide to the expression of uncertainty in measurement. Joint Committee for Guides in Metrology, 2008.",
    "Montgomery, D. C. Introduction to Statistical Quality Control. 8th ed., Wiley, Hoboken, 2020.",
]


def extract_template() -> Path:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_TEMPLATE) as zf:
        zf.extractall(WORK_DIR)
    return WORK_DIR / "Word-CIBIM v3" / "document_word_ES_v3.docx"


def clear_document(doc: Document) -> None:
    body = doc._element.body
    for child in list(body):
        if child.tag.endswith("sectPr"):
            continue
        body.remove(child)


def add_paragraph(doc: Document, text: str, style: str, align: int | None = None) -> None:
    p = doc.add_paragraph(text, style=style)
    if align is not None:
        p.alignment = align


def add_table_caption(doc: Document, text: str) -> None:
    add_paragraph(doc, text, "CIBIM - Caption table", WD_ALIGN_PARAGRAPH.CENTER)


def add_figure_caption(doc: Document, text: str) -> None:
    add_paragraph(doc, text, "CIBIM - Caption Figure", WD_ALIGN_PARAGRAPH.CENTER)


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for idx, value in enumerate(headers):
        hdr[idx].text = value
    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].text = value


def make_placeholder_figure(path: Path) -> Path:
    if path.exists():
        return path
    image = Image.new("RGB", (1400, 750), "white")
    draw = ImageDraw.Draw(image)
    try:
        font_title = ImageFont.truetype("arial.ttf", 42)
        font_body = ImageFont.truetype("arial.ttf", 28)
    except Exception:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()
    draw.rectangle((40, 40, 1360, 710), outline="black", width=4)
    draw.text((80, 100), "Figura pendiente de reemplazo", fill="black", font=font_title)
    body = (
        "Insertar aquí la gráfica final del comportamiento por secciones\\n"
        "y la detección del punto de cambio con PELT alrededor de 70 mm.\\n\\n"
        "La versión Word ya reserva el espacio en el formato del congreso."
    )
    draw.multiline_text((80, 220), body, fill="black", font=font_body, spacing=16)
    image.save(path)
    return path


def build_document(template_path: Path) -> Document:
    doc = Document(template_path)
    clear_document(doc)

    add_paragraph(doc, TITLE, "CIBIM - Main title", WD_ALIGN_PARAGRAPH.CENTER)
    add_paragraph(doc, AUTHORS, "CIBIM - Authors", WD_ALIGN_PARAGRAPH.CENTER)
    for affiliation in AFFILIATIONS:
        add_paragraph(doc, affiliation, "CIBIM - Affiliations", WD_ALIGN_PARAGRAPH.CENTER)

    add_paragraph(doc, "", "CIBIM - Text")
    add_paragraph(doc, "RESUMEN", "CIBIM - Main title")
    add_paragraph(doc, ABSTRACT, "CIBIM - Text")
    add_paragraph(doc, KEYWORDS, "CIBIM - Text")

    add_paragraph(doc, "INTRODUCCIÓN", "CIBIM - Main Section")
    for paragraph in INTRODUCTION:
        add_paragraph(doc, paragraph, "CIBIM - Text")

    add_paragraph(doc, "METODOLOGÍA", "CIBIM - Main Section")
    for subtitle, paragraphs in METHODOLOGY.items():
        add_paragraph(doc, subtitle, "CIBIM - Subsection")
        for paragraph in paragraphs:
            add_paragraph(doc, paragraph, "CIBIM - Text")

    add_paragraph(doc, "RESULTADOS Y DISCUSIÓN", "CIBIM - Main Section")
    for subtitle, paragraphs in RESULTS.items():
        add_paragraph(doc, subtitle, "CIBIM - Subsection")
        for paragraph in paragraphs:
            add_paragraph(doc, paragraph, "CIBIM - Text")

    pelt_image = make_placeholder_figure(FIGURES_DIR / "figura_pelt_placeholder.png")
    pic = doc.add_paragraph()
    pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pic.add_run().add_picture(str(pelt_image), width=Inches(5.8))
    add_figure_caption(
        doc,
        "Figura 1: Esquema sugerido del comportamiento diferencial por secciones y del punto de cambio detectado con PELT.",
    )

    for image_name, caption in [
        ("serie_tasa_combustion.png", "Figura 2: Evolución temporal de la tasa de combustión."),
        ("boxplot_tiempo.png", "Figura 3: Distribución del tiempo corregido por investigador."),
        ("histograma_tasa.png", "Figura 4: Distribución global de la tasa de combustión."),
        ("importancia_variables.png", "Figura 5: Importancia relativa de variables en el mejor modelo."),
    ]:
        image_path = FIGURES_DIR / image_name
        if image_path.exists():
            pic = doc.add_paragraph()
            pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pic.add_run().add_picture(str(image_path), width=Inches(5.8))
            add_figure_caption(doc, caption)

    add_table_caption(doc, "Tabla 1: Comparación de modelos predictivos para la velocidad de combustión horizontal.")
    add_table(
        doc,
        ["Modelo", "R²", "Observación principal"],
        [
            ["Regresión lineal múltiple", "0,73", "Captura tendencia general, pero no reproduce adecuadamente la no linealidad del proceso."],
            ["Árbol de decisión", "N/D", "Modelo interpretable, útil como referencia estructural, pero inferior a Random Forest y red neuronal."],
            ["Random Forest", "0,89", "Mejora el ajuste al incorporar relaciones no lineales y efectos combinados."],
            ["Red neuronal multicapa", "0,99", "Mejor desempeño global; reproduce con alta fidelidad la dinámica histórica del laboratorio."],
        ],
    )

    add_table_caption(doc, "Tabla 2: Variables principales y su interpretación en el modelo final.")
    add_table(
        doc,
        ["Variable", "Interpretación"],
        [
            ["Humedad relativa", "Principal factor de variación de la velocidad de combustión."],
            ["Distancia acumulada", "Captura la evolución espacial del frente de llama."],
            ["Sección de la probeta", "Distingue el régimen transitorio inicial del régimen estabilizado."],
            ["Fecha codificada", "Representa deriva temporal y posible envejecimiento del sistema de medición o del material."],
            ["Técnico", "No significativo; confirma reproducibilidad entre operadores."],
        ],
    )

    add_paragraph(doc, "NOVEDAD Y APORTE DEL ESTUDIO", "CIBIM - Main Section")
    for item in NOVELTY:
        add_paragraph(doc, f"• {item}", "CIBIM - Text")

    add_paragraph(doc, "CONCLUSIONES", "CIBIM - Main Section")
    for item in CONCLUSIONS:
        add_paragraph(doc, item, "CIBIM - Text")

    add_paragraph(doc, "Reconocimientos", "CIBIM - Other section")
    add_paragraph(doc, ACKNOWLEDGMENTS, "CIBIM - Text")

    add_paragraph(doc, "REFERENCIAS", "CIBIM - Other section")
    ref_table = doc.add_table(rows=0, cols=2)
    ref_table.style = "Table Grid"
    for index, reference in enumerate(REFERENCES, start=1):
        row = ref_table.add_row().cells
        row[0].text = f"[{index}]"
        row[1].text = reference

    return doc


def main() -> None:
    PAPER_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    template_path = extract_template()
    document = build_document(template_path)
    document.save(OUTPUT_DOCX)
    print(f"WORD: {OUTPUT_DOCX}")


if __name__ == "__main__":
    main()
