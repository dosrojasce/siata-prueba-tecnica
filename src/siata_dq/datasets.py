"""Metadatos de los cuatro conjuntos y reconstruccion del diccionario de datos.

Las unidades y rangos son SUPUESTOS documentados (no se entrego diccionario). Ver docs/diccionario_datos.md.
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from pathlib import Path

START, END = "2025-12-01 00:00", "2026-04-30 23:59"
# Coordenadas aproximadas del Valle de Aburra (las reales de cada estacion no se entregaron).
LAT, LON = 6.25, -75.57


@dataclass(frozen=True)
class Variable:
    name: str
    desc: str
    unit: str
    lo: float          # limite fisico inferior
    hi: float          # limite fisico superior
    max_step: float | None = None   # salto maximo plausible entre minutos consecutivos
    kind: str = "continua"          # continua | intermitente | circular | acumulada
    resolution: float | None = None


@dataclass(frozen=True)
class Dataset:
    key: str
    station: int
    filename: str
    variables: tuple[Variable, ...]
    primary: str                    # variable elegida para modelado (Tarea B)
    tz_note: str = ""
    sentinels: tuple[float, ...] = (-999.0,)

    @property
    def varnames(self):
        return [v.name for v in self.variables]

    def var(self, name):
        return next(v for v in self.variables if v.name == name)


DATASETS: dict[str, Dataset] = {
    "met": Dataset("met", 367, "Estacion_meteorologica_367_2025-12-01_2026-04-30.csv", (
        Variable("h", "Humedad relativa", "%", 0, 100, 25, resolution=0.01),
        Variable("t", "Temperatura del aire", "°C", -5, 45, 3, resolution=0.01),
        Variable("pr", "Presion atmosferica (estacion)", "hPa", 700, 900, 3, resolution=0.01),
        Variable("vv", "Velocidad del viento (promedio 1 min)", "m/s", 0, 60, 15, resolution=0.01),
        Variable("vv_max", "Rafaga maxima del minuto", "m/s", 0, 75, 20, resolution=0.1),
        Variable("dv", "Direccion del viento (promedio)", "°", 0, 360, None, "circular", 1.0),
        Variable("dv_max", "Direccion de la rafaga", "°", 0, 360, None, "circular", 1.0),
        Variable("p", "Precipitacion del minuto", "mm", 0, 10, 10, "intermitente", 0.01),
    ), primary="t", tz_note="hora local (UTC-5) segun ciclo diurno"),
    "niv": Dataset("niv", 803, "Estacion_nivel_803_2025-12-01_2026-04-30.csv", (
        Variable("nivel", "Nivel de la corriente", "cm (supuesto)", -10, 100, 40, resolution=0.1),
    ), primary="nivel", tz_note="hora local (UTC-5) por coherencia con lluvia"),
    "pir": Dataset("pir", 6004, "Estacion_piranometro_6004_2025-12-01_2026-04-30.csv", (
        Variable("radiacion", "Radiacion solar global horizontal", "W/m²", 0, 1500, 900, resolution=0.01),
    ), primary="radiacion", tz_note="UTC (desfase +5 h respecto a las demas estaciones)"),
    "pluv": Dataset("pluv", 35, "Estacion_pluviometrica_35_2025-12-01_2026-04-30.csv", (
        Variable("p1", "Precipitacion del minuto, pluviometro 1", "mm", 0, 10, 10, "intermitente", 0.254),
        Variable("p2", "Precipitacion del minuto, pluviometro 2", "mm", 0, 10, 10, "intermitente", 0.254),
    ), primary="p1", tz_note="hora local (UTC-5) por ciclo diurno de lluvia"),
}


def data_dir() -> Path:
    """Ruta de los CSV crudos: variable SIATA_DATA_DIR, o ./data."""
    return Path(os.environ.get("SIATA_DATA_DIR", Path(__file__).resolve().parents[2] / "data"))


def csv_path(key: str, base: Path | None = None) -> Path:
    return (base or data_dir()) / DATASETS[key].filename
