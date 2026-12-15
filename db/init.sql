CREATE DATABASE IF NOT EXISTS cafeteria_db
  CHARACTER SET latin1
  COLLATE latin1_swedish_ci;

USE cafeteria_db;

CREATE TABLE categorias (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL UNIQUE,
    activo BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE productos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    precio DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL DEFAULT 0,
    categoria_id INT NOT NULL,
    CONSTRAINT fk_producto_categoria
        FOREIGN KEY (categoria_id) REFERENCES categorias(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE clientes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    telefono VARCHAR(20) UNIQUE,
    puntos INT DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE pedidos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    estado ENUM('pendiente', 'preparando', 'entregado', 'cancelado') DEFAULT 'pendiente',
    metodo_pago ENUM('efectivo', 'tarjeta', 'transferencia') DEFAULT 'efectivo',
    total DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    cliente_id INT NULL,
    CONSTRAINT fk_pedido_cliente
        FOREIGN KEY (cliente_id) REFERENCES clientes(id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE detalle_pedidos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cantidad INT NOT NULL DEFAULT 1,
    precio_unitario DECIMAL(10, 2) NOT NULL,
    subtotal DECIMAL(10, 2) NOT NULL,
    pedido_id INT NOT NULL,
    producto_id INT NOT NULL,
    CONSTRAINT fk_detalle_pedido
        FOREIGN KEY (pedido_id) REFERENCES pedidos(id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_detalle_producto
        FOREIGN KEY (producto_id) REFERENCES productos(id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB;

-- CATEGORIAS (ids 1 a 6)
INSERT INTO categorias (nombre) VALUES
('Cafe Caliente'),
('Bebidas Frias'),
('Panaderia'),
('Postres'),
('Sandwiches'),
('Tes e Infusiones');

-- PRODUCTOS (ids 1 a 23)
INSERT INTO productos (nombre, precio, stock, categoria_id) VALUES
('Americano', 45.00, 50, 1),
('Capuchino', 58.00, 40, 1),
('Latte Vainilla', 62.00, 35, 1),
('Cold Brew', 65.00, 4, 2),
('Frappe Mocha', 72.00, 25, 2),
('Croissant Mantequilla', 42.00, 3, 3),
('Rol de Canela', 48.00, 15, 3),
('Pastel de Chocolate', 68.00, 8, 4),
('Espresso', 38.00, 60, 1),
('Moka Caliente', 66.00, 30, 1),
('Chai Latte', 60.00, 28, 1),
('Limonada Mineral', 40.00, 45, 2),
('Smoothie de Fresa', 70.00, 20, 2),
('Te Verde', 35.00, 50, 6),
('Te de Manzanilla', 35.00, 40, 6),
('Baguette de Jamon y Queso', 85.00, 12, 5),
('Sandwich de Pollo', 92.00, 10, 5),
('Panini Caprese', 88.00, 9, 5),
('Muffin de Arandano', 38.00, 2, 3),
('Concha', 25.00, 30, 3),
('Cheesecake de Fresa', 75.00, 6, 4),
('Brownie', 45.00, 18, 4),
('Galleta de Avena', 20.00, 5, 4);

-- CLIENTES (ids 1 a 10)
INSERT INTO clientes (nombre, telefono, puntos) VALUES
('Ana Lopez', '9511002030', 120),
('Carlos Ruiz', '9512003040', 45),
('Maria Torres', '9513004050', 210),
('Luis Mendoza', '9514005060', 15),
('Sofia Ramirez', '9515006070', 80),
('Jorge Hernandez', '9516007080', 300),
('Laura Garcia', '9517008090', 5),
('Pedro Castillo', '9518009100', 60),
('Daniela Flores', '9519010110', 175),
('Miguel Vargas', '9510011120', 25);

-- PEDIDOS (ids 1 a 20)
INSERT INTO pedidos (estado, metodo_pago, total, cliente_id) VALUES
('entregado', 'tarjeta', 103.00, 1),
('entregado', 'efectivo', 130.00, 2),
('preparando', 'transferencia', 110.00, 3),
('entregado', 'tarjeta', 130.00, 1),
('cancelado', 'efectivo', 45.00, 4),
('entregado', 'efectivo', 108.00, 5),
('entregado', 'tarjeta', 132.00, 6),
('pendiente', 'efectivo', 76.00, 7),
('entregado', 'transferencia', 150.00, 8),
('preparando', 'tarjeta', 143.00, 9),
('entregado', 'efectivo', 95.00, 10),
('entregado', 'efectivo', 132.00, NULL),
('entregado', 'tarjeta', 233.00, 6),
('cancelado', 'tarjeta', 72.00, 3),
('entregado', 'efectivo', 110.00, 9),
('pendiente', 'transferencia', 134.00, 2),
('entregado', 'tarjeta', 141.00, NULL),
('entregado', 'efectivo', 80.00, 1),
('preparando', 'tarjeta', 164.00, 5),
('entregado', 'efectivo', 146.00, 8);

-- DETALLE DE PEDIDOS
INSERT INTO detalle_pedidos (cantidad, precio_unitario, subtotal, pedido_id, producto_id) VALUES
-- Pedidos 1 a 5 (originales)
(1, 45.00, 45.00, 1, 1),
(1, 58.00, 58.00, 1, 2),
(2, 65.00, 130.00, 2, 4),
(1, 62.00, 62.00, 3, 3),
(1, 48.00, 48.00, 3, 7),
(1, 62.00, 62.00, 4, 3),
(1, 68.00, 68.00, 4, 8),
(1, 45.00, 45.00, 5, 1),
-- Pedido 6
(1, 58.00, 58.00, 6, 2),
(2, 25.00, 50.00, 6, 20),
-- Pedido 7
(1, 92.00, 92.00, 7, 17),
(1, 40.00, 40.00, 7, 12),
-- Pedido 8
(2, 38.00, 76.00, 8, 9),
-- Pedido 9
(1, 85.00, 85.00, 9, 16),
(1, 65.00, 65.00, 9, 4),
-- Pedido 10
(1, 60.00, 60.00, 10, 11),
(1, 45.00, 45.00, 10, 22),
(1, 38.00, 38.00, 10, 19),
-- Pedido 11
(1, 35.00, 35.00, 11, 14),
(3, 20.00, 60.00, 11, 23),
-- Pedido 12
(2, 45.00, 90.00, 12, 1),
(1, 42.00, 42.00, 12, 6),
-- Pedido 13
(1, 88.00, 88.00, 13, 18),
(1, 70.00, 70.00, 13, 13),
(1, 75.00, 75.00, 13, 21),
-- Pedido 14
(1, 72.00, 72.00, 14, 5),
-- Pedido 15
(1, 62.00, 62.00, 15, 3),
(1, 48.00, 48.00, 15, 7),
-- Pedido 16
(1, 66.00, 66.00, 16, 10),
(1, 68.00, 68.00, 16, 8),
-- Pedido 17
(2, 58.00, 116.00, 17, 2),
(1, 25.00, 25.00, 17, 20),
-- Pedido 18
(1, 35.00, 35.00, 18, 15),
(1, 45.00, 45.00, 18, 22),
-- Pedido 19
(1, 92.00, 92.00, 19, 17),
(1, 72.00, 72.00, 19, 5),
-- Pedido 20
(1, 45.00, 45.00, 20, 1),
(2, 38.00, 76.00, 20, 19),
(1, 25.00, 25.00, 20, 20);