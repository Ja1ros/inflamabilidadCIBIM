from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def kpi_summary(df: pd.DataFrame) -> dict[str, float]:
    return {
        "ensayos": int(len(df)),
        "investigadores": int(df["investigador"].nunique()),
        "periodos": int(df["periodo_texto"].nunique()),
        "tasa_promedio": float(df["tasa_mm_min"].mean()),
        "tiempo_promedio": float(df["tiempo_s"].mean()),
    }


def make_time_series(df: pd.DataFrame) -> go.Figure:
    ordered = (
        df.groupby(["fecha_periodo", "investigador"], as_index=False)["tasa_mm_min"].mean()
        .sort_values("fecha_periodo")
    )
    fig = px.line(
        ordered,
        x="fecha_periodo",
        y="tasa_mm_min",
        color="investigador",
        markers=True,
        title="Evolución temporal de la tasa de combustión",
        labels={"fecha_periodo": "Periodo", "tasa_mm_min": "Tasa (mm/min)"},
    )
    fig.update_layout(legend_title_text="Investigador")
    return fig


def make_boxplot(df: pd.DataFrame) -> go.Figure:
    return px.box(
        df,
        x="investigador",
        y="tiempo_s",
        color="investigador",
        title="Distribución del tiempo corregido por investigador",
        labels={"tiempo_s": "Tiempo corregido (s)", "investigador": "Investigador"},
    )


def make_histogram(df: pd.DataFrame) -> go.Figure:
    return px.histogram(
        df,
        x="tasa_mm_min",
        color="investigador",
        barmode="overlay",
        nbins=24,
        opacity=0.75,
        title="Histograma de la tasa de combustión",
        labels={"tasa_mm_min": "Tasa de combustión (mm/min)"},
    )


def make_environment_scatter(df: pd.DataFrame) -> go.Figure:
    return px.scatter(
        df,
        x="temperatura_c",
        y="humedad_relativa_pct",
        size="distancia_mm",
        color="tasa_mm_min",
        symbol="investigador",
        hover_data=["periodo_texto", "tiempo_s"],
        title="Condiciones ambientales y comportamiento del ensayo",
        labels={
            "temperatura_c": "Temperatura (°C)",
            "humedad_relativa_pct": "Humedad relativa (%)",
            "tasa_mm_min": "Tasa (mm/min)",
        },
    )


def make_correlation_heatmap(df: pd.DataFrame) -> go.Figure:
    columns = [
        "distancia_mm",
        "tiempo_s",
        "tasa_mm_min",
        "temperatura_c",
        "humedad_relativa_pct",
        "tasa_recalculada_mm_min",
        "error_tasa",
    ]
    corr = df[columns].corr(numeric_only=True)
    return px.imshow(
        corr,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Mapa de calor de correlaciones",
    )


def make_residuals_plot(residuals_df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        residuals_df,
        x="prediccion",
        y="residuo",
        color="modelo",
        title="Residuales por modelo",
        labels={"prediccion": "Tiempo predicho (s)", "residuo": "Residuo (s)"},
    )
    fig.add_hline(y=0, line_dash="dash")
    return fig


def make_importance_chart(importance_df: pd.DataFrame, model_name: str) -> go.Figure:
    filtered = importance_df[importance_df["modelo"] == model_name].head(12)
    return px.bar(
        filtered,
        x="importance",
        y="feature",
        orientation="h",
        title=f"Importancia / peso de variables: {model_name}",
        labels={"importance": "Importancia", "feature": "Variable"},
    )
