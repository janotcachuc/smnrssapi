# SMN Alerts API

## Descripción general

`smn-alerts-api` es un microservicio en Flask listo para producción que ingiere alertas meteorológicas desde el feed CAP RSS oficial del Servicio Meteorológico Nacional (SMN), las almacena en SQLite y las expone mediante una API REST.

El servicio utiliza únicamente el feed RSS público oficial:

`https://ssl.smn.gob.ar/feeds/CAP/rss_alertaCAP_nuevo.xml`

Cada item del RSS apunta a un documento CAP XML. La aplicación descarga esos archivos CAP, extrae los campos relevantes de la alerta, los guarda en SQLite y clasifica automáticamente las alertas que afectan regiones configuradas de la Provincia de Buenos Aires.

## Sistema de alertas CAP del SMN

El SMN publica alertas meteorológicas en formato CAP (Common Alerting Protocol). El feed RSS funciona como índice de documentos de alerta, y cada item enlaza a un XML CAP con los metadatos completos, vigencia, descripción y áreas geográficas afectadas.

Este proyecto consume el RSS, descarga los documentos CAP XML, parsea el namespace `urn:oasis:names:tc:emergency:cap:1.2` y mantiene una copia local consultable vía API.

## Características

- Ingesta del feed CAP RSS oficial del SMN
- Parseo de XML CAP con manejo de namespaces
- Cruce geoespacial con `data/partidos.geojson` para detectar partidos afectados
- Cruce geoespacial con `data/localidades.geojson` para detectar localidades afectadas
- Persistencia en SQLite con protección ante duplicados
- API REST para consultar alertas totales, activas y filtradas por Buenos Aires
- Detección automática de regiones de la Provincia de Buenos Aires usando `areaDesc`
- Despliegue con Docker y Docker Compose en servidores Ubuntu
- Persistencia de la base de datos mediante volumen Docker
- Licencia y atribución explícita para contenidos reutilizados del SMN

## Estructura del proyecto

```text
smn-alerts-api/
├── app.py
├── docker-compose.yaml
├── Dockerfile
├── README.md
├── requirements.txt
├── app/
│   ├── app.py
│   ├── config.py
│   ├── database.py
│   └── ingest_alerts.py
├── data/
│   └── alerts.db
├── models/
│   └── schema.sql
└── utils/
    ├── ba_regions.py
    └── cap_parser.py
```

## Base de datos

La aplicación crea y mantiene una base SQLite en:

`/app/data/alerts.db`

Nombre de la tabla:

`cap_alerts`

Campos almacenados:

- `identifier`
- `sent`
- `onset`
- `expires`
- `event`
- `headline`
- `description`
- `instruction`
- `areas`
- `polygons`
- `cap_url`
- `raw_xml`
- `ba_region`
- `ba_partidos`
- `ba_localidades`
- `created_at`

Las columnas `areas`, `polygons`, `ba_partidos` y `ba_localidades` se almacenan como cadenas serializadas en JSON.

## Detección de partidos, localidades y regiones de Buenos Aires

El servicio utiliza dos fuentes para ubicar mejor una alerta dentro de la Provincia de Buenos Aires:

- Intersección geométrica entre el `polygon` del CAP y los límites de `data/partidos.geojson`
- Texto de `areaDesc` como respaldo cuando no hay coincidencias geométricas

Cuando detecta intersección con el GeoJSON, guarda los partidos alcanzados en `ba_partidos`.
Cuando detecta puntos de localidades dentro del polígono CAP, guarda las localidades alcanzadas en `ba_localidades`.

Además asigna una región agregada usando estos valores:

- `sudoeste`
- `oeste`
- `centro`
- `sur_costa`

Si no se detecta ningún partido configurado, `ba_region` se guarda como `NULL`.

## API REST

### `GET /`

Devuelve el estado del servicio.

Respuesta de ejemplo:

```json
{
  "service": "smn-alerts-api",
  "status": "running"
}
```

### `GET /update`

Ejecuta la actualización del RSS y la sincronización de documentos CAP.

Ejemplo:

```bash
curl http://localhost:5080/update
```

Respuesta de ejemplo:

```json
{
  "status": "updated"
}
```

### `GET /alerts`

Devuelve todas las alertas ordenadas de la más nueva a la más antigua.

Ejemplo:

```bash
curl http://localhost:5080/alerts
```

Respuesta de ejemplo:

```json
[
  {
    "identifier": "urn:oid:2.49.0.1.32.0.2026.03.11.20.53.58",
    "sent": "2026-03-11T20:53:58-03:00",
    "onset": "2026-03-14T15:00:00-03:00",
    "expires": "2026-03-14T20:59:59-03:00",
    "event": "Tormentas",
    "headline": "Tormentas",
    "areas": [],
    "partidos": [],
    "localidades": [],
    "cap_url": "https://ssl.smn.gob.ar/feeds/CAP/cap_salida/CAP_20260311205445_Tormenta_Llanura_alertas_10.xml",
    "ba_region": null,
    "active": true
  }
]
```

### `GET /alerts/active`

Devuelve solo las alertas cuya fecha de expiración es mayor al momento actual.

Ejemplo:

```bash
curl http://localhost:5080/alerts/active
```

### `GET /alerts/buenos-aires`

Devuelve las alertas con `ba_region IS NOT NULL`.

Ejemplo:

```bash
curl http://localhost:5080/alerts/buenos-aires
```

### `GET /alerts/buenos-aires/<region>`

Valores válidos para `region`:

- `sudoeste`
- `oeste`
- `centro`
- `sur_costa`

Ejemplo:

```bash
curl http://localhost:5080/alerts/buenos-aires/sudoeste
```

### `GET /alerts/partido/<partido>`

Devuelve alertas que intersectan exactamente con el partido indicado.

Ejemplo:

```bash
curl "http://localhost:5080/alerts/partido/Bahía Blanca"
```

### `GET /alerts?partido=<partido>`

También se puede filtrar el endpoint general por nombre de partido.

Ejemplo:

```bash
curl "http://localhost:5080/alerts?partido=Tandil"
```

### `GET /alerts/localidad/<localidad>`

Devuelve alertas cuyo polígono CAP contiene la localidad indicada.

Ejemplo:

```bash
curl "http://localhost:5080/alerts/localidad/América"
```

### `GET /alerts?localidad=<localidad>`

También se puede filtrar el endpoint general por nombre de localidad.

Ejemplo:

```bash
curl "http://localhost:5080/alerts?localidad=General Villegas"
```

### `GET /partidos`

Devuelve el listado de partidos disponibles en el catálogo geográfico de Buenos Aires.

Ejemplo:

```bash
curl "http://localhost:5080/partidos"
```

### `GET /localidades`

Devuelve el listado de localidades disponibles en el catálogo geográfico de Buenos Aires.

Ejemplo:

```bash
curl "http://localhost:5080/localidades"
```

## Instalación en Ubuntu

Cloná el repositorio y levantá el servicio con Docker Compose:

```bash
git clone <url-del-repositorio> smn-alerts-api
cd smn-alerts-api
docker compose -f docker-compose.yaml build
docker compose -f docker-compose.yaml up -d
```

La API quedará disponible en:

`http://localhost:5080`

## Despliegue con Docker

### Dockerfile

El contenedor:

- Usa `python:3.11-slim`
- Instala dependencias desde `requirements.txt`
- Copia el código a `/app`
- Expone el puerto `5080`
- Inicia el servicio con `python app.py`

### Docker Compose Público

La configuración pública incluida en `docker-compose.yaml` incluye:

- `smn-alerts` como backend Flask expuesto solo dentro de la red Docker
- `nginx` como reverse proxy publicado en `80:80`
- `smn-alerts-updater` para actualizar internamente cada 5 minutos
- Montaje de volumen `./data:/app/data`
- Política de reinicio `unless-stopped`

## Despliegue con Nginx en Docker

El proyecto incluye una variante de despliegue con Nginx corriendo también en Docker dentro de la red `red-web`.

Componentes:

- `smn-alerts`: backend Flask
- `nginx`: reverse proxy con caché y rate limiting
- `smn-alerts-updater`: actualizador interno cada 5 minutos

En este esquema:

- el backend no se publica directamente al host
- Nginx expone el servicio HTTP
- `/update` no queda accesible públicamente
- la actualización periódica se realiza desde el contenedor `smn-alerts-updater`

## Límites y protecciones configurables

La configuración Nginx incluida en `deploy/nginx/` define protecciones pensadas para este servicio, donde la información no cambia con alta frecuencia.

Valores actuales:

- Límite por IP: `1 request por minuto`
- Tolerancia de ráfaga: `burst=2`
- Caché de respuestas `200`: `60 segundos`
- Caché de respuestas `404`: `30 segundos`
- Frecuencia de actualización interna: `300 segundos` (`5 minutos`)

Advertencias:

- Si los clientes legítimos hacen consultas muy seguidas, `1r/m` puede resultar demasiado estricto.
- Si el servicio se consulta desde un backend, un frontend con muchos usuarios detrás de la misma IP o una oficina con NAT, el rate limit por IP puede afectar a varios usuarios al mismo tiempo.
- La caché de `60 segundos` implica que algunos clientes pueden recibir datos con hasta un minuto de antigüedad aunque ya exista una actualización más reciente en la base.
- Si cambiás la frecuencia del actualizador interno, conviene revisar también el tiempo de caché y el rate limit para mantener coherencia.
- El endpoint `/update` está bloqueado hacia el exterior en la configuración Nginx incluida.

Archivos relevantes:

- `deploy/nginx/nginx.conf`
- `deploy/nginx/smn-alerts-http.conf`
- `deploy/nginx/smn-alerts-server.conf`

## Persistencia de datos

La base SQLite se guarda en `/app/data/alerts.db` dentro del contenedor.

Como Docker Compose monta:

```text
./data:/app/data
```

la base de datos persiste en el host Ubuntu aunque el contenedor sea recreado.

## Actualización automática

La variante pública con `docker-compose.yaml` ya incluye el contenedor `smn-alerts-updater`, que ejecuta la actualización cada `5 minutos` dentro de la red Docker.

Si en otro entorno decidís no usar ese contenedor y preferís un cron externo, podés ejecutar la actualización contra el backend o contra un endpoint interno no expuesto públicamente.

## Manejo de errores

El servicio maneja:

- Fallas al descargar el RSS
- Fallas al descargar documentos CAP XML
- Errores de parseo XML
- Alertas duplicadas mediante `INSERT OR IGNORE`

Si falla un documento CAP, la ingesta continúa con los demás.

## Licencia

El código fuente de este proyecto se distribuye bajo licencia `MIT`.

Archivos relacionados:

- `LICENSE`
- `NOTICE`

## Atribución al SMN

Este servicio consume contenidos públicos del Servicio Meteorológico Nacional (SMN), incluyendo el feed CAP RSS y los documentos CAP XML enlazados desde ese feed.

La atribución mínima recomendada al reutilizar información obtenida por este proyecto es:

`Fuente: Servicio Meteorológico Nacional (SMN), República Argentina.`

Referencias oficiales consultadas para la licencia del contenido del SMN:

- `https://repositorio.smn.gob.ar/community-list`
- `https://repositorio.smn.gob.ar/handle/20.500.12160/2622`

Nota:

- Los contenidos originales del SMN conservan su atribución y licencia `Creative Commons Reconocimiento 2.5 Argentina`.
- Este proyecto no representa una afiliación oficial con el SMN.

## Autoría

Autores del proyecto:

- Alejandro Ricardo Tcachuc (`janotkutn@gmail.com`)
- Codex

## Notas de implementación

- El esquema de base de datos se crea automáticamente al iniciar.
- Las alertas sin bloque `info` se ignoran.
- Si existen múltiples nodos `area`, se concatenan para clasificar y se serializan para almacenar.
- La API devuelve `areas` y `partidos` como arreglos JSON decodificados desde las cadenas almacenadas.
- La detección de partidos usa intersección geométrica entre el polígono CAP y `data/partidos.geojson`.
- La detección de localidades usa point-in-polygon con `data/localidades.geojson`.

## Uso rápido

```bash
curl http://localhost:5080/
curl http://localhost:5080/update
curl http://localhost:5080/alerts
curl http://localhost:5080/alerts/active
curl http://localhost:5080/alerts/buenos-aires
curl http://localhost:5080/alerts/buenos-aires/centro
curl "http://localhost:5080/alerts/partido/Olavarría"
curl "http://localhost:5080/alerts?partido=Necochea"
curl "http://localhost:5080/alerts/localidad/América"
curl "http://localhost:5080/alerts?localidad=General Villegas"
curl "http://localhost:5080/partidos"
curl "http://localhost:5080/localidades"
```
