from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mecanica_datos_entropia.reporting import generate_reports


def main() -> None:
    outputs = generate_reports()
    for kind, path in outputs.items():
        print(f"{kind.upper()}: {path}")


if __name__ == "__main__":
    main()
