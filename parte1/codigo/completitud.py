"""Indicador I1 (Completitud temporal efectiva) - Pregunta 1.4.

Uso:  python completitud.py RUTA.csv --valor p1 --intervalo-s 60 \
          --ini 2025-12-01 --fin 2026-05-01 --calidad-ok 1 2 --centinela -999
La ruta del CSV se pasa como argumento; los datos crudos nunca se modifican.
"""
import argparse
import pandas as pd


def completitud(df, valor, intervalo_s, ini, fin, centinelas=(-999,), calidad_ok=(1,)):
    """Fraccion de casillas del intervalo nominal con al menos un valor utilizable.

    Cada registro se asigna a su casilla de `intervalo_s` segundos; asi una
    estacion con muestreo mas fino no supera 100 % y los duplicados no suman.
    """
    d = df[["fecha_hora", valor, "calidad"]]
    d = d[(d.fecha_hora >= ini) & (d.fecha_hora < fin)]
    ok = d[valor].notna() & ~d[valor].isin(centinelas) & d["calidad"].isin(calidad_ok)
    casillas = ((d.loc[ok, "fecha_hora"] - ini).dt.total_seconds() // intervalo_s).nunique()
    esperado = int((fin - ini).total_seconds() // intervalo_s)
    return casillas / esperado, casillas, esperado


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--valor", required=True)
    ap.add_argument("--intervalo-s", type=int, default=60)
    ap.add_argument("--ini", required=True)
    ap.add_argument("--fin", required=True)
    ap.add_argument("--calidad-ok", type=int, nargs="+", default=[1])
    ap.add_argument("--centinela", type=float, nargs="*", default=[-999])
    a = ap.parse_args()
    df = pd.read_csv(a.csv, parse_dates=["fecha_hora"])
    r, n, e = completitud(df, a.valor, a.intervalo_s, pd.Timestamp(a.ini), pd.Timestamp(a.fin),
                          tuple(a.centinela), tuple(a.calidad_ok))
    print(f"completitud = {100*r:.3f} %  ({n} de {e} casillas)")
