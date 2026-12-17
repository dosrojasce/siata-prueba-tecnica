"""Dibuja el boceto previo (F1) del dashboard -> docs/wireframe_dashboard.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

fig, ax = plt.subplots(figsize=(11, 7)); ax.set_xlim(0, 100); ax.set_ylim(0, 66); ax.axis("off")
def box(x, y, w, h, txt, fc="#f2f2f2", fs=8, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", fc=fc, ec="#444", lw=1))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)
ax.text(1, 64, "Boceto: Calidad de datos SIATA (prototipo)  |  Audiencia: jefe de area / operador de red (no estadistico)", fontsize=10, fontweight="bold")
ax.text(1, 61.5, "Preguntas: 1) ¿Que estaciones/variables estan sanas?  2) ¿Que paso en una fecha y que pronostica el modelo?  3) ¿Que anomalias requieren accion?  4) ¿Que se relaciona con que?  5) ¿Puedo confiar en este dato?", fontsize=7.5)
for i, t in enumerate(["1 Salud de la red", "2 Series y pronostico", "3 Anomalias", "4 Relaciones", "5 Ayuda"]):
    box(1 + i * 19.6, 55, 18.6, 4, t, "#cfe3f3" if i == 0 else "#e8e8e8", 8.5, True)
ax.text(1, 53, "NIVEL 1 (lo primero que se ve): semaforo", fontsize=8, style="italic")
box(1, 36, 60, 16, "Tabla estacion x variable\nI1 Completitud + hueco | I2 Conformidad | I3 Consistencia\ncolor + simbolo (● ▲ ✖), paleta apta daltonismo\numbrales visibles en la cabecera", "#ffffff", 8)
box(63, 36, 36, 16, "Evolucion mensual de I1/I2/I3\n(rango y ejes honestos, sin truncar)", "#ffffff", 8)
ax.text(1, 34, "NIVEL 2: exploracion (filtros arriba: estacion, variable, rango de fechas)", fontsize=8, style="italic")
box(1, 14, 60, 19, "Serie 10 min con banda min-max\nmarcas: huecos | regla grave (x) | estadistico (◇) | calidad proveedor (△)\nlluvia = barras, viento = puntos circulares\nPronostico 24 h con intervalo 80 % + metricas", "#ffffff", 8)
box(63, 14, 36, 19, "Anomalias: tabla filtrable\n(tipo, severidad, regla/modelo)\nCorrelaciones: matriz + CCF con lags\n'desestacionalizada: SI/NO' rotulado", "#ffffff", 8)
ax.text(1, 12, "NIVEL 3: contexto y confianza", fontsize=8, style="italic")
box(1, 1, 98, 10, "Ayuda: diccionario de variables y codigos de calidad (inferidos), unidades, fuente, fecha de actualizacion, limitaciones conocidas, que se construiria con mas tiempo", "#fff6dd", 8)
fig.savefig("docs/wireframe_dashboard.png", bbox_inches="tight", dpi=130)
