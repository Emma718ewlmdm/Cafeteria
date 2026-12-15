const API = "http://localhost:8000";
const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const mxn = new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN" });
const DINERO = new Set(["precio", "total", "subtotal", "valor_inventario", "venta_del_dia"]);

// Las 10 consultas: [ruta, título, descripción, [filtros: nombre, etiqueta, tipo, valor por defecto]]
const CONSULTAS = [
  ["valor-inventario-categoria", "Valor del inventario por categoría", "Unidades y valor del inventario actual de cada categoría."],
  ["clientes-vip", "Clientes VIP", "Clientes con puntos mayores o iguales al mínimo.", [["puntos_minimos", "Puntos mínimos", "number", 100]]],
  ["pedidos-cliente", "Pedidos de un cliente", "Pedidos del cliente con ese teléfono.", [["telefono", "Teléfono", "text", "9511002030"]]],
  ["porcentaje-metodo-pago", "Participación por método de pago", "Porcentaje de las ventas no canceladas que aporta cada método."],
  ["productos-por-categoria", "Productos por categoría", "Categorías con al menos N productos registrados.", [["minimo", "Mínimo de productos", "number", 2]]],
  ["pedidos-cancelados", "Pedidos cancelados", "Historial de cancelaciones con los productos que incluían."],
  ["mas-caros-por-categoria", "Más caros por categoría", "El producto de mayor precio en cada categoría."],
  ["articulos-por-cliente", "Artículos por cliente", "Artículos comprados por cada cliente en pedidos entregados."],
  ["ventas-por-dia", "Ventas por día", "Ventas acumuladas de pedidos no cancelados."],
  ["productos-rango-precio", "Productos por rango de precio", "Productos dentro del rango, del más barato al más caro.", [["min_precio", "Precio mínimo", "number", 45], ["max_precio", "Precio máximo", "number", 65]]],
];

async function api(ruta, opciones) {
  const r = await fetch(API + ruta, opciones);
  const d = await r.json().catch(() => null);
  if (!r.ok) throw new Error(typeof d?.detail === "string" ? d.detail : `Error ${r.status}`);
  return d;
}

function aviso(msg, tipo = "") {
  const el = $("#aviso");
  el.textContent = msg;
  el.className = "aviso " + tipo;
  el.hidden = !msg;
  if (tipo === "ok") setTimeout(() => (el.hidden = true), 3000);
}
const falla = (e) =>
  aviso(e instanceof TypeError
    ? "No hay conexión con la API en localhost:8000. Revisa que Docker esté corriendo y abre esta página desde http://localhost:8080."
    : e.message);

function fmt(k, v) {
  if (v === null || v === undefined) return "—";
  if (DINERO.has(k)) return mxn.format(Number(v));
  if (k === "porcentaje") return `${v} %`;
  if (k === "fecha") return new Date(v).toLocaleString("es-MX");
  if (k === "dia") return new Date(v + "T00:00:00").toLocaleDateString("es-MX");
  return esc(v);
}

function tabla(filas) {
  if (!filas.length) return `<p class="vacio">No hay resultados con estos filtros.</p>`;
  const cols = Object.keys(filas[0]);
  const num = (k) => (DINERO.has(k) || typeof filas[0][k] === "number" ? ' class="n"' : "");
  return `<div class="tabla"><table><thead><tr>${cols.map((k) => `<th${num(k)}>${esc(k.replaceAll("_", " "))}</th>`).join("")}</tr></thead>
    <tbody>${filas.map((f) => `<tr>${cols.map((k) => `<td${num(k)}>${fmt(k, f[k])}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}

/* ---------- Navegación ---------- */
const vistas = { inicio: cargarInicio, productos: cargarProductos, consultas: () => {} };
function ir(v) {
  document.querySelectorAll(".side nav button").forEach((b) => b.classList.toggle("on", b.dataset.v === v));
  Object.keys(vistas).forEach((k) => ($("#v-" + k).hidden = k !== v));
  aviso("");
  vistas[v]();
}
document.querySelector(".side nav").addEventListener("click", (e) => e.target.dataset.v && ir(e.target.dataset.v));

/* ---------- Inicio ---------- */
async function cargarInicio() {
  try {
    const [prods, inv, ventas] = await Promise.all([
      api("/productos"),
      api("/consultas/valor-inventario-categoria"),
      api("/consultas/ventas-por-dia"),
    ]);
    const bajo = prods.filter((p) => p.stock <= 5).sort((a, b) => a.stock - b.stock).map((p) => ({ producto: p.nombre, stock: p.stock }));
    const suma = (a, k) => a.reduce((t, f) => t + Number(f[k] || 0), 0);
    const datos = [
      [prods.length, "productos en el menú"],
      [mxn.format(suma(inv, "valor_inventario")), "valor del inventario"],
      [mxn.format(suma(ventas, "venta_del_dia")), "ventas acumuladas"],
      [suma(ventas, "ordenes"), "pedidos no cancelados"],
    ];
    $("#stats").innerHTML = datos.map(([n, t]) => `<div class="stat"><b>${n}</b><span>${t}</span></div>`).join("");
    $("#bajo").innerHTML = bajo.length ? tabla(bajo) : `<p class="vacio">Todos los productos tienen existencias suficientes.</p>`;
  } catch (e) { falla(e); }
}

/* ---------- Productos (CRUD) ---------- */
let cats = [], prods = [], editando = null;
const nombreCat = (id) => cats.find((c) => c.id === id)?.nombre ?? id;

async function cargarProductos() {
  try {
    [cats, prods] = await Promise.all([api("/categorias"), api("/productos")]);
    $("#frm [name=categoria_id]").innerHTML = cats.map((c) => `<option value="${c.id}">${esc(c.nombre)}</option>`).join("");
    pintarProductos();
  } catch (e) { falla(e); }
}

function pintarProductos() {
  if (!prods.length) { $("#tabla-prod").innerHTML = `<p class="vacio">Aún no hay productos. Agrega el primero con "Nuevo producto".</p>`; return; }
  $("#tabla-prod").innerHTML = `<table><thead><tr><th>Producto</th><th>Categoría</th><th class="n">Precio</th><th class="n">Stock</th><th></th></tr></thead><tbody>${prods
    .map((p) => `<tr><td>${esc(p.nombre)}</td><td>${esc(nombreCat(p.categoria_id))}</td><td class="n">${mxn.format(Number(p.precio))}</td>
      <td class="n ${p.stock <= 5 ? "bajo" : ""}">${esc(p.stock)}</td>
      <td class="acc"><button data-ed="${p.id}">Editar</button> <button class="del" data-el="${p.id}">Eliminar</button></td></tr>`)
    .join("")}</tbody></table>`;
}

function abrirForm(p) {
  editando = p?.id ?? null;
  const f = $("#frm");
  $("#dlg-t").textContent = p ? "Editar producto" : "Nuevo producto";
  f.nombre.value = p?.nombre ?? "";
  f.precio.value = p?.precio ?? "";
  f.stock.value = p?.stock ?? 0;
  f.categoria_id.value = p?.categoria_id ?? cats[0]?.id ?? "";
  $("#dlg").showModal();
}

$("#nuevo").addEventListener("click", () => abrirForm());
$("#cancelar").addEventListener("click", () => $("#dlg").close());

$("#tabla-prod").addEventListener("click", async (e) => {
  const { ed, el } = e.target.dataset;
  if (ed) abrirForm(prods.find((p) => p.id == ed));
  if (el && confirm("¿Eliminar este producto? Esta acción no se puede deshacer.")) {
    try {
      await api(`/productos/${el}`, { method: "DELETE" });
      aviso("Producto eliminado.", "ok");
      cargarProductos();
    } catch (err) { falla(err); }
  }
});

$("#frm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target;
  const cuerpo = { nombre: f.nombre.value.trim(), precio: parseFloat(f.precio.value), stock: parseInt(f.stock.value, 10), categoria_id: parseInt(f.categoria_id.value, 10) };
  try {
    const resp = await api(editando ? `/productos/${editando}` : "/productos", {
      method: editando ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cuerpo),
    });
    $("#dlg").close();
    if (editando && resp?.modificado === false) {
      aviso("No se modificó ningún dato: los valores son los mismos.", "ok");
    } else {
      aviso(editando ? "Producto actualizado." : "Producto creado.", "ok");
    }
    cargarProductos();
  } catch (err) { $("#dlg").close(); falla(err); }
});

/* ---------- Consultas ---------- */
$("#lista-q").innerHTML = CONSULTAS.map(([ruta, titulo, desc, filtros = []]) => `
  <article class="card" data-ruta="${ruta}">
    <h3>${esc(titulo)}</h3>
    <p class="d">${esc(desc)}</p>
    <div class="filtros">
      ${filtros.map(([n, l, t, v]) => `<label>${esc(l)}<input name="${n}" type="${t}" value="${esc(v)}" step="any" required /></label>`).join("")}
      <button class="pri run">Ejecutar consulta</button>
    </div>
    <div class="res"></div>
  </article>`).join("");

$("#lista-q").addEventListener("click", async (e) => {
  const btn = e.target.closest(".run");
  if (!btn) return;
  const card = btn.closest(".card");
  const qs = new URLSearchParams();
  card.querySelectorAll("input").forEach((i) => i.value !== "" && qs.set(i.name, i.value));
  btn.disabled = true;
  try {
    const filas = await api(`/consultas/${card.dataset.ruta}?${qs}`);
    $(".res", card).innerHTML = tabla(filas) + (filas.length ? `<p class="cuenta">${filas.length} fila(s)</p>` : "");
  } catch (err) { $(".res", card).innerHTML = ""; falla(err); }
  btn.disabled = false;
});

ir("inicio");