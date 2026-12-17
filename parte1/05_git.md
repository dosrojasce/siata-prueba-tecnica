# 5. Flujo de trabajo con Git para un equipo de cinco (Pregunta 1.8)

**Contexto:** cinco personas mantienen código que valida datos que alimentan alertas. Se prioriza **trazabilidad, revisión y reproducibilidad** sobre velocidad, y un flujo lo bastante simple para que se cumpla.

## 1. Estrategia de ramas: *trunk-based* con ramas cortas

* `main`: siempre desplegable, **protegida** (no se empuja directo; exige *pull request*, revisión aprobada y CI en verde).
* Ramas de trabajo cortas (`feat/…`, `fix/…`, `docs/…`, `rules/…`), con vida de uno a tres días, que se integran por *squash merge* o *rebase* para mantener un historial lineal y legible.
* **Versiones por etiqueta**, no por rama larga: `v1.4.0`. Para corregir una versión ya desplegada se crea una rama `release/1.4` solo si hace falta un *hotfix* mientras `main` ya avanzó.
* Por qué no Gitflow completo: con cinco personas y un despliegue continuo, `develop` y múltiples ramas de *release* añaden conflictos y fricción sin aportar control; la protección de `main` más etiquetas ya da trazabilidad.

## 2. Convención de commits

*Conventional Commits* (`tipo(ámbito): resumen en imperativo`), en español, con cuerpo opcional que explique el **porqué**:

```
fix(reglas): tratar -999 como faltante en lluvia

El pluviómetro 35 reporta -999 con calidad 151; se sumaba como lluvia
negativa y alteraba los acumulados. Se añade el centinela al catálogo.
Refs #42
```

Tipos: `feat`, `fix`, `rules` (cambia un umbral o una regla: obliga a subir versión del algoritmo), `docs`, `test`, `refactor`, `ci`, `chore`. Un cambio lógico por commit; los commits que cambian umbrales llevan en el cuerpo la **justificación y la evidencia** (gráfico, consulta). Se vincula cada commit a una incidencia (*issue*). Los mensajes sirven para generar el registro de cambios (*changelog*) automático.

## 3. Revisión de código

* **Una aprobación obligatoria** (dos si el cambio toca umbrales o reglas que alimentan alertas), de una persona distinta del autor; `CODEOWNERS` asigna revisores por carpeta (reglas, API, infraestructura).
* El *pull request* usa una plantilla: qué cambia, por qué, cómo se probó, impacto en banderas e indicadores (¿cambia la proporción de datos marcados?), y si requiere reprocesamiento.
* Lista de verificación del revisor: pruebas añadidas, sin secretos ni datos, documentación y diccionario actualizados, sin cambios silenciosos de umbral.
* Tamaño: PR pequeños (< 400 líneas) para que la revisión sea real.

## 4. Pruebas automáticas (CI)

En cada PR y en `main`:

1. **Formato y análisis estático** (`ruff`, `black`/`ruff format`, tipado con `mypy` en el núcleo).
2. **Pruebas unitarias de cada regla** con casos mínimos conocidos: valores en el límite, centinelas, series congeladas, extremos reales que **no** deben eliminarse.
3. **Pruebas de propiedades** (p. ej., con `hypothesis`): idempotencia (aplicar dos veces da lo mismo), ninguna regla modifica el dato crudo.
4. **Pruebas de regresión con un conjunto pequeño de referencia** (datos sintéticos o anonimizados versionados en el repositorio): las banderas resultantes deben coincidir con las esperadas (*golden files*); un cambio de resultado exige actualizar el archivo esperado con justificación.
5. **Escaneo de seguridad:** dependencias y detección de secretos (`gitleaks`).
6. Reportar cobertura, con un umbral mínimo en el módulo de reglas (p. ej., 90 %).

## 5. Gestión de versiones del algoritmo de calidad

* **Versionado semántico** del paquete de reglas: *mayor* si un cambio altera el significado de una bandera o el esquema; *menor* si añade reglas o cambia umbrales; *parche* si corrige un error sin cambiar resultados esperados.
* **Cada registro validado guarda `version_reglas`** (y el hash del commit), para saber con qué versión se produjo.
* Un cambio de versión mayor o menor dispara el **informe de impacto**: cuántas observaciones cambiarían de bandera sobre un periodo histórico de referencia. Se decide entonces si se reprocesa (ver 1.7c).
* Las reglas se expresan en un archivo declarativo (YAML) separado del código, con un esquema validado en CI, para poder revisar un cambio de umbral sin leer código.

## 6. Manejo de datos grandes

* **Los datos no van en Git.** El repositorio contiene código, reglas, esquemas, documentación y **pequeñas muestras** para pruebas.
* Se agregan los directorios de datos a `.gitignore`, y el README documenta la ruta esperada y cómo obtener los datos (como lo exige este mismo enunciado para los CSV originales).
* Para datos versionados que sí se necesitan en el flujo (muestras de regresión grandes, modelos), usar **DVC** o **Git LFS** con almacenamiento en un bucket; se versiona el puntero con su hash y se verifica con SHA-256.
* Si un archivo grande se sube por error, se retira con `git filter-repo` (coordinado con el equipo) y se rotan las credenciales si había alguna; las protecciones de CI bloquean archivos > 5 MB.

## 7. Secretos

* **Nunca en el repositorio**, ni en el historial. Se usan variables de entorno y un gestor de secretos; en CI, credenciales de corta duración por OIDC.
* `pre-commit` con detección de secretos en local y en CI (doble barrera), y política de **rotación inmediata** si algo se filtra (borrar el commit no basta).
* Archivo `.env.example` con nombres de variables y sin valores.

## 8. Qué debe contener un buen README

1. **Qué es y para qué sirve** (dos frases) y a quién va dirigido.
2. **Estado y versión** (insignias de CI y de la última versión).
3. **Inicio rápido:** instalar y ejecutar en pocos comandos (un solo comando de arranque, ej. `make setup && make test`).
4. **Estructura del repositorio** (qué hay en cada carpeta).
5. **Datos:** de dónde vienen, ruta esperada, cómo verificar integridad (SHA-256), licencia y restricciones.
6. **Cómo reproducir los resultados** y las pruebas, con las versiones fijadas de las dependencias (`requirements.txt`/`environment.yml` o *lockfile*).
7. **Reglas de calidad y diccionario de banderas** (o enlace), y cómo proponer un cambio de umbral.
8. **Cómo contribuir:** ramas, commits, revisión; enlace a `CONTRIBUTING.md`.
9. **Limitaciones conocidas** y decisiones de diseño (registro de decisiones, ADR).
10. **Contacto y responsables**, y licencia del código.
11. **Manifiesto de uso de IA** cuando aplique, como lo pide esta evaluación.
