-- Create  table in public schema
CREATE TABLE IF NOT EXISTS public.sales_orders (
    id SERIAL PRIMARY KEY,
    order_no VARCHAR(50) UNIQUE NOT NULL,
    customer_name VARCHAR(150) NOT NULL,
    product_name VARCHAR(150) NOT NULL,
    quantity INT NOT NULL,
    unit_price NUMERIC(10, 2) NOT NULL,
    total_amount NUMERIC(12, 2) NOT NULL,
    ship_date DATE NOT NULL,
    status VARCHAR(50) DEFAULT 'Hazırlanıyor',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

TRUNCATE TABLE public.sales_orders CASCADE;

INSERT INTO public.sales_orders (order_no, customer_name, product_name, quantity, unit_price, total_amount, ship_date, status)
VALUES
('#SIP-2026-0142', 'Ford Otosan', 'Thinsulate TC2303', 1200, 24.00, 28800.00, '2026-07-22', 'Hazırlanıyor'),
('#SIP-2026-0141', 'TOGG', 'Thinsulate TF1500', 850, 39.00, 33150.00, '2026-07-20', 'Sevkiyatta'),
('#SIP-2026-0140', 'Hyundai Assan', 'AFTC SilverTape 1200', 450, 14.00, 6300.00, '2026-07-19', 'Teslim Edildi'),
('#SIP-2026-0139', 'Mercedes Türk', 'PE Köpük Bant', 2000, 4.00, 8000.00, '2026-07-18', 'Teslim Edildi'),
('#SIP-2026-0138', 'Renault MAİS', 'Akustik Keçe', 600, 18.00, 10800.00, '2026-07-17', 'İptal'),
('#SIP-2026-0137', 'Karsan Otomotiv', 'Thinsulate TC2303', 900, 24.00, 21600.00, '2026-07-15', 'Teslim Edildi');
