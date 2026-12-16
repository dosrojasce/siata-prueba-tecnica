"""Reconstruccion del diccionario de datos (C5 / A). TODO es inferido de los datos: no existe documentacion oficial.

Confianza: alta = el criterio explica ~todos los casos y es fisicamente interpretable;
           media = patron claro pero con interpretacion alternativa; baja = solo se describe el patron.
Estructura observada del codigo: `calidad` parece ser `<d><prueba>`, con d en {1,2} (hipotesis: 1 = marca automatica,
2 = marca de segunda revision) y `prueba` un identificador (51, 54, 502, 504, 511, 512, 567, 582, 583). El valor 1 = sin marca.
"""
from __future__ import annotations
import pandas as pd
from .datasets import DATASETS

# (dataset, codigo, significado inferido, evidencia, confianza)
QUALITY_CODES = [
    ("todos", 1, "Sin marca (dato valido por defecto)", "Mayoritario (97-99.7 %); contiene los extremos fisicos reales", "alta"),
    ("met", 154, "Humedad relativa saturada (100 %) sostenida en madrugada", "105 min, h=100 siempre, 04-06 h local, rachas de ~50 min (niebla/rocio o sensor mojado)", "media"),
    ("met", 1511, "Precipitacion minima de 0.01 mm (posible ruido de basculamiento o rocio)", "508 min, p=0.01 en el 100 %; 19 % coincide con 'lluvia aislada'; no ligada a hora", "media"),
    ("met", 1567, "Marca por coherencia con lluvia/humedad en la tarde (criterio exacto no identificado)", "72 min, 14-17 h local, solo marzo-abril, humedad ~82 %, p hasta 0.14", "baja"),
    ("niv", 2, "Marca de baja frecuencia sin patron de valor claro (posible revision manual)", "42 min, rachas <= 11 min, 08-20 h local, valores normales", "baja"),
    ("niv", 151, "Nivel fuera de rango / meseta alta (sensor atascado u obstruido)", "7955 min; mediana 165 (vs 2.6 en cod. 1); mesetas de 165 y 254 de hasta 1350 min; 59 % viola rango>100", "alta"),
    ("niv", 251, "Meseta alta confirmada en segunda revision (misma naturaleza que 151)", "394 min, 7-dic 00:01-06:33, valor ~157 con sd 5; 100 % viola rango", "media"),
    ("niv", 1502, "Variabilidad/ruido alto (picos positivos respecto a la mediana local)", "14333 min en rachas cortas (mediana 2 min); sd 10 min 1.7 vs 0.43 en cod. 1", "media"),
    ("niv", 1504, "Nivel negativo (bajo la referencia del cero)", "2987 min; 100 % valores < 0, mediana -0.5; concentrado 17-08 h local", "alta"),
    ("niv", 2502, "Variabilidad alta con valores elevados (segunda revision de 1502)", "565 min; mediana 8.6; casi todo en diciembre", "baja"),
    ("pir", 1582, "Radiacion residual al amanecer/atardecer (sol entre -3 y +5 grados)", "977 min; elevacion solar -2.6..2.9; valores 0.02-20 W/m2", "media"),
    ("pir", 1583, "Radiacion excesiva (>= cielo despejado / sobre la extraterrestre)", "754 min; kt mediana 1.02; hasta 1.23 x ET; 26 % supera ET+5 %", "alta"),
    ("pluv", 2, "Periodo de ceros no verificados (posible mantenimiento/relleno)", "2944 min continuos (14-dic 09:37 a 16-dic 10:40), p1=p2=0", "media"),
    ("pluv", 151, "Centinela -999 en p1 y p2 (sin dato)", "9 min; 7 con p1=p2=-999 (centinela de ausencia)", "alta"),
    ("pluv", 251, "Lluvia intensa discordante entre pluviometros (p1=2.03, p2=1.78) en un minuto", "1 min", "baja"),
    ("pluv", 1511, "Pluviometro 1 registra y el 2 no en el mismo minuto", "43/43 casos con p1>0 y p2=0", "alta"),
    ("pluv", 1512, "Pluviometro 2 registra y el 1 no en el mismo minuto", "54/54 casos con p2>0 y p1=0", "alta"),
    ("pluv", 2512, "Como 1512 con revision adicional", "1 min", "baja"),
]


def quality_code_dictionary() -> pd.DataFrame:
    return pd.DataFrame(QUALITY_CODES, columns=["dataset", "codigo", "significado_inferido", "evidencia", "confianza"])


def variable_dictionary() -> pd.DataFrame:
    rows = []
    for k, ds in DATASETS.items():
        for v in ds.variables:
            rows.append({"dataset": k, "estacion": ds.station, "variable": v.name, "descripcion": v.desc, "unidad_supuesta": v.unit,
                         "tipo": v.kind, "rango_fisico_usado": f"[{v.lo}, {v.hi}]", "salto_max_min": v.max_step,
                         "resolucion_observada": v.resolution, "zona_horaria": ds.tz_note,
                         "centinela": "-999" if k == "pluv" else "-"})
    return pd.DataFrame(rows)
