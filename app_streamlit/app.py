from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mecanica_datos_entropia import PROCESSED_DATA_DIR, run_pipeline
from mecanica_datos_entropia.modeling import build_features, detect_outliers_iqr, train_regression_models
from mecanica_datos_entropia.visualization import (
    kpi_summary,
    make_boxplot,
    make_correlation_heatmap,
    make_environment_scatter,
    make_histogram,
    make_importance_chart,
    make_residuals_plot,
    make_time_series,
)


st.set_page_config(page_title="Ensayos de Flamabilidad", layout="wide")


@st.cache_data
def load_dataset() -> pd.DataFrame:
    csv_path = PROCESSED_DATA_DIR / "historico_ensayos_material_referencia.csv"
    if not csv_path.exists():
        run_pipeline()
    return pd.read_csv(csv_path, parse_dates=["fecha_periodo"])


@st.cache_data
def load_modeled_dataset() -> tuple[pd.DataFrame, dict[str, object]]:
    df = detect_outliers_iqr(load_dataset())
    X, y, metadata = build_features(df)
    results = train_regression_models(X, y, metadata)
    return df, results


def sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filtros")
    anios = st.sidebar.multiselect(
        "Año",
        options=sorted(df["anio"].unique().tolist()),
        default=sorted(df["anio"].unique().tolist()),
    )
    investigadores = st.sidebar.multiselect(
        "Investigador",
        options=sorted(df["investigador"].unique().tolist()),
        default=sorted(df["investigador"].unique().tolist()),
    )
    meses = st.sidebar.multiselect(
        "Mes",
        options=sorted(df["mes"].unique().tolist(), key=lambda value: df.loc[df["mes"] == value, "mes_num"].iloc[0]),
        default=sorted(df["mes"].unique().tolist(), key=lambda value: df.loc[df["mes"] == value, "mes_num"].iloc[0]),
    )
    return df[
        df["anio"].isin(anios)
        & df["investigador"].isin(investigadores)
        & df["mes"].isin(meses)
    ].copy()


def render_summary(df: pd.DataFrame) -> None:
    st.header("Resumen")
    kpis = kpi_summary(df)
    cols = st.columns(5)
    labels = [
        ("Ensayos", kpis["ensayos"]),
        ("Investigadores", kpis["investigadores"]),
        ("Periodos", kpis["periodos"]),
        ("Tasa promedio", f'{kpis["tasa_promedio"]:.2f} mm/min'),
        ("Tiempo promedio", f'{kpis["tiempo_promedio"]:.2f} s'),
    ]
    for column, (label, value) in zip(cols, labels):
        column.metric(label, value)
    st.plotly_chart(make_time_series(df), use_container_width=True)


def render_dataset(df: pd.DataFrame) -> None:
    st.header("Dataset")
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_quality(df: pd.DataFrame) -> None:
    st.header("Calidad")
    quality_cols = st.columns(4)
    quality_cols[0].metric("Incoherencias fórmula", int((~df["coherencia_formula"]).sum()))
    quality_cols[1].metric("Outliers IQR", int(df["outlier_iqr_tiempo"].sum()))
    quality_cols[2].metric("Outliers Isolation", int(df["outlier_isolation"].sum()))
    quality_cols[3].metric("Distancia estándar", int(df["es_distancia_estandar"].sum()))
    st.plotly_chart(make_correlation_heatmap(df), use_container_width=True)
    st.dataframe(
        df.loc[~df["coherencia_formula"], ["periodo_texto", "investigador", "distancia_mm", "tiempo_s", "tasa_mm_min", "error_tasa"]],
        use_container_width=True,
        hide_index=True,
    )


def render_exploration(df: pd.DataFrame) -> None:
    st.header("Análisis Exploratorio")
    st.plotly_chart(make_boxplot(df), use_container_width=True)
    st.plotly_chart(make_histogram(df), use_container_width=True)
    st.plotly_chart(make_environment_scatter(df), use_container_width=True)


def render_modeling(df: pd.DataFrame, results: dict[str, object]) -> None:
    st.header("Modelado")
    st.dataframe(results["metrics"], use_container_width=True, hide_index=True)
    st.plotly_chart(make_residuals_plot(results["residuals"]), use_container_width=True)
    st.plotly_chart(
        make_importance_chart(results["feature_importances"], results["best_model_name"]),
        use_container_width=True,
    )


def render_prediction(df: pd.DataFrame, results: dict[str, object]) -> None:
    st.header("Predicción")
    st.write(
        "Ingrese valores del ensayo para estimar el tiempo corregido y derivar una tasa estimada."
    )
    with st.form("prediction_form"):
        distancia = st.number_input("Distancia corregida (mm)", min_value=1.0, value=254.6, step=0.1)
        temperatura = st.number_input("Temperatura (°C)", value=float(df["temperatura_c"].median()), step=0.1)
        humedad = st.number_input("Humedad relativa (%)", value=float(df["humedad_relativa_pct"].median()), step=0.1)
        mes_num = st.selectbox("Mes", options=sorted(df["mes_num"].unique().tolist()))
        anio = st.selectbox("Año", options=sorted(df["anio"].unique().tolist()))
        investigador = st.selectbox("Investigador", options=sorted(df["investigador"].unique().tolist()))
        submitted = st.form_submit_button("Estimar")

    if submitted:
        payload = pd.DataFrame(
            [
                {
                    "distancia_mm": distancia,
                    "temperatura_c": temperatura,
                    "humedad_relativa_pct": humedad,
                    "mes_num": mes_num,
                    "anio": anio,
                    "indice_periodo": (anio - df["anio"].min()) * 12 + mes_num - df["mes_num"].min(),
                    "es_distancia_estandar": int(abs(distancia - 254.6) <= 0.11),
                    "investigador": investigador,
                }
            ]
        )
        best_model = results["best_model"]
        tiempo_predicho = float(best_model.predict(payload)[0])
        tasa_estimada = 60.0 * distancia / tiempo_predicho
        st.success(
            f"Tiempo estimado: {tiempo_predicho:.2f} s | Tasa estimada: {tasa_estimada:.2f} mm/min"
        )


def render_downloads(df: pd.DataFrame, results: dict[str, object]) -> None:
    st.header("Descargas")
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    metrics_bytes = results["metrics"].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Descargar dataset procesado (CSV)",
        data=csv_bytes,
        file_name="historico_ensayos_material_referencia.csv",
        mime="text/csv",
    )
    st.download_button(
        "Descargar métricas de modelado (CSV)",
        data=metrics_bytes,
        file_name="metricas_modelado.csv",
        mime="text/csv",
    )


def main() -> None:
    df, results = load_modeled_dataset()
    filtered_df = sidebar_filters(df)
    st.title("Dashboard de Ensayos de Flamabilidad")

    if filtered_df.empty:
        st.warning("Los filtros seleccionados no devuelven registros. Ajuste la selección para continuar.")
        st.dataframe(df.head(20), use_container_width=True, hide_index=True)
        return

    sections = {
        "Resumen": lambda: render_summary(filtered_df),
        "Dataset": lambda: render_dataset(filtered_df),
        "Calidad": lambda: render_quality(filtered_df),
        "Análisis Exploratorio": lambda: render_exploration(filtered_df),
        "Modelado": lambda: render_modeling(filtered_df, results),
        "Predicción": lambda: render_prediction(filtered_df, results),
        "Descargas": lambda: render_downloads(filtered_df, results),
    }
    selected = st.radio("Sección", list(sections.keys()), horizontal=True)
    sections[selected]()


if __name__ == "__main__":
    main()
