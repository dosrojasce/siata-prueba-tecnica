# Manifiesto de uso de inteligencia artificial

> **Estado: borrador a revisar por el candidato antes de enviar.** Lo redacto yo, el asistente de IA, para dejar constancia fiel de lo que hice en esta sesion. Las partes que solo el candidato puede afirmar (que reviso y que entendio) estan marcadas como `[COMPLETAR]` y no las he rellenado: debe ser su propio texto y coincidir con lo que pueda explicar y modificar en la entrevista.

## ¿Que hizo la IA?
- **Herramienta y modelo:** Claude (modelo Sonnet 5.5, Anthropic) trabajando como agente de programacion en una sesion de proyecto de claude.ai, con acceso a una terminal en la nube, a los cuatro CSV entregados y al PDF de la prueba. El candidato dio la instruccion general ("resolver la prueba") y las decisiones de organizacion (usar una carpeta nueva en su computador).
- **Alcance:** Claude escribio **todo el codigo, las pruebas, los analisis y los textos de la Parte 2** de este repositorio (paquete `src/siata_dq`, `tests/`, `dashboard/app.py`, `scripts/`, `docs/`, `README.md`, resumen ejecutivo, y este manifiesto). La Parte 1 la hizo otra sesion de Claude en `parte1/` (su registro de uso de IA esta en [`parte1/NOTAS_IA.md`](parte1/NOTAS_IA.md)); en la consolidacion en un solo repositorio solo se unieron los historiales, se unifico el README y se alineo `docs/indicadores.md` con la ficha de la pregunta 1.3.
- El historial de commits refleja ese trabajo (commits hechos por el agente, con el trailer `Co-Authored-By` de Claude).

## ¿Como se apoyo en ella? (proceso real)
1. Lectura del enunciado y perfilamiento de los CSV; el hallazgo de que el piranometro esta en UTC y las demas estaciones en hora local salio de comparar ciclos diurnos y de una prueba con geometria solar (formula NOAA implementada en `solar.py`).
2. Inferencia de los codigos de `calidad` cruzandolos con valores, duracion de rachas y hora del dia (`outputs/tables/perfil_codigos_calidad_*.csv`). Varias hipotesis se descartaron o se rebajaron a confianza "baja/media" porque los datos no las respaldaban.
3. Iteracion sobre las reglas de QC **despues de ver los resultados contra la etiqueta debil `calidad`**. Ejemplos: la regla de "valor congelado" inicialmente marcaba humedad = 100 % sostenida (fisicamente posible: niebla) y lluvia constante (normal); se corrigio. La regla "radiacion > extraterrestre" se relajo de 105 % a 120 % porque el realce por nubes puede producir picos reales de 105–120 %; esos casos pasaron a advertencia. Los detectores MAD iniciales marcaban miles de minutos (escala degenerada en series suaves de 1 min) y se les puso un piso de escala. Esto significa que **algunos umbrales se ajustaron mirando la etiqueta debil**; el resultado de precision/exhaustividad en `comparacion_enfoques.csv` es por tanto optimista para las reglas y se reporta como tal.
4. Pronostico: primera version ejecuto con `ETSModel` y fallo silenciosamente (error al pasar un arreglo sin indice); se detecto porque el modelo no aparecia en la tabla de metricas, se corrigio y se agrego una prueba anti-fuga.
5. La hipotesis hidrologica (D5) dio un resultado contrario al esperado y sensible a la limpieza; se reporta como no concluyente en vez de forzar una conclusion.

## ¿Por que?
Se delego la escritura de codigo, las pruebas y el borrador de los textos por volumen (4 conjuntos × 6 tareas). **No se delego** (ni se pudo delegar desde aqui): decidir que se presenta como hallazgo, juzgar si los supuestos fisicos son razonables para SIATA (unidades, coordenadas, umbrales operativos) y validar la solucion con el equipo de SIATA. Eso queda para el candidato.

## ¿Que se verifico?
- **Por la IA (comprobado en la sesion):** 22+ pruebas automaticas pasan (`pytest`), incluida una prueba de que alterar todo lo posterior al origen no cambia los pronosticos; los SHA-256 de los CSV coinciden con los del enunciado; el pipeline completo se ejecuta de extremo a extremo y regenera todas las tablas; el dashboard se lanzo y se inspecciono con capturas.
- **Errores que la IA encontro en su propio trabajo:** el fallo silencioso de ETS; reglas con demasiados falsos positivos (ver arriba); un desfase de 5 h que habria falseado la correlacion radiacion–temperatura (r = 0.49 sin corregir vs 0.71 corregido); una figura de ejemplo que mostraba valores que no superaban el techo que rotulaba.
- **Limites reconocidos:** la IA no tiene acceso al diccionario oficial de SIATA, a metadatos de las estaciones ni a las coordenadas; las interpretaciones de los codigos son hipotesis con nivel de confianza explicito.
- **Por el candidato:** `[COMPLETAR: que reviso personalmente, que ejecuto por su cuenta (p. ej. python scripts/run_pipeline.py, pytest, streamlit run dashboard/app.py), que cambio o descarto y que errores encontro]`.

## Declaracion
Todo el contenido de la Parte 2 fue generado por IA bajo instruccion del candidato; el candidato es responsable de revisarlo, entenderlo y sustentarlo en la entrevista. `[COMPLETAR/confirmar por el candidato]`
