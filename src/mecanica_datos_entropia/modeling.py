from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


MODEL_FEATURES = [
    "distancia_mm",
    "temperatura_c",
    "humedad_relativa_pct",
    "mes_num",
    "anio",
    "indice_periodo",
    "es_distancia_estandar",
    "investigador",
]
TARGET_COLUMN = "tiempo_s"


@dataclass(frozen=True)
class FeatureArtifacts:
    X: pd.DataFrame
    y: pd.Series
    metadata: dict[str, object]


def build_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, dict[str, object]]:
    data = df.copy()
    X = data[MODEL_FEATURES].copy()
    X["es_distancia_estandar"] = X["es_distancia_estandar"].astype(int)
    y = data[TARGET_COLUMN].copy()
    metadata = {
        "feature_columns": MODEL_FEATURES,
        "target_column": TARGET_COLUMN,
        "n_rows": int(len(data)),
        "numeric_features": [
            "distancia_mm",
            "temperatura_c",
            "humedad_relativa_pct",
            "mes_num",
            "anio",
            "indice_periodo",
            "es_distancia_estandar",
        ],
        "categorical_features": ["investigador"],
    }
    return X, y, metadata


def _build_preprocessor(metadata: dict[str, object]) -> ColumnTransformer:
    numeric_features = metadata["numeric_features"]
    categorical_features = metadata["categorical_features"]
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, numeric_features),
            ("cat", categorical_pipeline, categorical_features),
        ]
    )


def _evaluate_predictions(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": rmse,
        "r2": float(r2_score(y_true, y_pred)),
    }


def _cross_validation_scores(model: Pipeline, X: pd.DataFrame, y: pd.Series) -> dict[str, float]:
    scoring = {
        "mae": "neg_mean_absolute_error",
        "rmse": "neg_root_mean_squared_error",
        "r2": "r2",
    }
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_validate(model, X, y, cv=cv, scoring=scoring, n_jobs=None)
    return {
        "cv_mae": float(-scores["test_mae"].mean()),
        "cv_rmse": float(-scores["test_rmse"].mean()),
        "cv_r2": float(scores["test_r2"].mean()),
    }


def _feature_importance(
    model_name: str,
    fitted_model: Pipeline,
    metadata: dict[str, object],
) -> pd.DataFrame:
    feature_names = fitted_model.named_steps["preprocessor"].get_feature_names_out()
    regressor = fitted_model.named_steps["regressor"]
    if model_name == "LinearRegression":
        importance = np.abs(regressor.coef_)
    else:
        importance = regressor.feature_importances_
    return (
        pd.DataFrame({"feature": feature_names, "importance": importance})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


def train_regression_models(
    X: pd.DataFrame,
    y: pd.Series,
    metadata: dict[str, object] | None = None,
) -> dict[str, object]:
    metadata = metadata or build_features(pd.concat([X, y], axis=1))[2]
    preprocessor = _build_preprocessor(metadata)
    model_candidates = {
        "LinearRegression": LinearRegression(),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=300,
            max_depth=None,
            random_state=42,
            min_samples_leaf=2,
        ),
    }

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    metrics_rows: list[dict[str, float | str]] = []
    importance_frames: list[pd.DataFrame] = []
    residuals_frames: list[pd.DataFrame] = []
    predictions_frames: list[pd.DataFrame] = []
    fitted_models: dict[str, Pipeline] = {}

    best_name = ""
    best_score = np.inf

    for model_name, estimator in model_candidates.items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("regressor", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        y_pred = pipeline.predict(X_test)
        test_metrics = _evaluate_predictions(y_test, y_pred)
        cv_metrics = _cross_validation_scores(pipeline, X, y)
        combined_metrics = {"modelo": model_name, **test_metrics, **cv_metrics}
        metrics_rows.append(combined_metrics)

        residuals_frames.append(
            pd.DataFrame(
                {
                    "modelo": model_name,
                    "valor_real": y_test.to_numpy(),
                    "prediccion": y_pred,
                    "residuo": y_test.to_numpy() - y_pred,
                }
            )
        )
        predictions_frames.append(
            pd.DataFrame(
                {
                    "modelo": model_name,
                    "valor_real": y_test.to_numpy(),
                    "prediccion": y_pred,
                }
            )
        )
        importance = _feature_importance(model_name, pipeline, metadata)
        importance["modelo"] = model_name
        importance_frames.append(importance)
        fitted_models[model_name] = pipeline

        if test_metrics["rmse"] < best_score:
            best_score = test_metrics["rmse"]
            best_name = model_name

    metrics_df = pd.DataFrame(metrics_rows).sort_values("rmse").reset_index(drop=True)
    feature_importances = pd.concat(importance_frames, ignore_index=True)
    residuals_df = pd.concat(residuals_frames, ignore_index=True)
    predictions_df = pd.concat(predictions_frames, ignore_index=True)

    best_model = fitted_models[best_name]
    full_predictions = best_model.predict(X)
    enriched_predictions = X.copy()
    enriched_predictions["tiempo_s_real"] = y.to_numpy()
    enriched_predictions["tiempo_s_predicho"] = full_predictions
    enriched_predictions["tasa_estimada_mm_min"] = (
        (60.0 * enriched_predictions["distancia_mm"])
        / enriched_predictions["tiempo_s_predicho"]
    )

    return {
        "metrics": metrics_df,
        "feature_importances": feature_importances,
        "residuals": residuals_df,
        "predictions_test": predictions_df,
        "predictions_full": enriched_predictions,
        "models": fitted_models,
        "best_model_name": best_name,
        "best_model": best_model,
        "train_shape": X_train.shape,
        "test_shape": X_test.shape,
    }


def detect_outliers_iqr(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    q1 = data["tiempo_s"].quantile(0.25)
    q3 = data["tiempo_s"].quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    data["outlier_iqr_tiempo"] = (data["tiempo_s"] < lower) | (data["tiempo_s"] > upper)

    iso_features = data[
        ["distancia_mm", "tiempo_s", "tasa_mm_min", "temperatura_c", "humedad_relativa_pct"]
    ]
    isolation = IsolationForest(contamination=0.08, random_state=42)
    data["outlier_isolation"] = isolation.fit_predict(iso_features) == -1
    return data
