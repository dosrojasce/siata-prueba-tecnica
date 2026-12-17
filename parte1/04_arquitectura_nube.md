# 4. Arquitectura en la nube e híbrida (Pregunta 1.7)

## Supuestos de partida

* Cientos de estaciones con datos por minuto: del orden de 10⁵ a 10⁶ mediciones por hora. Volumen pequeño en términos de big data (decenas de GB/año en crudo, Parquet comprimido), pero **crítico en disponibilidad**: el problema de SIATA no es la escala, es que **la alerta no puede depender de un enlace a internet ni de un proveedor**.
* Las decisiones de alerta (umbrales, modelos hidrológicos) se toman cerca de donde llegan los datos. La nube aporta elasticidad, almacenamiento duradero, publicación y analítica; no debe estar en el camino crítico de la alarma.
* Se elige **AWS** como referencia (el diseño es transferible a Google Cloud o Azure con servicios equivalentes). No existe región en Colombia: la más cercana es São Paulo (`sa-east-1`), con latencia mayor y un tema de residencia de datos que se discute en (f).

## Diagrama

```mermaid
flowchart LR
  subgraph CAMPO["Campo (estaciones)"]
    EST["Sensores + datalogger<br/>buffer local 7 días"]
  end

  subgraph ONPREM["On-premise (Torre SIATA / centro de datos)"]
    GW["Receptor de telemetría<br/>(MQTT / HTTPS / satélite)"]
    BUF["Buffer persistente local<br/>(cola + almacenamiento)"]
    QCL["QC en línea (etapas 1-4)<br/>reglas versionadas"]
    ALR["Motor de alertas y modelos<br/>operación crítica"]
    DBL["Base de series 'caliente'<br/>(últimos 30-90 días)"]
  end

  subgraph CLOUD["Nube (AWS, sa-east-1 + réplica)"]
    ING["Ingesta: Kinesis / MSK<br/>o SQS + Lambda"]
    RAW[("S3 · capa CRUDA<br/>JSON/CSV inmutable<br/>Object Lock")]
    VAL[("S3 · capa VALIDADA<br/>Parquet, partición<br/>variable/año/mes/día")]
    PRO[("S3 · capa PRODUCTO<br/>agregados, datasets abiertos")]
    ORQ["Orquestación: Airflow (MWAA)<br/>o Dagster + jobs idempotentes"]
    CAL["Repositorio de calidad<br/>catálogo (Glue/DataHub)<br/>reglas en Git · linaje"]
    QRY["Athena / DuckDB<br/>consultas analíticas"]
    API["API pública + portal<br/>API Gateway/ECS + CDN"]
    OBS["Observabilidad<br/>CloudWatch · Grafana"]
  end

  USR["Ciudadanos · gestores del riesgo<br/>investigadores · desarrolladores"]

  EST -->|minuto a minuto| GW --> BUF --> QCL
  QCL --> ALR
  QCL --> DBL
  BUF -.->|replicación asíncrona| ING --> RAW
  RAW --> ORQ --> VAL --> PRO
  CAL --- ORQ
  CAL --- VAL
  VAL --> QRY
  PRO --> API --> USR
  ALR -->|alertas, SMS, app, sirenas| USR
  ONPREM -.->|métricas de salud| OBS
  CLOUD -.-> OBS
  OBS -.->|alerta de estación caída| ONPREM
```

**Idea central:** el *camino crítico* (estación → receptor → QC en línea → alerta) vive **on-premise** y funciona aunque se caiga internet. La nube recibe una réplica asíncrona y se encarga de la *memoria larga*, el reprocesamiento, el repositorio de calidad y la publicación.

---

## (a) Modelos de servicio y de despliegue

| Concepto | Definición breve | Uso en SIATA |
|---|---|---|
| **IaaS** | Máquinas, red y almacenamiento virtuales; el cliente administra SO y software. | Solo donde hay software propio específico (receptor de telemetría, modelos numéricos). |
| **PaaS** | La plataforma gestiona infraestructura y runtime (bases de datos, colas, contenedores, orquestadores). | **Modelo preferido** para la cadena de datos: reduce operación y errores. |
| **SaaS** | Aplicación lista para usar. | Herramientas de apoyo (catálogo de datos, monitoreo, correo/SMS) cuando no sean el núcleo. |
| **Nube pública** | Recursos compartidos de un proveedor. | Almacenamiento duradero, analítica, publicación. |
| **Nube privada / on-premise** | Infraestructura dedicada propia. | Adquisición, QC en línea, alertas. |
| **Híbrida** | Combinación con orquestación entre ambas. | **Modelo elegido.** |

**Elección: híbrida, con PaaS en la nube.** Razones: (1) las alertas son críticas y no pueden depender de un enlace externo (*fail-operational* en local); (2) la nube resuelve mejor durabilidad, respaldo, escalamiento de la publicación abierta y reprocesamiento masivo; (3) evita comprar capacidad para picos que ocurren raramente (picos de consulta en emergencias); (4) permite una salida controlada del proveedor, porque lo local sigue operando sin él.

## (b) Capas de almacenamiento y formatos

| Capa | Contenido | Formato y organización | Política |
|---|---|---|---|
| **Cruda (*bronze*)** | Mensajes tal como llegan (con hora de recepción y huella `sha256`). | Archivos JSON/CSV comprimidos (`.gz`/`.zst`), un prefijo por `red/estacion/fecha`. | **Inmutable** (*Object Lock* modo gobernanza), versionada, retención larga (≥ 10 años o según norma). |
| **Validada (*silver*)** | Observaciones regularizadas, con banderas por prueba y metadatos de la estación (unión con el catálogo). | **Parquet** columnar con compresión `zstd`, particionado por `variable / año / mes / día` (no por estación: hay cientos y se generarían demasiados archivos pequeños), ordenado por `codigo, fecha_hora`. Formato de tabla abierto (Apache Iceberg o Delta) para *time travel* y control de versión. | Se puede reconstruir por completo desde la cruda. |
| **Producto (*gold*)** | Agregados horarios/diarios, indicadores de calidad, conjuntos para datos abiertos, tiles, extractos para modelos. | Parquet, CSV de descarga con diccionario, NetCDF-CF para series gridded. | Versionada con **número de versión del algoritmo de calidad** en cada archivo. |

Los archivos pequeños se compactan por lotes (objetivo ~128-512 MB por archivo) para que las consultas sean eficientes.

## (c) Orquestación, cómputo y reprocesamiento

* **Orquestación:** Airflow gestionado (MWAA) o Dagster, con DAG por red de sensores. Los disparos son por evento (llegada de archivo) y por calendario (horario/diario).
* **Cómputo:** QC en línea sobre flujos pequeños con funciones sin servidor (Lambda) o contenedores; trabajos por lotes (reprocesamiento, indicadores mensuales) en contenedores *spot*/ECS o Spark/Glue solo si el volumen lo exige.
* **Idempotencia:** cada tarea recibe como parámetros la ventana `[inicio, fin)`, la **versión del código y de las reglas**; escribe en una ruta determinada por esos parámetros (por ejemplo `.../variable=t/fecha=2026-04-30/v=1.3.0/`) y **reemplaza la partición completa de forma atómica** (escritura a una ruta temporal y *commit*). Re-ejecutar la misma ventana con el mismo código da el mismo resultado; no se suma ni se duplica.
* **Reprocesamiento:** cuando cambia una regla o se corrige un metadato, se lanza el DAG para el rango afectado: lee la capa cruda, produce una nueva versión de la validada y de los productos, y deja la anterior disponible (linaje y reversibilidad). Los datos tardíos (reenvío del buffer de una estación) activan el reprocesamiento solo de las particiones afectadas.

## (d) Modelo híbrido: qué va dónde

| Componente | On-premise | Nube | Justificación |
|---|---|---|---|
| **Adquisición y buffer local en estación o centro de datos** | **Sí** (principal). Buffer de 7 días en el datalogger y cola persistente en el receptor. | Réplica asíncrona de los mensajes. | La ingesta no puede perderse si cae el enlace; el buffer permite recuperar datos al restablecerse. Es el punto de entrada de la cadena crítica. |
| **Datos crudos históricos** | Copia reciente (30-90 días) para consulta rápida y operación. | **Archivo completo, inmutable**, con replicación a otra región. | La nube ofrece durabilidad (11 nueves), bajo costo por GB y respaldo geográfico; lo local mantiene lo útil para operación. |
| **Validación y control de calidad** | **QC en línea (etapas 1-4)**, para alimentar la alerta con latencia de segundos. | **QC completo (incluye espacial y estadístico)** y reprocesamiento por lotes. | La alerta no puede esperar una prueba que requiere muchas estaciones o histórico largo; el QC pesado y retrospectivo es elástico y se lleva a la nube. |
| **Repositorio de calidad (catálogo, banderas, reglas)** | Réplica de solo lectura de las reglas vigentes. | **Fuente de verdad** (catálogo, diccionario, linaje, indicadores). | Es un servicio de gobierno y consulta, con poca latencia crítica; en la nube se versiona con Git y se comparte con los equipos. |
| **Publicación para usuarios (API, datos abiertos)** | No (solo respaldo interno para emergencia). | **Sí**, con CDN, caché y autoescalamiento. | Los picos de demanda en emergencias no deben afectar a la red operativa; separa la superficie de ataque pública de la red crítica. |
| **Modelos y alertas de operación crítica** | **Sí.** | Entrenamiento, experimentación, simulaciones; réplica "tibia" (*warm standby*). | El camino de alerta debe funcionar con el enlace caído. Lo no urgente (entrenar modelos, pronósticos largos) aprovecha la nube. |

**Sincronización.** Replicación asíncrona **del buffer on-premise hacia la nube** (cola/stream con *at-least-once* y deduplicación por clave `codigo+fecha_hora+huella`), y **de reglas y catálogo desde la nube hacia on-premise** (paquete versionado y firmado que se despliega por CI/CD). Las diferencias se auditan con una conciliación diaria (conteos y sumas de verificación por partición).

**Continuidad operativa.**

* *Cae el enlace:* la operación sigue on-premise; el buffer acumula; al volver, se reenvía sin pérdida (idempotente) y se reprocesa. La publicación abierta se sirve desde la nube con el último dato recibido y un **aviso visible de desactualización**.
* *Cae el proveedor o la región:* la réplica en otra región atiende la publicación; la operación crítica no se ve afectada. Se prueba mediante simulacros semestrales (*game days*).
* *Cae el sitio on-premise:* conmutación a un sitio secundario o a la nube en modo "tibio" con los datos más recientes y las reglas. Es la situación más costosa y se documenta con un plan de contingencia (*runbook*) ensayado.

## (e) Repositorio de calidad en la nube

| Elemento | Cómo se dispone |
|---|---|
| **Catálogo de datos** | Servicio de catálogo (AWS Glue Data Catalog, con DataHub/OpenMetadata si se necesita interfaz de descubrimiento): un registro por conjunto, estación y variable, con descripción, responsable, frecuencia, licencia y esquema. Perfil ISO 19115 / WIGOS exportable. |
| **Diccionario de variables y banderas** | Archivo YAML/JSON versionado en Git (variable, unidad, resolución, rango, código de calidad y significado, centinelas) y publicado como página y como endpoint de la API. Es la única fuente de la que leen las pruebas y los usuarios. |
| **Reglas de validación versionadas** | Repositorio Git con reglas declarativas y pruebas automáticas; cada versión tiene número semántico y se registra en cada registro validado (`version_reglas`). |
| **Linaje** | Cada partición guarda: versión del código, versión de reglas, ruta de la entrada cruda y huella. Eventos con OpenLineage/OpenMetadata o con las propias tablas de metadatos de Iceberg. |
| **Indicadores de calidad** | Tabla `indicadores_calidad` (estación, variable, ventana, I1, I2, I3, semáforo, versión de reglas), alimentada por el orquestador y consultada por el tablero. |
| **Salidas al usuario** | API REST (OpenAPI) con paginación y filtros por estación/variable/rango, devolviendo valor, bandera y versión; descargas en lote (Parquet/CSV) con licencia y diccionario; datos abiertos publicados en datos.gov.co o catálogo propio. |
| **Control de acceso por rol** | Roles IAM/OIDC: *público anónimo* (productos abiertos con límite de uso), *investigador* (crudo validado con registro), *operador* (todo menos escritura en crudo), *administrador de calidad* (escritura en reglas y banderas), *auditor* (solo lectura de logs). Principio de mínimo privilegio. |
| **Retención** | Cruda: larga (≥ 10 años, a fijar con el área jurídica y la normativa de archivo); validada y producto: indefinida, con niveles de almacenamiento (acceso frecuente → poco frecuente → archivo) según uso. |
| **Respaldo y recuperación ante desastres** | Replicación entre regiones del almacenamiento (la capa cruda con *Object Lock*), versionado, copias de la base del catálogo y del código en el repositorio. Metas: ver tabla siguiente. |

**Metas de recuperación (propuestas):**

| Componente | RPO (pérdida máxima de datos) | RTO (tiempo máximo de recuperación) |
|---|---|---|
| Cadena crítica de alerta (on-premise) | ~ 0 (el buffer del datalogger recupera lo transmitido) | ≤ 15 min (conmutación al secundario) |
| Capa cruda en nube | ≤ 5 min (replicación) | ≤ 1 h |
| Repositorio de calidad (catálogo, reglas) | ≤ 1 h | ≤ 4 h |
| API pública y portal | No aplica (se regenera) | ≤ 1 h |

## (f) Seguridad y cumplimiento

* **Identidades:** autenticación federada (SSO/OIDC) con MFA para personas; **roles de servicio** con credenciales de corta duración, nunca llaves estáticas en código. Secretos en un gestor (AWS Secrets Manager / Vault).
* **Cifrado:** en tránsito (TLS 1.2+; MQTT/HTTPS con certificados por estación o dispositivo) y en reposo (KMS, claves gestionadas por el cliente para la capa cruda).
* **Mínimo privilegio y segmentación:** red de operación crítica aislada de la superficie pública; la API pública solo lee de la capa producto.
* **Normativa colombiana aplicable:** la **Ley 1581 de 2012** y su reglamentación (Decreto 1377 de 2013, compilado en el Decreto 1074 de 2015) rigen el **tratamiento de datos personales** —en la práctica, los datos de usuarios registrados en el portal y de colaboradores comunitarios (ciudadanos científicos), no los datos meteorológicos de la estación— y exigen finalidad, minimización y autorización. La **Ley 1712 de 2014** (transparencia y acceso a la información pública) respalda la publicación abierta; la **Ley 1523 de 2012** (Sistema Nacional de Gestión del Riesgo) enmarca el papel de las alertas. Se deben revisar las transferencias internacionales (los datos de usuarios viajan a una región fuera de Colombia) con asesoría jurídica. *Esto es una orientación técnica, no una opinión jurídica.*
* **Auditoría:** CloudTrail activo y registros inmutables, y revisión periódica de permisos.

## (g) Observabilidad

* **Métricas por estación:** último dato recibido (*heartbeat*), latencia, completitud en ventana móvil, tasa de fallo de reglas (I1 e I2 casi en tiempo real). Se publican como serie en Prometheus/CloudWatch y en un tablero (Grafana).
* **Alertas ante falla de estación:** si no llega dato durante N intervalos (p. ej., 5 min en la red por minuto) se abre un ticket y se avisa a mantenimiento; si la estación es crítica (nivel de río con alerta activa) la escalada es inmediata (llamada). La alerta de "estación sin datos" debe distinguirse de "enlace caído de todo un grupo" (causa común) para no inundar con avisos.
* **Observabilidad del pipeline:** trazas y logs estructurados, tamaños de cola, retraso de los DAG, tasa de reintentos, discrepancias de conciliación on-premise ↔ nube, y alarmas de *drift* de calidad (caída de I3).
* **Meta-vigilancia:** un componente externo e independiente que comprueba que el propio sistema de monitoreo está vivo (*dead man's switch*).

## (h) Costos

**Estimación cualitativa:**

| Rubro | Peso relativo | Comentario |
|---|---|---|
| Almacenamiento | Bajo | Volumen modesto; el archivo en niveles fríos es barato. |
| Cómputo (QC, reprocesamiento, orquestador) | Medio | El orquestador gestionado y la base del catálogo son costos fijos; los lotes son variables. |
| Red y **salida de datos (*egress*)** | **Medio-alto y variable** | La entrada es gratuita; la salida a internet y entre regiones se cobra. Una API pública abierta con descargas masivas puede disparar el costo. |
| Observabilidad (logs y métricas) | Medio | Los logs de alto volumen son un costo oculto frecuente. |
| Personal y operación | **El mayor** | Suele superar el costo de la infraestructura; la preferencia por PaaS reduce horas de operación. |

**Tres decisiones para controlarlo:**

1. **Controlar el *egress*:** servir la publicación pública detrás de un CDN con caché agresiva; ofrecer descargas masivas como archivos Parquet precalculados (una vez, con *requester pays* o solicitud con registro para volúmenes grandes) y limitar la tasa de la API; mantener cómputo y almacenamiento en la misma región para evitar transferencias entre regiones.
2. **Formato y niveles de almacenamiento:** Parquet + `zstd` + particionado por variable/fecha (las consultas leen solo lo necesario) y políticas de ciclo de vida (cruda caliente 90 días → acceso poco frecuente → archivo). Evitar millones de archivos pequeños (costo por solicitud).
3. **Cómputo efímero y con presupuesto:** trabajos por lotes en instancias *spot*/sin servidor que escalan a cero; alertas de presupuesto y etiquetado de costos por red de sensores (*cost allocation tags*) con revisión mensual.

## (i) Infraestructura como código y despliegue continuo

* **IaC:** Terraform (o CDK) en un repositorio propio; cuentas separadas por entorno (dev/stage/prod); módulos reutilizables; estado remoto bloqueado; revisión obligatoria en *pull request* con `terraform plan` comentado automáticamente; detección de *drift*.
* **CI/CD:** GitHub Actions (u otro) con autenticación OIDC (sin llaves estáticas): lint, pruebas unitarias de las reglas de calidad y pruebas de contrato de la API, análisis de seguridad (dependencias, secretos, IaC), construcción de imágenes con firma, despliegue a *dev* automático, a *stage* con pruebas de humo y a *prod* con aprobación manual y estrategia *canary*/reversa rápida.
* **Despliegue de reglas:** las reglas y el diccionario se publican como paquete versionado y firmado, y se distribuyen a la nube y al sitio on-premise con la misma canalización, para que ambos entornos apliquen siempre la misma versión.
* **Pruebas de caos y simulacros:** corte del enlace, pérdida de una zona y recuperación de respaldo, ejecutados de forma periódica y documentados.
