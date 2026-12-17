# Manifiesto de uso de inteligencia artificial

Usé inteligencia artificial en las dos partes de la prueba. El código, las pruebas y los borradores de los textos los produjo la IA bajo mi dirección; yo fijé los criterios, revisé los resultados y respondo por el contenido.

## 1. Qué hice con la IA
- **Herramienta:** Claude (Sonnet 5.5, Anthropic) como agente de programación en una sesión de claude.ai, con terminal, los cuatro CSV y el enunciado. La Parte 1 la redactó otra sesión de Claude, con búsqueda web, un navegador integrado y consultas a los CSV.
- **En qué partes:** Parte 1 (1.1 a 1.12): borradores de todas las respuestas, el código de 1.4 y el análisis del portal. Parte 2 (A a F): el paquete `src/siata_dq`, los scripts, el dashboard, las 25 pruebas, los análisis y el resumen ejecutivo. El historial de commits lo refleja (autoría de Claude y trailer `Co-Authored-By`).

## 2. Cómo me apoyé en ella
- Definí el encargo y fui iterando sobre los resultados: pedí que las dos partes fueran una sola propuesta coherente (los indicadores de la ficha 1.3 son los que muestra el dashboard, con los mismos umbrales) y que cada respuesta se contrastara con los requisitos del enunciado.
- **Qué se corrigió a partir de esa revisión:** el dashboard mostraba indicadores y umbrales distintos a los de la ficha 1.3 (se implementó el indicador de consistencia con referencia independiente y se unificaron los umbrales); el esquema de banderas de la Parte 1 y el de la Parte 2 diferían (se unificó); los intervalos de pronóstico no estaban calibrados (se aplicó calibración conforme secuencial); y el informe de 1.9 afirmaba más de lo comprobado (se rehízo con evidencia fechada y se acortó).
- **Qué se descartó:** presentar como positivo lo que los datos no sustentan. El pronóstico de lluvia no mejora de forma útil a la climatología y la hipótesis D5 no se sustenta; así se reporta.
- Portal (1.9): me registré e inicié sesión yo en el portal de SIATA. Con esa sesión, la IA repitió las pruebas de «Descargar información» y de `/monitoreo`, y yo intenté abrir `/monitoreo` en mi navegador, que tampoco cargó. Resultado: el bloqueo de la descarga no depende de la sesión.

## 3. Por qué
- **Delegué el volumen:** escribir código, pruebas y borradores, y el cálculo repetitivo sobre cuatro conjuntos y seis tareas.
- **No delegué la decisión final ni la responsabilidad:** la IA propuso los análisis y los supuestos, y yo decido qué se presenta como hallazgo, qué supuestos se declaran (zona horaria, unidades, significado de `calidad`, umbrales), no eliminar extremos reales (solo se marcan) y no afirmar lo que no se comprobó.

## 4. Qué verifiqué por mi cuenta
- **Por mi cuenta:** ejecuté el pipeline completo, las pruebas y el dashboard, y revisé los resultados.
- **Comprobado en un clon limpio, a mi pedido (lo ejecutó la IA):** pasan las 25 pruebas (incluida una anti-fuga que altera todo lo posterior al origen del pronóstico), los SHA-256 de los CSV coinciden con los del enunciado y el pipeline reproduce las conclusiones (≈ 11 min), con diferencias de la tercera cifra decimal por plataforma y versiones.
- **Errores encontrados y corregidos (detectados en la revisión de resultados):** el piranómetro está en UTC y el resto en hora local (sin corregirlo, la correlación radiación–temperatura era 0,49 en lugar de 0,71); ETS fallaba en silencio y no aparecía en la tabla de métricas; la regla de valor congelado marcaba humedad 100 % sostenida y lluvia constante, que son plausibles.
- **Limitaciones:** los códigos de `calidad` y las unidades son inferencias con nivel de confianza, sin diccionario oficial; varios umbrales de reglas se ajustaron mirando la etiqueta débil `calidad`, por lo que la precisión y la exhaustividad reportadas son optimistas; la calibración de los intervalos es aproximada (15 orígenes evaluables); solo hay 5 meses de datos y no hay coordenadas. En la Parte 1 hay referencias no verificadas (título exacto de OMM-No. 1131, asignación de organismos líderes de los pilares de Early Warnings for All, normas ISO de pago y algunas normas colombianas citadas de memoria); están marcadas en los textos.

## 5. Declaración
El código, las pruebas, los análisis y los borradores de los textos fueron producidos por IA bajo mi dirección; la responsabilidad de revisarlos, entenderlos y sustentarlos es mía. En la entrevista presentaré el trabajo, comentaré este manifiesto y modificaré el código en vivo.
