# Parte 1: Conceptual, estándares y arquitectura. Índice

Respuestas a las preguntas 1.1 a 1.12 de la *Prueba técnica, Profesional en Ciencia de Datos* (SIATA, v1.1, diciembre de 2026). Un archivo por bloque temático.

| Archivo | Preguntas | Puntos | Contenido |
|---|---|---|---|
| [`01_marco_conceptual.md`](01_marco_conceptual.md) | 1.1, 1.2 | 15 | Calidad como aptitud para el uso, dimensiones, dato / instrumento / proceso, plausible frente a correcto; tabla de niveles crudo, validado y consumo. |
| [`02_indicadores.md`](02_indicadores.md) | 1.3, 1.4 | 20 | Tres fichas técnicas (completitud, conformidad con reglas, consistencia con referencia independiente); SQL y Python probados para la completitud y tratamiento de intervalos distintos. Código en [`codigo/completitud.py`](codigo/completitud.py). |
| [`03_normas_y_control.md`](03_normas_y_control.md) | 1.5, 1.6 | 10 | Práctica concreta por estándar; cadena de control de calidad de cinco etapas con pruebas, umbrales y banderas. |
| [`04_arquitectura_nube.md`](04_arquitectura_nube.md) | 1.7 | 15 (con 1.8) | Arquitectura híbrida (diagrama Mermaid), almacenamiento, orquestación, tabla on-premise/nube, repositorio de calidad, seguridad, observabilidad, costos, IaC. |
| [`05_git.md`](05_git.md) | 1.8 | (incluido arriba) | Flujo de Git para cinco personas, CI, versionado del algoritmo, datos grandes, secretos, README. |
| [`06_auditoria_portal.md`](06_auditoria_portal.md) | 1.9 | 15 | Auditoría del portal y repositorio de datos de SIATA, con evidencia reproducible, plan impacto frente a esfuerzo a 30, 90 y 180 días. |
| [`07_early_warnings.md`](07_early_warnings.md) | 1.10 | 10 | Early Warnings for All, cadena de alerta, ejemplo con la estación pluviométrica 35, indicadores y comunicación de la incertidumbre. |
| [`08_referentes.md`](08_referentes.md) | 1.11 | 10 | IDEAM (nacional) y NOAA MADIS (internacional): tabla comparativa, tres prácticas adoptables, fuentes. |
| [`09_vacios.md`](09_vacios.md) | 1.12 | 5 | Seis vacíos priorizados con una acción cada uno. |
| [`NOTAS_IA.md`](NOTAS_IA.md) | n. a. | n. a. | Qué se apoyó en IA y qué se verificó (insumo del manifiesto `MANIFIESTO_IA.md`). |

## Convenciones y supuestos generales

* **Umbrales, semáforos y metas (RPO/RTO) son propuestas iniciales** que deben calibrarse con la distribución histórica de la red y con el criterio de los equipos de operación; así se declara en cada sección.
* Las cifras tomadas de los datos de la Parte 2 son consultas directas sobre los CSV entregados (que no se incluyen en este repositorio) y se citan solo como **ilustración**; el análisis completo corresponde a la Parte 2.
* La semántica de los códigos de la columna `calidad` **no está documentada** en los archivos entregados. Donde se usa (p. ej., `calidad_ok` en 1.4), es un supuesto parametrizable, no un hecho.
* La auditoría 1.9 se hizo el **16 de diciembre de 2026**; el estado de un portal en línea puede cambiar.
