"""Genera las figuras de outputs/figures (requiere los CSV crudos para fig2/fig3 y haber corrido run_pipeline.py)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from siata_dq import pipeline, figures
from siata_dq.datasets import data_dir

if __name__ == "__main__":
    figures.make_all(pipeline.load_all(data_dir()))
