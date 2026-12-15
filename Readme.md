# POS Cafetería — Documentación del proyecto

Aplicación web de punto de venta para una cafetería. Se compone de cuatro contenedores Docker: base de datos MySQL, API en FastAPI, phpMyAdmin y una página web estática servida con Nginx.

**Índice**

1. [Archivo `docker-compose.yml`](#1-archivo-docker-composeyml)
2. [La base de datos](#2-la-base-de-datos)
3. [Archivo `main.py`](#3-archivo-mainpy)
4. [La página web](#4-la-página-web)
5. [El CRUD de productos](#5-el-crud-de-productos)
6. [Cómo se relaciona el CRUD con las consultas](#6-cómo-se-relaciona-el-crud-con-las-consultas)
7. [Las 10 consultas](#7-las-10-consultas)
8. [Integrantes del equipo](#integrantes-del-equipo)

---

## 1. Archivo `docker-compose.yml`

Define los servicios que se levantan juntos. Para iniciar todo:

```bash
docker compose up -d --build
```

### 1.1 Servicios

| Servicio | Imagen | Contenedor | Función |
|---|---|---|---|
| `db` | `mysql:8.4` | `cafeteria_db` | Base de datos MySQL. |
| `api` | construida con `build: .` (usa el `Dockerfile`) | `cafeteria_api` | API REST en FastAPI (`main.py`). |
| `phpmyadmin` | `phpmyadmin:latest` | `cafeteria_phpmyadmin` | Administración visual de la base de datos. |
| `web` | `nginx:alpine` | `estudiantes_web` | Sirve la página (HTML + JS) desde la carpeta `./web`. |

> Nota: el contenedor de `web` se llama `estudiantes_web`, nombre heredado de otro proyecto. No afecta el funcionamiento; si se desea, puede renombrarse a `cafeteria_web`.

### 1.2 Puertos: cuál se cambia y cuál es el interno

En cada línea `ports` el formato es:

```
"PUERTO_EXTERNO:PUERTO_INTERNO"
```

- **Puerto externo (izquierda):** el que se usa desde el navegador o desde la computadora. **Es el que se puede cambiar.**
- **Puerto interno (derecha):** el puerto en el que escucha el programa dentro del contenedor. **No se cambia** (a menos que se cambie también la configuración del programa).

| Servicio | Línea en el compose | Externo (se puede cambiar) | Interno (fijo) | Dirección de acceso |
|---|---|---|---|---|
| `db` | `"3308:3306"` | 3308 | 3306 | `localhost:3308` (clientes SQL externos) |
| `api` | `"8000:8000"` | 8000 | 8000 | <http://localhost:8000> (documentación automática en `/docs`) |
| `phpmyadmin` | `"8081:80"` | 8081 | 80 | <http://localhost:8081> |
| `web` | `"8080:80"` | 8080 | 80 | <http://localhost:8080> |

Ejemplo: para abrir la página en el puerto 9000 se cambia solo el número de la izquierda:

```yaml
  web:
    ports:
      - "9000:80"   # externo 9000 -> interno 80
```

**Dónde debe coincidir el puerto interno.** Los contenedores se comunican entre sí por la red interna de Docker, usando el nombre del servicio y el puerto **interno**:

```yaml
  api:
    environment:
      DB_HOST: db        # nombre del servicio, no localhost
      DB_PORT: "3306"    # puerto INTERNO de MySQL (no 3308)
  phpmyadmin:
    environment:
      PMA_HOST: db
      PMA_PORT: "3306"   # puerto INTERNO de MySQL (no 3308)
```

Por eso, aunque se cambie `3308` por otro número, `DB_PORT` y `PMA_PORT` se mantienen en `3306`.

**Si se cambia el puerto de la página web** (por ejemplo de 8080 a 9000), también hay que actualizar la lista de orígenes permitidos (CORS) en `main.py`, de lo contrario el navegador bloqueará las peticiones a la API (ver sección 3.2). Si se cambia el puerto de la API (8000), debe actualizarse la dirección a la que llama el JavaScript de la carpeta `web`.

### 1.3 Variables de entorno (`environment`)

| Servicio | Variable | Valor | Para qué sirve |
|---|---|---|---|
| `db` | `MYSQL_ROOT_PASSWORD` | `rootpass` | Contraseña del usuario administrador. |
| `db` | `MYSQL_DATABASE` | `cafeteria_db` | Base de datos que se crea al iniciar. |
| `db` | `MYSQL_USER` / `MYSQL_PASSWORD` | `appuser` / `apppass` | Usuario que usa la aplicación. |
| `api` | `DB_HOST` | `db` | Servidor de base de datos (nombre del servicio). |
| `api` | `DB_PORT` | `3306` | Puerto interno de MySQL. |
| `api` | `DB_USER` / `DB_PASSWORD` / `DB_NAME` | `appuser` / `apppass` / `cafeteria_db` | Credenciales y base de datos para conectarse. |
| `phpmyadmin` | `PMA_HOST`, `PMA_PORT`, `PMA_USER`, `PMA_PASSWORD` | `db`, `3306`, `appuser`, `apppass` | Conexión automática a la base de datos. |

### 1.4 Volúmenes (`volumes`)

| Servicio | Volumen | Explicación |
|---|---|---|
| `db` | `cafeteria_data:/var/lib/mysql` | Guarda los datos de MySQL aunque el contenedor se elimine. |
| `db` | `./db/init.sql:/docker-entrypoint-initdb.d/init.sql:ro` | Script SQL que crea las tablas y los datos iniciales (ver sección 2). Solo se ejecuta la **primera vez**, cuando el volumen está vacío. |
| `db` | `./db/charset.cnf:/etc/mysql/conf.d/charset.cnf:ro` | Configuración de caracteres (acentos y ñ). |
| `api` | `./app:/code/app` | Enlaza el código local con el contenedor para ver los cambios sin reconstruir la imagen. |
| `web` | `./web:/usr/share/nginx/html:ro` | Carpeta de la página web; `:ro` significa solo lectura. |

Para reiniciar la base de datos desde cero (volver a ejecutar `init.sql`):

```bash
docker compose down -v
docker compose up -d --build
```

### 1.5 Orden de arranque (`healthcheck` y `depends_on`)

1. `db` ejecuta una comprobación de salud con `mysqladmin ping`.
2. `api` y `phpmyadmin` esperan con `condition: service_healthy` hasta que MySQL responda.
3. `web` espera a que `api` haya iniciado.

Valores numéricos de la comprobación: `interval: 5s` (cada cuánto se revisa), `timeout: 5s` (tiempo máximo por revisión) y `retries: 10` (intentos antes de marcarlo como fallido). Con estos valores MySQL dispone de unos 50 segundos para quedar listo.

### 1.6 Datos numéricos que pueden cambiarse por variables

Los puertos y los tiempos del `healthcheck` pueden sustituirse por variables con la sintaxis `${VARIABLE:-valor_por_defecto}`. Las variables se definen en un archivo `.env` junto al `docker-compose.yml`.

Archivo `.env`:

```env
DB_HOST_PORT=3308
API_PORT=8000
PMA_PORT=8081
WEB_PORT=8080
HEALTH_INTERVAL=5s
HEALTH_RETRIES=10
```

Uso en el `docker-compose.yml`:

```yaml
  db:
    ports:
      - "${DB_HOST_PORT:-3308}:3306"
    healthcheck:
      interval: ${HEALTH_INTERVAL:-5s}
      retries: ${HEALTH_RETRIES:-10}

  api:
    ports:
      - "${API_PORT:-8000}:8000"

  phpmyadmin:
    ports:
      - "${PMA_PORT:-8081}:80"

  web:
    ports:
      - "${WEB_PORT:-8080}:80"
```

Así, para cambiar un puerto basta con editar el `.env`, sin tocar el compose. Los puertos internos (3306, 8000, 80) se mantienen fijos.

---

## 2. La base de datos

El proyecto usa **MySQL 8.4** con la base de datos `cafeteria_db`. Sus tablas y datos iniciales se crean con el archivo `db/init.sql`, que el contenedor `db` ejecuta **una sola vez**, la primera vez que arranca con el volumen vacío (ver sección 1.4). La base tiene **5 tablas**.

Se puede consultar de dos formas: con phpMyAdmin en <http://localhost:8081> o con un cliente SQL externo en `localhost:3308` (usuario `appuser`, contraseña `apppass`).

### 2.1 Modelo entidad-relación

![Modelo entidad-relación de cafeteria_db](imagenes/modelo-er.png)

Cómo leer el diagrama:

1. Cada recuadro es una tabla. El ícono de llave marca la llave primaria (`id`) y, en `categorias` y `clientes`, los campos únicos (`nombre` y `telefono`).
2. Cada línea une una llave primaria con la llave foránea que la referencia.
3. La línea azul que cruza por detrás de la tabla `pedidos` conecta `productos` con `detalle_pedidos`, no con `pedidos`.

| Línea (color) | Une | Significado |
|---|---|---|
| Rosa | `categorias` — `productos` | Cada producto pertenece a una categoría. |
| Amarilla | `clientes` — `pedidos` | Cada pedido lo hace un cliente (opcional). |
| Verde | `pedidos` — `detalle_pedidos` | Cada pedido tiene uno o varios renglones. |
| Azul | `productos` — `detalle_pedidos` | Cada renglón corresponde a un producto. |

### 2.2 Tablas

**`categorias`** — grupos de productos.

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `INT` | Llave primaria, autoincremental. |
| `nombre` | `VARCHAR(80)` | Obligatorio y único. |
| `activo` | `BOOLEAN` | Por defecto `TRUE`. La API solo lista las categorías activas. |

**`productos`** — artículos a la venta.

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `INT` | Llave primaria, autoincremental. |
| `nombre` | `VARCHAR(120)` | Obligatorio. |
| `precio` | `DECIMAL(10,2)` | Obligatorio. |
| `stock` | `INT` | Obligatorio, por defecto 0. |
| `categoria_id` | `INT` | Obligatorio. Llave foránea a `categorias.id`. |

**`clientes`** — clientes registrados y su programa de puntos.

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `INT` | Llave primaria, autoincremental. |
| `nombre` | `VARCHAR(100)` | Obligatorio. |
| `telefono` | `VARCHAR(20)` | Único. |
| `puntos` | `INT` | Por defecto 0. |

**`pedidos`** — encabezado de cada venta.

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `INT` | Llave primaria, autoincremental (es el folio). |
| `fecha` | `TIMESTAMP` | Por defecto la fecha y hora actuales. |
| `estado` | `ENUM` | `pendiente`, `preparando`, `entregado` o `cancelado`. Por defecto `pendiente`. |
| `metodo_pago` | `ENUM` | `efectivo`, `tarjeta` o `transferencia`. Por defecto `efectivo`. |
| `total` | `DECIMAL(10,2)` | Obligatorio, por defecto 0.00. |
| `cliente_id` | `INT` | Puede ser vacío (`NULL`). Llave foránea a `clientes.id`. |

**`detalle_pedidos`** — renglones (productos) de cada pedido.

| Campo | Tipo | Restricciones |
|---|---|---|
| `id` | `INT` | Llave primaria, autoincremental. |
| `cantidad` | `INT` | Obligatorio, por defecto 1. |
| `precio_unitario` | `DECIMAL(10,2)` | Obligatorio. Precio del producto al momento de la venta. |
| `subtotal` | `DECIMAL(10,2)` | Obligatorio (cantidad × precio unitario). |
| `pedido_id` | `INT` | Obligatorio. Llave foránea a `pedidos.id`. |
| `producto_id` | `INT` | Obligatorio. Llave foránea a `productos.id`. |

### 2.3 Relaciones y reglas de borrado

| Relación | Cardinalidad | Llave foránea | `ON DELETE` | Efecto |
|---|---|---|---|---|
| `categorias` → `productos` | 1 a muchos | `productos.categoria_id` | `RESTRICT` | No se puede eliminar una categoría que tenga productos. |
| `clientes` → `pedidos` | 1 a muchos (opcional) | `pedidos.cliente_id` | `SET NULL` | Al eliminar un cliente, sus pedidos se conservan con el cliente vacío. |
| `pedidos` → `detalle_pedidos` | 1 a muchos | `detalle_pedidos.pedido_id` | `CASCADE` | Al eliminar un pedido, se eliminan sus renglones. |
| `productos` → `detalle_pedidos` | 1 a muchos | `detalle_pedidos.producto_id` | `RESTRICT` | No se puede eliminar un producto que ya se vendió. |

Las cuatro llaves foráneas tienen además `ON UPDATE CASCADE`: si cambia un `id`, el cambio se refleja en las tablas relacionadas.

Puntos importantes del modelo:

1. **`detalle_pedidos` es la tabla intermedia** entre `pedidos` y `productos`: un pedido incluye varios productos y un producto aparece en varios pedidos (relación de muchos a muchos).
2. **`precio_unitario` guarda el precio de la venta.** Si se edita el precio de un producto en el CRUD, los pedidos anteriores no cambian.
3. **`RESTRICT` en `productos`** es la causa del error 400 al eliminar un producto vendido (sección 5.5).
4. **`cliente_id` puede ser `NULL`**, por eso la consulta 6 usa `LEFT JOIN` con `clientes`. En los datos iniciales, los pedidos 12 y 17 no tienen cliente.

### 2.4 Datos iniciales

`init.sql` crea la base con el juego de caracteres `latin1` y carga estos datos de ejemplo, escritos sin acentos:

| Tabla | Registros |
|---|---|
| `categorias` | 6 (Cafe Caliente, Bebidas Frias, Panaderia, Postres, Sandwiches, Tes e Infusiones) |
| `productos` | 23 |
| `clientes` | 10 |
| `pedidos` | 20 (13 entregados, 3 preparando, 2 pendientes, 2 cancelados) |
| `detalle_pedidos` | 39 |

Estos datos numéricos (precios, stock, puntos, cantidades) son solo ejemplos: se pueden modificar en `init.sql` o, para los productos, desde el CRUD. Los umbrales de las consultas (puntos, mínimo de productos, rango de precio) no están escritos en la base de datos, sino que se reciben como variables en la API (sección 7).

---

## 3. Archivo `main.py`

Es la API REST. Usa **FastAPI** para definir las rutas, **Pydantic** para validar los datos de entrada y **PyMySQL** para comunicarse con MySQL. La conexión se obtiene con `get_connection()`, importada desde `app/db.py`.

### 3.1 Estructura

1. **Creación de la app** — `FastAPI(title="POS Cafetería API", version="1.0.0", ...)`. Genera la documentación interactiva en <http://localhost:8000/docs>.
2. **CORS** — permite que la página web llame a la API.
3. **Modelo `ProductoIn`** — define y valida los campos de un producto.
4. **Función `ejecutar_select`** — ejecuta consultas `SELECT` de forma reutilizable.
5. **CRUD de productos** — cinco rutas.
6. **Consultas** — diez rutas `GET` bajo `/consultas/...`.
7. **Categorías** — ruta para llenar el selector del formulario.

### 3.2 CORS (dónde se relaciona con el puerto de la web)

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    ...
)
```

Son los orígenes autorizados a usar la API. El `8080` es el **puerto externo del servicio `web`**: si se cambia en el compose, debe cambiarse también aquí.

### 3.3 Modelo de entrada

```python
class ProductoIn(BaseModel):
    nombre: str
    precio: float
    stock: int
    categoria_id: int
```

Si la petición trae un tipo incorrecto (por ejemplo, texto en `precio`), FastAPI responde con error automáticamente.

### 3.4 Función auxiliar `ejecutar_select`

```python
def ejecutar_select(sql: str, params: tuple = ()):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    finally:
        conn.close()
```

Abre la conexión, ejecuta la consulta, devuelve todas las filas y siempre cierra la conexión (`finally`). Los valores se pasan por separado en `params` y se insertan en los marcadores `%s`; esto son **consultas parametrizadas** y evitan la inyección SQL.

### 3.5 Rutas disponibles

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Mensaje de bienvenida. |
| GET | `/productos` | Lista todos los productos. |
| GET | `/productos/{producto_id}` | Obtiene un producto. |
| POST | `/productos` | Crea un producto. |
| PUT | `/productos/{producto_id}` | Actualiza un producto. |
| DELETE | `/productos/{producto_id}` | Elimina un producto. |
| GET | `/categorias` | Lista las categorías activas. |
| GET | `/consultas/...` | Las 10 consultas (sección 7). |

---

## 4. La página web

La página es **estática** (HTML + JavaScript). Nginx la sirve desde la carpeta `./web`, montada en modo solo lectura, y se accede en <http://localhost:8080>.

Funcionamiento:

1. El navegador carga la página desde Nginx (puerto 8080).
2. El JavaScript de la página hace peticiones a la API (puerto 8000).
3. La API consulta MySQL y devuelve los datos en formato JSON.
4. El JavaScript los muestra en pantalla.

Como la página (puerto 8080) y la API (puerto 8000) tienen distinto origen, la API necesita la configuración CORS de la sección 3.2.

La página tiene un menú lateral con tres secciones:

| Sección | Contenido |
|---|---|
| **Inicio** | Pantalla principal. |
| **Productos** | Tabla de productos con el CRUD (sección 5). |
| **Consultas** | Tarjetas con las 10 consultas (sección 7). |

---

## 5. El CRUD de productos

CRUD son las cuatro operaciones básicas sobre los datos: **C**reate (crear), **R**ead (leer), **U**pdate (actualizar) y **D**elete (eliminar). En el proyecto se aplican a la tabla `productos`.

![Pantalla de Productos con el CRUD](imagenes/crud-productos.png)

### 5.1 Qué hace cada elemento de la pantalla

| Elemento en la pantalla | Operación | Método HTTP | Ruta de la API |
|---|---|---|---|
| Tabla de productos | Read (listar) | GET | `/productos` |
| Botón **Nuevo producto** | Create | POST | `/productos` |
| Botón **Editar** | Update | PUT | `/productos/{id}` |
| Botón **Eliminar** | Delete | DELETE | `/productos/{id}` |
| Lista de categorías del formulario | Read (auxiliar) | GET | `/categorias` |

### 5.2 Create — `POST /productos`

Recibe `nombre`, `precio`, `stock` y `categoria_id`, ejecuta un `INSERT` y devuelve el producto con su nuevo `id` (código 201). Si la `categoria_id` no existe, responde con error 400 ("La categoria_id indicada no existe").

### 5.3 Read — `GET /productos` y `GET /productos/{id}`

Devuelve la lista completa o un solo producto. Si el `id` no existe, responde 404 ("Producto no encontrado"). En la captura, el stock bajo (4 y 3 unidades) aparece resaltado en rojo.

### 5.4 Update — `PUT /productos/{id}`

1. Comprueba con un `SELECT` que el producto exista (404 si no existe).
2. Ejecuta el `UPDATE` de los cuatro campos.
3. Si los valores nuevos son iguales a los que ya había, MySQL reporta 0 filas modificadas; en ese caso la API responde que no se modificó ningún dato (`"modificado": false`) en lugar de marcar un error.

### 5.5 Delete — `DELETE /productos/{id}`

Ejecuta el `DELETE`. Si no existe, responde 404. Si el producto ya aparece en pedidos anteriores (tabla `detalle_pedidos`), MySQL lo impide por la llave foránea y la API responde 400: "No se puede eliminar el producto porque ya forma parte de pedidos históricos". Así se conserva el historial de ventas.

---

## 6. Cómo se relaciona el CRUD con las consultas

El CRUD **modifica** la tabla `productos`; las consultas **leen** esa misma tabla (y otras). Por eso, cualquier cambio hecho desde la pantalla de Productos se refleja de inmediato en los resultados de varias consultas.

| Acción del CRUD | Consultas que cambian | Efecto |
|---|---|---|
| **Crear** un producto | 1, 5, 7, 10 | Suma unidades y valor al inventario de su categoría (1); aumenta el conteo de productos (5); puede convertirse en el más caro (7); puede entrar en el rango de precio (10). |
| **Editar el stock** | 1 | Cambia las unidades y el valor del inventario de la categoría. |
| **Editar el precio** | 1, 7, 10 | Cambia el valor del inventario, el producto más caro y si cae dentro del rango de precio. |
| **Editar la categoría** | 1, 5, 7, 10 | El producto pasa de una categoría a otra en los resultados. |
| **Eliminar** un producto | 1, 5, 7, 10 | Desaparece de esas consultas. Si ya fue vendido, no se puede eliminar, y por eso la consulta 6 (cancelados) sigue mostrando su nombre. |

Las consultas 2, 3, 4, 8 y 9 trabajan con `clientes`, `pedidos` y `detalle_pedidos`, tablas que este CRUD no modifica. La consulta 6 también usa `productos` (solo para mostrar el nombre del producto de cada pedido).

**Ejemplo con los datos iniciales de `init.sql`.** La consulta 10 con el rango predeterminado ($45.00 a $65.00) devuelve siete productos: Americano ($45), Brownie ($45), Rol de Canela ($48), Capuchino ($58), Chai Latte ($60), Latte Vainilla ($62) y Cold Brew ($65). Si en el CRUD se edita el precio del Capuchino a $70, deja de aparecer en esa consulta; si se edita el del Croissant Mantequilla de $42 a $50, empieza a aparecer.

---

## 7. Las 10 consultas

La pantalla **Consultas** muestra una tarjeta por consulta, con su botón **Ejecutar consulta**. Las que reciben un dato tienen un campo de texto (por ejemplo "Puntos mínimos" o "Teléfono").

![Pantalla de Consultas](imagenes/consultas.png)

### Datos numéricos que son variables

En el código de la API, los valores fijos de varias consultas se reciben como **parámetros** con un valor por defecto. En lugar de escribir el número dentro del SQL, se usa el marcador `%s` y el valor se pasa aparte.

| # | Consulta | Parámetro | Valor por defecto | Ejemplo de uso |
|---|---|---|---|---|
| 2 | Clientes VIP | `puntos_minimos` | 100 | `/consultas/clientes-vip?puntos_minimos=150` |
| 3 | Pedidos de un cliente | `telefono` | `9511002030` | `/consultas/pedidos-cliente?telefono=9511005050` |
| 5 | Productos por categoría | `minimo` | 2 | `/consultas/productos-por-categoria?minimo=3` |
| 10 | Rango de precio | `min_precio`, `max_precio` | 45.00 y 65.00 | `/consultas/productos-rango-precio?min_precio=50&max_precio=70` |

Otros valores numéricos que hoy están fijos en el SQL y podrían volverse variables si se requiere: los **2 decimales** del `ROUND(..., 2)` de la consulta 4 y el **100** de la consulta 2 en el SQL original (ya es variable en la API). Los textos `'cancelado'` y `'entregado'` son estados de los pedidos, no datos numéricos.

---

### Consulta 1 — Valor total del inventario por categoría

**Ruta:** `GET /consultas/valor-inventario-categoria`

```sql
SELECT c.nombre AS categoria,
       SUM(p.stock) AS unidades_en_inventario,
       SUM(p.precio * p.stock) AS valor_inventario
FROM productos p
INNER JOIN categorias c ON p.categoria_id = c.id
GROUP BY c.id, c.nombre;
```

**Explicación:**

1. `INNER JOIN` une cada producto con su categoría.
2. `GROUP BY` agrupa los productos por categoría.
3. `SUM(p.stock)` suma las unidades; `SUM(p.precio * p.stock)` suma el valor (precio × existencias) de cada producto.

---

### Consulta 2 — Clientes VIP

**Ruta:** `GET /consultas/clientes-vip?puntos_minimos=100`

```sql
SELECT nombre, telefono, puntos
FROM clientes
WHERE puntos >= %s
ORDER BY puntos DESC;
```

**Explicación:**

1. `WHERE puntos >= %s` selecciona a los clientes con puntos mayores o iguales al mínimo (por defecto 100).
2. `ORDER BY puntos DESC` ordena del que tiene más puntos al que tiene menos.

---

### Consulta 3 — Pedidos de un cliente específico

**Ruta:** `GET /consultas/pedidos-cliente?telefono=9511002030`

```sql
SELECT cl.nombre, pe.id AS folio, pe.fecha, pe.estado, pe.total
FROM pedidos pe
INNER JOIN clientes cl ON pe.cliente_id = cl.id
WHERE cl.telefono = %s;
```

**Explicación:**

1. `INNER JOIN` une cada pedido con el cliente que lo hizo.
2. `WHERE cl.telefono = %s` deja solo los pedidos del cliente con ese teléfono.
3. Se muestran folio, fecha, estado y total de cada pedido.

---

### Consulta 4 — Porcentaje de participación de cada método de pago

**Ruta:** `GET /consultas/porcentaje-metodo-pago`

```sql
SELECT metodo_pago,
       SUM(total) AS subtotal,
       ROUND((SUM(total) * 100 / (SELECT SUM(total) FROM pedidos WHERE estado != 'cancelado')), 2) AS porcentaje
FROM pedidos
WHERE estado != 'cancelado'
GROUP BY metodo_pago;
```

**Explicación:**

1. `WHERE estado != 'cancelado'` excluye los pedidos cancelados.
2. `GROUP BY metodo_pago` calcula el subtotal vendido con cada método.
3. La subconsulta `(SELECT SUM(total) ...)` obtiene la venta total no cancelada.
4. Porcentaje = subtotal × 100 ÷ venta total, redondeado a 2 decimales con `ROUND`.

---

### Consulta 5 — Cantidad de productos por categoría

**Ruta:** `GET /consultas/productos-por-categoria?minimo=2`

```sql
SELECT c.nombre AS categoria, COUNT(p.id) AS cantidad_productos
FROM categorias c
INNER JOIN productos p ON c.id = p.categoria_id
GROUP BY c.id, c.nombre
HAVING COUNT(p.id) >= %s;
```

**Explicación:**

1. `COUNT(p.id)` cuenta los productos de cada categoría.
2. `HAVING COUNT(p.id) >= %s` filtra los **grupos** que tienen al menos el mínimo indicado (por defecto 2). Se usa `HAVING` y no `WHERE` porque la condición depende de un resultado agrupado.

---

### Consulta 6 — Historial de pedidos cancelados con sus productos

**Ruta:** `GET /consultas/pedidos-cancelados`

```sql
SELECT pe.id AS folio_cancelado,
       cl.nombre AS cliente,
       pr.nombre AS producto,
       dp.cantidad,
       pe.total
FROM pedidos pe
LEFT JOIN clientes cl ON pe.cliente_id = cl.id
INNER JOIN detalle_pedidos dp ON pe.id = dp.pedido_id
INNER JOIN productos pr ON dp.producto_id = pr.id
WHERE pe.estado = 'cancelado';
```

**Explicación:**

1. `WHERE pe.estado = 'cancelado'` selecciona solo los pedidos cancelados.
2. `LEFT JOIN clientes` conserva el pedido aunque no tenga cliente registrado (el nombre aparece vacío), algo posible porque `pedidos.cliente_id` admite `NULL` (sección 2.3).
3. `INNER JOIN detalle_pedidos` y `INNER JOIN productos` agregan los productos y las cantidades de cada pedido.

---

### Consulta 7 — Productos más caros de cada categoría

**Ruta:** `GET /consultas/mas-caros-por-categoria`

```sql
SELECT c.nombre AS categoria,
       p.nombre AS producto,
       p.precio
FROM productos p
INNER JOIN categorias c ON p.categoria_id = c.id
WHERE p.precio = (
    SELECT MAX(p2.precio)
    FROM productos p2
    WHERE p2.categoria_id = p.categoria_id
);
```

**Explicación:**

1. La subconsulta calcula el precio máximo de la categoría del producto que se está revisando (subconsulta correlacionada).
2. `WHERE p.precio = (...)` deja solo los productos cuyo precio es igual a ese máximo.
3. Si dos productos de una categoría empatan en el precio más alto, aparecen ambos.

---

### Consulta 8 — Total de artículos comprados por cada cliente

**Ruta:** `GET /consultas/articulos-por-cliente`

```sql
SELECT cl.nombre AS cliente,
       SUM(dp.cantidad) AS total_articulos_comprados
FROM clientes cl
INNER JOIN pedidos pe ON cl.id = pe.cliente_id
INNER JOIN detalle_pedidos dp ON pe.id = dp.pedido_id
WHERE pe.estado = 'entregado'
GROUP BY cl.id, cl.nombre
ORDER BY total_articulos_comprados DESC;
```

**Explicación:**

1. Se unen clientes, pedidos y detalle de pedidos.
2. `WHERE pe.estado = 'entregado'` cuenta solo los pedidos entregados.
3. `SUM(dp.cantidad)` suma los artículos por cliente.
4. `ORDER BY ... DESC` pone primero al cliente que más ha comprado.

---

### Consulta 9 — Ventas acumuladas por día

**Ruta:** `GET /consultas/ventas-por-dia`

```sql
SELECT DATE(fecha) AS dia,
       COUNT(id) AS ordenes,
       SUM(total) AS venta_del_dia
FROM pedidos
WHERE estado != 'cancelado'
GROUP BY DATE(fecha)
ORDER BY dia DESC;
```

**Explicación:**

1. `DATE(fecha)` toma solo la fecha, sin la hora, para agrupar por día.
2. `COUNT(id)` da el número de órdenes y `SUM(total)` el dinero vendido ese día.
3. Se excluyen los pedidos cancelados y se ordena del día más reciente al más antiguo.

---

### Consulta 10 — Productos con precio entre $45.00 y $65.00

**Ruta:** `GET /consultas/productos-rango-precio?min_precio=45&max_precio=65`

```sql
SELECT p.nombre AS producto,
       p.precio,
       c.nombre AS categoria
FROM productos p
INNER JOIN categorias c ON p.categoria_id = c.id
WHERE p.precio BETWEEN %s AND %s
ORDER BY p.precio ASC;
```

**Explicación:**

1. `BETWEEN %s AND %s` incluye los extremos (un producto de $45.00 o de $65.00 sí aparece).
2. Los dos límites son variables (`min_precio` y `max_precio`) con valores por defecto de 45.00 y 65.00.
3. `ORDER BY p.precio ASC` ordena de menor a mayor.

---

## Integrantes del equipo

- Gonzales Fuentes Emmanuel
- Carrada Riaño Yesleny Marisol
- Bautista Aguilar Alexis Edwin
