# SIATA, prueba técnica: Parte 1 (conceptual, estándares y arquitectura)

Respuestas a las preguntas 1.1 a 1.12 en [`parte1/`](parte1/00_indice.md).

* Empiece por el índice: [`parte1/00_indice.md`](parte1/00_indice.md).
* La Parte 2 (código, análisis y tablero) vive en otro repositorio y se unirá a este antes de la entrega.
* Los CSV originales de la evaluación **no** se publican; las cifras que se citan son consultas directas sobre ellos. Para reproducirlas, ubique los cuatro archivos en una carpeta local y ejecute, por ejemplo:

```bash
pip install pandas
python parte1/codigo/completitud.py RUTA/Estacion_pluviometrica_35_2025-12-01_2026-04-30.csv \
    --valor p1 --ini 2025-12-01 --fin 2026-05-01 --calidad-ok 1 2
```

El uso de IA está registrado en [`parte1/NOTAS_IA.md`](parte1/NOTAS_IA.md).
