"""Atajo: python scripts/run_pipeline.py [--data-dir RUTA] [--stages profile,quality,relations,forecast]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from siata_dq.pipeline import main
main()
