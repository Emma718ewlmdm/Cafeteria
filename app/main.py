from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pymysql
from app.db import get_connection

app = FastAPI(
    title="POS Cafetería API",
    description="API REST con FastAPI y MySQL 8.4 para gestión de punto de venta de cafetería.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# MODELOS DE ENTRADA (PYDANTIC)
# ==========================================
class ProductoIn(BaseModel):
    nombre: str
    precio: float
    stock: int
    categoria_id: int


# ==========================================
# FUNCIÓN AUXILIAR PARA CONSULTAS SELECT
# ==========================================
def ejecutar_select(sql: str, params: tuple = ()):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    finally:
        conn.close()


# ==========================================
# 1. CRUD DE PRODUCTOS (Create, Read, Update, Delete)
# ==========================================
@app.get("/")
def raiz():
    return {"mensaje": "Hello, you are in the coffee shop's FastAPI."}


@app.get("/productos", tags=["CRUD Productos"])
def listar_productos():
    return ejecutar_select("SELECT * FROM productos")


@app.get("/productos/{producto_id}", tags=["CRUD Productos"])
def obtener_producto(producto_id: int):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM productos WHERE id = %s", (producto_id,))
            producto = cursor.fetchone()
            if not producto:
                raise HTTPException(status_code=404, detail="Producto no encontrado")
            return producto
    finally:
        conn.close()


@app.post("/productos", tags=["CRUD Productos"], status_code=201)
def crear_producto(prod: ProductoIn):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO productos (nombre, precio, stock, categoria_id)
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(sql, (prod.nombre, prod.precio, prod.stock, prod.categoria_id))
            conn.commit()
            nuevo_id = cursor.lastrowid
            return {"id": nuevo_id, **prod.model_dump()}
    except pymysql.err.IntegrityError:
        raise HTTPException(status_code=400, detail="La categoria_id indicada no existe")
    finally:
        conn.close()


@app.put("/productos/{producto_id}", tags=["CRUD Productos"])
def actualizar_producto(producto_id: int, prod: ProductoIn):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            # MySQL devuelve rowcount = 0 cuando los valores son iguales a los
            # existentes, asi que la existencia se verifica con un SELECT.
            cursor.execute("SELECT id FROM productos WHERE id = %s", (producto_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Producto no encontrado")

            sql = """
                UPDATE productos
                SET nombre = %s, precio = %s, stock = %s, categoria_id = %s
                WHERE id = %s
            """
            cursor.execute(
                sql, (prod.nombre, prod.precio, prod.stock, prod.categoria_id, producto_id)
            )
            conn.commit()

            if cursor.rowcount == 0:
                return {
                    "mensaje": "No se modificó ningún dato: los valores son los mismos",
                    "id": producto_id,
                    "modificado": False,
                }
            return {
                "mensaje": "Producto actualizado correctamente",
                "id": producto_id,
                "modificado": True,
            }
    except pymysql.err.IntegrityError:
        raise HTTPException(status_code=400, detail="La categoria_id indicada no existe")
    finally:
        conn.close()


@app.delete("/productos/{producto_id}", tags=["CRUD Productos"])
def eliminar_producto(producto_id: int):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM productos WHERE id = %s", (producto_id,))
            conn.commit()
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Producto no encontrado")
            return {"mensaje": "Producto eliminado correctamente"}
    except pymysql.err.IntegrityError:
        raise HTTPException(
            status_code=400,
            detail="No se puede eliminar el producto porque ya forma parte de pedidos históricos",
        )
    finally:
        conn.close()


# ==========================================
# 2. CONSULTAS
# ==========================================
@app.get("/consultas/valor-inventario-categoria", tags=["Consultas"])
def valor_inventario_categoria():
    """Valor total del inventario actual por categoría."""
    sql = """
        SELECT c.nombre AS categoria,
               SUM(p.stock) AS unidades_en_inventario,
               SUM(p.precio * p.stock) AS valor_inventario
        FROM productos p
        INNER JOIN categorias c ON p.categoria_id = c.id
        GROUP BY c.id, c.nombre;
    """
    return ejecutar_select(sql)


@app.get("/consultas/clientes-vip", tags=["Consultas"])
def clientes_vip(puntos_minimos: int = 100):
    """Clientes VIP con puntos mayores o iguales al umbral indicado."""
    sql = """
        SELECT nombre, telefono, puntos
        FROM clientes
        WHERE puntos >= %s
        ORDER BY puntos DESC;
    """
    return ejecutar_select(sql, (puntos_minimos,))


@app.get("/consultas/pedidos-cliente", tags=["Consultas"])
def pedidos_cliente(telefono: str = "9511002030"):
    """Pedidos realizados por un cliente específico filtrado por teléfono."""
    sql = """
        SELECT cl.nombre, pe.id AS folio, pe.fecha, pe.estado, pe.total
        FROM pedidos pe
        INNER JOIN clientes cl ON pe.cliente_id = cl.id
        WHERE cl.telefono = %s;
    """
    return ejecutar_select(sql, (telefono,))


@app.get("/consultas/porcentaje-metodo-pago", tags=["Consultas"])
def porcentaje_metodo_pago():
    """Porcentaje de participación de cada método de pago en las ventas no canceladas."""
    sql = """
        SELECT metodo_pago,
               SUM(total) AS subtotal,
               ROUND((SUM(total) * 100 / (SELECT SUM(total) FROM pedidos WHERE estado != 'cancelado')), 2) AS porcentaje
        FROM pedidos
        WHERE estado != 'cancelado'
        GROUP BY metodo_pago;
    """
    return ejecutar_select(sql)


@app.get("/consultas/productos-por-categoria", tags=["Consultas"])
def productos_por_categoria(minimo: int = 2):
    """Cantidad de productos registrados por categoría con al menos el mínimo indicado."""
    sql = """
        SELECT c.nombre AS categoria, COUNT(p.id) AS cantidad_productos
        FROM categorias c
        INNER JOIN productos p ON c.id = p.categoria_id
        GROUP BY c.id, c.nombre
        HAVING COUNT(p.id) >= %s;
    """
    return ejecutar_select(sql, (minimo,))


@app.get("/consultas/pedidos-cancelados", tags=["Consultas"])
def pedidos_cancelados():
    """Historial de pedidos cancelados con los productos que incluían."""
    sql = """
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
    """
    return ejecutar_select(sql)


@app.get("/consultas/mas-caros-por-categoria", tags=["Consultas"])
def mas_caros_por_categoria():
    """Productos más caros de cada categoría."""
    sql = """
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
    """
    return ejecutar_select(sql)


@app.get("/consultas/articulos-por-cliente", tags=["Consultas"])
def articulos_por_cliente():
    """Total de artículos comprados por cada cliente en pedidos entregados."""
    sql = """
        SELECT cl.nombre AS cliente,
               SUM(dp.cantidad) AS total_articulos_comprados
        FROM clientes cl
        INNER JOIN pedidos pe ON cl.id = pe.cliente_id
        INNER JOIN detalle_pedidos dp ON pe.id = dp.pedido_id
        WHERE pe.estado = 'entregado'
        GROUP BY cl.id, cl.nombre
        ORDER BY total_articulos_comprados DESC;
    """
    return ejecutar_select(sql)


@app.get("/consultas/ventas-por-dia", tags=["Consultas"])
def ventas_por_dia():
    """Ventas acumuladas por día en pedidos no cancelados."""
    sql = """
        SELECT DATE(fecha) AS dia,
               COUNT(id) AS ordenes,
               SUM(total) AS venta_del_dia
        FROM pedidos
        WHERE estado != 'cancelado'
        GROUP BY DATE(fecha)
        ORDER BY dia DESC;
    """
    return ejecutar_select(sql)


@app.get("/consultas/productos-rango-precio", tags=["Consultas"])
def productos_rango_precio(min_precio: float = 45.00, max_precio: float = 65.00):
    """Productos dentro de un rango de precio ordenados de menor a mayor."""
    sql = """
        SELECT p.nombre AS producto,
               p.precio,
               c.nombre AS categoria
        FROM productos p
        INNER JOIN categorias c ON p.categoria_id = c.id
        WHERE p.precio BETWEEN %s AND %s
        ORDER BY p.precio ASC;
    """
    return ejecutar_select(sql, (min_precio, max_precio))

# ==========================================
# 3. CATEGORÍAS (para el selector del formulario de productos)
# ==========================================
@app.get("/categorias", tags=["Categorías"])
def listar_categorias():
    return ejecutar_select("SELECT id, nombre FROM categorias WHERE activo = TRUE ORDER BY nombre")