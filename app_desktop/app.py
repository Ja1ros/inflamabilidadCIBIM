from __future__ import annotations

import sys
import threading
import subprocess
import time
import webbrowser
from pathlib import Path
from tkinter import BOTH, LEFT, RIGHT, TOP, VERTICAL, Button, Frame, Label, Scrollbar, Text, Tk, ttk

import matplotlib
import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

matplotlib.use("TkAgg")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mecanica_datos_entropia import PROCESSED_DATA_DIR, run_pipeline


def load_dataset() -> pd.DataFrame:
    csv_path = PROCESSED_DATA_DIR / "historico_ensayos_material_referencia.csv"
    if not csv_path.exists():
        run_pipeline()
    return pd.read_csv(csv_path, parse_dates=["fecha_periodo"])


class FlamabilidadApp:
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.root.title("Visor de Ensayos de Flamabilidad")
        self.root.geometry("1200x720")
        self.df = load_dataset()
        self.streamlit_process: subprocess.Popen[str] | None = None
        self._build_layout()

    def _build_layout(self) -> None:
        top_frame = Frame(self.root)
        top_frame.pack(side=TOP, fill="x", padx=10, pady=10)

        kpis = [
            ("Ensayos", len(self.df)),
            ("Investigadores", self.df["investigador"].nunique()),
            ("Periodos", self.df["periodo_texto"].nunique()),
            ("Tasa promedio", f'{self.df["tasa_mm_min"].mean():.2f}'),
        ]
        for label, value in kpis:
            item = Frame(top_frame, bd=1, relief="solid", padx=12, pady=8)
            item.pack(side=LEFT, padx=6)
            Label(item, text=label, font=("Segoe UI", 10, "bold")).pack()
            Label(item, text=str(value), font=("Segoe UI", 11)).pack()

        Button(
            top_frame,
            text="Abrir Streamlit",
            command=self._open_streamlit,
            padx=12,
            pady=8,
        ).pack(side=RIGHT, padx=8)

        content = Frame(self.root)
        content.pack(fill=BOTH, expand=True, padx=10, pady=10)

        left_panel = Frame(content)
        left_panel.pack(side=LEFT, fill=BOTH, expand=True)

        right_panel = Frame(content)
        right_panel.pack(side=RIGHT, fill=BOTH, expand=True)

        self._build_table(left_panel)
        self._build_plot(right_panel)

    def _build_table(self, parent: Frame) -> None:
        columns = [
            "periodo_texto",
            "investigador",
            "distancia_mm",
            "tiempo_s",
            "tasa_mm_min",
            "temperatura_c",
            "humedad_relativa_pct",
        ]
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=18)
        for column in columns:
            tree.heading(column, text=column)
            tree.column(column, width=120, anchor="center")
        for _, row in self.df.head(50).iterrows():
            tree.insert("", "end", values=[row[col] for col in columns])
        scrollbar = ttk.Scrollbar(parent, orient=VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side=LEFT, fill=BOTH, expand=True)
        scrollbar.pack(side=RIGHT, fill="y")

    def _build_plot(self, parent: Frame) -> None:
        fig = Figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)
        summary = (
            self.df.groupby(["periodo_texto", "investigador"], as_index=False)["tasa_mm_min"].mean()
        )
        for investigador, chunk in summary.groupby("investigador"):
            ax.plot(chunk["periodo_texto"], chunk["tasa_mm_min"], marker="o", label=investigador)
        ax.set_title("Tasa promedio por periodo")
        ax.set_ylabel("mm/min")
        ax.tick_params(axis="x", rotation=90)
        ax.legend()
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=BOTH, expand=True)

        info = Text(parent, height=8, wrap="word")
        info.insert(
            "1.0",
            "La GUI de escritorio ofrece un visor rápido del dataset y una gráfica resumen. "
            "Para explorar filtros, métricas de modelado y descargas, use el dashboard Streamlit.",
        )
        info.configure(state="disabled")
        info.pack(fill="x", pady=8)

    def _open_streamlit(self) -> None:
        def worker() -> None:
            if self.streamlit_process is None or self.streamlit_process.poll() is not None:
                self.streamlit_process = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "streamlit",
                        "run",
                        str(PROJECT_ROOT / "app_streamlit" / "app.py"),
                        "--server.headless=true",
                        "--server.port=8501",
                    ],
                    cwd=str(PROJECT_ROOT),
                )
                time.sleep(3)
            webbrowser.open("http://localhost:8501")

        threading.Thread(target=worker, daemon=True).start()


def main() -> None:
    root = Tk()
    FlamabilidadApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
