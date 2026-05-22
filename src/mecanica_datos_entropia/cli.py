from __future__ import annotations

import argparse

from .data_pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline de ensayos de flamabilidad.")
    parser.add_argument("--docx", default=None, help="Ruta opcional al archivo DOCX fuente.")
    parser.add_argument("--pdf", default=None, help="Ruta opcional al archivo PDF del requerimiento.")
    parser.add_argument(
        "--out-dir", default=None, help="Ruta de salida para los datos procesados."
    )
    args = parser.parse_args()

    artifacts = run_pipeline(docx_path=args.docx, pdf_path=args.pdf, out_dir=args.out_dir)
    print("Pipeline ejecutado correctamente.")
    print(f"Filas procesadas: {len(artifacts.dataset)}")
    print(f"Resumen de validación: {artifacts.validation_summary}")


if __name__ == "__main__":
    main()
