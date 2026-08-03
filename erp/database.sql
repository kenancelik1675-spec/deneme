-- Burbant ERP Veritabanı Tablo Yapısı
-- Bu dosya MySQL, PostgreSQL veya SQLite gibi SQL tabanlı ilişkisel veritabanları için tabloları tanımlar.

-- 1. Kullanıcılar Tablosu (users)
-- id aralıklarına göre yetki belirlenir:
-- 1-19: Yönetici | 20-29: Kalite | 30-39: Satın Alma | 40-49: Proje
-- 50-59: Planlama | 60-69: Depo | 70-79: Bakım | 80-89: İK
-- 90-99: Üretim | 100-109: Muhasebe | 120+: İşçi/Personel
CREATE TABLE users (
    id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



-- 2. Satış Siparişleri Tablosu (sales_orders)
CREATE TABLE sales_orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_no VARCHAR(20) UNIQUE NOT NULL, -- Örn: #SIP-2026-0143
    customer_name VARCHAR(150) NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    quantity INT NOT NULL, -- m² cinsinden
    unit_price DECIMAL(10, 2) NOT NULL,
    total_amount DECIMAL(12, 2) NOT NULL,
    ship_date DATE NOT NULL,
    status VARCHAR(50) DEFAULT 'Hazırlanıyor', -- Hazırlanıyor, Üretimde, Teslim Edildi
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 3. Depo ve Stok Yönetimi Tablosu (warehouse_inventory)
CREATE TABLE warehouse_inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    material_code VARCHAR(50) UNIQUE NOT NULL, -- Örn: HM-002
    material_name VARCHAR(150) NOT NULL,
    unit VARCHAR(10) NOT NULL, -- m², kg, adet, lt vb.
    quantity INT NOT NULL DEFAULT 0,
    min_quantity INT NOT NULL DEFAULT 0, -- Kritik stok seviyesi
    warehouse_name VARCHAR(100) NOT NULL, -- A-1 Ana Depo, B-2 Hammadde Deposu vb.
    status VARCHAR(50) DEFAULT 'Yeterli', -- Yeterli, Kritik Stok
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);


-- 4. Üretim İş Emirleri Tablosu (production_orders)
CREATE TABLE production_orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_no VARCHAR(20) UNIQUE NOT NULL, -- Örn: #IE-0313
    product_name VARCHAR(150) NOT NULL,
    production_line VARCHAR(50) NOT NULL, -- Hat-1, Hat-2 vb.
    target_quantity INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,
    priority VARCHAR(20) DEFAULT 'Normal', -- Normal, Yüksek, Acil
    progress INT DEFAULT 0, -- Üretim ilerleme yüzdesi (0-100)
    status VARCHAR(50) DEFAULT 'Planlandı', -- Planlandı, Üretimde, Tamamlandı
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 5. Personel Kayıtları (İnsan Kaynakları) Tablosu (employees)
CREATE TABLE employees (
    id INT AUTO_INCREMENT PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20) NOT NULL,
    department VARCHAR(50) NOT NULL, -- Üretim, İK vb.
    position VARCHAR(100) NOT NULL, -- Operatör, Mühendis, Yönetici vb.
    hire_date DATE NOT NULL,
    salary DECIMAL(10, 2) NOT NULL,
    status VARCHAR(20) DEFAULT 'Aktif', -- Aktif, İzinli, Ayrıldı
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
