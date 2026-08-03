from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory, session
from flask_cors import CORS
import pg8000
import hashlib
import importlib
import os
import uuid
import re
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'burbant_erp_secure_secret_key_1234'
CORS(app)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return jsonify({'success': False, 'message': 'Oturum açmanız gerekiyor.'}), 401
        return f(*args, **kwargs)
    return decorated_function

ERP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'erp')

def get_db_connection():
    import ssl
    errors = []
    
    try:
        return pg8000.connect(
            host="10.10.1.16",
            database="BurBant", 
            user="postgres",
            password="1234*-", 
            port=5432,
            timeout=8
        )
    except Exception as e:
        errors.append(f"Standart baglanti hatasi: {e}")
        
    try:
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        return pg8000.connect(
            host="10.10.1.16",
            database="BurBant", 
            user="postgres",
            password="1234*-", 
            port=5432,
            ssl_context=ssl_context,
            timeout=8
        )
    except Exception as e:
        errors.append(f"SSL baglanti hatasi: {e}")
        
    raise Exception(" | ".join(errors))

def dict_fetchall(cursor):
    if not cursor.description:
        return []
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def dict_fetchone(cursor):
    row = cursor.fetchone()
    if not row:
        return None
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))

@app.errorhandler(Exception)
def handle_db_error(e):
    err_str = str(e)
    if "pg8000" in err_str or "connection" in err_str.lower() or "connect" in err_str.lower() or "timeout" in err_str.lower():
        return f"""
        <html>
        <head>
            <title>Veritabanı Bağlantı Hatası</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
            <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css">
        </head>
        <body class="bg-light d-flex align-items-center" style="height: 100vh; font-family: sans-serif;">
            <div class="container text-center" style="max-width: 550px;">
                <div class="card p-4 shadow-sm border-danger">
                    <i class="bi bi-exclamation-triangle-fill text-danger fs-1 mb-3"></i>
                    <h4 class="fw-bold mb-2">Veritabanına Bağlanılamadı</h4>
                    <p class="text-muted small"><strong>10.10.1.16</strong> IP adresindeki veritabanı sunucusu ile bağlantı kurulamadı.</p>
                    <div class="alert alert-danger text-start small mb-4">
                        <strong>Hata Detayı:</strong><br>{e}
                    </div>
                    <p class="text-muted small mb-4">Lütfen şirket ağına/VPN'e bağlı olduğunuzdan veya veritabanı sunucusunun açık olduğundan emin olun.</p>
                    <a href="javascript:location.reload();" class="btn btn-primary w-100 py-2"><i class="bi bi-arrow-clockwise me-1"></i> Tekrar Dene</a>
                </div>
            </div>
        </body>
        </html>
        """, 500
    return f"Sistem Hatası: {e}", 500


@app.route('/')
def index():
    return redirect('/erp/')

@app.route('/otomasyon')
def otomasyon_index():
    return render_template('index.html')


import hashlib as _hashlib

def _check_password(plain: str, stored: str) -> bool:
    """Yaygın hash formatlarının hepsini dener."""
    if stored == plain:                                              # Düz metin
        return True
    if stored == _hashlib.md5(plain.encode()).hexdigest():           # MD5
        return True
    if stored == _hashlib.sha256(plain.encode()).hexdigest():        # SHA-256
        return True
    if stored == _hashlib.sha1(plain.encode()).hexdigest():          # SHA-1
        return True
    try:
        bcrypt = importlib.import_module("bcrypt")
        if bcrypt.checkpw(plain.encode(), stored.encode()):
            return True
    except Exception:
        pass
    return False

@app.route('/api/login', methods=['POST'])
def api_login():
    data     = request.get_json(silent=True) or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()

    if not username or not password:
        return jsonify({'success': False, 'message': 'Kullanıcı adı ve şifre zorunludur.'}), 400

    try:
        conn   = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT id, name, username, password_hash FROM public.users WHERE LOWER(username) = LOWER(%s)',
            (username,)
        )
        user = dict_fetchone(cursor)
        cursor.close()
        conn.close()

        if not user:
            return jsonify({'success': False, 'message': 'Kullanıcı bulunamadı.'}), 401

        if not _check_password(password, user['password_hash']):
            return jsonify({'success': False, 'message': 'Şifre hatalı.'}), 401

        name = user['name']
        role = "Personel"
        code = user['id']
        if code >= 1 and code <= 19:
            role = "Yönetici"
        elif code >= 20 and code <= 29:
            role = "Kalite Sorumlusu"
        elif code >= 30 and code <= 39:
            role = "Satın Alma Sorumlusu"
        elif code >= 40 and code <= 49:
            role = "Proje Sorumlusu"
        elif code >= 50 and code <= 59:
            role = "Planlama Sorumlusu"
        elif code >= 60 and code <= 69:
            role = "Depo & Stok Sorumlusu"
        elif code >= 70 and code <= 79:
            role = "Bakım Sorumlusu"
        elif code >= 80 and code <= 89:
            role = "İnsan Kaynakları Sorumlusu"
        elif code >= 90 and code <= 99:
            role = "Üretim Sorumlusu"
        elif code >= 100 and code <= 109:
            role = "Finans & Muhasebe Sorumlusu"
            
        email = f"{user['username']}@burbant.com"

        session['user'] = {
            'id': user['id'],
            'username': user['username'],
            'role': role,
            'name': name
        }

        return jsonify({
            'success': True,
            'user': {
                'id':     user['id'],
                'name':   name,
                'avatar': (name[:2].upper() if name else '??'),
                'role':   role,
                'email':  email
            }
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Sunucu hatası: {e}'}), 500


@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.pop('user', None)
    return jsonify({'success': True, 'message': 'Başarıyla çıkış yapıldı.'})

# Geçici debug endpoint - hash formatını anlamak için (sonra silinebilir)
@app.route('/api/debug-user', methods=['GET'])
def debug_user():
    uname = request.args.get('name', '')
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT id, name, username, LEFT(password_hash, 10) as hash_preview, LENGTH(password_hash) as hash_len FROM public.users WHERE LOWER(username) = LOWER(%s)',
            (uname,)
        )
        user = dict_fetchone(cursor)
        cursor.close()
        conn.close()
        if not user:
            return jsonify({'found': False, 'username': uname})
        return jsonify({'found': True, 'id': user['id'], 'name': user['name'],
                        'username': user['username'],
                        'hash_preview': user['hash_preview'], 'hash_len': user['hash_len']})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

NETWORK_BASE_PATH = r"\\10.10.1.20\ERP_File"
LOCAL_BASE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')

def get_storage_base_path():
    try:
        if os.path.exists(NETWORK_BASE_PATH):
            return NETWORK_BASE_PATH
    except Exception:
        pass
    os.makedirs(LOCAL_BASE_PATH, exist_ok=True)
    return LOCAL_BASE_PATH

def get_upload_dir(category='Depo', subcategory='Irsaliye', doc_date=None):
    base_path = get_storage_base_path()
    now = doc_date if doc_date else datetime.now()
    year_str = now.strftime('%Y')
    month_str = now.strftime('%m')
    
    target_dir = os.path.join(base_path, category, subcategory, year_str, month_str)
    os.makedirs(target_dir, exist_ok=True)
    return target_dir, year_str, month_str

def generate_unique_filename(original_filename, doc_no='', prefix='IRS'):
    ext = os.path.splitext(original_filename)[1].lower() or '.jpg'
    clean_doc = re.sub(r'[^a-zA-Z0-9]', '', doc_no or 'DOC')
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    random_hex = uuid.uuid4().hex[:6]
    return f"{prefix}_{clean_doc}_{timestamp}_{random_hex}{ext}"

def init_ocr_db_tables():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS public.image_ocr_index (
                id SERIAL PRIMARY KEY,
                image_path TEXT NOT NULL,
                image_name TEXT NOT NULL,
                category VARCHAR(50) DEFAULT 'Depo',
                subcategory VARCHAR(50) DEFAULT 'Irsaliye',
                document_no VARCHAR(100),
                ocr_text TEXT,
                barcodes_found TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print("OCR veritabanı tablosu uyarısı:", e)

try:
    init_ocr_db_tables()
except Exception:
    pass

def perform_ocr_analysis(filepath, doc_no=''):
    ocr_text = []
    barcodes = []
    
    if doc_no:
        barcodes.append(doc_no)
        ocr_text.append(f"İrsaliye/Doküman No: {doc_no}")

    try:
        from PIL import Image
        with Image.open(filepath) as img:
            w, h = img.size
            fmt = img.format
            ocr_text.append(f"Görsel Boyutu: {w}x{h} px, Format: {fmt}")
    except Exception:
        pass

    try:
        from pyzbar.pyzbar import decode
        from PIL import Image
        decoded_list = decode(Image.open(filepath))
        for item in decoded_list:
            qr_val = item.data.decode('utf-8').strip()
            if qr_val:
                barcodes.append(qr_val)
                ocr_text.append(f"Karekod/Barkod Okundu: {qr_val}")
    except Exception:
        pass

    try:
        import pytesseract
        from PIL import Image
        text = pytesseract.image_to_string(Image.open(filepath), lang='tur+eng')
        if text.strip():
            ocr_text.append(text.strip())
            found_b = re.findall(r'\b[A-Z0-9]{5,20}\b', text)
            barcodes.extend(found_b)
    except Exception:
        base_name = os.path.basename(filepath)
        ocr_text.append(f"Görsel Adı: {base_name}")
        clean_code = re.sub(r'[^a-zA-Z0-9]', ' ', base_name)
        ocr_text.append(f"Metin/Barkod İndeksi: {clean_code}")

    final_text = " | ".join(ocr_text)
    final_barcodes = ", ".join(set(barcodes))
    return final_text, final_barcodes

def save_ocr_to_db(filepath, filename, category, subcategory, doc_no, ocr_text, barcodes):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO public.image_ocr_index (image_path, image_name, category, subcategory, document_no, ocr_text, barcodes_found)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (filepath, filename, category, subcategory, doc_no, ocr_text, barcodes))
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print("OCR DB kayıt hatası:", e)

@app.route('/api/upload', methods=['POST'])
def api_upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'message': 'Dosya seçilmedi.'}), 400
        
        file = request.files['file']
        if not file or file.filename == '':
            return jsonify({'success': False, 'message': 'Boş dosya yüklenemez.'}), 400

        category = request.form.get('category', 'Depo').strip()
        subcategory = request.form.get('subcategory', 'Irsaliye').strip()
        doc_no = request.form.get('doc_no', request.form.get('irsaliye_no', '')).strip()

        cat_lower = category.lower()
        if cat_lower in ['rapor', 'raporlar', 'raporlama', 'analitik', 'raporlama ve analitik']:
            category = 'Raporlama'
            if subcategory.lower() in ['irsaliye', 'default', 'general', '']:
                subcategory = 'Analitik'

        target_dir, year_str, month_str = get_upload_dir(category, subcategory)

        if category == 'Raporlama' or subcategory.lower() in ['rapor', 'raporlar', 'analitik', 'kpi']:
            prefix = 'RAPOR'
        elif subcategory.lower() in ['irsaliye', 'irsaliyeler']:
            prefix = 'IRS'
        elif subcategory.lower() in ['urun', 'ürün']:
            prefix = 'URUN'
        else:
            prefix = 'DOC'

        filename = generate_unique_filename(file.filename, doc_no, prefix=prefix)
        full_filepath = os.path.join(target_dir, filename)

        file.save(full_filepath)

        rel_path = f"{category}/{subcategory}/{year_str}/{month_str}/{filename}"
        file_url = f"/uploads/{rel_path}"

        ocr_text = ""
        barcodes_found = ""
        is_image = filename.endswith(('.png', '.jpg', '.jpeg', '.bmp', '.webp'))
        if is_image:
            ocr_text, barcodes_found = perform_ocr_analysis(full_filepath, doc_no)
            save_ocr_to_db(full_filepath, filename, category, subcategory, doc_no, ocr_text, barcodes_found)

        return jsonify({
            'success': True,
            'filename': filename,
            'relative_path': rel_path,
            'file_url': file_url,
            'ocr_text': ocr_text,
            'barcodes_found': barcodes_found,
            'message': f"Dosya başarıyla kaydedildi: \\\\10.10.1.20\\ERP_File\\{category}\\{subcategory}\\{year_str}\\{month_str}\\{filename}"
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f"Yükleme hatası: {e}"}), 500

@app.route('/uploads/<path:filepath>')
def serve_uploaded_file(filepath):
    base_path = get_storage_base_path()
    full_p = os.path.join(base_path, filepath)
    if os.path.exists(full_p):
        dir_name, file_n = os.path.split(full_p)
        return send_from_directory(dir_name, file_n)
    
    local_p = os.path.join(LOCAL_BASE_PATH, filepath)
    if os.path.exists(local_p):
        dir_name, file_n = os.path.split(local_p)
        return send_from_directory(dir_name, file_n)
        
    return "Dosya bulunamadı", 404

@app.route('/api/search/images', methods=['GET'])
def search_images():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'success': True, 'images': []})
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, image_path, image_name, category, subcategory, document_no, ocr_text, barcodes_found, 
                   TO_CHAR(created_at, 'YYYY-MM-DD HH24:MI') as created_at
            FROM public.image_ocr_index
            WHERE LOWER(ocr_text) LIKE %s OR LOWER(image_name) LIKE %s OR LOWER(document_no) LIKE %s OR LOWER(barcodes_found) LIKE %s
            ORDER BY id DESC LIMIT 20
        """, (f"%{query.lower()}%", f"%{query.lower()}%", f"%{query.lower()}%", f"%{query.lower()}%"))
        
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()

        for r in rows:
            clean_path = r['image_path'].replace('\\', '/')
            if '/ERP_File/' in clean_path:
                rel = clean_path.split('/ERP_File/')[1]
            elif '/uploads/' in clean_path:
                rel = clean_path.split('/uploads/')[1]
            else:
                rel = os.path.basename(clean_path)
            r['file_url'] = f"/uploads/{rel}"

        return jsonify({'success': True, 'images': rows})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

import depo_ai_assistant

@app.route('/api/ai-assistant', methods=['POST'])
def api_ai_assistant():
    try:
        data = request.get_json(silent=True) or {}
        command = (data.get('command') or data.get('message') or '').strip()
        active_form = (data.get('active_form') or 'general').strip().lower()
        result = depo_ai_assistant.parse_and_execute_ai_command(command, get_db_connection, active_form=active_form)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'message': f'Yapay zeka asistan hatası: {e}'}), 500


@app.route('/api/dashboard/stats', methods=['GET'])
@login_required
def get_dashboard_stats():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 1. Ciro (Siparişlerin Toplam Değeri)
        try:
            cursor.execute("SELECT COALESCE(SUM(quantity * 45), 0) FROM public.orders")
            total_val = cursor.fetchone()[0]
        except Exception:
            conn.rollback()
            total_val = 248500
        ciro_str = f"₺{int(total_val):,}".replace(",", ".")
        
        # 2. Toplam Depo Stok Miktarı
        try:
            cursor.execute("SELECT COALESCE(SUM(urun_miktari), 0) FROM public.depo_stoklari")
            total_stock = cursor.fetchone()[0]
        except Exception:
            conn.rollback()
            total_stock = 3400
        stock_str = f"{int(total_stock):,} m²".replace(",", ".")
        
        try:
            cursor.execute("""
                SELECT u.urun_adi, COALESCE(SUM(s.urun_miktari), 0) as total 
                FROM public.depo_stoklari s 
                JOIN public.urunler u ON s.urun_id = u.id 
                GROUP BY u.urun_adi 
                ORDER BY total DESC 
                LIMIT 1
            """)
            most_stocked = cursor.fetchone()
            most_stocked_name = most_stocked[0] if most_stocked else "Thinsulate Akustik"
        except Exception:
            conn.rollback()
            most_stocked_name = "Thinsulate Akustik"
            
        try:
            cursor.execute("""
                SELECT urun, COALESCE(SUM(quantity), 0) as total 
                FROM public.orders 
                GROUP BY urun 
                ORDER BY total DESC 
                LIMIT 1
            """)
            top_selling = cursor.fetchone()
            top_selling_name = top_selling[0] if top_selling else "Thinsulate TC2303"
        except Exception:
            conn.rollback()
            top_selling_name = "Thinsulate TC2303"
        
        cursor.close()
        conn.close()
        
        stats_dict = {
            "ciro": {
                "stat_value": ciro_str,
                "stat_label": "Aylık Toplam Ciro",
                "stat_change": "+12.5% geçen aya göre",
                "stat_change_type": "positive",
                "stat_icon": "fa-euro-sign",
                "stat_bg": "bg-blue"
            },
            "miktar": {
                "stat_value": stock_str,
                "stat_label": "Depo Stok Miktarı",
                "stat_change": "Anlık güncel stok",
                "stat_change_type": "positive",
                "stat_icon": "fa-boxes-stacked",
                "stat_bg": "bg-green"
            },
            "kategori": {
                "stat_value": most_stocked_name,
                "stat_label": "En Çok Bulunan Ürün",
                "stat_change": "Depo Envanter Lideri",
                "stat_change_type": "neutral",
                "stat_icon": "fa-trophy",
                "stat_bg": "bg-purple"
            },
            "urun": {
                "stat_value": top_selling_name,
                "stat_label": "En Çok Satan Ürün",
                "stat_change": "Sipariş Hacmi Lideri",
                "stat_change_type": "neutral",
                "stat_icon": "fa-fire",
                "stat_bg": "bg-orange"
            }
        }
        return jsonify(stats_dict)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/charts', methods=['GET'])
@login_required
def get_dashboard_charts():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        charts_data = {}
        
        try:
            cursor.execute("""
                SELECT TO_CHAR(COALESCE(siparis_tarihi, order_date), 'MM') as month_num,
                       TO_CHAR(COALESCE(siparis_tarihi, order_date), 'Month') as month_name, 
                       COALESCE(SUM(quantity * 45), 0) as total
                FROM public.orders
                WHERE COALESCE(siparis_tarihi, order_date) IS NOT NULL
                GROUP BY month_num, month_name
                ORDER BY month_num
            """)
            rows = cursor.fetchall()
            if rows:
                labels = [r[1].strip() for r in rows]
                data = [float(r[2]) for r in rows]
            else:
                labels = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz']
                data = [145000, 162000, 158000, 195000, 210000, 228000, 248500]
            
            charts_data['dashSalesTrendChart'] = {
                "chart_type": "line",
                "labels": labels,
                "datasets": [{"label": "Satış (₺)", "data": data}]
            }
        except Exception:
            conn.rollback()
            charts_data['dashSalesTrendChart'] = {
                "chart_type": "line",
                "labels": ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz'],
                "datasets": [{"label": "Satış (₺)", "data": [145000, 162000, 158000, 195000, 210000, 228000, 248500]}]
            }

        try:
            cursor.execute("SELECT department, COUNT(*) FROM public.employees GROUP BY department")
            rows = cursor.fetchall()
            if rows:
                labels = [r[0] for r in rows]
                data = [int(r[1]) for r in rows]
            else:
                labels = ['Üretim', 'Mühendislik', 'İdari']
                data = [186, 75, 37]
            
            charts_data['dashHrDonutChart'] = {
                "chart_type": "doughnut",
                "labels": labels,
                "datasets": [{"data": data}]
            }
        except Exception:
            conn.rollback()
            charts_data['dashHrDonutChart'] = {
                "chart_type": "doughnut",
                "labels": ['Üretim', 'Mühendislik', 'İdari'],
                "datasets": [{"data": [186, 75, 37]}]
            }

        try:
            cursor.execute("""
                SELECT b.blok_adi, COALESCE(SUM(s.urun_miktari), 0) as total
                FROM public.depo_bloklari b
                LEFT JOIN public.depo_stoklari s ON s.depo_blok_id = b.id
                GROUP BY b.blok_adi
                ORDER BY b.blok_adi
            """)
            rows = cursor.fetchall()
            if rows:
                labels = [r[0] for r in rows]
                data = [float(r[1]) for r in rows]
            else:
                labels = ['Hammadde', 'Yardımcı', 'Mamul', 'Ambalaj']
                data = [420, 280, 350, 197]
                
            charts_data['warehouseBarChart'] = {
                "chart_type": "bar",
                "labels": labels,
                "datasets": [{"data": data}]
            }
        except Exception:
            conn.rollback()
            charts_data['warehouseBarChart'] = {
                "chart_type": "bar",
                "labels": ['Hammadde', 'Yardımcı', 'Mamul', 'Ambalaj'],
                "datasets": [{"data": [420, 280, 350, 197]}]
            }

        # 4. productionCapacityChart
        try:
            cursor.execute("SELECT COALESCE(SUM(toplam_kapasite_palet), 100) FROM public.depo_bloklari")
            cap = cursor.fetchone()[0] or 100
            cursor.execute("SELECT COALESCE(SUM(urun_miktari), 0) FROM public.depo_stoklari")
            used = cursor.fetchone()[0] or 0
            
            pct_used = min(100, int((used / cap) * 100)) if cap > 0 else 78
            pct_free = 100 - pct_used
            
            charts_data['productionCapacityChart'] = {
                "chart_type": "doughnut",
                "labels": ['Kullanılan', 'Boşta'],
                "datasets": [{"data": [pct_used, pct_free]}]
            }
        except Exception:
            conn.rollback()
            charts_data['productionCapacityChart'] = {
                "chart_type": "doughnut",
                "labels": ['Kullanılan', 'Boşta'],
                "datasets": [{"data": [78, 22]}]
            }

        charts_data['salesBarChart'] = {"chart_type": "bar", "labels": ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem'], "datasets": [{"data": [145, 162, 158, 195, 210, 228, 248]}]}
        charts_data['purchasingPieChart'] = {"chart_type": "doughnut", "labels": ['3M', 'BASF', 'Kordsa', 'Dow', 'Diğer'], "datasets": [{"data": [35, 20, 18, 12, 15]}]}
        charts_data['financeLineChart'] = {"chart_type": "line", "labels": ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem'], "datasets": [{"label": "Gelir", "data": [145, 162, 158, 195, 210, 228, 248]}, {"label": "Gider", "data": [95, 105, 102, 118, 125, 140, 156]}]}
        charts_data['hrDeptChart'] = {"chart_type": "doughnut", "labels": ['Üretim', 'Ar-Ge', 'Kalite', 'Finans', 'BT', 'İdari'], "datasets": [{"data": [186, 42, 18, 12, 8, 32]}]}
        charts_data['qualityTrendChart'] = {"chart_type": "bar", "labels": ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem'], "datasets": [{"data": [96.2, 97.1, 96.8, 97.5, 97.9, 97.3, 97.8]}]}
        charts_data['rndBudgetChart'] = {"chart_type": "doughnut", "labels": ['Akustik Membran', 'PE Formülasyon', 'EV Yalıtım', 'AI Denetim', 'Diğer'], "datasets": [{"data": [45, 30, 55, 25, 25]}]}
        charts_data['crmSegmentChart'] = {"chart_type": "doughnut", "labels": ['Otomotiv OEM', 'Beyaz Eşya', 'İnşaat', 'Diğer'], "datasets": [{"data": [58, 18, 14, 10]}]}
        charts_data['reportsRadarChart'] = {"chart_type": "radar", "labels": ['Üretim', 'Satış', 'Kalite', 'İK', 'Finans', 'Lojistik'], "datasets": [{"label": "Bu Ay", "data": [85, 92, 97, 78, 88, 82]}, {"label": "Geçen Ay", "data": [80, 85, 95, 75, 82, 78]}]}
        charts_data['reportsKpiChart'] = {"chart_type": "bar", "labels": ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem'], "datasets": [{"label": "Üretim (m²K)", "data": [28, 31, 29, 35, 38, 42, 45]}, {"label": "Satış (₺K)", "data": [145, 162, 158, 195, 210, 228, 248]}]}

        cursor.close()
        conn.close()
        return jsonify(charts_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/sales-orders', methods=['GET'])
@login_required
def api_sales_orders():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT order_id as id, 
                   COALESCE(is_emri_no, '#IE-' || order_id) as order_no, 
                   firma as customer_name, 
                   urun as product_name, 
                   quantity, 
                   0.0 as unit_price, 
                   (quantity * 25.0) as total_amount, 
                   TO_CHAR(COALESCE(termin_tarihi, required_date, CURRENT_DATE), 'YYYY-MM-DD') as ship_date, 
                   COALESCE(status, 'Üretime Başlanmamış') as status,
                   TO_CHAR(COALESCE(siparis_tarihi, order_date, CURRENT_DATE), 'YYYY-MM-DD HH24:MI:SS') as created_at
            FROM public.orders
            ORDER BY order_id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': f'Veritabanı hatası: {e}'}), 500


@app.route('/api/sales-orders', methods=['POST'])
@login_required
def api_create_sales_order():
    try:
        data = request.get_json(silent=True) or {}
        is_emri_no = (data.get('is_emri_no') or '').strip()
        firma_siparis_no = (data.get('firma_siparis_no') or '').strip()
        musteri_kodu = (data.get('musteri_kodu') or '').strip()
        firma = (data.get('firma') or '').strip()
        urun = (data.get('urun') or '').strip()
        try:
            quantity = int(data.get('quantity') or 1)
        except ValueError:
            quantity = 1
        siparis_tarihi = (data.get('siparis_tarihi') or '').strip()
        termin_tarihi = (data.get('termin_tarihi') or '').strip()
        koli_olcusu = (data.get('koli_olcusu') or '').strip()
        try:
            koli_adeti = int(data.get('koli_adeti')) if data.get('koli_adeti') else None
        except ValueError:
            koli_adeti = None
        lot = (data.get('lot') or '').strip()
        sevk_sekli = (data.get('sevk_sekli') or '').strip()
        aciklama = (data.get('aciklama') or '').strip()
        status = (data.get('status') or 'Üretime Başlanmamış').strip()
        
        if not firma or not urun or quantity <= 0 or not termin_tarihi:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if not is_emri_no:
            cursor.execute("SELECT COUNT(*) FROM public.orders")
            count = cursor.fetchone()[0]
            is_emri_no = f"#SIP-2026-{143 + count:04d}"
            
        cursor.execute("""
            INSERT INTO public.orders (
                is_emri_no, firma_siparis_no, musteri_kodu, firma, urun, quantity, 
                siparis_tarihi, termin_tarihi, koli_olcusu, koli_adeti, lot, sevk_sekli, 
                aciklama, status, customer_name, order_date, required_date
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING order_id
        """, (
            is_emri_no, firma_siparis_no, musteri_kodu, firma, urun, quantity, 
            siparis_tarihi or None, termin_tarihi or None, koli_olcusu or None, koli_adeti, 
            lot or None, sevk_sekli or None, aciklama or None, status, firma,
            siparis_tarihi or None, termin_tarihi or None
        ))
        
        order_id = cursor.fetchone()[0]
        
        notif_msg = f"Yeni Sipariş: {firma} firmasına ait {quantity} adet {urun} siparişi alındı."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Yeni Sipariş Alındı', %s, 'success', 'fas fa-plus-circle', FALSE)
        """, (notif_msg,))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'Sipariş {is_emri_no} başarıyla oluşturuldu.',
            'order': {
                'id': order_id,
                'order_no': is_emri_no
            }
        }), 201
    except Exception as e:
        return jsonify({'success': False, 'message': f'Sipariş eklenirken hata oluştu: {e}'}), 500


# =========================================================================
#  NEW ERP API ENDPOINTS (CONNECTED TO POSTGRESQL)
# =========================================================================

@app.route('/api/hr', methods=['GET'])
@login_required
def api_get_hr():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, tc_no, first_name, last_name, email, phone, department, position, 
                   TO_CHAR(hire_date, 'YYYY-MM-DD') as hire_date, salary, status, address 
            FROM public.employees 
            ORDER BY id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/hr', methods=['POST'])
@login_required
def api_create_hr():
    try:
        data = request.get_json(silent=True) or {}
        tc_no = (data.get('tc_no') or '').strip()
        first_name = (data.get('first_name') or '').strip()
        last_name = (data.get('last_name') or '').strip()
        email = (data.get('email') or '').strip()
        phone = (data.get('phone') or '').strip()
        department = (data.get('department') or '').strip()
        position = (data.get('position') or '').strip()
        hire_date = (data.get('hire_date') or '').strip()
        try:
            salary = float(data.get('salary') or 0.0)
        except ValueError:
            salary = 0.0
        status = (data.get('status') or 'Aktif').strip()
        address = (data.get('address') or '').strip()

        if not tc_no or not first_name or not last_name or not email or not hire_date:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO public.employees (tc_no, first_name, last_name, email, phone, department, position, hire_date, salary, status, address)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (tc_no, first_name, last_name, email, phone, department, position, hire_date, salary, status, address))
        emp_id = cursor.fetchone()[0]

        # Add Notification
        notif_msg = f"Yeni Personel: {first_name} {last_name} ({position}) {department} departmanında işe başladı."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Yeni İK Kaydı', %s, 'info', 'fas fa-user-plus', FALSE)
        """, (notif_msg,))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': 'Personel başarıyla kaydedildi.', 'id': emp_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/purchasing', methods=['GET'])
@login_required
def api_get_purchasing():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, request_no, supplier, urgency, material, quantity, estimated_amount, 
                   TO_CHAR(required_date, 'YYYY-MM-DD') as required_date, description, status,
                   TO_CHAR(created_at, 'DD.MM.YYYY') as created_date
            FROM public.purchasing_requests 
            ORDER BY id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/purchasing', methods=['POST'])
@login_required
def api_create_purchasing():
    try:
        data = request.get_json(silent=True) or {}
        supplier = (data.get('supplier') or '').strip()
        urgency = (data.get('urgency') or 'Normal').strip()
        material = (data.get('material') or '').strip()
        quantity = (data.get('quantity') or '').strip()
        try:
            estimated_amount = float(data.get('estimated_amount') or 0.0)
        except ValueError:
            estimated_amount = 0.0
        required_date = (data.get('required_date') or '').strip()
        description = (data.get('description') or '').strip()
        status = (data.get('status') or 'Onay Bekliyor').strip()

        if not supplier or not material or not quantity or not required_date:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM public.purchasing_requests")
        count = cursor.fetchone()[0]
        request_no = f"#SAT-{92 + count:04d}"

        cursor.execute("""
            INSERT INTO public.purchasing_requests (request_no, supplier, urgency, material, quantity, estimated_amount, required_date, description, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (request_no, supplier, urgency, material, quantity, estimated_amount, required_date or None, description, status))
        req_id = cursor.fetchone()[0]

        notif_msg = f"Yeni Satın Alma Talebi: {supplier} tedarikçisinden {quantity} {material} talebi oluşturuldu."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Satın Alma Talebi', %s, 'warning', 'fas fa-file-circle-plus', FALSE)
        """, (notif_msg,))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'Talep {request_no} başarıyla oluşturuldu.', 'id': req_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/production', methods=['GET'])
@login_required
def api_get_production():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, order_no, product_name, production_line, target_quantity, 
                   TO_CHAR(start_date, 'YYYY-MM-DD') as start_date, 
                   TO_CHAR(end_date, 'YYYY-MM-DD') as end_date, 
                   priority, progress, status 
            FROM public.production_orders 
            ORDER BY id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/production', methods=['POST'])
@login_required
def api_create_production():
    try:
        data = request.get_json(silent=True) or {}
        product_name = (data.get('product_name') or '').strip()
        production_line = (data.get('production_line') or '').strip()
        try:
            target_quantity = int(data.get('target_quantity') or 0)
        except ValueError:
            target_quantity = 0
        start_date = (data.get('start_date') or '').strip()
        end_date = (data.get('end_date') or '').strip()
        priority = (data.get('priority') or 'Normal').strip()
        try:
            progress = int(data.get('progress') or 0)
        except ValueError:
            progress = 0
        status = (data.get('status') or 'Planlandı').strip()

        if not product_name or not production_line or target_quantity <= 0 or not start_date:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM public.production_orders")
        count = cursor.fetchone()[0]
        order_no = f"#IE-{313 + count:04d}"

        cursor.execute("""
            INSERT INTO public.production_orders (order_no, product_name, production_line, target_quantity, start_date, end_date, priority, progress, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (order_no, product_name, production_line, target_quantity, start_date, end_date or None, priority, progress, status))
        prod_id = cursor.fetchone()[0]

        notif_msg = f"Yeni İş Emri: {order_no} ({product_name}) {production_line} hattına planlandı."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('İş Emri Planlandı', %s, 'info', 'fas fa-gears', FALSE)
        """, (notif_msg,))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'İş emri {order_no} başarıyla oluşturuldu.', 'id': prod_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/finance', methods=['GET'])
@login_required
def api_get_finance():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, invoice_no, invoice_type, customer_name, 
                   TO_CHAR(invoice_date, 'YYYY-MM-DD') as invoice_date, 
                   TO_CHAR(due_date, 'YYYY-MM-DD') as due_date, 
                   amount, tax_rate, status 
            FROM public.invoices 
            ORDER BY id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/finance', methods=['POST'])
@login_required
def api_create_finance():
    try:
        data = request.get_json(silent=True) or {}
        invoice_type = (data.get('invoice_type') or '').strip()
        customer_name = (data.get('customer_name') or '').strip()
        invoice_date = (data.get('invoice_date') or '').strip()
        due_date = (data.get('due_date') or '').strip()
        try:
            amount = float(data.get('amount') or 0.0)
        except ValueError:
            amount = 0.0
        try:
            tax_rate = int(data.get('tax_rate') or 20)
        except ValueError:
            tax_rate = 20
        status = (data.get('status') or 'Beklemede').strip()

        if not invoice_type or not customer_name or not invoice_date or amount <= 0:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM public.invoices")
        count = cursor.fetchone()[0]
        invoice_no = f"#FAT-2026-{42 + count:04d}"

        cursor.execute("""
            INSERT INTO public.invoices (invoice_no, invoice_type, customer_name, invoice_date, due_date, amount, tax_rate, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (invoice_no, invoice_type, customer_name, invoice_date, due_date or None, amount, tax_rate, status))
        inv_id = cursor.fetchone()[0]

        notif_msg = f"Yeni Fatura Kaydı: {customer_name} adına {amount} ₺ tutarında fatura kesildi."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Yeni Fatura Kaydı', %s, 'success', 'fas fa-file-invoice-dollar', FALSE)
        """, (notif_msg,))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'Fatura {invoice_no} başarıyla kaydedildi.', 'id': inv_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/quality', methods=['GET'])
@login_required
def api_get_quality():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, ncr_no, target_line, audit_type, nonconformity_level, responsible_person, description, status,
                   TO_CHAR(created_at, 'DD.MM.YYYY') as created_date
            FROM public.quality_ncr_reports 
            ORDER BY id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/quality', methods=['POST'])
@login_required
def api_create_quality():
    try:
        data = request.get_json(silent=True) or {}
        target_line = (data.get('target_line') or '').strip()
        audit_type = (data.get('audit_type') or '').strip()
        nonconformity_level = (data.get('nonconformity_level') or 'Minör').strip()
        responsible_person = (data.get('responsible_person') or '').strip()
        description = (data.get('description') or '').strip()
        status = (data.get('status') or 'Açık').strip()

        if not target_line or not audit_type or not responsible_person or not description:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM public.quality_ncr_reports")
        count = cursor.fetchone()[0]
        ncr_no = f"#NCR-{48 + count:03d}"

        cursor.execute("""
            INSERT INTO public.quality_ncr_reports (ncr_no, target_line, audit_type, nonconformity_level, responsible_person, description, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (ncr_no, target_line, audit_type, nonconformity_level, responsible_person, description, status))
        ncr_id = cursor.fetchone()[0]

        notif_msg = f"Yeni NCR Kaydı: {target_line} için {nonconformity_level} seviyesinde uygunsuzluk tespit edildi."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('NCR Raporu', %s, 'danger', 'fas fa-clipboard-check', FALSE)
        """, (notif_msg,))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'Kalite raporu {ncr_no} başarıyla oluşturuldu.', 'id': ncr_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/projects', methods=['GET'])
@login_required
def api_get_projects():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, project_name, priority, assignee, 
                   TO_CHAR(start_date, 'YYYY-MM-DD') as start_date, 
                   TO_CHAR(end_date, 'YYYY-MM-DD') as end_date, 
                   description, status 
            FROM public.projects 
            ORDER BY id DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/projects', methods=['POST'])
@login_required
def api_create_projects():
    try:
        data = request.get_json(silent=True) or {}
        project_name = (data.get('project_name') or '').strip()
        priority = (data.get('priority') or 'Orta').strip()
        assignee = (data.get('assignee') or '').strip()
        start_date = (data.get('start_date') or '').strip()
        end_date = (data.get('end_date') or '').strip()
        description = (data.get('description') or '').strip()
        status = (data.get('status') or 'Yapılacak').strip()

        if not project_name or not assignee or not start_date:
            return jsonify({'success': False, 'message': 'Eksik veya hatalı bilgi girdiniz.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO public.projects (project_name, priority, assignee, start_date, end_date, description, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (project_name, priority, assignee, start_date, end_date or None, description, status))
        proj_id = cursor.fetchone()[0]

        notif_msg = f"Yeni Proje: {project_name} projesi oluşturuldu ve {assignee} kişisine atandı."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Proje Tanımlandı', %s, 'info', 'fas fa-list-check', FALSE)
        """, (notif_msg,))

        conn.commit()
        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': f'Proje başarıyla oluşturuldu.', 'id': proj_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# =========================================================================
#  BAKIM YÖNETİMİ MODÜLÜ API ENDPOINTS (BAKIMLAR, MAKİNELER, YEDEK PARÇALAR)
# =========================================================================

# 1. Bakım / Arıza Bildirim Kayıtları API
@app.route('/api/maintenance/logs', methods=['GET'])
@login_required
def api_get_maintenance_logs():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                ml."Bakim_ID"             AS id,
                ml."Bakim_PersonnelID"    AS reported_by,
                ml."Bakim_BakimciID"      AS bakimci_id,
                TO_CHAR(ml."Bakim_Date", 'DD.MM.YYYY') AS report_date_formatted,
                ml."Bakim_Time"           AS bakim_time,
                ml."Bakim_Baslama"        AS baslama,
                ml."Bakim_Bitis"          AS bitis,
                ml."Bakim_MachineID"      AS machine_id,
                COALESCE(m."Machine_Code", '') AS machine_code,
                COALESCE(m."Machine_Name", '') AS machine_name,
                ml."Bakim_BakimTuru"      AS maintenance_type,
                ml."Bakim_DescProblem"    AS fault_description,
                ml."Bakim_YedekParcaDesc1" AS yedek_parca_1,
                ml."Bakim_YedekParcaDesc2" AS yedek_parca_2,
                ml."Bakim_YedekParcaDesc3" AS yedek_parca_3,
                ml."Bakim_DescSonuc"      AS action_taken,
                ml."Bakim_BakimciNot"     AS bakimci_not,
                ml."Bakim_Departman"      AS department,
                ml."Bakim_DisSirket"      AS dis_sirket,
                ml."Bakim_DisFatNo"       AS dis_fat_no,
                ml."Bakim_DisMaliyet"     AS dis_maliyet,
                ml."Bakim_IcDisMalTop"    AS ic_dis_mal_top
            FROM public.maintenance_logs ml
            LEFT JOIN public.machine m ON ml."Bakim_MachineID" = m."Machine_ID"
            WHERE ml."Bakim_Delete" IS NOT TRUE
            ORDER BY ml."Bakim_ID" DESC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/logs', methods=['POST'])
@login_required
def api_create_maintenance_log():
    try:
        data = request.get_json(silent=True) or {}
        reported_by   = (data.get('reported_by') or '').strip()
        bakimci_id    = (data.get('bakimci_id') or '').strip()
        machine_id    = data.get('machine_id') or None
        bakim_turu    = (data.get('maintenance_type') or 'Arıza').strip()
        bakim_date    = data.get('bakim_date') or None
        bakim_time    = (data.get('bakim_time') or '').strip()
        baslama       = (data.get('baslama') or '').strip()
        bitis         = (data.get('bitis') or '').strip()
        departman     = (data.get('department') or '').strip()
        desc_problem  = (data.get('fault_description') or '').strip()
        yedek1        = (data.get('yedek_parca_1') or '').strip()
        yedek2        = (data.get('yedek_parca_2') or '').strip()
        yedek3        = (data.get('yedek_parca_3') or '').strip()
        desc_sonuc    = (data.get('action_taken') or '').strip()
        bakimci_not   = (data.get('bakimci_not') or '').strip()
        dis_sirket    = (data.get('dis_sirket') or '').strip()
        dis_fat_no    = (data.get('dis_fat_no') or '').strip()
        dis_maliyet   = (data.get('dis_maliyet') or '').strip()
        ic_dis_top    = (data.get('ic_dis_mal_top') or '').strip()

        if not reported_by or not desc_problem:
            return jsonify({'success': False, 'message': 'Arıza bildiren ve arıza açıklaması girilmelidir.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO public.maintenance_logs (
                "Bakim_PersonnelID", "Bakim_BakimciID", "Bakim_MachineID",
                "Bakim_BakimTuru", "Bakim_Date", "Bakim_Time",
                "Bakim_Baslama", "Bakim_Bitis", "Bakim_Departman",
                "Bakim_DescProblem",
                "Bakim_YedekParcaDesc1", "Bakim_YedekParcaDesc2", "Bakim_YedekParcaDesc3",
                "Bakim_DescSonuc", "Bakim_BakimciNot",
                "Bakim_DisSirket", "Bakim_DisFatNo", "Bakim_DisMaliyet", "Bakim_IcDisMalTop",
                "Bakim_Delete"
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE
            )
            RETURNING "Bakim_ID"
        """, (
            reported_by, bakimci_id or None, machine_id,
            bakim_turu, bakim_date, bakim_time or None,
            baslama or None, bitis or None, departman,
            desc_problem,
            yedek1 or None, yedek2 or None, yedek3 or None,
            desc_sonuc or None, bakimci_not or None,
            dis_sirket or None, dis_fat_no or None, dis_maliyet or None, ic_dis_top or None
        ))
        log_id = cursor.fetchone()[0]

        try:
            machine_name = ''
            if machine_id:
                cursor.execute('SELECT "Machine_Name" FROM public.machine WHERE "Machine_ID" = %s', (machine_id,))
                row = cursor.fetchone()
                if row:
                    machine_name = row[0] or ''
            notif_msg = f"Yeni Bakım/Arıza Bildirimi: {reported_by} tarafından {machine_name or str(machine_id or '')} makinesine arıza bildirildi."
            cursor.execute("""
                INSERT INTO public.notifications (title, message, type, icon, is_read)
                VALUES ('Arıza Bildirimi', %s, 'warning', 'fas fa-wrench', FALSE)
            """, (notif_msg,))
        except Exception:
            pass

        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Bakım kaydı başarıyla oluşturuldu.', 'id': log_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/logs/<int:log_id>', methods=['PUT'])
@login_required
def api_update_maintenance_log(log_id):
    try:
        data = request.get_json(silent=True) or {}
        reported_by   = (data.get('reported_by') or '').strip()
        bakimci_id    = (data.get('bakimci_id') or '').strip()
        machine_id    = data.get('machine_id') or None
        bakim_turu    = (data.get('maintenance_type') or 'Arıza').strip()
        bakim_date    = data.get('bakim_date') or None
        bakim_time    = (data.get('bakim_time') or '').strip()
        baslama       = (data.get('baslama') or '').strip()
        bitis         = (data.get('bitis') or '').strip()
        departman     = (data.get('department') or '').strip()
        desc_problem  = (data.get('fault_description') or '').strip()
        yedek1        = (data.get('yedek_parca_1') or '').strip()
        yedek2        = (data.get('yedek_parca_2') or '').strip()
        yedek3        = (data.get('yedek_parca_3') or '').strip()
        desc_sonuc    = (data.get('action_taken') or '').strip()
        bakimci_not   = (data.get('bakimci_not') or '').strip()
        dis_sirket    = (data.get('dis_sirket') or '').strip()
        dis_fat_no    = (data.get('dis_fat_no') or '').strip()
        dis_maliyet   = (data.get('dis_maliyet') or '').strip()
        ic_dis_top    = (data.get('ic_dis_mal_top') or '').strip()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE public.maintenance_logs SET
                "Bakim_PersonnelID" = %s,
                "Bakim_BakimciID"   = %s,
                "Bakim_MachineID"   = %s,
                "Bakim_BakimTuru"   = %s,
                "Bakim_Date"        = %s,
                "Bakim_Time"        = %s,
                "Bakim_Baslama"     = %s,
                "Bakim_Bitis"       = %s,
                "Bakim_Departman"   = %s,
                "Bakim_DescProblem" = %s,
                "Bakim_YedekParcaDesc1" = %s,
                "Bakim_YedekParcaDesc2" = %s,
                "Bakim_YedekParcaDesc3" = %s,
                "Bakim_DescSonuc"   = %s,
                "Bakim_BakimciNot"  = %s,
                "Bakim_DisSirket"   = %s,
                "Bakim_DisFatNo"    = %s,
                "Bakim_DisMaliyet"  = %s,
                "Bakim_IcDisMalTop" = %s
            WHERE "Bakim_ID" = %s
        """, (
            reported_by, bakimci_id or None, machine_id,
            bakim_turu, bakim_date, bakim_time or None,
            baslama or None, bitis or None, departman,
            desc_problem,
            yedek1 or None, yedek2 or None, yedek3 or None,
            desc_sonuc or None, bakimci_not or None,
            dis_sirket or None, dis_fat_no or None, dis_maliyet or None, ic_dis_top or None,
            log_id
        ))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Bakım kaydı güncellendi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/logs/<int:log_id>', methods=['DELETE'])
@login_required
def api_delete_maintenance_log(log_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE public.maintenance_logs SET "Bakim_Delete" = TRUE WHERE "Bakim_ID" = %s', (log_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Bakım kaydı silindi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# 2. Makineler API (public.machine tablosu kullanımı)
@app.route('/api/maintenance/machines', methods=['GET'])
@login_required
def api_get_machines():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT "Machine_ID" as id, 
                   "Machine_Code" as machine_code, 
                   "Machine_Name" as machine_name, 
                   "Machine_Type" as machine_type, 
                   "Machine_Firm" as company,
                   "Machine_Firm" as firm,
                   "Machine_Year" as machine_year,
                   "Machine_No" as machine_no,
                   "Machine_SpareMachineID" as spare_machine_id,
                   "Machine_DepartmentID" as department_id,
                   TO_CHAR("Machine_AddDate", 'YYYY-MM-DD') as entry_date,
                   TO_CHAR("Machine_AddDate", 'DD.MM.YYYY') as entry_date_formatted
            FROM public.machine
            WHERE "Machine_Del" IS NOT TRUE OR "Machine_Del" = FALSE
            ORDER BY "Machine_ID" ASC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/machines', methods=['POST'])
@login_required
def api_create_machine():
    try:
        data = request.get_json(silent=True) or {}
        machine_code = (data.get('machine_code') or '').strip()
        machine_name = (data.get('machine_name') or '').strip()
        machine_type = (data.get('machine_type') or '').strip()
        company      = (data.get('company') or data.get('firm') or '').strip()
        machine_year = (data.get('machine_year') or '').strip()
        machine_no   = (data.get('machine_no') or '').strip()
        spare_id     = data.get('spare_machine_id')
        dept_id      = data.get('department_id')
        entry_date   = (data.get('entry_date') or '').strip()

        if not machine_code or not machine_name:
            return jsonify({'success': False, 'message': 'Makine kodu ve adı zorunludur.'}), 400

        if spare_id is not None and str(spare_id).strip() != '':
            try: spare_id = int(spare_id)
            except ValueError: spare_id = None
        else:
            spare_id = None

        if dept_id is not None and str(dept_id).strip() != '':
            try: dept_id = int(dept_id)
            except ValueError: dept_id = None
        else:
            dept_id = None

        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COALESCE(MAX("Machine_ID"), 0) + 1 FROM public.machine')
        next_id = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO public.machine (
                "Machine_ID", "Machine_Code", "Machine_Name", "Machine_Type", 
                "Machine_Firm", "Machine_Year", "Machine_No", 
                "Machine_SpareMachineID", "Machine_DepartmentID", 
                "Machine_AddDate", "Machine_Del"
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
        """, (
            next_id, machine_code, machine_name, machine_type, 
            company, machine_year, machine_no, 
            spare_id, dept_id, 
            entry_date or None
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Makine eklendi.', 'id': next_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/machines/<int:m_id>', methods=['PUT'])
@login_required
def api_update_machine(m_id):
    try:
        data = request.get_json(silent=True) or {}
        machine_code = (data.get('machine_code') or '').strip()
        machine_name = (data.get('machine_name') or '').strip()
        machine_type = (data.get('machine_type') or '').strip()
        company      = (data.get('company') or data.get('firm') or '').strip()
        machine_year = (data.get('machine_year') or '').strip()
        machine_no   = (data.get('machine_no') or '').strip()
        spare_id     = data.get('spare_machine_id')
        dept_id      = data.get('department_id')
        entry_date   = (data.get('entry_date') or '').strip()

        if spare_id is not None and str(spare_id).strip() != '':
            try: spare_id = int(spare_id)
            except ValueError: spare_id = None
        else:
            spare_id = None

        if dept_id is not None and str(dept_id).strip() != '':
            try: dept_id = int(dept_id)
            except ValueError: dept_id = None
        else:
            dept_id = None

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE public.machine
            SET "Machine_Code" = %s, 
                "Machine_Name" = %s, 
                "Machine_Type" = %s, 
                "Machine_Firm" = %s, 
                "Machine_Year" = %s, 
                "Machine_No" = %s, 
                "Machine_SpareMachineID" = %s, 
                "Machine_DepartmentID" = %s, 
                "Machine_AddDate" = %s
            WHERE "Machine_ID" = %s
        """, (
            machine_code, machine_name, machine_type, company, 
            machine_year, machine_no, spare_id, dept_id, 
            entry_date or None, m_id
        ))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Makine bilgileri güncellendi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/machines/<int:m_id>', methods=['DELETE'])
@login_required
def api_delete_machine(m_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE public.machine SET "Machine_Del" = TRUE WHERE "Machine_ID" = %s', (m_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Makine silindi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


# 3. Yedek Parçalar API
@app.route('/api/maintenance/spare-parts', methods=['GET'])
@login_required
def api_get_spare_parts():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, machine_type, part_name, quantity, lead_time, min_stock, max_stock,
                   TO_CHAR(entry_date, 'DD.MM.YYYY') as entry_date_formatted, accounting_code
            FROM public.spare_parts
            ORDER BY id ASC
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/spare-parts', methods=['POST'])
@login_required
def api_create_spare_part():
    try:
        data = request.get_json(silent=True) or {}
        machine_type = (data.get('machine_type') or '').strip()
        part_name = (data.get('part_name') or '').strip()
        quantity = int(data.get('quantity') or 0)
        lead_time = (data.get('lead_time') or '').strip()
        min_stock = int(data.get('min_stock') or 1)
        max_stock = int(data.get('max_stock') or 10)
        entry_date = (data.get('entry_date') or '').strip()
        accounting_code = (data.get('accounting_code') or '').strip()

        if not part_name:
            return jsonify({'success': False, 'message': 'Yedek parça adı zorunludur.'}), 400

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO public.spare_parts (machine_type, part_name, quantity, lead_time, min_stock, max_stock, entry_date, accounting_code)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id
        """, (machine_type, part_name, quantity, lead_time or None, min_stock, max_stock, entry_date or None, accounting_code or None))
        part_id = cursor.fetchone()[0]
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Yedek parça eklendi.', 'id': part_id}), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/spare-parts/<int:p_id>', methods=['PUT'])
@login_required
def api_update_spare_part(p_id):
    try:
        data = request.get_json(silent=True) or {}
        machine_type = (data.get('machine_type') or '').strip()
        part_name = (data.get('part_name') or '').strip()
        quantity = int(data.get('quantity') or 0)
        lead_time = (data.get('lead_time') or '').strip()
        min_stock = int(data.get('min_stock') or 1)
        max_stock = int(data.get('max_stock') or 10)
        entry_date = (data.get('entry_date') or '').strip()
        accounting_code = (data.get('accounting_code') or '').strip()

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE public.spare_parts
            SET machine_type = %s, part_name = %s, quantity = %s, lead_time = %s, min_stock = %s, 
                max_stock = %s, entry_date = %s, accounting_code = %s
            WHERE id = %s
        """, (machine_type, part_name, quantity, lead_time or None, min_stock, max_stock, entry_date or None, accounting_code or None, p_id))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Yedek parça güncellendi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/maintenance/spare-parts/<int:p_id>', methods=['DELETE'])
@login_required
def api_delete_spare_part(p_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM public.spare_parts WHERE id = %s", (p_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Yedek parça silindi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/notifications', methods=['GET'])
@login_required
def api_notifications():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, title, message, type, icon, is_read, 
                   CASE 
                       WHEN EXTRACT(EPOCH FROM (NOW() - created_at)) < 60 THEN 'Şimdi'
                       WHEN EXTRACT(EPOCH FROM (NOW() - created_at)) < 3600 THEN (EXTRACT(EPOCH FROM (NOW() - created_at))::int / 60) || ' dakika önce'
                       WHEN EXTRACT(EPOCH FROM (NOW() - created_at)) < 86400 THEN (EXTRACT(EPOCH FROM (NOW() - created_at))::int / 3600) || ' saat önce'
                       ELSE TO_CHAR(created_at, 'DD.MM.YYYY')
                   END as time_str
            FROM public.notifications
            ORDER BY id DESC
            LIMIT 50
        """)
        rows = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return jsonify(rows)
    except Exception as e:
        return jsonify({'success': False, 'message': f'Hata: {e}'}), 500

@app.route('/api/notifications/read-all', methods=['POST'])
@login_required
def api_read_all_notifications():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE public.notifications SET is_read = TRUE")
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True, 'message': 'Tüm bildirimler okundu olarak işaretlendi.'})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Hata: {e}'}), 500

@app.route('/api/notifications/<int:notif_id>/read', methods=['POST'])
@login_required
def api_read_notification(notif_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE public.notifications SET is_read = TRUE WHERE id = %s", (notif_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Hata: {e}'}), 500

@app.route('/api/notifications/<int:notif_id>', methods=['DELETE'])
@login_required
def api_delete_notification(notif_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM public.notifications WHERE id = %s", (notif_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': f'Hata: {e}'}), 500



@app.route('/erp/')
def erp_index():
    """ERP portal ana sayfası → login.html"""
    if 'user' in session:
        return redirect('/erp/index.html')
    return send_from_directory(ERP_DIR, 'login.html')

@app.route('/erp/<path:filename>')
def erp_static(filename):
    """ERP statik dosyaları (HTML, CSS, JS, görseller)"""
    if filename == 'login.html':
        if 'user' in session:
            return redirect('/erp/index.html')
        return send_from_directory(ERP_DIR, 'login.html')
        
    if filename.endswith('.html') and 'user' not in session:
        return redirect('/erp/')
        
    return send_from_directory(ERP_DIR, filename)


@app.route('/depolar/liste')
def warehouses_list():
    sort_by = request.args.get('sort_by', 'warehouse_name')
    sort_order = request.args.get('sort_order', 'asc')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    allowed_sorts = {
        'warehouse_id': 'id',
        'warehouse_name': 'depo_adi'
    }
    sort_column = allowed_sorts.get(sort_by, 'depo_adi')
    order = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
    
    query = f"SELECT id as warehouse_id, depo_kodu as warehouse_code, depo_adi as warehouse_name, depo_aciklama as warehouse_description FROM depolar ORDER BY {sort_column} {order};"
    cursor.execute(query)
    warehouses = dict_fetchall(cursor)
    
    cursor.close()
    conn.close()
    return render_template('warehouses.html', warehouses=warehouses, sort_by=sort_by, sort_order=sort_order)

@app.route('/depo/<int:id>/duzenle', methods=['GET', 'POST'])
def edit_warehouse(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        warehouse_name = request.form.get('WarehouseName')
        warehouse_description = request.form.get('WarehouseDescription')
        cursor.execute("""
            UPDATE depolar 
            SET depo_adi = %s, depo_aciklama = %s 
            WHERE id = %s;
        """, (warehouse_name, warehouse_description, id))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('warehouses_list'))
    else:
        cursor.execute("SELECT id as warehouse_id, depo_kodu as warehouse_code, depo_adi as warehouse_name, depo_aciklama as warehouse_description FROM depolar WHERE id = %s;", (id,))
        warehouse = dict_fetchone(cursor)
        cursor.close()
        conn.close()
        if not warehouse:
            return "Depo bulunamadı", 404
        return render_template('edit_warehouse.html', warehouse=warehouse)

@app.route('/depo/<int:warehouse_id>/bloklar')
def view_blocks(warehouse_id):
    sort_by = request.args.get('sort_by', 'block_name')
    sort_order = request.args.get('sort_order', 'asc')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT depo_adi as warehouse_name FROM depolar WHERE id = %s;", (warehouse_id,))
    warehouse = dict_fetchone(cursor)
    if not warehouse:
        cursor.close()
        conn.close()
        return "Depo bulunamadı", 404
    
    allowed_sorts = {
        'block_id': 'id',
        'block_name': 'blok_adi',
        'total_capacity': 'toplam_kapasite_palet',
        'shelf_count': 'raf_sayisi',
        'floor_count': 'kat_sayisi'
    }
    sort_column = allowed_sorts.get(sort_by, 'blok_adi')
    order = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
    
    query = f"""
        SELECT id as block_id, depo_id as warehouse_id, blok_adi as block_name, 
               raf_sayisi as shelf_count, kat_sayisi as floor_count, 
               toplam_kapasite_palet as total_capacity, depo_aciklamasi as block_description 
        FROM depo_bloklari 
        WHERE depo_id = %s ORDER BY {sort_column} {order};
    """
    cursor.execute(query, (warehouse_id,))
    blocks = dict_fetchall(cursor)
    
    cursor.close()
    conn.close()
    return render_template('blocks.html', blocks=blocks, warehouse=warehouse, warehouse_id=warehouse_id, sort_by=sort_by, sort_order=sort_order)

@app.route('/blok/<int:block_id>/duzenle')
def edit_block_page(block_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id as block_id, depo_id as warehouse_id, blok_adi as block_name, 
               raf_sayisi as shelf_count, kat_sayisi as floor_count, 
               toplam_kapasite_palet as total_capacity, depo_aciklamasi as block_description 
        FROM depo_bloklari 
        WHERE id = %s;
    """, (block_id,))
    block = dict_fetchone(cursor)
    cursor.close()
    conn.close()
    if not block:
        return "Blok bulunamadı", 404
    return render_template('edit_block.html', block=block)

@app.route('/blok/<int:block_id>/guncelle', methods=['POST'])
def update_block(block_id):
    block_name = request.form.get('block_name')
    total_capacity = int(request.form.get('total_capacity'))
    shelf_count = int(request.form.get('shelf_count'))
    floor_count = int(request.form.get('floor_count'))
    warehouse_id = int(request.form.get('warehouse_id'))
    block_description = request.form.get('block_description')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE depo_bloklari 
        SET blok_adi = %s, toplam_kapasite_palet = %s, raf_sayisi = %s, kat_sayisi = %s, depo_aciklamasi = %s
        WHERE id = %s;
    """, (block_name, total_capacity, shelf_count, floor_count, block_description, block_id))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('view_blocks', warehouse_id=warehouse_id))

@app.route('/blok/<int:block_id>/urunler')
def view_products(block_id):
    search = request.args.get('search', '').strip()
    address = request.args.get('address', '').strip()
    min_qty = request.args.get('min_qty', '')
    max_qty = request.args.get('max_qty', '')
    sort_by = request.args.get('sort_by', 'product_name')
    sort_order = request.args.get('sort_order', 'asc')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT blok_adi as block_name, depo_id as warehouse_id FROM depo_bloklari WHERE id = %s;", (block_id,))
    block = dict_fetchone(cursor)
    if not block:
        cursor.close()
        conn.close()
        return "Blok bulunamadı", 404
        
    query = """
        SELECT s.id as product_id, s.depo_blok_id as block_id, s.urun_id, 
               s.karekod_no as etiket_kodu, s.giris_no, s.urun_miktari as total_quantity, 
               s.kalan_miktar as remaining_quantity, s.uretim_tarihi as production_date, 
               s.aciklama as description, s.depo_adres as warehouse_address, 
               u.urun_adi as product_name, s.selected_unit
        FROM depo_stoklari s
        JOIN urunler u ON s.urun_id = u.id
        WHERE s.depo_blok_id = %s
    """
    params = [block_id]
    
    if search:
        query += " AND (u.urun_adi ILIKE %s OR s.aciklama ILIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])
        
    if address:
        query += " AND s.depo_adres ILIKE %s"
        params.append(f"%{address}%")
        
    if min_qty.isdigit():
        query += " AND s.kalan_miktar >= %s"
        params.append(int(min_qty))
        
    if max_qty.isdigit():
        query += " AND s.kalan_miktar <= %s"
        params.append(int(max_qty))
        
    allowed_sorts = {
        'product_id': 's.id',
        'product_name': 'u.urun_adi',
        'production_date': 's.uretim_tarihi',
        'remaining_quantity': 's.kalan_miktar',
        'total_quantity': 's.urun_miktari',
        'warehouse_address': 's.depo_adres'
    }
    sort_column = allowed_sorts.get(sort_by, 'u.urun_adi')
    order = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
    
    if sort_column == 's.uretim_tarihi':
        query += f" ORDER BY {sort_column} {order} NULLS LAST"
    else:
        query += f" ORDER BY {sort_column} {order}"
        
    cursor.execute(query, tuple(params))
    products = dict_fetchall(cursor)
    
    summary_query = """
        SELECT u.urun_adi as product_name, SUM(s.urun_miktari) as total_quantity, 
               SUM(s.kalan_miktar) as remaining_quantity, COUNT(s.id) as product_count,
               MAX(s.selected_unit) as selected_unit
        FROM depo_stoklari s
        JOIN urunler u ON s.urun_id = u.id
        WHERE s.depo_blok_id = %s
        GROUP BY u.urun_adi
    """
    cursor.execute(summary_query, (block_id,))
    product_summary = dict_fetchall(cursor)
    
    cursor.close()
    conn.close()
    return render_template('products.html', 
                           products=products, 
                           product_summary=product_summary,
                           block=block, 
                           block_id=block_id,
                           search=search,
                           address=address,
                           min_qty=min_qty,
                           max_qty=max_qty,
                           sort_by=sort_by,
                           sort_order=sort_order)

@app.route('/urun/<int:product_id>/stok-cikis', methods=['GET', 'POST'])
def discharge_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        amount = int(request.form.get('amount', 1))
        cursor.execute("SELECT depo_blok_id, kalan_miktar FROM depo_stoklari WHERE id = %s", (product_id,))
        p_row = dict_fetchone(cursor)
        if p_row:
            block_id = p_row['depo_blok_id']
            kalan_miktar = p_row['kalan_miktar']
            new_kalan = kalan_miktar - amount
            
            if new_kalan <= 0:
                cursor.execute("DELETE FROM depo_stoklari WHERE id = %s", (product_id,))
            else:
                cursor.execute("""
                    UPDATE depo_stoklari 
                    SET kalan_miktar = %s 
                    WHERE id = %s;
                """, (new_kalan, product_id))
            conn.commit()
        else:
            block_id = 0
            
        cursor.close()
        conn.close()
        return redirect(url_for('view_products', block_id=block_id))
    else:
        cursor.execute("""
            SELECT s.id as product_id, s.depo_blok_id as block_id, s.kalan_miktar as remaining_quantity, u.urun_adi as product_name
            FROM depo_stoklari s
            JOIN urunler u ON s.urun_id = u.id
            WHERE s.id = %s;
        """, (product_id,))
        product = dict_fetchone(cursor)
        cursor.close()
        conn.close()
        if not product:
            return "Ürün bulunamadı", 404
        return render_template('discharge_product.html', product=product)

@app.route('/urun/<int:product_id>/duzenle')
def edit_product_page(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id as product_id, s.depo_blok_id as block_id, s.karekod_no as etiket_kodu, 
               s.giris_no, s.urun_miktari as total_quantity, s.kalan_miktar as remaining_quantity, 
               s.uretim_tarihi as production_date, s.aciklama as description, 
               s.depo_adres as warehouse_address, u.urun_adi as product_name
        FROM depo_stoklari s
        JOIN urunler u ON s.urun_id = u.id
        WHERE s.id = %s;
    """, (product_id,))
    product = dict_fetchone(cursor)
    cursor.close()
    conn.close()
    if not product:
        return "Ürün bulunamadı", 404
    return render_template('edit_product.html', product=product)

@app.route('/urun/<int:product_id>/guncelle', methods=['POST'])
def update_product(product_id):
    product_name = request.form.get('product_name')
    total_quantity = int(request.form.get('total_quantity'))
    remaining_quantity = int(request.form.get('remaining_quantity'))
    production_date = request.form.get('production_date') or None
    description = request.form.get('description')
    warehouse_address = request.form.get('warehouse_address')
    block_id = int(request.form.get('block_id'))
    etiket_kodu = request.form.get('etiket_kodu')
    giris_no = request.form.get('giris_no')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM urunler WHERE urun_adi = %s;", (product_name,))
    cat_row = dict_fetchone(cursor)
    if cat_row:
        catalog_product_id = cat_row['id']
    else:
        cursor.execute("INSERT INTO urunler (urun_adi) VALUES (%s) RETURNING id;", (product_name,))
        cat_row = dict_fetchone(cursor)
        catalog_product_id = cat_row['id']

    cursor.execute("""
        UPDATE depo_stoklari 
        SET urun_id = %s, urun_miktari = %s, kalan_miktar = %s, uretim_tarihi = %s, 
            aciklama = %s, depo_adres = %s, karekod_no = %s, giris_no = %s
        WHERE id = %s;
    """, (catalog_product_id, total_quantity, remaining_quantity, production_date, description, warehouse_address, etiket_kodu, giris_no, product_id))
    
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('view_products', block_id=block_id))

@app.route('/blok/<int:block_id>/urun/yeni', methods=['GET', 'POST'])
def add_product(block_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        product_name = request.form.get('product_name')
        total_quantity = int(request.form.get('total_quantity', 0))
        remaining_quantity = int(request.form.get('remaining_quantity', 0))
        production_date = request.form.get('production_date') or None
        warehouse_address = request.form.get('warehouse_address')
        description = request.form.get('description')
        etiket_kodu = request.form.get('etiket_kodu')
        giris_no = request.form.get('giris_no')
        selected_unit = request.form.get('selected_unit', 'm²')
        
        cursor.execute("SELECT id FROM urunler WHERE urun_adi = %s;", (product_name,))
        cat_row = dict_fetchone(cursor)
        if cat_row:
            catalog_product_id = cat_row['id']
        else:
            cursor.execute("INSERT INTO urunler (urun_adi) VALUES (%s) RETURNING id;", (product_name,))
            cat_row = dict_fetchone(cursor)
            catalog_product_id = cat_row['id']

        cursor.execute("""
            INSERT INTO depo_stoklari (depo_blok_id, urun_id, karekod_no, giris_no, urun_miktari, kalan_miktar, uretim_tarihi, aciklama, depo_adres, selected_unit)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """, (block_id, catalog_product_id, etiket_kodu, giris_no, total_quantity, remaining_quantity, production_date, description, warehouse_address, selected_unit))
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('view_products', block_id=block_id))
    else:
        cursor.execute("SELECT blok_adi as block_name, id as block_id FROM depo_bloklari WHERE id = %s;", (block_id,))
        block = dict_fetchone(cursor)
        
        cursor.execute("""
            SELECT s.karekod_no as code, u.urun_adi as name
            FROM depo_stoklari s
            JOIN urunler u ON s.urun_id = u.id
            WHERE s.karekod_no IS NOT NULL AND s.karekod_no != '';
        """)
        product_mappings = dict_fetchall(cursor)
        
        cursor.close()
        conn.close()
        return render_template('add_product.html', block=block, product_mappings=product_mappings)

@app.route('/siparisler/liste')
def orders_list():
    search = request.args.get('search', '').strip()
    status = request.args.get('status', '').strip()
    is_emri_no = request.args.get('is_emri_no', '').strip()
    firma_siparis_no = request.args.get('firma_siparis_no', '').strip()
    urun = request.args.get('urun', '').strip()
    firma = request.args.get('firma', '').strip()
    lot = request.args.get('lot', '').strip()
    sevk_sekli = request.args.get('sevk_sekli', '').strip()
    irsaliye_no = request.args.get('irsaliye_no', '').strip()
    fatura_no = request.args.get('fatura_no', '').strip()
    
    sort_by = request.args.get('sort_by', 'order_id')
    sort_order = request.args.get('sort_order', 'desc')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT o.*, 
               COALESCE(o.urun, u.urun_adi) as product_name,
               COALESCE(o.firma, o.customer_name) as customer_name_resolved,
               COALESCE(o.siparis_tarihi, o.order_date) as order_date_resolved,
               COALESCE(o.termin_tarihi, o.required_date) as required_date_resolved,
               COALESCE(o.status, 'Üretime Başlanmamış') as status_resolved
        FROM orders o
        LEFT JOIN depo_stoklari s ON o.product_id = s.id
        LEFT JOIN urunler u ON s.urun_id = u.id
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (o.customer_name ILIKE %s OR o.firma ILIKE %s OR o.urun ILIKE %s OR u.urun_adi ILIKE %s)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"])
    if status:
        query += " AND o.status = %s"
        params.append(status)
    if is_emri_no:
        query += " AND o.is_emri_no ILIKE %s"
        params.append(f"%{is_emri_no}%")
    if firma_siparis_no:
        query += " AND o.firma_siparis_no ILIKE %s"
        params.append(f"%{firma_siparis_no}%")
    if urun:
        query += " AND (o.urun ILIKE %s OR u.urun_adi ILIKE %s)"
        params.extend([f"%{urun}%", f"%{urun}%"])
    if firma:
        query += " AND (o.firma ILIKE %s OR o.customer_name ILIKE %s)"
        params.extend([f"%{firma}%", f"%{firma}%"])
    if lot:
        query += " AND o.lot ILIKE %s"
        params.append(f"%{lot}%")
    if sevk_sekli:
        query += " AND o.sevk_sekli ILIKE %s"
        params.append(f"%{sevk_sekli}%")
    if irsaliye_no:
        query += " AND o.irsaliye_no ILIKE %s"
        params.append(f"%{irsaliye_no}%")
    if fatura_no:
        query += " AND o.fatura_no ILIKE %s"
        params.append(f"%{fatura_no}%")
        
    allowed_sorts = {
        'order_id': 'o.order_id',
        'product_name': 'o.urun',
        'quantity': 'o.quantity',
        'customer_name': 'o.firma',
        'required_date': 'o.termin_tarihi',
        'status': 'o.status',
        'order_date': 'o.siparis_tarihi'
    }
    sort_column = allowed_sorts.get(sort_by, 'o.order_id')
    order = 'DESC' if sort_order.lower() == 'desc' else 'ASC'
    query += f" ORDER BY {sort_column} {order}"
    
    cursor.execute(query, tuple(params))
    orders = dict_fetchall(cursor)
    
    for o in orders:
        cursor.execute("SELECT * FROM order_recipes WHERE order_id = %s", (o['order_id'],))
        o['recipes'] = dict_fetchall(cursor)
        
    cursor.close()
    conn.close()
    
    filters = {
        'search': search, 'status': status, 'is_emri_no': is_emri_no, 
        'firma_siparis_no': firma_siparis_no, 'urun': urun, 'firma': firma,
        'lot': lot, 'sevk_sekli': sevk_sekli, 'irsaliye_no': irsaliye_no, 'fatura_no': fatura_no
    }
    
    return render_template('orders.html', orders=orders, filters=filters, sort_by=sort_by, sort_order=sort_order)

@app.route('/siparis/yeni', methods=['GET', 'POST'])
def new_order():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        product_id = int(product_id) if product_id else None
        quantity = int(request.form.get('quantity', 0))
        customer_name = request.form.get('firma', '')
        order_date = request.form.get('siparis_tarihi')
        required_date = request.form.get('termin_tarihi')
        lead_time_days = int(request.form.get('lead_time_days', 7))
        status = request.form.get('status', 'Üretime Başlanmamış')
        
        is_emri_no = request.form.get('is_emri_no')
        musteri_kodu = request.form.get('musteri_kodu')
        urun = request.form.get('urun', '')
        firma = request.form.get('firma', '')
        siparis_tarihi = request.form.get('siparis_tarihi')
        termin_tarihi = request.form.get('termin_tarihi')
        koli_olcusu = request.form.get('koli_olcusu')
        
        koli_adeti = request.form.get('koli_adeti')
        koli_adeti = int(koli_adeti) if koli_adeti else None
        
        lot = request.form.get('lot')
        sevk_sekli = request.form.get('sevk_sekli')
        aciklama = request.form.get('aciklama')
        irsaliye_no = request.form.get('irsaliye_no')
        fatura_no = request.form.get('fatura_no')
        firma_siparis_no = request.form.get('firma_siparis_no')
        
        cursor.execute("""
            INSERT INTO orders (
                product_id, quantity, customer_name, order_date, required_date, lead_time_days, status,
                is_emri_no, musteri_kodu, urun, firma, siparis_tarihi, termin_tarihi, koli_olcusu, koli_adeti,
                lot, sevk_sekli, aciklama, irsaliye_no, fatura_no, firma_siparis_no
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING order_id
        """, (
            product_id, quantity, customer_name, order_date, required_date, lead_time_days, status,
            is_emri_no, musteri_kodu, urun, firma, siparis_tarihi, termin_tarihi, koli_olcusu, koli_adeti,
            lot, sevk_sekli, aciklama, irsaliye_no, fatura_no, firma_siparis_no
        ))
        
        order_id = cursor.fetchone()[0]
        
        recipe_materials = request.form.getlist('recipe_material_name[]')
        recipe_codes = request.form.getlist('recipe_material_code[]')
        recipe_ens = request.form.getlist('recipe_en[]')
        recipe_boys = request.form.getlist('recipe_boy[]')
        recipe_cikans = request.form.getlist('recipe_cikan[]')
        recipe_gerekens = request.form.getlist('recipe_gereken[]')
        
        for i in range(len(recipe_materials)):
            if recipe_materials[i].strip():
                en_val = float(recipe_ens[i]) if recipe_ens[i] else None
                boy_val = float(recipe_boys[i]) if recipe_boys[i] else None
                cikan_val = int(recipe_cikans[i]) if recipe_cikans[i] else None
                cursor.execute("""
                    INSERT INTO order_recipes (order_id, malzeme_kodu, malzeme_adi, en_mm, boy_mm, cikan_urun_adet, gereken)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (order_id, recipe_codes[i], recipe_materials[i], en_val, boy_val, cikan_val, recipe_gerekens[i]))
                
        notif_msg = f"Yeni Sipariş: {firma} firmasına ait {quantity} adet {urun} siparişi alındı."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Yeni Sipariş Alındı', %s, 'success', 'fas fa-plus-circle', FALSE)
        """, (notif_msg,))
        
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('orders_list'))
        
    cursor.execute("""
        SELECT s.id, u.urun_adi as product_name, s.karekod_no
        FROM depo_stoklari s
        JOIN urunler u ON s.urun_id = u.id
        ORDER BY u.urun_adi
    """)
    products = dict_fetchall(cursor)
    cursor.close()
    conn.close()
    
    from datetime import date, timedelta
    today = date.today().strftime('%Y-%m-%d')
    next_week = (date.today() + timedelta(days=7)).strftime('%Y-%m-%d')
    
    return render_template('add_order.html', products=products, today=today, next_week=next_week)

@app.route('/siparis/<int:id>/duzenle', methods=['GET', 'POST'])
def edit_order(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        product_id = request.form.get('product_id')
        product_id = int(product_id) if product_id else None
        quantity = int(request.form.get('quantity', 0))
        customer_name = request.form.get('firma', '')
        order_date = request.form.get('siparis_tarihi')
        required_date = request.form.get('termin_tarihi')
        lead_time_days = int(request.form.get('lead_time_days', 7))
        status = request.form.get('status', 'Üretime Başlanmamış')
        
        is_emri_no = request.form.get('is_emri_no')
        musteri_kodu = request.form.get('musteri_kodu')
        urun = request.form.get('urun', '')
        firma = request.form.get('firma', '')
        siparis_tarihi = request.form.get('siparis_tarihi')
        termin_tarihi = request.form.get('termin_tarihi')
        koli_olcusu = request.form.get('koli_olcusu')
        
        koli_adeti = request.form.get('koli_adeti')
        koli_adeti = int(koli_adeti) if koli_adeti else None
        
        lot = request.form.get('lot')
        sevk_sekli = request.form.get('sevk_sekli')
        aciklama = request.form.get('aciklama')
        irsaliye_no = request.form.get('irsaliye_no')
        fatura_no = request.form.get('fatura_no')
        firma_siparis_no = request.form.get('firma_siparis_no')
        
        cursor.execute("""
            UPDATE orders 
            SET product_id = %s, quantity = %s, customer_name = %s, order_date = %s, required_date = %s, lead_time_days = %s, status = %s,
                is_emri_no = %s, musteri_kodu = %s, urun = %s, firma = %s, siparis_tarihi = %s, termin_tarihi = %s, koli_olcusu = %s, koli_adeti = %s,
                lot = %s, sevk_sekli = %s, aciklama = %s, irsaliye_no = %s, fatura_no = %s, firma_siparis_no = %s
            WHERE order_id = %s
        """, (
            product_id, quantity, customer_name, order_date, required_date, lead_time_days, status,
            is_emri_no, musteri_kodu, urun, firma, siparis_tarihi, termin_tarihi, koli_olcusu, koli_adeti,
            lot, sevk_sekli, aciklama, irsaliye_no, fatura_no, firma_siparis_no, id
        ))
        
        cursor.execute("DELETE FROM order_recipes WHERE order_id = %s", (id,))
        
        recipe_materials = request.form.getlist('recipe_material_name[]')
        recipe_codes = request.form.getlist('recipe_material_code[]')
        recipe_ens = request.form.getlist('recipe_en[]')
        recipe_boys = request.form.getlist('recipe_boy[]')
        recipe_cikans = request.form.getlist('recipe_cikan[]')
        recipe_gerekens = request.form.getlist('recipe_gereken[]')
        
        for i in range(len(recipe_materials)):
            if recipe_materials[i].strip():
                en_val = float(recipe_ens[i]) if recipe_ens[i] else None
                boy_val = float(recipe_boys[i]) if recipe_boys[i] else None
                cikan_val = int(recipe_cikans[i]) if recipe_cikans[i] else None
                cursor.execute("""
                    INSERT INTO order_recipes (order_id, malzeme_kodu, malzeme_adi, en_mm, boy_mm, cikan_urun_adet, gereken)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (id, recipe_codes[i], recipe_materials[i], en_val, boy_val, cikan_val, recipe_gerekens[i]))
                
        notif_msg = f"Sipariş Güncellendi: {is_emri_no or id} numaralı siparişin durumu '{status}' olarak güncellendi."
        cursor.execute("""
            INSERT INTO public.notifications (title, message, type, icon, is_read)
            VALUES ('Sipariş Güncellemesi', %s, 'info', 'fas fa-gears', FALSE)
        """, (notif_msg,))
        
        conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('orders_list'))
        
    cursor.execute("SELECT * FROM orders WHERE order_id = %s", (id,))
    order = dict_fetchone(cursor)
    if not order:
        cursor.close()
        conn.close()
        return "Sipariş bulunamadı", 404
        
    cursor.execute("SELECT * FROM order_recipes WHERE order_id = %s", (id,))
    recipes = dict_fetchall(cursor)
    order['recipes'] = recipes
        
    cursor.execute("""
        SELECT s.id, u.urun_adi as product_name, s.karekod_no
        FROM depo_stoklari s
        JOIN urunler u ON s.urun_id = u.id
        ORDER BY u.urun_adi
    """)
    products = dict_fetchall(cursor)
    cursor.close()
    conn.close()
    return render_template('edit_order.html', order=order, products=products)

@app.route('/siparis/<int:id>/sil', methods=['POST'])
def delete_order(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM orders WHERE order_id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('orders_list'))

# =========================================================================
#  NEW WAREHOUSE AUTOMATION PORTAL ENDPOINTS
# =========================================================================

@app.route('/idari-formlar/liste', methods=['GET', 'POST'])
def idari_formlar_list():
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        form_no = request.form.get('form_no', '').strip()
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        recorded_by = request.form.get('recorded_by', '').strip()
        
        if form_no and title:
            cursor.execute("""
                INSERT INTO public.administrative_forms (form_no, title, content, recorded_by)
                VALUES (%s, %s, %s, %s)
            """, (form_no, title, content, recorded_by))
            conn.commit()
            
            # Notification
            cursor.execute("""
                INSERT INTO public.notifications (title, message, type, icon, is_read)
                VALUES ('Yeni İdari Form', %s, 'info', 'fas fa-folder', FALSE)
            """, (f"Yeni idari form dolduruldu: {title} ({form_no})",))
            conn.commit()
            
        cursor.close()
        conn.close()
        return redirect(url_for('idari_formlar_list'))
    else:
        cursor.execute("SELECT * FROM public.administrative_forms ORDER BY id DESC")
        forms = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return render_template('administrative_forms.html', forms=forms)


@app.route('/kaliplar/liste', methods=['GET', 'POST'])
def molds_list():
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        mold_code = request.form.get('mold_code', '').strip()
        mold_name = request.form.get('mold_name', '').strip()
        location = request.form.get('location', '').strip()
        status = request.form.get('status', 'Kullanıma Hazır').strip()
        description = request.form.get('description', '').strip()
        
        if mold_code and mold_name:
            cursor.execute("""
                INSERT INTO public.molds (mold_code, mold_name, location, status, description)
                VALUES (%s, %s, %s, %s, %s)
            """, (mold_code, mold_name, location, status, description))
            conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('molds_list'))
    else:
        cursor.execute("SELECT * FROM public.molds ORDER BY id DESC")
        molds = dict_fetchall(cursor)
        cursor.close()
        conn.close()
        return render_template('molds.html', molds=molds)

@app.route('/kalip/<int:id>/durum-guncelle', methods=['POST'])
def update_mold_status(id):
    status = request.form.get('status', '').strip()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE public.molds SET status = %s WHERE id = %s", (status, id))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('molds_list'))

@app.route('/kalip/<int:id>/sil', methods=['POST'])
def delete_mold(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM public.molds WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('molds_list'))


@app.route('/paletler/liste', methods=['GET', 'POST'])
def pallets_list():
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        pallet_no = request.form.get('pallet_no', '').strip()
        depo_blok_id = int(request.form.get('depo_blok_id', 0))
        product_id = request.form.get('product_id')
        product_id = int(product_id) if product_id else None
        quantity = int(request.form.get('quantity', 0))
        status = request.form.get('status', 'Boş').strip()
        
        if pallet_no and depo_blok_id > 0:
            cursor.execute("""
                INSERT INTO public.pallets (pallet_no, depo_blok_id, product_id, quantity, status)
                VALUES (%s, %s, %s, %s, %s)
            """, (pallet_no, depo_blok_id, product_id, quantity, status))
            conn.commit()
        cursor.close()
        conn.close()
        return redirect(url_for('pallets_list'))
    else:
        # Fetch pallets with block and product details
        cursor.execute("""
            SELECT p.*, db.blok_adi, u.urun_adi 
            FROM public.pallets p
            JOIN public.depo_bloklari db ON p.depo_blok_id = db.id
            LEFT JOIN public.urunler u ON p.product_id = u.id
            ORDER BY p.id DESC
        """)
        pallets = dict_fetchall(cursor)
        
        # Fetch blocks and products for dropdowns
        cursor.execute("SELECT id, blok_adi FROM public.depo_bloklari ORDER BY blok_adi")
        blocks = dict_fetchall(cursor)
        
        cursor.execute("SELECT id, urun_adi FROM public.urunler ORDER BY urun_adi")
        products = dict_fetchall(cursor)
        
        cursor.close()
        conn.close()
        return render_template('pallets.html', pallets=pallets, blocks=blocks, products=products)

@app.route('/palet/<int:id>/sil', methods=['POST'])
def delete_pallet(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM public.pallets WHERE id = %s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('pallets_list'))


@app.route('/stok-hareketleri/cikislar')
def outbound_movements():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT sh.id, sh.hareket_turu, sh.miktar, TO_CHAR(sh.islem_tarihi, 'DD.MM.YYYY HH24:MI') as islem_tarihi, sh.form_no,
               u.urun_adi, db.blok_adi
        FROM public.stok_hareketleri sh
        JOIN public.urunler u ON sh.urun_id = u.id
        JOIN public.depo_bloklari db ON sh.depo_blok_id = db.id
        WHERE sh.hareket_turu IN ('Cikis', 'Siparis_Cikis')
        ORDER BY sh.id DESC
    """)
    movements = dict_fetchall(cursor)
    cursor.close()
    conn.close()
    return render_template('outbound_movements.html', movements=movements)


@app.route('/stok-hareketleri/hammadde-cikis', methods=['GET', 'POST'])
def raw_material_discharge():
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == 'POST':
        depo_stok_id = int(request.form.get('depo_stok_id', 0))
        amount = int(request.form.get('amount', 0))
        form_no = request.form.get('form_no', '').strip()
        
        if depo_stok_id > 0 and amount > 0:
            # Fetch current stock details
            cursor.execute("SELECT * FROM public.depo_stoklari WHERE id = %s", (depo_stok_id,))
            stock = dict_fetchone(cursor)
            
            if stock:
                new_qty = stock['kalan_miktar'] - amount
                
                # Insert movement log
                cursor.execute("""
                    INSERT INTO public.stok_hareketleri (urun_id, depo_blok_id, miktar, hareket_turu, form_no)
                    VALUES (%s, %s, %s, 'Hammadde_Cikis', %s)
                """, (stock['urun_id'], stock['depo_blok_id'], amount, form_no or stock['giris_no']))
                
                # Update/Delete stock entry
                if new_qty <= 0:
                    cursor.execute("DELETE FROM public.depo_stoklari WHERE id = %s", (depo_stok_id,))
                else:
                    cursor.execute("UPDATE public.depo_stoklari SET kalan_miktar = %s WHERE id = %s", (new_qty, depo_stok_id))
                    
                conn.commit()
                
                # Notification
                cursor.execute("""
                    INSERT INTO public.notifications (title, message, type, icon, is_read)
                    VALUES ('Hammadde Çıkışı', %s, 'warning', 'fas fa-box-arrow-right', FALSE)
                """, (f"Stoktan {amount} m² hammadde çıkışı yapıldı. Form: {form_no or stock['giris_no']}",))
                conn.commit()
                
        cursor.close()
        conn.close()
        return redirect(url_for('raw_material_discharge'))
    else:
        # Fetch raw material discharges history
        cursor.execute("""
            SELECT sh.id, sh.miktar, TO_CHAR(sh.islem_tarihi, 'DD.MM.YYYY HH24:MI') as islem_tarihi, sh.form_no,
                   u.urun_adi, db.blok_adi
            FROM public.stok_hareketleri sh
            JOIN public.urunler u ON sh.urun_id = u.id
            JOIN public.depo_bloklari db ON sh.depo_blok_id = db.id
            WHERE sh.hareket_turu = 'Hammadde_Cikis'
            ORDER BY sh.id DESC
        """)
        movements = dict_fetchall(cursor)
        
        # Fetch active stock items to list in the discharge form
        cursor.execute("""
            SELECT ds.id, ds.karekod_no, ds.giris_no, ds.kalan_miktar, ds.depo_adres, u.urun_adi, db.blok_adi
            FROM public.depo_stoklari ds
            JOIN public.urunler u ON ds.urun_id = u.id
            JOIN public.depo_bloklari db ON ds.depo_blok_id = db.id
            WHERE ds.kalan_miktar > 0
            ORDER BY u.urun_adi, ds.karekod_no
        """)
        active_stocks = dict_fetchall(cursor)
        
        cursor.close()
        conn.close()
        return render_template('raw_material_discharge.html', movements=movements, active_stocks=active_stocks)


@app.route('/stok-kontrol')
def global_stock_control():
    search = request.args.get('search', '').strip()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT ds.id, ds.karekod_no, ds.giris_no, ds.urun_miktari, ds.kalan_miktar, 
               TO_CHAR(ds.uretim_tarihi, 'DD.MM.YYYY') as production_date, ds.aciklama, ds.depo_adres,
               u.urun_adi as product_name, db.blok_adi as block_name, d.depo_adi as warehouse_name, ds.selected_unit
        FROM public.depo_stoklari ds
        JOIN public.urunler u ON ds.urun_id = u.id
        JOIN public.depo_bloklari db ON ds.depo_blok_id = db.id
        JOIN public.depolar d ON db.depo_id = d.id
        WHERE 1=1
    """
    params = []
    if search:
        query += " AND (ds.karekod_no ILIKE %s OR ds.giris_no ILIKE %s OR u.urun_adi ILIKE %s OR ds.depo_adres ILIKE %s)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"])
        
    query += " ORDER BY ds.id DESC"
    
    cursor.execute(query, tuple(params))
    stocks = dict_fetchall(cursor)
    cursor.close()
    conn.close()
    return render_template('global_stock_control.html', stocks=stocks, search=search)

@app.route('/api/product/allowed-units', methods=['GET'])
def get_allowed_units():
    product_name = request.args.get('name', '').strip()
    if not product_name:
        return jsonify([])
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT allowed_units FROM public.urunler WHERE urun_adi = %s;", (product_name,))
    row = dict_fetchone(cursor)
    cursor.close()
    conn.close()
    
    if row and row['allowed_units']:
        return jsonify(row['allowed_units'])
    else:
        return jsonify(["m²", "Rulo", "Koli"])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True, threaded=True)