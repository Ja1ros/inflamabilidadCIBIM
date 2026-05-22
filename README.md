# Proyecto de análisis de ensayos de flamabilidad

Este repositorio implementa un flujo reproducible en Python para:

- tabular automáticamente el histórico de ensayos desde el `.docx` fuente,
- validar la coherencia física de las mediciones,
- analizar y modelar el comportamiento del ensayo,
- revisar el proceso paso a paso en notebooks,
- visualizar resultados en `Streamlit` y en una GUI ligera de escritorio.

## Estructura

- `data/raw`: documentos originales utilizados como fuente.
- `data/processed`: dataset limpio exportado a `csv` y `parquet`.
- `src/mecanica_datos_entropia`: paquete con parsing, validación, modelado y visualización.
- `notebooks`: notebooks generados para revisar cada etapa.
- `app_streamlit`: dashboard interactivo principal.
- `app_desktop`: visor local de apoyo basado en `tkinter`.
- `tests`: pruebas de humo y validaciones clave.

## Instalación

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Ejecución rápida

1. Generar datos procesados:

```powershell
python -m mecanica_datos_entropia.cli
```

2. Generar notebooks:

```powershell
python scripts\generate_notebooks.py
```

3. Lanzar Streamlit:

```powershell
streamlit run app_streamlit\app.py
```

4. Abrir la GUI local:

```powershell
python app_desktop\app.py
```

## Resultado esperado

- `195` filas extraídas del histórico.
- Validación de fórmula `60 * distancia / tiempo`.
- Modelo base e interpretación comparativa entre regresión lineal y bosque aleatorio.
- Visualizaciones por periodo, investigador y condiciones ambientales.

