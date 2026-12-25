-- ============================================================
--  Moonveil Bunny Shop — Supabase Schema
--  วิธีใช้: Supabase Dashboard → SQL Editor → วางทั้งหมด → Run
-- ============================================================

-- ── ORDERS TABLE ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
  id               TEXT        PRIMARY KEY,
  created_at       TIMESTAMPTZ DEFAULT NOW(),
  customer_name    TEXT        NOT NULL,
  customer_email   TEXT        NOT NULL,
  customer_discord TEXT,
  items            JSONB       NOT NULL,
  total            NUMERIC(10,2) NOT NULL,
  status           TEXT        DEFAULT 'pending'
                                CHECK (status IN ('pending','paid','failed')),
  slip_verified    BOOLEAN     DEFAULT FALSE,
  slip_amount      NUMERIC(10,2),
  slip_ref         TEXT,
  slip_date        TEXT
);

ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- Frontend (anon) สามารถสร้าง order ใหม่ได้
CREATE POLICY "anon_insert_orders"
  ON orders FOR INSERT TO anon
  WITH CHECK (true);

-- Edge Functions (service_role) ทำได้ทุกอย่าง
CREATE POLICY "service_all_orders"
  ON orders FOR ALL TO service_role
  USING (true) WITH CHECK (true);


-- ── PRODUCTS TABLE ─────────────────────────────────────────
-- download_url เก็บ server-side ไม่ให้ frontend เห็นโดยตรง
CREATE TABLE IF NOT EXISTS products (
  id           TEXT          PRIMARY KEY,
  name         TEXT          NOT NULL,
  price        NUMERIC(10,2) NOT NULL,
  download_url TEXT          NOT NULL   -- Google Drive link หรือ URL ไฟล์
);

ALTER TABLE products ENABLE ROW LEVEL SECURITY;

-- เฉพาะ Edge Functions (service_role) อ่าน download_url ได้
CREATE POLICY "service_reads_products"
  ON products FOR SELECT TO service_role
  USING (true);


-- ── SEED PRODUCTS ──────────────────────────────────────────
-- ⚠️  เปลี่ยน download_url เป็น Google Drive link จริงของคุณ
--    วิธีได้ link: Drive → คลิกขวาไฟล์ → Share → "Anyone with the link" → Copy link

INSERT INTO products (id, name, price, download_url) VALUES
  ('mv-01', 'Moonveil Magical Pets Add-on',         350.00, 'https://drive.google.com/file/d/REPLACE_ID_1/view?usp=sharing'),
  ('mv-02', 'Custom Skill VFX & Animations Add-on', 490.00, 'https://drive.google.com/file/d/REPLACE_ID_2/view?usp=sharing'),
  ('mv-03', 'Moonveil Crystal PvP Texture Pack',    290.00, 'https://drive.google.com/file/d/REPLACE_ID_3/view?usp=sharing'),
  ('mv-04', 'Cozy Pastel Bunny World Resource Pack',190.00, 'https://drive.google.com/file/d/REPLACE_ID_4/view?usp=sharing'),
  ('mv-05', 'Chibi Moonveil Bunny Warrior Skin',    120.00, 'https://drive.google.com/file/d/REPLACE_ID_5/view?usp=sharing'),
  ('mv-06', 'Cyberpunk Cyber Bunny Premium Skin',   150.00, 'https://drive.google.com/file/d/REPLACE_ID_6/view?usp=sharing')
ON CONFLICT (id) DO NOTHING;
