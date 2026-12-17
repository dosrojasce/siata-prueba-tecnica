# Resumen ejecutivo — Parte 2 (calidad de datos de 4 estaciones SIATA)

**Para:** jefatura de area. **Datos:** estaciones 367 (meteorologica), 803 (nivel), 6004 (radiacion) y 35 (lluvia), 1-dic-2025 a 30-abr-2026, un dato por minuto. Todas las cifras salen de `python scripts/run_pipeline.py`.

## Lo mas importante (por prioridad)
| # | Hallazgo | Por que importa | Que hacer |
|---|---|---|---|
| 1 | **El piranometro (6004) registra en hora UTC y las demas estaciones en hora local (5 h de diferencia).** El sol lo confirma: solo sin desfase no hay "radiacion de noche". | Sin corregirlo, la relacion radiacion–temperatura parece debil (0,49) y es mas fuerte (0,71). Se falsean comparaciones y alertas. | Declarar la zona horaria en los metadatos y unificarla al ingerir. |
| 2 | **Nivel 803: 3,8 % del tiempo en «mesetas» imposibles** (165–255 cm cuando lo normal es ≈ 3 cm; hasta 22 h seguidas) y valores negativos. | Una alerta por nivel con estos datos daria **falsas alarmas**. | Excluir esos tramos de los productos y revisar el sensor y su cero. |
| 3 | **Piranometro: 29 horas sin datos (8–9 abr).** | El promedio (98 %) luce bien pero oculta el hueco: por eso medimos tambien el hueco mas largo. | Alerta por hueco largo, no solo por porcentaje. |
| 4 | **Lluvia 35: 49 h de ceros sin verificar** (14–16 dic) y 7 minutos con el codigo «−999». | Posible lluvia no registrada; mostrar «sin verificar», no «seco». | Marcar ese tramo y tratar el −999 como dato faltante. |
| 5 | **La meteorologica 367 es la mas limpia** (hueco maximo 57 min, 0 violaciones graves). | Sirve de referencia. | Usarla como punto de comparacion. |

<table><tr>
<td><img src="../outputs/figures/fig2_defectos_ejemplo.png" width="400"><br><sub>Defectos encontrados (con su evidencia)</sub></td>
<td><img src="capturas/01_salud_red.png" width="400"><br><sub>Panel de salud de la red (semaforo + simbolo)</sub></td>
</tr></table>

## ¿Se puede pronosticar a 24 horas?
Probamos cuatro metodos con validacion que **no usa informacion del futuro**. **Temperatura y nivel: si, con mejora modesta** sobre repetir el dia anterior. **Radiacion: ningun metodo mejora de forma util. Lluvia: no sirve para alertas** (casi no mejora al promedio historico; hace falta radar). Las bandas de incertidumbre del 80 % **no son confiables aun** (la de GBM cubre 69 %). Detalle y supuestos de falla: `docs/pronostico_B6.md`.

## Anomalias y relaciones
- Las reglas fisicas casi nunca se equivocan cuando marcan (99,9 % en el nivel) pero ven solo una parte de lo que el proveedor marca (19 %): hay marcas que corresponden a datos **plausibles pero dudosos**, que solo se detectan con el instrumento. Los extremos reales (p. ej. 43 mm de lluvia en una hora el 3-abr) **se conservan**.
- Al quitar el ciclo del dia, la relacion radiacion–temperatura baja de 0,71 a 0,44: **parte era coincidencia del ciclo diario**. La hipotesis «un aguacero en 35 sube el nivel en 803» **no se sustento** (probablemente otra cuenca).

## Que haria en produccion
Normalizar a UTC, validar al llegar cada dato (reglas) y por lote (modelos), y publicar con cada dato su bandera y 3 indicadores con semaforo: **completitud, conformidad con reglas y consistencia con una referencia** (`docs/indicadores.md`, `docs/pipeline_nube.md`).

**Limites:** sin diccionario oficial (unidades y codigos inferidos), sin coordenadas, solo 5 meses. Tablero: `streamlit run dashboard/app.py`.
