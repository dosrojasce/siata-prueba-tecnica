# Manifiesto de uso de inteligencia artificial

**En una frase:** usé Claude (Anthropic) como agente de programación y redacción para cubrir el volumen de la prueba, y asumí yo el papel que más importa en calidad de datos: fijar el criterio, exigir evidencia, someter el resultado a una revisión adversarial y decidir qué se afirma y qué no. No presento el código ni los textos como escritos a mano; sí respondo por ellos y puedo explicarlos y modificarlos.

## 1. Qué hizo la IA
- **Herramienta:** Claude (modelo Sonnet 5.5) como agente de programación en una sesión de proyecto de claude.ai, con terminal, los cuatro CSV entregados y el PDF del enunciado. La Parte 1 la redactó otra sesión de Claude; su registro propio está en [`parte1/NOTAS_IA.md`](parte1/NOTAS_IA.md).
- **Qué escribió:** el código (`src/siata_dq`, `scripts/`, `dashboard/app.py`), las 24 pruebas, los análisis y los borradores de los textos de ambas partes. El historial de commits lo refleja (autoría de Claude y trailer `Co-Authored-By`).

## 2. Cómo dirigí el trabajo (el criterio fue mío)
1. **Un solo repositorio coherente.** Decidí mantener la Parte 1 y la Parte 2 como una sola propuesta: lo que se diseña en las fichas de indicadores (1.3) tiene que ser lo que muestra el dashboard (F2).
2. **Revisión adversarial antes de entregar.** Pedí a la IA que auditara su propio trabajo como lo haría un evaluador exigente, requisito por requisito contra el PDF, y que fuera explícita con lo débil y lo que no se pudo responder. De esa auditoría salieron correcciones reales (sección 4).
3. **Prueba como la haría el evaluador.** Exigí un clon limpio, entorno nuevo, instalación de dependencias, pruebas, regeneración completa del pipeline y apertura del dashboard, antes de dar nada por bueno.
4. **Ninguna afirmación sin comprobar.** En la auditoría del portal (1.9) no se afirmó que el bloqueo de la descarga dependiera de no tener cuenta: lo comprobé registrándome e iniciando sesión yo mismo, y la IA repitió las pruebas con mi sesión. Resultado: «Descargar información» está deshabilitada también con sesión, `/monitoreo` da 500 y la ruta antigua da 404 (evidencia fechada en `parte1/evidencia_portal/`).
5. **Revisión en una copia privada** del repositorio antes de preparar la versión que se envía.

## 3. Qué delegué y qué no
- **Delegué** el volumen: escribir código, pruebas y borradores (4 conjuntos × 6 tareas), y el cálculo repetitivo.
- **No delegué** (ni podía hacerse sin SIATA): decidir qué se presenta como hallazgo, qué supuestos se declaran (zona horaria, unidades, significado de `calidad`, umbrales) y qué no se puede afirmar con estos datos; y validar la solución con el equipo de SIATA.

## 4. Qué se verificó y qué errores se encontraron
- **Verificado de forma independiente** (clon limpio): las 24 pruebas pasan (incluida una anti-fuga que altera todo lo posterior al origen del pronóstico); los SHA-256 de los CSV coinciden con los del enunciado; el pipeline completo corre de extremo a extremo (≈ 11 min) y reproduce las conclusiones, con diferencias de la tercera cifra decimal por plataforma y versiones; las 5 vistas del dashboard abren sin errores.
- **Errores encontrados y corregidos:**
  - el piranómetro estaba en UTC y el resto en hora local; sin corregirlo la correlación radiación–temperatura daba 0,49 en vez de 0,71;
  - ETS fallaba en silencio (se notó porque el modelo no aparecía en la tabla) y se añadió la prueba anti-fuga;
  - la regla de valor congelado marcaba humedad 100 % sostenida y lluvia constante, que son plausibles;
  - **el dashboard mostraba indicadores distintos a los de mi ficha 1.3 y con otros umbrales**: se implementó el indicador de consistencia con referencia independiente y se unificaron los umbrales (en la meteorológica y el nivel aparece «n/a» porque los datos no traen referencia; no se inventó una);
  - el informe de 1.9 afirmaba más de lo comprobado; se corrigió con la prueba con sesión.
- **Limitaciones que declaro** (están en el repositorio): los códigos de `calidad` y las unidades son inferencias con nivel de confianza, sin diccionario oficial; varios umbrales de reglas se ajustaron mirando la etiqueta débil `calidad`, por lo que la precisión y exhaustividad reportadas son **optimistas**; los intervalos del pronóstico no están calibrados (GBM cubre 69 % en vez de 80 % en temperatura); solo hay 5 meses de datos y no hay coordenadas.

## 5. Lo que aporto yo
`[DONOBAN, escribe 4–6 líneas con tus palabras, solo lo que sea cierto. Preguntas guía: ¿qué parte de la solución entiendes mejor y podrías defender en vivo (por ejemplo la corrección de la zona horaria del piranómetro, la anti-fuga del pronóstico o los indicadores I1–I3)? ¿ejecutaste tú mismo run_pipeline.py, pytest y streamlit run dashboard/app.py? ¿qué cambiaste o descartaste de lo que propuso la IA? ¿qué error encontraste tú y no la IA?]`

## 6. Declaración
El código, las pruebas, los análisis y los borradores de los textos fueron producidos por IA bajo mi dirección; la responsabilidad de revisarlos, entenderlos y sustentarlos es mía. En la entrevista presentaré el flujo completo, comentaré este manifiesto y modificaré el código en vivo.
`[DONOBAN: confirma esta frase solo si es cierta hoy. Si hay un tema que aún no dominas (STL, ETS/GBM, cuantiles…), nómbralo aquí: un candidato que sabe dónde están sus límites es más creíble que uno que promete dominio de todo.]`
