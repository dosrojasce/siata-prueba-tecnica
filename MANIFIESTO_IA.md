# Manifiesto de uso de inteligencia artificial

**Resumen:** usé Claude (Anthropic) como agente de programación y redacción para cubrir el volumen de la prueba, y asumí yo lo que más pesa en calidad de datos: fijar el criterio, exigir evidencia, someter el resultado a una revisión adversarial, comprobarlo en un entorno limpio y decidir qué se afirma y qué no. **No presento el código ni los textos como escritos a mano.** Sí respondo por cada decisión técnica y puedo explicarla y modificarla.

## 1. Qué hice con la IA: herramientas y partes de la prueba
- **Herramienta:** Claude (Sonnet 5.5) como agente de programación en una sesión de proyecto de claude.ai, con terminal, los cuatro CSV y el PDF del enunciado. La Parte 1 la redactó otra sesión de Claude, con búsqueda web, navegador integrado y consultas a los CSV; su estado de verificación está en la sección 4.
- **Qué escribió:** el código (`src/siata_dq`, `scripts/`, `dashboard/app.py`), las 25 pruebas, los análisis y los borradores de los textos de ambas partes. El historial de commits lo refleja (autoría de Claude y trailer `Co-Authored-By`).

## 2. Cómo me apoyé en ella: lo que decidí y dirigí
1. **Un solo repositorio coherente.** Exigí que la Parte 1 y la Parte 2 fueran una sola propuesta: los indicadores diseñados en las fichas 1.3 deben ser los que muestra el dashboard (F2). Cuando no coincidían, pedí que se implementaran los de la ficha (completitud con guarda de hueco máximo, conformidad con reglas, consistencia con referencia independiente) y que los umbrales fueran uno solo.
2. **Revisión adversarial.** Pedí que la IA auditara su propio trabajo como un evaluador exigente, requisito por requisito contra el PDF, diciendo qué estaba débil y qué no se pudo responder. De ahí salieron las correcciones de la sección 4.
3. **Prueba como la haría el evaluador.** Exigí clon limpio, entorno nuevo, instalación, pruebas, regeneración completa del pipeline y apertura del dashboard antes de dar nada por bueno.
4. **Ninguna afirmación sin comprobar.** En la auditoría del portal (1.9) no se afirmó que la descarga dependiera de no tener cuenta: la probé yo, con una cuenta propia en el portal (la IA nunca escribió credenciales), y la IA repitió las pruebas con mi sesión. Resultado: «Descargar información» sigue deshabilitada con sesión, `/monitoreo` da 500 y la ruta antigua da 404 (evidencia fechada en `parte1/evidencia_portal/`).
5. **Revisión previa en una copia privada** del repositorio, y una versión final limpia (sin material de trabajo) para enviar.
6. **Material para sustentar.** Pedí un documento de estudio técnico para entender y poder defender cada parte del trabajo; es mi material de preparación y no forma parte de la entrega.

## 3. Por qué: decisiones técnicas y alternativas descartadas
Las propuso la IA al analizar los datos; yo las reviso, las hago mías y puedo defenderlas. Cada una tiene su evidencia en `outputs/` o en `docs/`.

| Decisión | Alternativa descartada | Por qué | Cómo se comprobó |
|---|---|---|---|
| **Llevar el piranómetro de UTC a hora local** (solo en memoria; los CSV no se tocan) | Cruzar las estaciones tal cual | La radiación «de noche» es 0 solo con desfase 0 contra la geometría solar; sin corregir, r(radiación, temperatura) = 0,49; corregido, 0,71 | `outputs/tables/desfase_piranometro.csv` y una prueba que recupera un desfase conocido |
| **Marcar, no borrar** los extremos | Eliminar los valores extremos | Los extremos reales son lo que importa para alertar (43,18 mm/h el 3-abr-2026); se separan los graves de las advertencias | Reglas graves vs advertencias en `qc.py`; la lluvia coincide en p1 y p2 |
| **Reglas deterministas y detección estadística/ML a la vez** (MAD móvil, Isolation Forest, cambio de régimen) | Solo una familia | Se complementan: las reglas son precisas pero ciegas a lo que no se escribió; el nivel tiene mesetas que un detector puntual no ve | Comparación contra `calidad` en `comparacion_enfoques.csv` |
| **Tres indicadores no redundantes** y consistencia «n/a» donde no hay referencia | Un solo porcentaje de «calidad»; inventar una referencia | Tres dimensiones con tres acciones correctivas distintas; el hueco máximo evita que un promedio oculte un corte de 29 h | Pruebas de indicadores; semáforos del dashboard iguales a la ficha |
| **Validación de pronóstico con origen móvil y MASE**, sin fuga | Partición única entrenamiento/prueba | Respeta el tiempo y compara con un ingenuo estacional | Prueba que altera todo lo posterior al origen y verifica que no cambia el pronóstico |
| **Reportar que la lluvia no se pronostica bien** y que D5 no se sustenta | Presentar un resultado «bonito» | Brier 0,0506 frente a 0,0535 de la climatología; el nivel no responde con el signo esperado | `pronostico_metricas.csv`, `docs/pronostico_B6.md` |
| **Dirección del viento como variable circular** | Promediar grados | La media aritmética da 178° y la circular 311° | `viento_estadistica_circular.csv` |

## 4. Qué verifiqué por mi cuenta y qué errores se encontraron
- **Verificado de forma independiente** (clon limpio): las 25 pruebas pasan; los SHA-256 de los CSV coinciden con los del enunciado; el pipeline completo corre de extremo a extremo (≈ 11 min) y reproduce las conclusiones, con diferencias de la tercera cifra decimal por plataforma y versiones; las 5 vistas del dashboard abren sin errores.
- **Errores encontrados y corregidos:**
  - ETS fallaba en silencio (se notó porque el modelo no aparecía en la tabla de métricas);
  - la regla de valor congelado marcaba humedad 100 % sostenida y lluvia constante, que son plausibles;
  - **el dashboard mostraba indicadores y umbrales distintos a los de mi ficha 1.3** (se corrigió y se añadió «n/a» donde no hay referencia);
  - el informe de 1.9 afirmaba más de lo comprobado; se corrigió con la prueba con sesión.
- **Parte 1, qué se comprobó:** el código de 1.4 (Python y SQL/DuckDB) da 99,950 % en la estación 35 con `calidad_ok = {1, 2}`, y 98,001 % (piranómetro) y 87,860 % (nivel) con `{1}`; las cifras de los CSV citadas (7 registros con −999, máximo horario de 43,18 mm el 2026-04-03 16:00, 11 minutos con diferencia p1–p2 mayor que una pulsada); los hallazgos del portal (1.9) con navegador y peticiones HTTP, repetidos el 17-dic-2026 con sesión iniciada.
- **Parte 1, qué NO se verificó** (está marcado en los textos): el título exacto de OMM-No. 1131; la asignación de organismos líderes de los pilares de Early Warnings for All (conocimiento general); las normas colombianas más allá de la Ley 1581 y su decreto (citadas de memoria; no es asesoría jurídica); las normas ISO de pago (descritas, no leídas); la descarga del portal DHIME del IDEAM; y los umbrales, semáforos, RPO/RTO y costos, que son propuestas sin calibrar con datos de operación de SIATA.
- **Limitaciones que declaro:** los códigos de `calidad` y las unidades son inferencias con nivel de confianza, sin diccionario oficial; varios umbrales de reglas se ajustaron mirando la etiqueta débil `calidad`, por lo que la precisión y exhaustividad reportadas son **optimistas**; los intervalos originales del pronóstico no estaban calibrados (GBM cubría 69 % en vez de 80 % en temperatura); se aplicó una calibración conforme secuencial que los acerca al 80 % (71 → 87,5 % en esa serie), pero con solo 15 orígenes evaluables la cobertura es aproximada; solo hay 5 meses de datos y no hay coordenadas; la numeración de banderas de la Parte 1 y de la Parte 2 no se unificó (hay tabla de correspondencia).

## 5. Qué puedo explicar y modificar en vivo
- **Datos y calidad:** por qué el piranómetro está en UTC y cómo se midió; qué marca cada regla de `qc.py` y con qué umbral; por qué se ignoran el 0 en lluvia y radiación y el 100 % en humedad.
- **Indicadores:** cómo se calculan I1–I3, por qué un umbral es verde/amarillo/rojo, y cómo cambia I1 de la estación 35 de 98,60 % a 99,95 % si se acepta el código de calidad 2 (se cambia en `indicators.py`).
- **Pronóstico:** qué es MASE, por qué origen móvil, qué hace el GBM por cuantiles y por qué la cobertura del 80 % no se cumple siempre.
- **Relaciones:** por qué una correlación puede ser espuria (ciclo diurno compartido), qué aportan Spearman e información mutua, y cómo se contrasta D5 por permutación.
- **Cambios en vivo:** cambiar un umbral de semáforo o de regla, añadir una regla o un modelo y ejecutar `pytest` para comprobarlo.

Yo mismo ejecuté el pipeline completo (`run_pipeline.py`), las pruebas (`pytest`) y el dashboard (`streamlit run`), y revisé los resultados. Me registré yo en el portal de SIATA para comprobar el bloqueo de la descarga.

## 6. Declaración
El código, las pruebas, los análisis y los borradores de los textos fueron producidos por IA bajo mi dirección; la responsabilidad de revisarlos, entenderlos y sustentarlos es mía. En la entrevista presentaré el flujo completo, comentaré este manifiesto y modificaré el código en vivo.
