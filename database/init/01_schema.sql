CREATE DATABASE IF NOT EXISTS shawarma_house
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE shawarma_house;

CREATE TABLE IF NOT EXISTS users (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(254) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('customer','admin') NOT NULL DEFAULT 'customer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email),
    UNIQUE KEY uq_users_phone (phone),
    KEY idx_users_role_active (role, is_active)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS products (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    category VARCHAR(60) NOT NULL,
    name VARCHAR(120) NOT NULL,
    description VARCHAR(500) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    image_url VARCHAR(1000) NULL,
    tag VARCHAR(40) NULL,
    is_available BOOLEAN NOT NULL DEFAULT TRUE,
    display_order INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_products_name (name),
    KEY idx_products_category_available (category, is_available),
    CONSTRAINT chk_products_price CHECK (price >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS orders (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id BIGINT UNSIGNED NULL,
    customer_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    delivery_address VARCHAR(500) NOT NULL,
    notes VARCHAR(500) NULL,
    status ENUM('pending','confirmed','preparing','out_for_delivery','completed','cancelled')
        NOT NULL DEFAULT 'pending',
    subtotal DECIMAL(10,2) NOT NULL,
    total DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_orders_user_created (user_id, created_at),
    KEY idx_orders_phone_created (phone, created_at),
    KEY idx_orders_status_created (status, created_at),
    CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT chk_orders_subtotal CHECK (subtotal >= 0),
    CONSTRAINT chk_orders_total CHECK (total >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS order_items (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    order_id BIGINT UNSIGNED NOT NULL,
    product_id BIGINT UNSIGNED NULL,
    product_name VARCHAR(120) NOT NULL,
    quantity SMALLINT UNSIGNED NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    line_total DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_order_items_order (order_id),
    KEY idx_order_items_product (product_id),
    CONSTRAINT fk_order_items_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL,
    CONSTRAINT chk_order_items_quantity CHECK (quantity > 0),
    CONSTRAINT chk_order_items_price CHECK (unit_price >= 0 AND line_total >= 0)
) ENGINE=InnoDB;

INSERT INTO products
(category, name, description, price, image_url, tag, display_order)
VALUES
('Shawarma','Classic Chicken Shawarma','Tender chicken, garlic sauce, pickles and fresh vegetables.',480,'https://images.unsplash.com/photo-1529006557810-274b9b2fc783?auto=format&fit=crop&w=900&q=85','Bestseller',1),
('Shawarma','Turkish Shawarma','Turkish-spiced chicken with creamy garlic sauce.',520,'https://images.unsplash.com/photo-1561651823-34feb02250e4?auto=format&fit=crop&w=900&q=85','Popular',2),
('Shawarma','Cheese Shawarma','Juicy chicken, melted cheese and house sauce.',560,'https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=900&q=85',NULL,3),
('Shawarma','Special House Shawarma','Double chicken, cheese and signature sauce.',750,'https://images.unsplash.com/photo-1626700051175-6818013e1d4f?auto=format&fit=crop&w=900&q=85','House special',4),
('Burgers','Classic Zinger Burger','Crispy chicken fillet, lettuce and creamy mayo.',520,'https://images.unsplash.com/photo-1606755962773-d324e0a13086?auto=format&fit=crop&w=900&q=85',NULL,5),
('Burgers','Cheese Zinger Burger','Crispy chicken with melted cheese.',570,'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=85',NULL,6),
('Burgers','Beef Smash Burger','Beef patty, cheese, pickles and burger sauce.',650,'https://images.unsplash.com/photo-1568901346375-23c9450c58cd?auto=format&fit=crop&w=900&q=85',NULL,7),
('Sandwiches','Club Sandwich','Chicken, egg, cheese and crisp vegetables.',650,'https://images.unsplash.com/photo-1528735602780-2552fd46c7af?auto=format&fit=crop&w=900&q=85',NULL,8),
('Sandwiches','Grilled Chicken Sandwich','Grilled chicken, lettuce and house dressing.',520,'https://images.unsplash.com/photo-1553909489-cd47e0ef937f?auto=format&fit=crop&w=900&q=85',NULL,9),
('Chicken Strips','3 Pcs Chicken Strips','Three crispy tenders with dipping sauce.',360,'https://images.unsplash.com/photo-1562967914-608f82629710?auto=format&fit=crop&w=900&q=85',NULL,10),
('Chicken Strips','5 Pcs Chicken Strips','Five crunchy chicken tenders with dip.',520,'https://images.unsplash.com/photo-1562967914-608f82629710?auto=format&fit=crop&w=900&q=85',NULL,11),
('Wings','6 Pcs BBQ Wings','Crispy wings tossed in smoky BBQ sauce.',520,'https://images.unsplash.com/photo-1527477396000-e27163b481c2?auto=format&fit=crop&w=900&q=85',NULL,12),
('Fries & Sides','Masala Fries','Golden fries tossed in signature masala.',290,'https://images.unsplash.com/photo-1573080496219-bb080dd4f877?auto=format&fit=crop&w=900&q=85',NULL,13),
('Fries & Sides','Loaded Chicken Fries','Fries topped with chicken, cheese and sauce.',490,'https://images.unsplash.com/photo-1518013431117-eb1465fa5752?auto=format&fit=crop&w=900&q=85',NULL,14),
('Drinks','Mint Margarita','Refreshing mint and lemon cooler.',290,'https://images.unsplash.com/photo-1513558161293-cdart?auto=format&fit=crop&w=900&q=85',NULL,15)
ON DUPLICATE KEY UPDATE
category=VALUES(category), description=VALUES(description), price=VALUES(price),
image_url=VALUES(image_url), tag=VALUES(tag), display_order=VALUES(display_order);
