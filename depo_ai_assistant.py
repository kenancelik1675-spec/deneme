import re
import os
import json
import sys
import math
import difflib
from collections import Counter
import urllib.request
from datetime import datetime

if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

NAVIGATION_PATTERNS = [
    ('warehouse', ['depo', 'depolar', 'depolara', 'stok', 'stoklar', 'stokları', 'envanter', 'blok', 'bloklar', 'palet', 'paletler', 'ambar', 'ürünler', 'otomasyon'], 'Depo & Stok'),
    ('maintenance-machines', ['makineler', 'makineleri', 'makinelere', 'makine listesi', 'makine parkuru', 'makine envanteri', 'makineleri göster', 'makinelere git'], 'Makineler Envanteri'),
    ('maintenance-spare-parts', ['yedek parça', 'yedek parçalar', 'yedek parça stok', 'sarf malzeme'], 'Yedek Parça Envanteri'),
    ('maintenance-logs', ['bakım', 'bakımlar', 'bakımları', 'arıza', 'arızalar', 'arızaları', 'tamir', 'bakım kaydı', 'arıza bildirimi', 'bakım yönetimi'], 'Arıza & Bakım Yönetimi'),
    ('sales', ['satış', 'satışlar', 'sevkiyat', 'sevk', 'sipariş', 'siparişler', 'müşteri'], 'Satış & Sevkiyat'),
    ('purchasing', ['satın alma', 'satınalma', 'tedarik', 'satın alma talepleri'], 'Satın Alma'),
    ('production', ['üretim', 'üretimi', 'üretim hattı', 'imalat', 'iş emri', 'iş emirleri'], 'Üretim'),
    ('finance', ['finans', 'finansı', 'muhasebe', 'muhasebeyi', 'fatura', 'faturalar', 'gelir', 'gider', 'kasa'], 'Finans & Muhasebe'),
    ('hr', ['ik', 'insan kaynakları', 'insan kaynaklari', 'personel', 'personeller', 'çalışan', 'çalışanlar', 'eleman'], 'İnsan Kaynakları'),
    ('quality', ['kalite', 'kalite kontrol', 'denetim', 'ncr'], 'Kalite Kontrol'),
    ('reports', ['rapor', 'raporlar', 'analitik', 'kpi', 'grafik', 'grafikler', 'raporlama', 'raporlama ve analitik', 'raporlama modülü', 'analitik modülü'], 'Raporlama & Analitik'),
    ('projects', ['proje', 'projeler', 'proje yönetimi'], 'Proje Yönetimi'),
    ('dashboard', ['dashboard', 'ana sayfa', 'genel durum', 'özet', 'ana ekran','anasayfa'], 'Dashboard')
]

CONVERSATIONAL_WORDS = {
    'yanlış', 'doğru', 'tamam', 'oldu', 'bitti', 'evet', 'hayır', 'değil',
    'işte', 'yani', 'hata', 'olmuş', 'olmuyor', 'bekle', 'dur', 'anladım',
    'durdur', 'iptal', 'sil', 'geç', 'atla', 'haydi', 'hadi', 'ee', 'aa',
    'ama', 'lakin', 'fakat', 'çünkü', 'yok', 'var', 'bu', 'şu', 'o',
    'neden', 'nasıl', 'ne', 'kim', 'nerede', 'nereye', 'niçin',
    'allah', 'allahım', 'allahim', 'yarabbim', 'yarabbi', 'yarat',
    'maşallah', 'masallah', 'inşallah', 'insallah', 'elhamdülillah',
    'subhanallah', 'estağfurullah', 'bismillah', 'vay', 'of', 'uf',
    'hay', 'hay allah', 'of allah', 'ya allah', 'ya rabbi',
    'aman', 'aman allah', 'eyvah', 'yazık', 'tövbe', 'lanet',
    'bir', 'iki', 'üç', 'dört', 'beş', 'on', 'yüz', 'bin',
    'bak', 'oraya', 'okumuyor', 'okumadı', 'değişik', 'ya', 'şuna', 'baksana',
    'neler', 'yaptı', 'yapıyor', 'görüyorsun', 'bakıver', 'bakalım', 'olmadı', 'oluyor',
    'bana', 'buna', 'şuna', 'onu', 'şunu', 'şöyle', 'böyle', 'yapmış', 'buralara', 'yazıyor'
}


def _tr_ascii(s):
    return ((s or '').replace('ş','s').replace('ı','i').replace('ğ','g')
                    .replace('ü','u').replace('ö','o').replace('ç','c')
                    .replace('İ','i').replace('Ş','s').replace('Ğ','g'))

def strip_turkish_suffixes(word):
    """Türkçe ek/çekim temizleyici: 'Ahmet'in' -> 'Ahmet', 'Kalite'de' -> 'Kalite'"""
    if not word: return ''
    w = str(word).strip()
    if "'" in w or "’" in w:
        return re.sub(r"['’].*$", '', w)
    w_lower = w.lower()
    suffixes = [
        r'(?:nin|nın|nun|nün|in|ın|un|ün)$',
        r'(?:den|dan|ten|tan)$',
        r'(?:de|da|te|ta)$',
        r'(?:ye|ya)$',
        r'(?:yi|yı|yu|yü)$',
    ]
    for suff in suffixes:
        m = re.search(suff, w_lower)
        if m and len(w_lower) - len(m.group(0)) >= 4:
            w = w[:len(w) - len(m.group(0))]
            break
    return w

def extract_number(text):
    m = re.search(r'\b(\d[\d.,]*)\b', text)
    return m.group(1).replace(',', '.') if m else None

def extract_date(text):
    text_clean = text.lower()
    m = re.search(r'\b(\d{4})[/.\-](\d{1,2})[/.\-](\d{1,2})\b', text_clean)
    if m: return f"{m.group(1)}-{m.group(2).zfill(2)}-{m.group(3).zfill(2)}"
    m = re.search(r'\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b', text_clean)
    if m: return f"{m.group(3)}-{m.group(2).zfill(2)}-{m.group(1).zfill(2)}"
    m = re.search(r'\b(\d{2})(\d{2})\s+(?:20)?-?(\d{2})\b', text_clean)
    if m:
        dd, mm, y2 = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= dd <= 31 and 1 <= mm <= 12 and 20 <= y2 <= 35:
            return f"20{y2:02d}-{m.group(2)}-{m.group(1)}"

    m = re.search(r'\b(\d{2})(\d{2})(\d{2})\b', text_clean)
    if m:
        dd, mm, y2 = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= dd <= 31 and 1 <= mm <= 12 and 20 <= y2 <= 35:
            return f"20{y2:02d}-{m.group(2)}-{m.group(1)}"

    m = re.search(r'\b(\d{3,4})\s+(\d{4})\b', text_clean)
    if m:
        s1, yyyy = m.group(1), int(m.group(2))
        dd, mm = int(s1[:2]), int(s1[2:])
        if 1 <= dd <= 31 and 1 <= mm <= 12 and 2020 <= yyyy <= 2035:
            return f"{yyyy}-{mm:02d}-{dd:02d}"
    m = re.search(r'\b(\d{2})(\d{2})(\d{2})\s+(\d{2})\b', text_clean)
    if m:
        dd, mm, y1, y2 = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
        if 1 <= dd <= 31 and 1 <= mm <= 12 and (y1 == 20 or y1 == y2):
            return f"20{y2:02d}-{mm:02d}-{dd:02d}"
    m = re.search(r'\b(\d{2})(\d{2})(\d{4})\b', text_clean)
    if m:
        dd, mm, yyyy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= dd <= 31 and 1 <= mm <= 12 and 2020 <= yyyy <= 2035:
            return f"{yyyy}-{mm:02d}-{dd:02d}"
    m = re.search(r'\b(\d{1,2})\s+(\d{1,2})\s+(\d{4})\b', text_clean)
    if m:
        dd, mm, yyyy = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= dd <= 31 and 1 <= mm <= 12 and 2020 <= yyyy <= 2035:
            return f"{yyyy}-{mm:02d}-{dd:02d}"
    MONTHS = {'ocak':'01','şubat':'02','mart':'03','nisan':'04','mayıs':'05','haziran':'06',
              'temmuz':'07','ağustos':'08','eylül':'09','ekim':'10','kasım':'11','aralık':'12'}
    m = re.search(r'\b(\d{1,2})\s+(' + '|'.join(MONTHS.keys()) + r')(?:\s+(\d{4}))?\b', text_clean)
    if m:
        d_str = m.group(1).zfill(2)
        m_str = MONTHS[m.group(2)]
        y_str = m.group(3) if m.group(3) else '2026'
        return f"{y_str}-{m_str}-{d_str}"
    return None

def extract_words(text, exclude_words=None):
    excl = set(exclude_words or [])
    words = [w for w in re.findall(r'[a-zA-ZğüşıöçĞÜŞİÖÇ]+', text) if len(w) >= 2 and w.lower() not in excl]
    return words


def dict_fetchall(cursor):
    if not cursor.description:
        return []
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def get_db_master_lists(conn_func):
    depts = [
        "Yönetim", "Kalite", "Satın Alma", "Proje Yönetimi", "Planlama",
        "Depo & Stok", "Bakım & Onarım", "İnsan Kaynakları", "Üretim",
        "Finans & Muhasebe", "Ar-Ge", "İdari İşler", "Satış", "Lojistik", "Pazarlama"
    ]
    roles = [
        "Yönetici", "Kalite Sorumlusu", "Satın Alma Sorumlusu", "Proje Sorumlusu",
        "Planlama Sorumlusu", "Depo & Stok Sorumlusu", "Bakım Sorumlusu",
        "İnsan Kaynakları Sorumlusu", "Üretim Sorumlusu", "Finans & Muhasebe Sorumlusu",
        "Mühendis", "Uzman", "Operatör", "Müdür", "Teknisyen", "İşçi", "Tekniker"
    ]
    firms = ["Ford", "TOGG", "Renault", "BMW", "Mercedes", "Volkswagen", "Toyota", "Honda", "Stellantis", "Hyundai", "Oyak"]
    suppliers = ["3M Türkiye", "BASF Kimya", "Kordsa Global", "Dow Chemical", "Nuh Çimento"]
    products = ["Thinsulate TC2303", "SilverTape 1200", "PE Köpük Bant", "Akustik Keçe"]

    if not conn_func:
        return depts, roles, firms, suppliers, products

    try:
        conn_obj = conn_func()
        cursor = conn_obj.cursor()
        
        try:
            cursor.execute("SELECT DISTINCT department FROM public.employees WHERE department IS NOT NULL AND department != ''")
            db_depts = [r.get('department') for r in dict_fetchall(cursor) if r.get('department')]
            if db_depts:
                for d in db_depts:
                    if d not in depts:
                        depts.append(d)
        except Exception: pass
        
        try:
            cursor.execute("SELECT DISTINCT position FROM public.employees WHERE position IS NOT NULL AND position != ''")
            db_roles = [r.get('position') for r in dict_fetchall(cursor) if r.get('position')]
            if db_roles:
                for r in db_roles:
                    if r not in roles:
                        roles.append(r)
        except Exception: pass

       
        try:
            cursor.execute("""
                SELECT DISTINCT customer_name AS val FROM public.invoices WHERE customer_name IS NOT NULL AND customer_name != ''
                UNION
                SELECT DISTINCT customer_name AS val FROM public.orders WHERE customer_name IS NOT NULL AND customer_name != ''
            """)
            db_firms = [r.get('val') for r in dict_fetchall(cursor) if r.get('val')]
            if db_firms:
                firms = db_firms
        except Exception: pass

        
        try:
            cursor.execute("SELECT DISTINCT supplier FROM public.purchasing_requests WHERE supplier IS NOT NULL AND supplier != ''")
            db_suppliers = [r.get('supplier') for r in dict_fetchall(cursor) if r.get('supplier')]
            if db_suppliers:
                suppliers = db_suppliers
        except Exception: pass

        
        try:
            cursor.execute("""
                SELECT DISTINCT urun_adi AS val FROM public.urunler WHERE urun_adi IS NOT NULL AND urun_adi != ''
                UNION
                SELECT DISTINCT product_name AS val FROM public.production_orders WHERE product_name IS NOT NULL AND product_name != ''
            """)
            db_products = [r.get('val') for r in dict_fetchall(cursor) if r.get('val')]
            if db_products:
                products = db_products
        except Exception: pass

        cursor.close()
        conn_obj.close()
    except Exception: pass
    return depts, roles, firms, suppliers, products

def get_existing_depolar_and_bloklar(conn_func):
    depolar = []
    bloklar_by_depo = {}
    if not conn_func:
        return depolar, bloklar_by_depo

    try:
        conn = conn_func()
        cursor = conn.cursor()
        cursor.execute('SELECT id, depo_kodu, depo_adi FROM public.depolar ORDER BY id')
        depo_rows = dict_fetchall(cursor)
        for d in depo_rows:
            depolar.append({
                'id': d['id'],
                'kodu': d['depo_kodu'],
                'adi': d['depo_adi']
            })

        cursor.execute('SELECT id, depo_id, blok_adi FROM public.depo_bloklari ORDER BY id')
        blok_rows = dict_fetchall(cursor)
        for b in blok_rows:
            d_id = b['depo_id']
            if d_id not in bloklar_by_depo:
                bloklar_by_depo[d_id] = []
            bloklar_by_depo[d_id].append({
                'id': b['id'],
                'blok_adi': str(b['blok_adi'])
            })

        cursor.close()
        conn.close()
    except Exception as e:
        print("Depo/Blok veritabanı okuma hatası:", e)

    return depolar, bloklar_by_depo

import time
_master_lists_cache = None
_master_lists_cache_time = 0
_depo_blok_cache = None
_depo_blok_cache_time = 0
CACHE_TTL = 300 

def get_db_master_lists_cached(conn_func):
    global _master_lists_cache, _master_lists_cache_time
    now = time.time()
    if _master_lists_cache is None or (now - _master_lists_cache_time) > CACHE_TTL:
        _master_lists_cache = get_db_master_lists(conn_func)
        _master_lists_cache_time = now
    return _master_lists_cache

def get_existing_depolar_and_bloklar_cached(conn_func):
    global _depo_blok_cache, _depo_blok_cache_time
    now = time.time()
    if _depo_blok_cache is None or (now - _depo_blok_cache_time) > CACHE_TTL:
        _depo_blok_cache = get_existing_depolar_and_bloklar(conn_func)
        _depo_blok_cache_time = now
    return _depo_blok_cache

def find_employee_in_db(search_term, conn_func):
    if not conn_func:
        return None
    try:
        conn = conn_func()
        cursor = conn.cursor()
        term = str(search_term or '').strip().lower()

        digits = None
        d_match = re.search(r'\b\d+\b', term)
        if d_match:
            digits = int(d_match.group(0))

        emp = None
        if digits is not None:
            cursor.execute("""
                SELECT id, tc_no, first_name, last_name, email, phone, department, position, 
                       TO_CHAR(hire_date, 'YYYY-MM-DD') as hire_date, salary, status, address 
                FROM public.employees 
                WHERE id = %s OR tc_no LIKE %s
            """, (digits, f"%{digits}%"))
            rows = dict_fetchall(cursor)
            if rows:
                emp = rows[0]

        if not emp:
            clean_name = re.sub(r'[^a-zA-ZğüşıöçĞÜŞİÖÇ\s]', '', term).strip()
            if clean_name and len(clean_name) >= 2:
                cursor.execute("""
                    SELECT id, tc_no, first_name, last_name, email, phone, department, position, 
                           TO_CHAR(hire_date, 'YYYY-MM-DD') as hire_date, salary, status, address 
                    FROM public.employees 
                    WHERE LOWER(CONCAT(first_name, ' ', last_name)) LIKE %s
                       OR LOWER(first_name) LIKE %s
                       OR LOWER(last_name) LIKE %s
                    ORDER BY id DESC
                """, (f"%{clean_name}%", f"%{clean_name}%", f"%{clean_name}%"))
                rows = dict_fetchall(cursor)
                if rows:
                    emp = rows[0]

        if not emp:
            cursor.execute("""
                SELECT id, tc_no, first_name, last_name, email, phone, department, position, 
                       TO_CHAR(hire_date, 'YYYY-MM-DD') as hire_date, salary, status, address 
                FROM public.employees 
                ORDER BY id DESC
                LIMIT 1
            """)
            rows = dict_fetchall(cursor)
            if rows:
                emp = rows[0]

        cursor.close()
        conn.close()
        return emp
    except Exception as e:
        print("Employee DB search error:", e)
        return None

def find_machine_in_db(search_term, conn_func):
    if not conn_func:
        return None
    try:
        conn = conn_func()
        cursor = conn.cursor()
        term = str(search_term or '').strip().lower()

        digits = None
        d_match = re.search(r'\b\d+\b', term)
        if d_match:
            digits = int(d_match.group(0))

        mach = None
        if digits is not None:
            cursor.execute("""
                SELECT "Machine_ID", "Machine_No", "Machine_Name", "Machine_Type", "Machine_Firm", "Machine_Year", 
                       "Machine_SpareMachineID", "Machine_DepartmentID", "Machine_Code", 
                       TO_CHAR("Machine_AddDate", 'YYYY-MM-DD') as "Machine_AddDate"
                FROM public.machine 
                WHERE ("Machine_Del" IS NOT TRUE OR "Machine_Del" = FALSE)
                  AND ("Machine_ID" = %s OR "Machine_SpareMachineID" = %s OR "Machine_Code" LIKE %s OR "Machine_No" LIKE %s)
            """, (digits, digits, f"%{digits}%", f"%{digits}%"))
            rows = dict_fetchall(cursor)
            if rows:
                mach = rows[0]

        if not mach:
            clean_name = re.sub(r'[^a-zA-Z0-9ğüşıöçĞÜŞİÖÇ\s]', '', term).strip()
            if clean_name and len(clean_name) >= 2:
                cursor.execute("""
                    SELECT "Machine_ID", "Machine_No", "Machine_Name", "Machine_Type", "Machine_Firm", "Machine_Year", 
                           "Machine_SpareMachineID", "Machine_DepartmentID", "Machine_Code", 
                           TO_CHAR("Machine_AddDate", 'YYYY-MM-DD') as "Machine_AddDate"
                    FROM public.machine 
                    WHERE ("Machine_Del" IS NOT TRUE OR "Machine_Del" = FALSE)
                      AND (LOWER("Machine_Name") LIKE %s
                        OR LOWER("Machine_Type") LIKE %s
                        OR LOWER("Machine_Code") LIKE %s
                        OR LOWER("Machine_No") LIKE %s
                        OR LOWER("Machine_Firm") LIKE %s)
                    ORDER BY "Machine_ID" ASC
                """, (f"%{clean_name}%", f"%{clean_name}%", f"%{clean_name}%", f"%{clean_name}%", f"%{clean_name}%"))
                rows = dict_fetchall(cursor)
                if rows:
                    mach = rows[0]

        if not mach:
            cursor.execute("""
                SELECT "Machine_ID", "Machine_No", "Machine_Name", "Machine_Type", "Machine_Firm", "Machine_Year", 
                       "Machine_SpareMachineID", "Machine_DepartmentID", "Machine_Code", 
                       TO_CHAR("Machine_AddDate", 'YYYY-MM-DD') as "Machine_AddDate"
                FROM public.machine 
                WHERE "Machine_Del" IS NOT TRUE OR "Machine_Del" = FALSE
                ORDER BY "Machine_ID" DESC
                LIMIT 1
            """)
            rows = dict_fetchall(cursor)
            if rows:
                mach = rows[0]

        cursor.close()
        conn.close()
        return mach
    except Exception as e:
        print("Machine DB search error:", e)
        return None


def fuzzy_match_list(word, candidate_list, threshold=0.65):
    if not word or not candidate_list:
        return None, 0.0
    word_clean = str(word).lower().strip()
    if "'" in word_clean or "’" in word_clean:
        word_clean = re.sub(r"['’].*$", '', word_clean)

    best_match = None
    best_ratio = 0.0

    for cand in candidate_list:
        cand_clean = str(cand).lower().strip()
        if word_clean == cand_clean:
            return cand, 1.0
        if re.search(r'\b' + re.escape(cand_clean) + r'\b', word_clean):
            return cand, 0.95

        ratio = difflib.SequenceMatcher(None, word_clean, cand_clean).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_match = cand

    if best_ratio >= threshold:
        return best_match, best_ratio
    return None, 0.0

def match_spoken_depo(spoken_text, depolar):
    if not spoken_text or not depolar:
        return None

    clean = spoken_text.lower().replace('.', '').replace(',', '').strip()
    clean = re.sub(r'\bda\s*osb\b', 'osb', clean)
    clean = re.sub(r'\bdeba\b', 'depo', clean)
    clean_ascii = _tr_ascii(clean)

    # Açıkça depo/stok/blok/zemin/üst kelimesi geçmiyorsa depo arama
    has_explicit_depo_kw = any(kw in clean for kw in ['depo', 'depolar', 'depolara', 'stok', 'osb', 'zemin', 'üst', 'ust', 'blok', 'ambar'])
    if not has_explicit_depo_kw:
        return None

    for d in depolar:
        name_lower = d['adi'].lower()
        name_ascii = _tr_ascii(name_lower)
        kodu_lower = str(d['kodu']).lower()
        if name_lower in clean or name_ascii in clean_ascii or kodu_lower == clean:
            return d

    depo_num_m = re.search(r'\b(\d+)\s*(?:nolu|no|numaralı|numarali)?\s*depo\b|\bdepo\s*(\d+)\b', clean)
    if depo_num_m:
        num_str = depo_num_m.group(1) or depo_num_m.group(2)
        for d in depolar:
            if str(d['id']) == num_str or str(d['kodu']) == num_str:
                return d

    UST_WORDS = {'üst', 'ust', 'üstü', 'ustu', 'üstte', 'ustte', 'üstteki', 'ustteki', 'üstündeki', 'ustundeki', 'üstün', 'ustun'}
    ZEMIN_WORDS = {'zemin', 'zemini', 'zeminde', 'zemindeki', 'zeminli', 'alt', 'alti', 'alttaki', 'altında', 'altindaki'}

    words_set = set(clean.split()).union(set(clean_ascii.split()))
    has_ust = bool(words_set & UST_WORDS)
    has_zemin = bool(words_set & ZEMIN_WORDS)

    if has_ust and not has_zemin:
        for d in depolar:
            if 'üst' in d['adi'].lower() or 'ust' in _tr_ascii(d['adi'].lower()):
                return d
    elif has_zemin and not has_ust:
        for d in depolar:
            if 'zemin' in d['adi'].lower() or 'alt' in d['adi'].lower():
                return d
    elif has_ust and has_zemin:
        pos_ust = min([clean.find(w) for w in ['üst', 'ust'] if clean.find(w) != -1] or [999])
        pos_zemin = min([clean.find(w) for w in ['zemin', 'alt'] if clean.find(w) != -1] or [999])
        target_kw = 'üst' if pos_ust < pos_zemin else 'zemin'
        for d in depolar:
            if target_kw in d['adi'].lower() or _tr_ascii(target_kw) in _tr_ascii(d['adi'].lower()):
                return d

    best_match = None
    max_overlap = 0

    for d in depolar:
        name_lower = d['adi'].lower()
        name_words = name_lower.split()
        overlap = 0
        for w in clean.split():
            if len(w) < 2 or w in ['depo', 'depolar', 'depolara', 'depoları', 'stok']:
                continue
            if w in name_words or _tr_ascii(w) in [_tr_ascii(nw) for nw in name_words]:
                overlap += 5

        if overlap > max_overlap:
            max_overlap = overlap
            best_match = d

    if max_overlap > 0:
        return best_match

    return None

def match_spoken_blok(spoken_text, available_blocks):
    if not spoken_text or not available_blocks:
        return None

    clean = spoken_text.lower().replace('.', '').replace(',', '').strip()

    if any(kw in clean for kw in ['tc', 'kimlik', 't.c.', 'soyad', 'personel', 'çalışan', 'telefon', 'maaş', 'pozisyon', 'makine', 'makineler', 'tezgah', 'cihaz', 'sipariş', 'fatura', 'talep', 'kasa', 'hat', 'hatlar', 'üretim', 'vardiya']):
        return None

    has_blok_kw = any(w in clean for w in ['blok', 'bloklar', 'glock', 'blog', 'glok', 'blook', 'bloku', 'bloğu', 'bloş', 'lok'])
    is_form_field_kw = any(w in clean for w in ['miktar', 'miktarı', 'adet', 'tane', 'rulo', 'kg', 'm2', 'm²', 'toplam miktar', 'karekod', 'stok kodu', 'etiket', 'irsaliye', 'açıklama', 'açıklamasını', 'açıklaması', 'depo açıklaması', 'raf sayısı', 'kat sayısı', 'kapasite', 'toplam kapasite', 'not', 'notlar'])
    if is_form_field_kw and not has_blok_kw:
        return None

    clean = re.sub(r'\b(?:glock|blog|glok|blook|bloku|bloğu|bloş|lok)\b', 'blok', clean)

    nums = re.findall(r'\b\d+\b', clean)
    if len(nums) > 3:
        return None

    for b in available_blocks:
        b_name = b['blok_adi'].lower()
        if clean == b_name or f"blok {b_name}" in clean or f"blok{b_name}" in clean or clean == f"{b_name}. blok":
            return b
        for num in nums:
            if num == b_name or num.zfill(2) == b_name or b_name.zfill(2) == num:
                return b

    return None


ERP_KNOWLEDGE_BASE = [
    {
        "intent": "YARDIM_GENEL",
        "patterns": [
            "şu konuda yardım istiyorum", "bana yardım et", "yardımına ihtiyacım var",
            "sistemi nasıl kullanırım", "neler yapabilirsin", "komutları göster",
            "yardım alabilir miyim", "ne işe yarıyorsun", "nasıl çalışıyorsun", "kullanım rehberi"
        ],
        "response": "🤖 **Burbant ERP Akıllı Asistanı Hizmetinizde!**\n\nBana sesli veya yazılı olarak şu konularda komut verebilirsiniz:\n• 📦 **Stok & Ürün:** *'OSB ZEMİN Blok 05 ürünü düzenle'*, *'GEBIN 500 m²'* \n• 👥 **Personel (İK):** *'3 nolu personel düzenle'*, *'Merve Yılmaz 35000 ₺'* \n• ⚙️ **Bakım & Makine:** *'4 nolu makine düzenle'*, *'LAZER 1 arıza bildir'* \n• 🧾 **Sipariş & Fatura:** *'PO-992 sipariş aç'*, *'Satış faturası oluştur'*"
    },
    {
        "intent": "YARDIM_STOK_EKLEME",
        "patterns": [
            "yeni ürün nasıl eklenir", "ürün oluşturma adımları nedir", "stok girişi nasıl yapılır",
            "bloğa nasıl ürün eklerim", "depo seçimi nasıl olur", "ürün açma rehberi"
        ],
        "response": "📦 **Yeni Ürün / Stok Ekleme Rehberi:**\n\n1. Sesle *'yeni ürün oluştur'* veya *'ürün ekle'* deyin.\n2. Asistan size sırasıyla **Depo** (Örn: *OSB ZEMİN*) ve **Blok** (Örn: *Blok 05*) soracaktır.\n3. Bloğu seçtiğinizde form açılır; *'GEBIN 500 m²'* diyerek formu otomatik doldurabilirsiniz."
    },
    {
        "intent": "YARDIM_ARIZA_BILDIRIM",
        "patterns": [
            "arıza kaydı nasıl açılır", "makine bozuldu ne yapmalıyım", "bakım talebi nasıl oluşturulur",
            "arıza bildirimi yapmak istiyorum", "makine arızası bildirimi"
        ],
        "response": "⚙️ **Arıza Bildirimi & Bakım Kaydı:**\n\nEkrandan veya sesle *'Arıza bildir'* veya *'Bakım kaydı ekle'* diyerek ilgili formu açabilirsiniz. Makine adı ve arıza detayını belirttiğinizde bakım ekibine anında bildirim düşer."
    },
    {
        "intent": "YARDIM_PERSONEL",
        "patterns": [
            "yeni personel nasıl eklenir", "personel kaydı nasıl yapılır", "personel arama nasıl olur",
            "çalışan ekleme adımları"
        ],
        "response": "👥 **Personel Yönetimi Rehberi:**\n\n1. *'Yeni personel ekle'* diyerek İK formunu açabilirsiniz.\n2. *'3 nolu personel düzenle'* veya *'Nisa Çelik düzenle'* diyerek mevcut personellerin maaş, pozisyon ve adres bilgilerini güncelleyebilirsiniz."
    },
    {
        "intent": "YARDIM_DUZENLEME",
        "patterns": [
            "bir veriyi nasıl düzenlerim", "düzenleme komutları nelerdir", "nasıl güncellenir",
            "kayıt düzeltme nasıl yapılır"
        ],
        "response": "✏️ **Veritabanı Düzenleme Rehberi:**\n\nSistemdeki tüm kayıtları sesle düzenleyebilirsiniz:\n• ⚙️ *'4 nolu makine düzenle'* veya *'PRES 1 düzenle'*\n• 👥 *'3 nolu personel düzenle'* veya *'Nisa Çelik düzenle'*\n• 📦 *'OSB ZEMİN Blok 05 ürünü düzenle'*"
    }
]

def _text_to_vec(text):
    words = re.findall(r'\w+', _tr_ascii(text).lower())
    return Counter(words)

def _cosine_similarity(vec1, vec2):
    intersection = set(vec1.keys()) & set(vec2.keys())
    numerator = sum([vec1[x] * vec2[x] for x in intersection])
    sum1 = sum([v**2 for v in vec1.values()])
    sum2 = sum([v**2 for v in vec2.values()])
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    return float(numerator) / denominator if denominator else 0.0

def match_knowledge_dataset(user_query):
    query_text = (user_query or '').lower()

    is_explicit_help = any(kw in query_text or kw in _tr_ascii(query_text) for kw in [
        'yardım', 'yardim', 'nasıl', 'nasil', 'rehber', 'nedir', 'adımları', 'adimlari',
        'ne yapmalıyım', 'ne yapmaliym', 'sorum var', 'bilgi ver', 'açıkla', 'acikla',
        'neler yapabilirsin', 'ne işe yarıyorsun'
    ])
    if not is_explicit_help:
        return None

    query_vec = _text_to_vec(query_text)
    best_score = 0.0
    best_item = None

    for item in ERP_KNOWLEDGE_BASE:
        for pattern in item["patterns"]:
            pat_vec = _text_to_vec(pattern)
            score = _cosine_similarity(query_vec, pat_vec)
            if score > best_score:
                best_score = score
                best_item = item

    if best_score >= 0.35 and best_item:
        return best_item
    return None


def call_ollama_qwen_assistant(raw_text: str, active_form: str = 'general', model_name: str = 'qwen2.5'):
    """
    Yerel makinede Ollama üzerinde çalışan Qwen modeli için yedek katman.
    """
    url = os.environ.get("OLLAMA_HOST", "http://localhost:11434/api/chat")
    system_prompt = f"""
    Sen bir ERP Akıllı Asistanısın. Kullanıcının serbest metin/ses girdisini analiz et.
    Şu anki aktif form/sayfa bağlamı: '{active_form}'
    
    Görevin: Kullanıcının niyetini anla ve SADECE geçerli bir JSON objesi döndür.
    JSON Şeması:
    {{
        "success": true,
        "intent": "FORM_DOLDURMA veya YONLENDIRME veya GENEL_CEVAP",
        "message": "Kullanıcıya verilecek samimi açıklama",
        "navigate_section": "Yönlendirilecek modülün data-section değeri ('warehouse', 'hr', 'sales', 'purchasing', 'production', 'finance', 'maintenance-logs', 'maintenance-machines', 'maintenance-spare-parts', 'quality', 'reports', 'projects', 'dashboard'), yoksa null",
        "navigate_iframe_url": "Yönlendirilecek sayfa URL'si (örnek: '/depolar/liste', '/otomasyon', '/paletler/liste', '/kaliplar/liste'), yoksa null",
        "prefill_data": {{ "alan_adi": "deger" }}
    }}
    """

    payload = {
        "model": os.environ.get("OLLAMA_MODEL", model_name),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": raw_text}
        ],
        "format": "json",
        "stream": False
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            content_str = res_data.get('message', {}).get('content', '')
            return json.loads(content_str)
    except Exception as e:
        print("Yerel Ollama Hatası:", e)
        return None


def handle_daily_conversations(clean_t: str, clean_ascii: str, raw_text: str) -> dict:
    """
    Günlük sohbet, selamlaşma, hal hatır sorma, Cuma günü tebriği, hava durumu ve teşekkür
    gibi ifadeleri tespit edip samimi, profesyonel yanıtlar döndürür.
    """
    now = datetime.now()
    is_friday = (now.weekday() == 4)  # 4 = Cuma

    # 1. Dini / Özel Selamlaşma: Selamün Aleyküm
    sa_patterns = ['selamun aleykum', 'selamin aleykum', 'selamun aleykūm', 'selamun aleykum', 'selam aleykum', 'selam aleykūm', 'selamın aleyküm', 'selamün aleyküm', 'selam aleyküm', 'selamün aleyküm', 'selamünaleyküm', 'selamün aleyküm']
    if any(p in clean_ascii or p in clean_t for p in sa_patterns) or clean_ascii in ['sa', 's a', 's.a', 's.a.']:
        msg = "Ve aleyküm selam! Hoş geldiniz. 😊\nSize ve tesisinize hayırlı, bereketli çalışmalar dilerim. Bugün hangi ERP veya depo işlemini yapalım?"
        if is_friday:
            msg += "\n\n✨ *Bu vesileyle Hayırlı Cumalar dilerim! Dualarınız ve işleriniz bereketli olsun.* 🤲"
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET", "message": msg,
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 2. Hayırlı Cumalar / Cuma Tebriki
    cuma_patterns = ['hayirli cumalar', 'hayırlı cumalar', 'cumaniz mubarek olsun', 'cumanız mübarek olsun', 'hayırlı cuma', 'hayirli cuma', 'cuma mesajı', 'cuma tebriki', 'hayırlı cumalar dilerim', 'cumaniz mubarek']
    if any(p in clean_ascii or p in clean_t for p in cuma_patterns):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "🤲 **Hayırlı Cumalar!**\n\nGününüz bereketli, dualarınız ve işleriniz kabul olsun. Size ve sevdiklerinize sağlık, huzur ve kolaylıklar dilerim. ✨\nBugün yapmak istediğiniz bir ERP veya stok işlemi var mı?",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 3. Günaydın
    if any(p in clean_ascii for p in ['gunaydin', 'gunaydinlar']) or 'günaydın' in clean_t:
        msg = "☀️ **Günaydın!** Harika, verimli ve bereketli bir gün dilerim.\nBurbant ERP Asistanı olarak tüm depo ve fabrika işlemleriniz için hazırım. Nasıl yardımcı olabilirim?"
        if is_friday:
            msg += "\n\n✨ *Bu vesileyle Hayırlı Cumalar dilerim!* 🤲"
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET", "message": msg,
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 4. Hayırlı İşler / Kolay Gelsin / İyi Çalışmalar
    if any(p in clean_ascii for p in ['kolay gelsin', 'hayirli isler', 'hayirli calismalar', 'iyi calismalar']) or any(p in clean_t for p in ['hayırlı işler', 'hayırlı çalışmalar', 'kolay gelsin', 'iyi çalışmalar']):
        msg = "💼 **Çok teşekkür ederim!** Size de kolay gelsin, bereketli ve başarılı çalışmalar dilerim! ✨\nYardımcı olabileceğim bir stok, sipariş veya fatura kaydı var mı?"
        if is_friday:
            msg += "\n\n✨ *Hayırlı Cumalar dilerim!* 🤲"
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET", "message": msg,
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 5. İyi Akşamlar / İyi Geceler
    if any(p in clean_ascii for p in ['iyi aksamlar', 'hayirli aksamlar']) or any(p in clean_t for p in ['iyi akşamlar', 'hayırlı akşamlar']):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "🌙 **İyi akşamlar dilerim!** Gününüzün geri kalanı huzurlu ve keyifli geçsin. Yapmak istediğiniz bir işlem var mıydı?",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }
    if any(p in clean_ascii for p in ['iyi geceler', 'hayirli geceler']) or any(p in clean_t for p in ['iyi geceler', 'hayırlı geceler']):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "🌌 **İyi geceler dilerim!** Dinlendirici ve huzurlu bir gece geçirmeniz dileğiyle. 😴",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 6. Genel Selam / Merhaba
    if clean_ascii in ['selam', 'merhaba', 'merhabalar', 'selamlar', 'iyi gunler'] or clean_t in ['selam', 'merhaba', 'merhabalar', 'selamlar', 'iyi günler', 'hayırlı günler']:
        msg = "👋 **Merhabalar, Hoş Geldiniz!**\nBugün size nasıl yardımcı olabilirim? *(Örn: 'Depoları aç', 'Personel ekle', 'Fatura kes', 'Bakım kaydı ekle')*"
        if is_friday:
            msg += "\n\n✨ *Bu vesileyle Hayırlı Cumalar dilerim!* 🤲"
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET", "message": msg,
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 7. Nasılsın / Hal Hatır Sorma
    nasilsin_kw = ['nasilsin', 'nasilsiniz', 'neler yapiyorsun', 'ne haber', 'ne var ne yok', 'nasil gidiyor', 'keyifler nasil', 'nasil gidiyo', 'nasil gidiyorlar']
    nasilsin_tr = ['nasılsın', 'nasılsınız', 'neler yapıyorsun', 'ne haber', 'ne var ne yok', 'nasıl gidiyor', 'keyifler nasıl']
    if any(p in clean_ascii for p in nasilsin_kw) or any(p in clean_t for p in nasilsin_tr):
        msg = "😊 **Çok iyiyim, sorduğunuz için teşekkür ederim!**\nBurbant ERP Asistanı olarak sistemlerimi ve veritabanımı hazır tutuyorum. Siz nasılsınız, bugün fabrikanız için hangi işlemi gerçekleştirelim?"
        if is_friday:
            msg += "\n\n✨ *Hayırlı Cumalar dilerim!* 🤲"
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET", "message": msg,
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 8. Hava Durumu Sorma
    hava_kw = ['hava nasil', 'hava durumu', 'bugun hava nasil', 'hava durumu nasil', 'hava kac derece', 'hava nasil oralarda']
    hava_tr = ['hava nasıl', 'hava durumu', 'bugün hava nasıl', 'hava durumu nasıl', 'hava kaç derece', 'hava nasıl oralarda']
    if any(p in clean_ascii for p in hava_kw) or any(p in clean_t for p in hava_tr):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "🌤️ **Hava Durumu Bilgisi:**\nBen bir ERP & Depo Yönetim Asistanıyım, canlı hava durumu servisine henüz bağlı değilim; ama umarım bulunduğunuz yerde hava çok güzeldir ve gününüz ferah geçiyordur! ☀️\n\nERP işlemlerinizde (Stok, Personel, Fatura, Bakım vb.) her zaman hizmetinizdeyim.",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 9. Teşekkür / İltifat
    tesekkur_kw = ['tesekkur ederim', 'tesekkurler', 'sagol', 'eyvallah', 'eline saglik', 'harikasin', 'supersin', 'adamsin', 'ellerine saglik', 'cok iyi']
    tesekkur_tr = ['teşekkür ederim', 'teşekkürler', 'sağol', 'eyvallah', 'eline sağlık', 'harikasın', 'süpersin', 'adamsın', 'ellerine sağlık', 'çok iyi']
    if any(p in clean_ascii for p in tesekkur_kw) or any(p in clean_t for p in tesekkur_tr):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "🌟 **Rica ederim, ne demek!**\nYardımcı olabildiysem ne mutlu bana. Her zaman buradayım, istediğiniz komutu verebilirsiniz. 😊",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 10. Kimlik / Ad Sorma
    kimlik_kw = ['sen kimsin', 'adin ne', 'ismin ne', 'senin adin ne', 'kimsin sen', 'sen ne ise yararsin']
    kimlik_tr = ['sen kimsin', 'adın ne', 'ismin ne', 'senin adın ne', 'kimsin sen', 'sen ne işe yararsın']
    if any(p in clean_ascii for p in kimlik_kw) or any(p in clean_t for p in kimlik_tr):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "🤖 **Ben Burbant ERP Akıllı Yapay Zekâ Asistanıyım!**\n\nDepo stok takibi, personel kaydı, makine arıza/bakım yönetimi, fatura ve sipariş oluşturma gibi tüm işlemleri sesli ve yazılı komutlarla kolayca yapmanızı sağlıyorum. Size nasıl yardımcı olabilirim?",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 11. Yazdırma / Etiket Basma Komutları
    if any(p in clean_ascii for p in ['etiket yazdir', 'etiket bas', 'karekod yazdir', 'barkod etiket', 'etiket basma', 'etiket sablonu']) or any(p in clean_t for p in ['etiket yazdır', 'etiket bas', 'karekod yazdır', 'barkod etiket', 'etiket şablonu']):
        return {
            "success": True, "command": raw_text, "intent": "ETIKET_YAZDIR", "trigger_print_label": True,
            "message": "🏷️ **Karekod / Barkod Etiketi Baskı Şablonu hazırlanıyor...**",
            "navigate_section": None, "open_modal": "print-label-modal", "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    if any(p in clean_ascii for p in ['yazdir', 'baski al', 'sayfayi yazdir', 'yazdirma sayfasi']) or any(p in clean_t for p in ['yazdır', 'baskı al', 'sayfayı yazdır', 'yazdırma sayfası']):
        return {
            "success": True, "command": raw_text, "intent": "YAZDIR", "trigger_print": True,
            "message": "🖨️ **Yazdırma modu aktifleştirildi, sistem yazıcı penceresi açılıyor...**",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    # 12. Kamera / Fotoğraf Çekme İzni Soruları
    foto_kw = ['fotograf', 'foto', 'resim', 'kamera', 'fotoğraf']
    izin_kw = ['izin', 'iznin', 'cekebilir', 'çekebilir', 'cekmek', 'çekmek', 'alabilir']
    if any(f in clean_ascii for f in foto_kw) and any(i in clean_ascii for i in izin_kw):
        return {
            "success": True, "command": raw_text, "intent": "GUNLUK_SOHBET",
            "message": "📸 **Fotoğraf & Kamera İzni:** Sistemde irsaliye, ürün ve ekipman fotoğraflarını yüklemek için dosya yükleme butonlarını kullanabilirsiniz. Cihazınızın kamera/dosya erişim izni aktifse fotoğrafları anında yükleyebilir ve OCR ile indeksleyebilirsiniz.",
            "navigate_section": None, "open_modal": None, "select_block": None, "select_depo": None, "prefill_data": {}, "db_updated": False
        }

    return None


def parse_and_execute_ai_command(command_text: str, conn_func=None, active_form='general') -> dict:
    raw_text = (command_text or '').strip()
    if not raw_text:
        return {
            "success": False,
            "command": "",
            "intent": "BOS",
            "message": "Lütfen bir sesli veya yazılı komut veriniz.",
            "navigate_section": None,
            "navigate_iframe_url": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    t = raw_text.lower()
    clean_t = re.sub(r'^(?:asistan|hey asistan|asistanım|burbant|hey burbant|hey depo)\b\s*', '', t).strip()
    if not clean_t:
        clean_t = t

    clean_ascii = _tr_ascii(clean_t)

    # 0. Günlük Sohbet & Selamlaşma Yanıtları
    daily_conv = handle_daily_conversations(clean_t, clean_ascii, raw_text)
    if daily_conv:
        return daily_conv

    # 0.5. Karekod / Barkod Doğrudan Okutma Otomasyonu
    qr_match = re.search(r'\b(IRS[-\w\d]+|SIP[-\w\d]+|IE[-\w\d]+|HM[-\w\d]+|STK[-\w\d]+|MAC[-\w\d]+)\b', raw_text, re.I)
    if qr_match and not any(w in clean_t for w in ['yazdır', 'bas', 'sil', 'iptal']):
        code_val = qr_match.group(1).upper()
        if code_val.startswith('IRS'):
            return {
                "success": True,
                "command": raw_text,
                "intent": "KAREKOD_IRSALIYE",
                "navigate_section": "warehouse",
                "open_modal": "print-label-modal",
                "prefill_data": {"irsaliye_no": code_val, "document_no": code_val},
                "message": f"📦 **İrsaliye Karekodu Algılandı ({code_val}):** İrsaliye bilgileri ve etiket şablonu otomatik açıldı."
            }
        elif code_val.startswith('SIP'):
            return {
                "success": True,
                "command": raw_text,
                "intent": "KAREKOD_SIPARIS",
                "navigate_section": "sales",
                "open_modal": "sales",
                "prefill_data": {"order_no": code_val, "sales-is-emri-no": code_val},
                "message": f"🛒 **Sipariş Karekodu Algılandı ({code_val}):** Sipariş formu otomatik açıldı ve dolduruldu."
            }
        elif code_val.startswith('IE'):
            return {
                "success": True,
                "command": raw_text,
                "intent": "KAREKOD_IS_EMRI",
                "navigate_section": "production",
                "open_modal": "production",
                "prefill_data": {"production-product": code_val},
                "message": f"⚙️ **İş Emri Karekodu Algılandı ({code_val}):** Üretim formu otomatik açıldı ve dolduruldu."
            }
        elif code_val.startswith(('HM', 'STK', 'PRD')):
            return {
                "success": True,
                "command": raw_text,
                "intent": "KAREKOD_STOK",
                "navigate_section": "warehouse",
                "prefill_data": {"warehouse-code": code_val, "product_name": code_val},
                "message": f"📦 **Stok/Malzeme Karekodu Algılandı ({code_val}):** Depo stok bilgileri yüklendi."
            }

    if clean_t in ['', 'asistan', 'hey asistan', 'asistanım', 'burbant', 'hey burbant', 'dinliyor', 'dinleniyor', 'dinliyorum', 'bekliyor']:
        return {
            "success": True,
            "command": raw_text,
            "intent": "UYANDIRMA",
            "message": "🎙️ **Dinliyorum!** Ne yapmak istersiniz?\n\nÖrnek komutlar:\n• *'Depoları aç'*\n• *'OSB ÜST Deposu'*\n• *'Fatura oluştur'*\n• *'Yeni personel ekle'*\n• *'Sipariş aç'*",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    CLOSE_CHATBOT_PATTERNS = [
        'kapat', 'görüşürüz', 'gorusuruz', 'kendini kapat', 'hoşça kal', 'hosca kal',
        'kapan', 'güle güle', 'gule gule', 'çıkış yap', 'cikis yap', 'bye',
        'asistanı kapat', 'asistani kapat', 'chatbotu kapat', 'dinlemeyi bırak', 'dinlemeyi birak',
        'görüşmek üzere', 'gorusmek uzere', 'kapat kendini'
    ]

    is_close_cmd = (clean_t in CLOSE_CHATBOT_PATTERNS or clean_ascii in CLOSE_CHATBOT_PATTERNS or
                    any(p in clean_t for p in ['kendini kapat', 'chatbotu kapat', 'asistanı kapat', 'dinlemeyi bırak']))

    if is_close_cmd:
        return {
            "success": True,
            "command": raw_text,
            "intent": "CHATBOT_KAPAT",
            "stop_listening": True,
            "close_chatbot": True,
            "close_active_modal": True,
            "reset_active_form": True,
            "message": "👋 **Görüşmek üzere!** Asistan kapatılıyor...",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    CANCEL_PATTERNS = [
        'iptal', 'iptal et', 'iptal etsek', 'vazgeç', 'vazgec', 'vazgeçtim', 'vazgectim',
        'eski haline getir', 'eski haline donsun', 'eski haline dönsün', 'formu kapat', 'modalı kapat',
        'modali kapat', 'pencereyi kapat', 'iptal edelim', 'vazgeçelim', 'vazgecelim'
    ]
    is_cancel_cmd = (clean_t in CANCEL_PATTERNS or clean_ascii in CANCEL_PATTERNS or
                    any(p in clean_t for p in ['iptal et', 'vazgeçtim', 'eski haline getir', 'formu kapat', 'pencereyi kapat', 'modalı kapat']))

    if is_cancel_cmd:
        return {
            "success": True,
            "command": raw_text,
            "intent": "FORM_IPTAL",
            "close_active_modal": True,
            "reset_active_form": True,
            "message": "❌ **İşlem iptal edildi, açık pencere ve form temizlendi.**",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    GO_BACK_PATTERNS = [
        'geri git', 'geri dön', 'geridon', 'gerigit', 'önceki sayfa', 'onceki sayfa',
        'önceki ekran', 'onceki ekran', 'bir adım geri', 'geriye dön', 'geriye don',
        'önceki moda dön', 'bir önceki', 'geriye git', 'sayfaya geri dön', 'geri al'
    ]
    is_go_back = (clean_t in ['geri', 'geri git', 'geri dön'] or clean_ascii in ['geri', 'geri git', 'geri don'] or
                  any(p in clean_t for p in GO_BACK_PATTERNS) or any(p in clean_ascii for p in ['geri git', 'geri don', 'onceki sayfa', 'onceki ekran']))

    if is_go_back:
        return {
            "success": True,
            "command": raw_text,
            "intent": "GERI_GIT",
            "go_back": True,
            "close_active_modal": True,
            "message": "↩️ **Bir önceki ekrana / sayfaya geri dönülüyor...**",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    CLEAR_HISTORY_PATTERNS = [
        'geçmişi sil', 'gecmisi sil', 'sohbeti temizle', 'geçmişi temizle', 'gecmisi temizle',
        'sohbet geçmişini sil', 'sohbet gecmisini sil', 'mesajları temizle', 'mesajlari temizle',
        'tüm mesajları sil', 'tum mesajlari sil', 'geçmişi sıfırla', 'gecmisi sifirla', 'sohbeti sil'
    ]
    is_clear_history = (clean_t in CLEAR_HISTORY_PATTERNS or clean_ascii in CLEAR_HISTORY_PATTERNS or
                         any(p in clean_t for p in ['geçmişi sil', 'gecmisi sil', 'sohbeti temizle', 'geçmişi temizle', 'mesajları temizle']))

    if is_clear_history:
        return {
            "success": True,
            "command": raw_text,
            "intent": "GECMISI_SIL",
            "clear_chat_history": True,
            "message": "🗑️ **Sohbet geçmişi ve tüm mesajlar temizlendi.**",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    STOP_LISTENING_PATTERNS = [
        'tamam', 'tamamdır', 'tamamdir', 'bekle', 'beklemeye al', 'uykuya geç', 'uykuya gec',
        'beklemede kal', 'tamam teşekkürler', 'tamam tesekkurler', 'tamam sağol', 'tamam sagol',
        'dur', 'durdur', 'dinlemeyi kes'
    ]

    is_sleep_cmd = clean_t in STOP_LISTENING_PATTERNS or clean_ascii in STOP_LISTENING_PATTERNS or any(p in clean_t for p in ['beklemeye al', 'uykuya geç', 'beklemede kal'])
    if is_sleep_cmd:
        return {
            "success": True,
            "command": raw_text,
            "intent": "BEKLEMEYE_AL",
            "stop_listening": True,
            "message": "💤 **Tamamdır, bekleme moduna geçiyorum.**\nTekrar komut vermek için *'Asistan'* diyabilir veya yazabilirsiniz.",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    DARK_MODE_KEYWORDS = ['karanlık tema', 'koyu tema', 'gece modu', 'siyah tema', 'dark mode', 'karanlık mod', 'koyu mod']
    LIGHT_MODE_KEYWORDS = ['açık tema', 'aydınlık tema', 'gündüz modu', 'beyaz tema', 'light mode', 'açık mod', 'aydınlık mod']

    is_dark_theme_cmd = any(kw in clean_t for kw in DARK_MODE_KEYWORDS)
    is_light_theme_cmd = any(kw in clean_t for kw in LIGHT_MODE_KEYWORDS)

    if is_dark_theme_cmd or is_light_theme_cmd:
        theme_val = 'dark' if is_dark_theme_cmd else 'light'
        theme_msg = "🌙 **Karanlık mod** aktif edildi." if is_dark_theme_cmd else "☀️ **Aydınlık mod** aktif edildi."
        return {
            "success": True,
            "command": raw_text,
            "intent": "TEMA_DEGISTIR",
            "set_theme": theme_val,
            "message": theme_msg,
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

    NOISE_PHRASES = {
        'ee', 'hıhı', 'öhö', 'alo', 'öksürük', 'hmm', 'hm', 'ah', 'oh',
        'ses', 'deneme', 'deneme 1 2', 'ses 1 2 3', 'test', 'mikrofon test',
        'aynen öyle ya'
    }
    NOISE_SINGLE_WORDS = {
        'efendim', 'peki', 'evet', 'hayır', 'hadi', 'aynen'
    }
    is_noise = (clean_t in NOISE_PHRASES or clean_ascii in NOISE_PHRASES or
                (clean_t in NOISE_SINGLE_WORDS and len(clean_t.split()) == 1))
    if is_noise:
        return {
            "success": True,
            "command": raw_text,
            "intent": "GURULTU_SEZILDI",
            "message": "🎧 **Ortam sesi algılandı.**\nLütfen ERP komutunuzu belirtiniz *(Örn: 'Sipariş aç', 'Personel ekle', 'LAZER 1 düzenle')*.",
            "navigate_section": None,
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False
        }

   
    is_conversational = is_noise or is_close_cmd or is_cancel_cmd or is_sleep_cmd

    if active_form == 'general':
        kb_match = match_knowledge_dataset(clean_t)
        if kb_match:
            return {
                "success": True,
                "command": raw_text,
                "intent": kb_match["intent"],
                "message": kb_match["response"],
                "navigate_section": None,
                "open_modal": None,
                "select_block": None,
                "select_depo": None,
                "prefill_data": {},
                "db_updated": False
            }

   
    if any(w in clean_t for w in ['formu kaydet', 'kaydet', 'gönder', 'onayla', 'kaydı tamamla', 'tamamla']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "FORM_KAYDET",
            "submit_active_form": True,
            "message": "💾 **Form kaydediliyor ve veritabanına işleniyor...**",
            "navigate_section": None,
            "open_modal": None
        }

    _iptal_pattern = r'\b(?:iptal|iptal et|kapat|vazgeç|vazgec|vazgeçtim|vazgectim|formu kapat|formu iptal|modalı kapat|modali kapat|pencereyi kapat|geri dön|geri don|çık|cik|çıkış|cikis|hayır|hayir|cancel|temizle|formu temizle|sıfırla|sifirla|formu sıfırla|baştan al|bastan al|baştan başla|bastan basla|sil|alanları temizle|alanlari temizle)\b'
    if re.search(_iptal_pattern, clean_t, re.I) or re.search(_iptal_pattern, clean_ascii, re.I):
        return {
            "success": True,
            "command": raw_text,
            "intent": "FORM_IPTAL",
            "close_active_modal": True,
            "reset_active_form": True,
            "message": "❌ **İşlem iptal edildi, açık pencere ve form temizlendi.**",
            "navigate_section": None,
            "open_modal": None
        }

    
    if any(kw in clean_t for kw in ['personel oluştur', 'personel ekle', 'yeni personel', 'çalışan ekle', 'eleman ekle', 'personel kaydı', 'yeni çalışan']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "hr",
            "open_modal": "hr",
            "message": "👥 **Yeni Personel Kaydı Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['sipariş oluştur', 'sipariş aç', 'yeni sipariş', 'sipariş ekle', 'sipariş kaydı']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "sales",
            "open_modal": "sales",
            "message": "🛒 **Yeni Sipariş Oluşturma Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['satın alma talebi', 'satınalma ekle', 'yeni talep', 'tedarik talebi', 'satın alma oluştur', 'satınalma oluştur']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "purchasing",
            "open_modal": "purchasing",
            "message": "🚚 **Yeni Satın Alma Talebi Formu** açılıyor..."
        }

    if active_form != 'sales' and any(kw in clean_t for kw in ['yeni iş emri', 'iş emri oluştur', 'üretim emri', 'iş emri ekle', 'iş emri aç']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "production",
            "open_modal": "production",
            "message": "⚙️ **Yeni İş Emri Oluşturma Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['fatura oluştur', 'fatura kaydı', 'yeni fatura', 'fatura ekle', 'fatura aç', 'kasa ekle', 'finans kaydı']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "finance",
            "open_modal": "finance",
            "message": "💰 **Yeni Fatura Kaydı Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['arıza bildir', 'arıza ekle', 'yeni arıza', 'bakım ekle', 'arıza kaydı oluştur', 'yeni bakım', 'bakım oluştur', 'arıza oluştur']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "maintenance-logs",
            "open_modal": "btn-add-maintenance-log",
            "message": "🛠️ **Arıza Bildirimi ve Bakım Ekleme Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['makine ekle', 'yeni makine', 'makine kaydet', 'makine oluştur']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "maintenance-machines",
            "open_modal": "btn-add-machine",
            "message": "⚙️ **Yeni Makine Ekleme Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['yedek parça ekle', 'yeni yedek parça', 'parça ekle', 'yedek parça oluştur']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "maintenance-spare-parts",
            "open_modal": "btn-add-spare-part",
            "message": "📦 **Yeni Yedek Parça Ekleme Formu** açılıyor..."
        }

    if any(kw in clean_t for kw in ['bildirim', 'bildirimler', 'bildirimleri', 'duyuru', 'duyurular', 'bildirim kutusu', 'bildirim paneli']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "open_modal": "notification-btn",
            "message": "🔔 **Bildirimler Paneli** açılıyor..."
        }

    if any(kw in clean_t for kw in ['rapor oluştur', 'yeni rapor', 'rapor ekle', 'raporlama oluştur', 'analitik raporu', 'rapor aç', 'rapor al']):
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "reports",
            "open_modal": "reports",
            "message": "📊 **Raporlama & Analitik Modülü - Rapor Oluşturma Formu** açılıyor..."
        }

    
    # 5. Makine Formu Açma & Form İçi Doldurma Modu (Örn: "yeni makine eklemek istiyorum", "makine kodu bb 015")
    is_explicit_machine_action = any(kw in clean_t for kw in ['makine ekle', 'yeni makine', 'makine kaydet', 'makine oluştur', 'makine eklemek istiyorum', 'yeni makine eklemek istiyorum', 'makine formu'])
    is_machine_field_input = any(kw in clean_t for kw in ['makine kodu', 'makine adı', 'makine adi', 'makine no', 'makine türü', 'makine firması', 'makine markası', 'makine kutu'])
    is_active_machine_form = (active_form in ['maintenance-machines', 'machine', 'btn-add-machine'] and not is_conversational and not is_cancel_cmd and not is_close_cmd)

    if is_explicit_machine_action:
        return {
            "success": True,
            "command": raw_text,
            "intent": "MODAL_AC",
            "navigate_section": "maintenance-machines",
            "open_modal": "btn-add-machine",
            "set_active_form": "maintenance-machines",
            "message": "⚙️ **Yeni Makine Ekleme Formu** açıldı.\n\nİptal diyene kadar makine kodu, adı, türü ve markasını söyleyerek formu doldurabilirsiniz:\n• *'Makine kodu BB015'*\n• *'Makine adı Kutu BP 015'*\n• *'Türü Pres'*\n• *'Markası Eser Makine'*"
        }

    if is_machine_field_input or is_active_machine_form:
        m_code_match = re.search(r'(?:makine\s*kodu|kodu|makine\s*no|no|kod)\s*[:=]?\s*([a-zA-Z0-9\s\-]+)', raw_text, re.I)
        m_name_match = re.search(r'(?:makine\s*adı|makine\s*adi|adı|adi|makine\s*kutu|kutu)\s*[:=]?\s*([a-zA-Z0-9\s\-]+)', raw_text, re.I)
        m_type_match = re.search(r'(?:makine\s*türü|türü|turu|makine\s*tipi|tipi)\s*[:=]?\s*([a-zA-Z0-9\s\-]+)', raw_text, re.I)
        m_firm_match = re.search(r'(?:makine\s*firması|firması|firmasi|markası|markasi|üretici)\s*[:=]?\s*([a-zA-Z0-9\s\-]+)', raw_text, re.I)

        search_query = ''
        prefill = {}
        filled_fields = []

        if m_code_match:
            val = m_code_match.group(1).strip().upper()
            prefill['m-code'] = val
            prefill['machine_code'] = val
            filled_fields.append(f"Makine Kodu: {val}")
            search_query = val

        if m_name_match:
            val = m_name_match.group(1).strip().title()
            prefill['m-name'] = val
            prefill['machine_name'] = val
            filled_fields.append(f"Makine Adı: {val}")
            if not search_query: search_query = val

        if m_type_match:
            val = m_type_match.group(1).strip().title()
            prefill['m-type'] = val
            prefill['machine_type'] = val
            filled_fields.append(f"Makine Türü: {val}")

        if m_firm_match:
            val = m_firm_match.group(1).strip().title()
            prefill['m-company'] = val
            filled_fields.append(f"Firma / Marka: {val}")

        if not prefill and is_active_machine_form:
            clean_val = re.sub(r'\b(?:makine|makineler|ekle|eklemek|istiyorum)\b', '', clean_t, flags=re.I).strip()
            if clean_val and len(clean_val) >= 2:
                prefill['m-code'] = clean_val.upper()
                prefill['machine_code'] = clean_val.upper()
                prefill['m-name'] = clean_val.title()
                prefill['machine_name'] = clean_val.title()
                filled_fields.append(f"Makine Kodu/Adı: {clean_val.upper()}")
                search_query = clean_val

        if prefill:
            mach = find_machine_in_db(search_query, conn_func) if search_query else None
            if mach and not m_type_match:
                if mach.get('Machine_Type'): prefill['m-type'] = mach.get('Machine_Type')
                if mach.get('Machine_Firm'): prefill['m-company'] = mach.get('Machine_Firm')

            msg_fields = "\n".join([f"• **{f}**" for f in filled_fields])
            return {
                "success": True,
                "command": raw_text,
                "intent": "FORM_DOLDURMA",
                "navigate_section": "maintenance-machines",
                "open_modal": "btn-add-machine",
                "set_active_form": "maintenance-machines",
                "prefill_data": prefill,
                "message": f"✍️ **Makine Formu Güncellendi:**\n{msg_fields}\n\nFormu kaydetmek için *'Kaydet'*, iptal etmek için *'İptal'* diyebilirsiniz."
            }

    has_form_field_target = any(kw in clean_t for kw in ['açıklama', 'açıklamasını', 'açıklaması', 'depo açıklaması', 'raf sayısı', 'kat sayısı', 'kapasite', 'toplam kapasite', 'blok adı', 'ürün adı', 'miktar', 'miktarı', 'tarih', 'tarihi', 'konum', 'konumu', 'adres', 'adresi', 'karekod', 'etiket', 'giriş no'])
    is_duzenle_kw = any(w in clean_t for w in ['düzenle', 'duzenle', 'güncelle', 'guncelle', 'editle', 'düzelt', 'duzelt', 'düzeltmek', 'duzeltmek', 'değiştir', 'degistir', 'düzen', 'duzen', 'düzenleme', 'duzenleme']) or any(w in clean_ascii for w in ['duzenle', 'guncelle', 'editle', 'duzelt', 'duzeltmek', 'degistir', 'duzen', 'duzenleme'])
    is_duzenle_action = is_duzenle_kw and not (active_form != 'general' and has_form_field_target)
    strip_common = r'\b(?:düzenle|duzenle|düzenlemek|duzenlemek|düzenleme|duzenleme|güncelle|guncelle|güncellemek|guncellemek|editle|düzelt|duzelt|düzeltmek|duzeltmek|değiştir|degistir|düzen|duzen|istiyorum|yapalım|edelim)\b'

    if is_duzenle_action:
       
        if any(w in clean_t for w in ['makine', 'makineler', 'tezgah', 'cihaz']) or any(w in clean_ascii for w in ['makine', 'tezgah', 'cihaz']) or active_form in ['maintenance-machines', 'maintenance']:
            m_num = re.search(r'(\d+)\s*(?:sıra|sira|nolu|no|numaralı|numarali|id|nolu makine|makine)|makine\s*(\d+)|\b(\d+)\b', clean_t)
            num_val = (m_num.group(1) or m_num.group(2) or m_num.group(3)) if m_num else None
            m_name = re.sub(r'\b(?:makine|makineler|makineleri|tezgah|cihaz|sıra|sira|nolu|no|numaralı|numarali|id)\b', '', clean_t)
            m_name = re.sub(strip_common, '', m_name).strip()
            search_query = num_val or m_name

            mach = find_machine_in_db(search_query, conn_func)
            if mach:
                mach_id = mach.get('Machine_ID')
                mach_code = mach.get('Machine_Code') or ''
                mach_name = mach.get('Machine_Name') or ''
                mach_type = mach.get('Machine_Type') or ''
                mach_firm = mach.get('Machine_Firm') or ''
                mach_no = mach.get('Machine_No') or ''
                mach_year = mach.get('Machine_Year') or ''
                spare_id = mach.get('Machine_SpareMachineID') or ''
                dept_id = mach.get('Machine_DepartmentID') or ''
                add_date = mach.get('Machine_AddDate') or ''

                return {
                    "success": True,
                    "command": raw_text,
                    "intent": "MAKINE_DUZENLE",
                    "navigate_section": "maintenance-machines",
                    "open_modal": "btn-add-machine",
                    "prefill_data": {
                        "machine_code": mach_code,
                        "m-code": mach_code,
                        "machine_name": mach_name,
                        "m-name": mach_name,
                        "machine_type": mach_type,
                        "m-type": mach_type,
                        "company": mach_firm,
                        "m-company": mach_firm,
                        "machine_no": mach_no,
                        "m-no": mach_no,
                        "machine_year": mach_year,
                        "m-year": mach_year,
                        "spare_machine_id": spare_id,
                        "m-spare-id": spare_id,
                        "department_id": dept_id,
                        "m-dept-id": dept_id,
                        "entry_date": add_date,
                        "m-date": add_date
                    },
                    "message": f"⚙️ **Makine Kaydı Bulundu (ID: {mach_id}):** **{mach_name}** ({mach_type}, Kodu: {mach_code}).\n\nMevcut veriler veritabanından çekildi ve form alanlarına yüklendi."
                }

        elif any(w in clean_t for w in ['personel', 'personeller', 'çalışan', 'calisan', 'eleman', 'ik', 'hr']) or any(w in clean_ascii for w in ['personel', 'calisan', 'eleman']) or active_form == 'hr':
            p_name = re.sub(r'\b(?:personel|personeller|personeli|çalışan|calisan|eleman|ik|hr|id|no|tc)\b', '', clean_t)
            p_name = re.sub(strip_common, '', p_name).strip()
            emp = find_employee_in_db(p_name, conn_func)
            if emp:
                emp_id = emp.get('id')
                first_name = emp.get('first_name') or ''
                last_name = emp.get('last_name') or ''
                dept = emp.get('department') or ''
                pos = emp.get('position') or ''
                tc = emp.get('tc_no') or ''
                email = emp.get('email') or ''
                phone = emp.get('phone') or ''
                salary = str(emp.get('salary') or '')
                address = emp.get('address') or ''
                return {
                    "success": True,
                    "command": raw_text,
                    "intent": "PERSONEL_DUZENLE",
                    "navigate_section": "hr",
                    "open_modal": "hr",
                    "prefill_data": {
                        "hr-tc": tc,
                        "hr-firstname": first_name,
                        "hr-lastname": last_name,
                        "hr-email": email,
                        "hr-phone": phone,
                        "hr-dept": dept,
                        "hr-position": pos,
                        "hr-salary": salary,
                        "hr-address": address
                    },
                    "message": f"👥 **Personel Kaydı Bulundu (ID: {emp_id}):** **{first_name} {last_name}** ({dept} - {pos}).\n\nMevcut veriler veritabanından çekildi ve form alanlarına yüklendi."
                }

        
        elif any(w in clean_t for w in ['ürün', 'urun', 'stok', 'blok', 'bloklar', 'bloğu', 'bloku', 'blogu', 'bloşu', 'lok', 'malzeme']) or any(w in clean_ascii for w in ['urun', 'stok', 'blok', 'bloklar', 'blogu', 'bloku', 'malzeme']):
            db_depolar, db_bloklar_map = get_existing_depolar_and_bloklar_cached(conn_func)
            if not db_depolar:
                db_depolar = [{'id': 1, 'kodu': '1', 'adi': 'OSB ZEMİN'}, {'id': 2, 'kodu': '2', 'adi': 'OSB ÜST'}]
                db_bloklar_map = {1: [{'id': i, 'blok_adi': f"{i:02d}"} for i in range(1, 15)], 2: [{'id': i, 'blok_adi': str(i)} for i in range(20, 27)]}

            m_depo = match_spoken_depo(clean_t, db_depolar)
            avail_b = db_bloklar_map.get(m_depo['id'], []) if m_depo else []
            m_blok = match_spoken_blok(clean_t, avail_b)
            if not m_blok:
                for d_id, blocks in db_bloklar_map.items():
                    mb = match_spoken_blok(clean_t, blocks)
                    if mb:
                        m_blok = mb
                        if not m_depo:
                            for d in db_depolar:
                                if d['id'] == d_id: m_depo = d; break
                        break

            u_name = re.sub(r'\b(?:ürün|urun|ürünü|ürününü|stok|stoku|stokları|blok|bloğu|bloşu|malzeme|malzemeyi)\b', '', clean_t)
            u_name = re.sub(strip_common, '', u_name).strip()

            if m_blok:
                d_adi = m_depo['adi'] if m_depo else "OSB ZEMİN"
                b_adi = m_blok['blok_adi']
                b_id = m_blok['id']
                return {
                    "success": True,
                    "command": raw_text,
                    "intent": "BLOK_DUZENLE",
                    "navigate_section": "warehouse",
                    "navigate_iframe_url": f"/blok/{b_id}/duzenle",
                    "select_depo": d_adi,
                    "select_block": f"Blok {b_adi}",
                    "message": f"✏️ **{d_adi} - Blok {b_adi}** düzenleme formu açılıyor."
                }
            elif u_name:
                return {
                    "success": True,
                    "command": raw_text,
                    "intent": "URUN_DUZENLE",
                    "navigate_section": "warehouse",
                    "prefill_data": {"product_name": u_name.title()},
                    "message": f"📦 **{u_name.title()}** ürünü için düzenleme sayfası açılıyor."
                }

       
        search_query = re.sub(strip_common, '', clean_t).strip()
        has_depo_or_block_word = any(w in search_query.lower() for w in ['blok', 'bloğu', 'blogu', 'bloku', 'depo', 'stok'])
        if search_query and len(search_query) >= 2 and not has_depo_or_block_word:
            mach = find_machine_in_db(search_query, conn_func)
            if mach:
                mach_id = mach.get('Machine_ID')
                mach_name = mach.get('Machine_Name') or ''
                mach_type = mach.get('Machine_Type') or ''
                mach_no = mach.get('Machine_No') or ''
                return {
                    "success": True,
                    "command": raw_text,
                    "intent": "MAKINE_DUZENLE",
                    "navigate_section": "maintenance-machines",
                    "open_modal": "btn-add-machine",
                    "prefill_data": {
                        "machine_name": mach_name,
                        "m-name": mach_name,
                        "machine_type": mach_type,
                        "m-type": mach_type,
                        "machine_code": mach_no,
                        "m-code": mach_no
                    },
                    "message": f"⚙️ **Makine Kaydı Bulundu (ID: {mach_id}):** **{mach_name}** ({mach_type}, Kodu: {mach_no}).\n\nMevcut bilgileri form alanlarına yüklendi. Değiştirmek istediğiniz alanları söyleyebilir veya 'Kaydet' diyebilirsiniz."
                }

            emp = find_employee_in_db(search_query, conn_func)
            if emp:
                emp_id = emp.get('id')
                first_name = emp.get('first_name') or ''
                last_name = emp.get('last_name') or ''
                dept = emp.get('department') or ''
                pos = emp.get('position') or ''
                tc = emp.get('tc_no') or ''
                email = emp.get('email') or ''
                phone = emp.get('phone') or ''
                salary = str(emp.get('salary') or '')
                address = emp.get('address') or ''
                return {
                    "success": True,
                    "command": raw_text,
                    "intent": "PERSONEL_DUZENLE",
                    "navigate_section": "hr",
                    "open_modal": "hr",
                    "prefill_data": {
                        "hr-tc": tc,
                        "hr-firstname": first_name,
                        "hr-lastname": last_name,
                        "hr-email": email,
                        "hr-phone": phone,
                        "hr-dept": dept,
                        "hr-position": pos,
                        "hr-salary": salary,
                        "hr-address": address
                    },
                    "message": f"👥 **Personel Kaydı Bulundu (ID: {emp_id}):** **{first_name} {last_name}** ({dept} - {pos}).\n\nMevcut bilgileri form alanlarına dolduruldu. Değiştirmek istediğiniz alanı söyleyebilir veya 'Kaydet' diyebilirsiniz."
                }

        return {
            "success": True,
            "command": raw_text,
            "intent": "DUZENLEME_SOR",
            "message": (
                "✏️ **Ne Düzenlemek İstiyorsunuz?**\n\n"
                "Lütfen düzenlemek istediğiniz modülü ve nesneyi belirtiniz:\n\n"
                "• ⚙️ *'4 nolu makine düzenle'*\n"
                "• 👥 *'3 nolu personel düzenle'*\n"
                "• 📦 *'OSB ZEMİN Blok 05 ürünü düzenle'*"
            )
        }

  
    has_depo_intent = any(w in clean_t for w in [
        'depo', 'depolar', 'depolara', 'depoları', 'depom', 'depomuz', 'stok', 'stoklar',
        'blok', 'bloklar', 'glock', 'blog', 'glok', 'blook', 'bloku', 'bloğu', 'bloş', 'lok',
        'ürün', 'osb', 'zemin', 'üst', 'ust'
    ])
    is_product_action = any(kw in clean_t for kw in ['ürün oluştur', 'ürün ekle', 'yeni ürün', 'stok gir', 'ürün eklemek', 'ürünü eklemek', 'ürün ekleme', 'ürün eklemek istiyorum', 'yeni ürünü eklemek'])
    is_hr_or_tc_input = bool(re.search(r'\b(?:tc|kimlik|t\.c\.)\b', clean_t, re.I)) or any(w in clean_t for w in ['soyad', 'soyadı', 'maaş', 'pozisyon', 'çalışan', 'personel'])

    db_depolar, db_bloklar_map = get_existing_depolar_and_bloklar_cached(conn_func)
    if not db_depolar:
        db_depolar = [{'id': 1, 'kodu': '1', 'adi': 'OSB ZEMİN'}, {'id': 2, 'kodu': '2', 'adi': 'OSB ÜST'}]
        db_bloklar_map = {1: [{'id': i, 'blok_adi': f"{i:02d}"} for i in range(1, 15)], 2: [{'id': i, 'blok_adi': str(i)} for i in range(20, 27)]}

    matched_depo = match_spoken_depo(clean_t, db_depolar)
    avail_blocks = db_bloklar_map.get(matched_depo['id'], []) if matched_depo else []
    matched_blok = match_spoken_blok(clean_t, avail_blocks)

    if not matched_blok:
        for d_id, blocks in db_bloklar_map.items():
            mb = match_spoken_blok(clean_t, blocks)
            if mb:
                matched_blok = mb
                if not matched_depo:
                    for d in db_depolar:
                        if d['id'] == d_id: matched_depo = d; break
                break

    has_blok_kw = any(w in clean_t for w in ['blok', 'bloklar', 'glock', 'blog', 'glok', 'blook', 'bloku', 'bloğu', 'bloş', 'lok'])
    is_explicit_depo_action = any(kw in clean_t for kw in [
        'ürün oluştur', 'ürün ekle', 'yeni ürün', 'stok gir', 'ürün eklemek',
        'depo seç', 'blok seç', 'depoya git', 'bloğa git', 'depo seçimi', 'blok seçimi'
    ])

    if (active_form not in ('general', 'warehouse') or (has_form_field_target and not has_blok_kw)) and not is_explicit_depo_action:
        should_run_depo_selection = False
    else:
        should_run_depo_selection = (is_product_action or bool(matched_depo or matched_blok)) and not is_hr_or_tc_input

    if should_run_depo_selection:
        response = {
            "success": True,
            "command": raw_text,
            "intent": "DEPO_SECIM_ISTE",
            "navigate_section": "warehouse",
            "navigate_iframe_url": "/depolar/liste",
            "open_modal": None,
            "select_block": None,
            "select_depo": None,
            "prefill_data": {},
            "db_updated": False,
            "message": ""
        }

        if not matched_depo and not matched_blok:
            depo_list_str = "\n".join([f"• *{d['adi']}*" for d in db_depolar])
            response['intent'] = "DEPO_SECIM_ISTE"
            response['navigate_iframe_url'] = "/depolar/liste"
            response['message'] = (
                "🏬 **Lütfen Ürün Eklemek İstediğiniz Depoyu Seçiniz:**\n\n"
                f"Sistemde Kayıtlı Depolarınız:\n{depo_list_str}\n\n"
                "*(Örn: 'OSB ZEMİN' veya 'OSB ÜST' seçebilirsiniz)*"
            )
            return response

        if matched_depo and not matched_blok:
            depo_id = matched_depo['id']
            depo_adi = matched_depo['adi']
            depo_blocks = db_bloklar_map.get(depo_id, [])
            block_list_str = "\n".join([f"• *Blok {b['blok_adi']}*" for b in depo_blocks]) if depo_blocks else "• *(Sistemde kayıtlı blok bulunamadı)*"

            response['intent'] = "BLOK_SECIM_ISTE"
            response['select_depo'] = depo_adi
            response['navigate_iframe_url'] = f"/depo/{depo_id}/bloklar"
            response['message'] = (
                f"📍 **{depo_adi}** Deposu Açılıyor!\n"
                f"İsterseniz ürün eklemek veya görüntülemek için bir **Blok** belirtebilirsiniz:\n\n{block_list_str}"
            )
            return response

        depo_adi = matched_depo['adi'] if matched_depo else "OSB ÜST"
        blok_adi = matched_blok['blok_adi'] if matched_blok else "20"
        blok_id = matched_blok['id'] if matched_blok else None

        response['intent'] = "URUN_OLUSTURMA_FORMU"
        response['select_depo'] = depo_adi
        response['select_block'] = f"Blok {blok_adi}"
        response['open_modal'] = None

        if blok_id:
            is_view_page_only = any(w in clean_t for w in ['git', 'gitsin', 'aç', 'ac', 'açılsın', 'acilsin', 'sayfa', 'sayfası', 'sayfasina', 'göster', 'goster', 'gitmek', 'gitmak', 'istiyorum', 'görmek']) and not is_product_action
            if is_view_page_only:
                response['navigate_iframe_url'] = f"/blok/{blok_id}/urunler"
                response['message'] = f"📦 **{depo_adi} - Blok {blok_adi}** ürünler sayfası açılıyor..."
            else:
                response['navigate_iframe_url'] = f"/blok/{blok_id}/urun/yeni"
                response['message'] = (
                    f"✅ **{depo_adi} - Blok {blok_adi}** seçildi!\n\n"
                    f"📋 **Yeni Ürün Ekle** formu açılıyor. Lütfen eklemek istediğiniz ürün adı, karekod ve miktar detaylarını giriniz."
                )
        else:
            response['navigate_iframe_url'] = f"/depo/{matched_depo['id']}/bloklar" if matched_depo else "/depolar/liste"
            response['message'] = (
                f"✅ **{depo_adi}** deposu seçildi!\n\n"
                "📋 Depo bloklarına yönlendiriliyorsunuz."
            )
        return response

    
    is_explicit_nav = any(w in clean_t for w in ['git', 'gitsin', 'aç', 'ac', 'geç', 'geçelim', 'geçsin', 'açılsın', 'acilsin', 'sayfa', 'sayfası', 'sayfasina', 'göster', 'goster', 'gitmek', 'gitmak', 'istiyorum', 'açmak', 'acmak', 'görmek'])
    if not is_duzenle_action and not (active_form != 'general' and has_form_field_target):
        for sec_id, keywords, display_name in NAVIGATION_PATTERNS:
            for kw in keywords:
                    kw_pattern = r'\b' + re.escape(kw) + r'\b'
                    kw_ascii_pattern = r'\b' + re.escape(_tr_ascii(kw)) + r'\b'
                    if re.search(kw_pattern, clean_t, re.I) or re.search(kw_ascii_pattern, clean_ascii, re.I):
                        if sec_id == "warehouse":
                            # Determine the exact iframe URL based on specific keywords
                            if any(w in clean_t for w in ['palet', 'paletler', 'palete']):
                                nav_url = "/paletler/liste"
                                msg = "📦 **Palet Yönetimi** açılıyor..."
                            elif any(w in clean_t for w in ['kalıp', 'kalıplar', 'kaliplar', 'kalip']):
                                nav_url = "/kaliplar/liste"
                                msg = "⚙️ **Kalıp Listesi** açılıyor..."
                            elif any(w in clean_t for w in ['idari form', 'idari formlar', 'idari', 'giriş form', 'giris form']):
                                nav_url = "/idari-formlar/liste"
                                msg = "📋 **İdari Formlar** açılıyor..."
                            elif any(w in clean_t for w in ['sipariş çıkış', 'siparis cikis', 'çıkış hareket', 'cikis hareket']):
                                nav_url = "/stok-hareketleri/cikislar"
                                msg = "🔄 **Sipariş Çıkış Hareketleri** açılıyor..."
                            elif any(w in clean_t for w in ['hammadde çıkış', 'hammadde cikis', 'hammadde']):
                                nav_url = "/stok-hareketleri/hammadde-cikis"
                                msg = "🪵 **Hammadde Çıkış** sayfası açılıyor..."
                            elif any(w in clean_t for w in ['stok durum', 'stok kontrol', 'stok kontrolü', 'stok kontrolu']):
                                nav_url = "/stok-kontrol"
                                msg = "🔍 **Stok Durum Kontrolü** açılıyor..."
                            elif any(w in clean_t for w in ['depo ve stok', 'depo & stok', 'depo stok', 'otomasyon']):
                                nav_url = "/otomasyon"
                                msg = "🏬 **Depo & Stok** modülü açılıyor..."
                            elif any(w in clean_t for w in ['depolar', 'depolara', 'depoları', 'depolar listesi', 'depoları göster', 'depolara git']):
                                nav_url = "/depolar/liste"
                                msg = "🏬 **Depolar Listesi** açılıyor..."
                            elif 'depo' in clean_t:
                                if any(w in clean_t for w in ['git', 'gitsin', 'aç', 'ac', 'göster', 'goster']) and not any(w in clean_t for w in ['blok', 'ürün', 'urun']):
                                    if 'depolar' in clean_t or 'depolara' in clean_t:
                                        nav_url = "/depolar/liste"
                                        msg = "🏬 **Depolar Listesi** açılıyor..."
                                    else:
                                        nav_url = "/otomasyon"
                                        msg = "🏬 **Depo & Stok** modülü açılıyor..."
                                else:
                                    nav_url = "/otomasyon"
                                    msg = "🏬 **Depo & Stok** modülü açılıyor..."
                            else:
                                nav_url = "/otomasyon"
                                msg = "🏬 **Depo & Stok** modülü açılıyor..."
                        else:
                            nav_url = None
                            msg = f"🚀 **{display_name}** modülü açılıyor..."
                        
                        return {
                            "success": True,
                            "command": raw_text,
                            "intent": "YONLENDIRME",
                            "navigate_section": sec_id,
                            "navigate_iframe_url": nav_url,
                            "message": msg
                        }


    prefill = {}
    filled_fields = []

    clean_t_for_conv = re.sub(r"'", '', clean_t)
    is_conversational = any(w in clean_t_for_conv.split() for w in CONVERSATIONAL_WORDS)

    is_hr_ctx = (active_form == 'hr') or any(w in clean_t for w in ['soyad', 'maaş', 'pozisyon', 'çalışan', 'personel'])
    if is_hr_ctx:

        tc_raw = raw_text
        tc_compact = re.sub(r'(?<=\d)\s+(?=\d)', '', tc_raw)
        tc_m = re.search(r'\b[1-9]\d{10}\b', tc_compact)
        has_tc = False
        if tc_m:
            prefill['hr-tc'] = tc_m.group(0)
            filled_fields.append(f"TC: {tc_m.group(0)}")
            has_tc = True

        has_phone_keyword = any(w in clean_t for w in ['telefon', 'tel', 'numara', 'cep', 'gsm'])
        phone_m = re.search(r'(?:\+90|0)?\s*(5\d{2})\s*(\d{3})\s*(\d{2})\s*(\d{2})', raw_text)
        if phone_m:
            raw_digits = ''.join(phone_m.groups())
            full_digits_str = '0' + raw_digits
            if has_phone_keyword or phone_m.group(0).lstrip().startswith(('+90', '0')):
                prefill['hr-phone'] = full_digits_str
                filled_fields.append(f"Tel: {full_digits_str}")
                if has_tc and prefill.get('hr-tc', '').lstrip('0') == raw_digits:
                    del prefill['hr-tc']
                    filled_fields = [f for f in filled_fields if not f.startswith('TC:')]
                    has_tc = False

        has_date = False
        date_val = extract_date(raw_text)
        if date_val:
            prefill['hr-date'] = date_val
            filled_fields.append(f"Giriş Tarihi: {date_val}")
            has_date = True

        has_salary_kw = any(w in clean_t for w in ['maaş', 'maaşı', 'ücret', 'ücreti', 'tl', '₺', 'lira'])
        is_date_kw = any(w in clean_t for w in ['tarih', 'tarihi', 'giriş', 'girişi', 'başlangıç', 'bitiş', 'termin'])
        if not has_tc and not has_date and not is_date_kw:
            if has_salary_kw:
                salary_m = re.search(r'\b(\d{4,7})\b', raw_text)
                if salary_m and not phone_m:
                    prefill['hr-salary'] = salary_m.group(1)
                    filled_fields.append(f"Maaş: {salary_m.group(1)}₺")
            else:
                salary_m = re.search(r'\b([1-9]\d{4,5})\b', raw_text)
                if salary_m and not phone_m:
                    val = int(salary_m.group(1))
                    if 10000 <= val <= 500000:
                        prefill['hr-salary'] = salary_m.group(1)
                        filled_fields.append(f"Maaş: {salary_m.group(1)}₺")

        has_email = False
        email_m = re.search(r'[\w.\-]+@[\w.\-]+\.\w+', raw_text)
        if email_m:
            prefill['hr-email'] = email_m.group(0)
            filled_fields.append(f"E-posta: {email_m.group(0)}")
            has_email = True
        else:
            has_email_keyword = any(w in clean_t for w in ['e-posta', 'eposta', 'mail', 'email'])
            has_at_word = 'et' in clean_t.split()
            if has_email_keyword or has_at_word:
                email_raw = raw_text.lower()
                DOMAIN_FIXES = [
                    ('kurbancom', 'burbant.com'), ('kurban com', 'burbant.com'), ('kurban', 'burbant'),
                    ('gurbancom', 'burbant.com'), ('gurban com', 'burbant.com'), ('gurban', 'burbant'),
                    ('burgancom', 'burbant.com'), ('burgan com', 'burbant.com'), ('burgan', 'burbant'),
                    ('bor bakcom', 'burbant.com'), ('bur bakcom', 'burbant.com'),
                    ('bor bant com', 'burbant.com'), ('bur bant com', 'burbant.com'),
                    ('bor bant', 'burbant'), ('bur bant', 'burbant'),
                    ('borbant com', 'burbant.com'), ('burbant com', 'burbant.com'),
                    ('borbant', 'burbant'), ('bur bantcom', 'burbant.com'),
                    ('bokcom', '.com'), ('bakcom', '.com'), ('dot com', '.com'),
                    ('nokta com', '.com'), ('nokta net', '.net'), ('nokta org', '.org'),
                    ('nokta tr', '.tr'), ('nokta edu', '.edu'), ('nokta', '.'),
                    ('gmail com', 'gmail.com'), ('hotmail com', 'hotmail.com'),
                    ('yahoo com', 'yahoo.com'), ('outlook com', 'outlook.com'),
                ]
                for wrong, correct in DOMAIN_FIXES:
                    email_raw = email_raw.replace(wrong, correct)
                email_raw = re.sub(r'\bet\b', '@', email_raw)
                email_raw = re.sub(r'\s*@\s*', '@', email_raw)
                email_raw = re.sub(
                    r'@(burbant|gmail|hotmail|yahoo|outlook|yandex|icloud)(?!\.)',
                    r'@\1.com', email_raw
                )
                email_raw = re.sub(
                    r'@([a-zA-Z]{3,20})\b(?!\.)',
                    lambda m: f'@{m.group(1)}.com' if '.' not in m.group(0) else m.group(0),
                    email_raw
                )
                email_raw = re.sub(r'\b(?:e-posta|eposta|email|mail|adres)\b', '', email_raw).strip()
                email_candidate = re.search(r'([\w.]+)@([\w.]+\.(?:com|net|org|tr|edu|gov))', email_raw)
                if email_candidate:
                    candidate = email_candidate.group(0).strip('.')
                    prefill['hr-email'] = candidate
                    filled_fields.append(f"E-posta: {candidate}")
                    has_email = True

        VALID_DEPTS, VALID_POSITIONS, _, _, _ = get_db_master_lists_cached(conn_func)

        clean_t_for_conv = re.sub(r"'", '', clean_t)
        is_conversational = any(w in clean_t_for_conv.split() for w in CONVERSATIONAL_WORDS)

        has_dept = False
        is_dept_keyword = any(w in clean_t for w in ['departman', 'departmanı', 'bölüm', 'bölümü'])
        clean_dept_text = re.sub(r'\b(?:departman|departmanı|bölüm|bölümü)\b', '', clean_t).strip()

        if not is_conversational:
            if is_dept_keyword:
                matched_dept, dept_score = fuzzy_match_list(clean_dept_text if clean_dept_text else clean_t, VALID_DEPTS, threshold=0.6)
                if matched_dept:
                    prefill['hr-dept'] = matched_dept
                    filled_fields.append(f"Departman: {matched_dept}")
                    has_dept = True
                elif clean_dept_text:
                    prefill['hr-dept'] = clean_dept_text.title()
                    filled_fields.append(f"Departman: {clean_dept_text.title()}")
                    has_dept = True
            else:
                for d_cand in VALID_DEPTS:
                    d_low = d_cand.lower()
                    if d_low in clean_t or _tr_ascii(d_low) in clean_ascii:
                        prefill['hr-dept'] = d_cand
                        filled_fields.append(f"Departman: {d_cand}")
                        has_dept = True
                        break

        has_pos = False
        is_pos_keyword = any(w in clean_t for w in ['pozisyon', 'pozisyonu', 'görev', 'görevi', 'unvan', 'unvanı', 'rol', 'rolü'])
        clean_pos_text = re.sub(r'\b(?:pozisyon|pozisyonu|görev|görevi|unvan|unvanı|rol|rolü)\b', '', clean_t).strip()

        if not is_conversational:
            if is_pos_keyword:
                matched_pos, pos_score = fuzzy_match_list(clean_pos_text if clean_pos_text else clean_t, VALID_POSITIONS, threshold=0.6)
                if matched_pos:
                    prefill['hr-role'] = matched_pos
                    filled_fields.append(f"Pozisyon: {matched_pos}")
                    has_pos = True
                elif clean_pos_text:
                    prefill['hr-role'] = clean_pos_text.title()
                    filled_fields.append(f"Pozisyon: {clean_pos_text.title()}")
                    has_pos = True
            else:
                for p_cand in VALID_POSITIONS:
                    p_low = p_cand.lower()
                    if p_low in clean_t or _tr_ascii(p_low) in clean_ascii:
                        prefill['hr-role'] = p_cand
                        filled_fields.append(f"Pozisyon: {p_cand}")
                        has_pos = True
                        break

        has_address = False
        addr_m = re.search(r'(?:adres|adresi|ikamet|ikametgah|oturduğu\s*yer)\s*[:=]?\s*(.+)', raw_text, re.I)
        if addr_m:
            addr_val = addr_m.group(1).strip().title()
            prefill['hr-address'] = addr_val
            filled_fields.append(f"Adres: {addr_val}")
            has_address = True

        has_name_kw = any(w in clean_t.split() for w in ['ad', 'adı', 'isim', 'ismini'])
        has_surname_kw = any(w in clean_t.split() for w in ['soyad', 'soyadı', 'soyisim', 'soyismini'])
        has_fullname_kw = any(kw in clean_t for kw in ['ad soyad', 'isim soyisim', 'personel', 'çalışan', 'eleman'])

        if not is_conversational:
            # 1. Explicit Surname Only (e.g. "soyad çelik", "soyisim yılmaz")
            if has_surname_kw and not has_name_kw:
                clean_name = raw_text
                clean_name = re.sub(r'[\w.\-]+@[\w.\-]+\.\w+', '', clean_name)
                clean_name = re.sub(r'\b\d{1,4}[-./\s]\d{1,2}[-./\s]\d{2,4}\b', '', clean_name)
                clean_name = re.sub(r'\b\d{4,7}\b', '', clean_name)
                hr_strip = ['soyad', 'soyadı', 'soyisim', 'soyismini', 'giriş', 'tarihi', 'tarih', 'maaş', 'maaşı', 'ücret', 'ücreti', 'tl', '₺', 'lira', 'adres', 'adresi', 'departman', 'departmanı', 'bölüm', 'bölümü', 'pozisyon', 'pozisyonu', 'görev', 'görevi', 'unvan', 'unvanı', 'rol', 'rolü', 'tc', 't.c.', 'kimlik', 'telefon', 'tel', 'numara', 'cep', 'gsm']
                for kw in hr_strip:
                    clean_name = re.sub(r'\b' + re.escape(kw) + r'\b', '', clean_name, flags=re.I)
                surname_words = [strip_turkish_suffixes(w) for w in clean_name.split() if re.match(r'^[a-zA-ZğüşıöçĞÜŞİÖÇ\'’]+$', w) and len(w) >= 2 and w.lower() not in CONVERSATIONAL_WORDS]
                surname_val = " ".join(surname_words).title()
                if surname_val:
                    prefill['hr-lastname'] = surname_val
                    filled_fields.append(f"Soyad: {surname_val}")

            # 2. Explicit Name Only (e.g. "isim nisa", "ad ahmet")
            elif has_name_kw and not has_surname_kw:
                clean_name = raw_text
                clean_name = re.sub(r'[\w.\-]+@[\w.\-]+\.\w+', '', clean_name)
                clean_name = re.sub(r'\b\d{1,4}[-./\s]\d{1,2}[-./\s]\d{2,4}\b', '', clean_name)
                clean_name = re.sub(r'\b\d{4,7}\b', '', clean_name)
                hr_strip = ['ad', 'adı', 'isim', 'ismini', 'giriş', 'tarihi', 'tarih', 'maaş', 'maaşı', 'ücret', 'ücreti', 'tl', '₺', 'lira', 'adres', 'adresi', 'departman', 'departmanı', 'bölüm', 'bölümü', 'pozisyon', 'pozisyonu', 'görev', 'görevi', 'unvan', 'unvanı', 'rol', 'rolü', 'tc', 't.c.', 'kimlik', 'telefon', 'tel', 'numara', 'cep', 'gsm']
                for kw in hr_strip:
                    clean_name = re.sub(r'\b' + re.escape(kw) + r'\b', '', clean_name, flags=re.I)
                name_words = [strip_turkish_suffixes(w) for w in clean_name.split() if re.match(r'^[a-zA-ZğüşıöçĞÜŞİÖÇ\'’]+$', w) and len(w) >= 2 and w.lower() not in CONVERSATIONAL_WORDS]
                name_val = " ".join(name_words).title()
                if name_val:
                    prefill['hr-firstname'] = name_val
                    filled_fields.append(f"Ad: {name_val}")

            # 3. Both Name & Surname or Fullname / Unlabelled 2-word input in HR form
            elif has_fullname_kw or (has_name_kw and has_surname_kw) or (active_form == 'hr' and not prefill and not has_name_kw and not has_surname_kw):
                clean_name = raw_text
                if 'hr-email' in prefill: clean_name = clean_name.replace(prefill['hr-email'], '')
                clean_name = re.sub(r'[\w.\-]+@[\w.\-]+\.\w+', '', clean_name)
                clean_name = re.sub(r'\b(?:e-posta|eposta|email|mail|et)\b.*$', '', clean_name, flags=re.I)
                clean_name = re.sub(r'\b\d{1,4}[-./\s]\d{1,2}[-./\s]\d{2,4}\b', '', clean_name)
                clean_name = re.sub(r'\b\d{4,7}\b', '', clean_name)
                hr_strip_kws = ['ad soyad', 'isim soyisim', 'personel', 'çalışan', 'eleman', 'ad', 'adı', 'isim', 'ismini', 'soyad', 'soyadı', 'soyisim', 'soyismini', 'giriş', 'tarihi', 'tarih', 'maaş', 'maaşı', 'ücret', 'ücreti', 'tl', '₺', 'lira', 'adres', 'adresi', 'departman', 'departmanı', 'bölüm', 'bölümü', 'pozisyon', 'pozisyonu', 'görev', 'görevi', 'unvan', 'unvanı', 'rol', 'rolü', 'tc', 't.c.', 'kimlik', 'telefon', 'tel', 'numara', 'cep', 'gsm', 'sorumlu', 'sorumlusu']
                for d_item in VALID_DEPTS:
                    hr_strip_kws.append(d_item.lower())
                for p_item in VALID_POSITIONS:
                    hr_strip_kws.append(p_item.lower())
                for kw in hr_strip_kws:
                    clean_name = re.sub(r'\b' + re.escape(kw) + r'\b', '', clean_name, flags=re.I)
                clean_name = re.sub(r'\s+', ' ', clean_name).strip()
                name_words = [strip_turkish_suffixes(w) for w in clean_name.split() if re.match(r'^[a-zA-ZğüşıöçĞÜŞİÖÇ\'’]+$', w) and len(w) >= 2 and w.lower() not in CONVERSATIONAL_WORDS]
                if len(name_words) >= 2:
                    prefill['hr-firstname'] = " ".join(name_words[:-1]).title()
                    prefill['hr-lastname'] = name_words[-1].title()
                    filled_fields.append(f"Ad: {prefill['hr-firstname']}, Soyad: {prefill['hr-lastname']}")
                elif len(name_words) == 1 and (has_fullname_kw or has_name_kw):
                    prefill['hr-firstname'] = name_words[0].title()
                    filled_fields.append(f"Ad: {prefill['hr-firstname']}")

        if prefill:
            msg_str = "✍️ **Personel formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "✍️ **Personel formu alanları dolduruldu.**"
            return {
                "success": True,
                "command": raw_text,
                "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": msg_str
            }

  
    if active_form == 'sales':
        filled_fields = []

        po_m = re.search(r'\b(?:po|sipariş|sip|is emri|is-emri)[^\w]*([A-Z0-9\-]+)\b', raw_text, re.I)
        if po_m:
            prefill['sales-firma-sip-no'] = po_m.group(1).upper()
            filled_fields.append(f"Sipariş No: {po_m.group(1).upper()}")

        ie_m = re.search(r'\b(\d{5,6})\b', raw_text)
        if ie_m and not po_m:
            prefill['sales-is-emri-no'] = ie_m.group(1)
            filled_fields.append(f"İş Emri No: {ie_m.group(1)}")

        _, _, KNOWN_FIRMS, _, _ = get_db_master_lists_cached(conn_func)
        clean_firm_t = re.sub(r'\b(?:firma|firması|müşteri|müşterisi|şirket|cari)\b', '', clean_t).strip()
        matched_firm, firm_score = fuzzy_match_list(clean_firm_t if clean_firm_t else clean_t, [f.lower() for f in KNOWN_FIRMS], threshold=0.55)
        if matched_firm:
            proper = next((f for f in KNOWN_FIRMS if f.lower() == matched_firm), matched_firm.title())
            prefill['sales-firma'] = proper
            filled_fields.append(f"Firma: {proper}")

        clean_urun_t = re.sub(r'\b(?:ürün|ürünü|malzeme|materyal|ürün adı)\b', '', raw_text, re.I).strip()
        urun_m = re.search(r'\b([a-zA-ZğüşıöçĞÜŞİÖÇ0-9\s\-]{2,30})\b', clean_urun_t)
        if (urun_m and urun_m.group(1).lower() not in [f.lower() for f in KNOWN_FIRMS]
            and not prefill.get('sales-firma')):
            prefill['sales-urun'] = urun_m.group(1).strip().upper()
            filled_fields.append(f"Ürün: {urun_m.group(1).strip()}")

        date_val = extract_date(raw_text)

        date_stripped = re.sub(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}[/.]\d{1,2}[/.]\d{4}\b', '', raw_text)
        qty = extract_number(date_stripped)
        if qty and float(qty) < 100000 and 'sales-firma-sip-no' not in prefill and 'sales-is-emri-no' not in prefill:
            prefill['sales-quantity'] = qty
            filled_fields.append(f"Miktar: {qty}")

        if date_val:
            if 'termin' in clean_t or 'son' in clean_t or 'bitiş' in clean_t:
                prefill['sales-termin-tarihi'] = date_val
                filled_fields.append(f"Termin: {date_val}")
            else:
                prefill['sales-siparis-tarihi'] = date_val
                filled_fields.append(f"Sipariş Tarihi: {date_val}")

        lot_m = re.search(r'\blot\s*[:=]?\s*([A-Z0-9\-]+)\b', raw_text, re.I)
        if lot_m:
            prefill['sales-lot'] = lot_m.group(1).upper()
            filled_fields.append(f"Lot: {lot_m.group(1).upper()}")

        koli_olcu_m = re.search(r'\b(?:koli ölçüsü|koli olcusu|koli ölçü|koli olcu)\s*[:=]?\s*([A-Z0-9\-]+)\b', clean_t, re.I)
        if koli_olcu_m:
            prefill['sales-koli-olcusu'] = koli_olcu_m.group(1).upper()
            filled_fields.append(f"Koli Ölçüsü: {koli_olcu_m.group(1).upper()}")

        koli_adet_m = re.search(r'\b(?:koli adeti|koli adedi|koli sayısı|koli sayisi|koli adet)\s*[:=]?\s*(\d+)\b', clean_t, re.I)
        if koli_adet_m:
            prefill['sales-koli-adeti'] = koli_adet_m.group(1)
            filled_fields.append(f"Koli Adeti: {koli_adet_m.group(1)}")

        sevk_m = re.search(r'\b(?:sevk şekli|sevk sekli|sevk)\s*[:=]?\s*([a-zA-ZğüşıöçĞÜŞİÖÇ\s\-]+)\b', clean_t, re.I)
        if sevk_m:
            sevk_val = sevk_m.group(1).strip().title()
            if sevk_val.lower() not in ['git', 'aç', 'et', 'olsun', 'yeni', 'ekle']:
                prefill['sales-sevk-sekli'] = sevk_val
                filled_fields.append(f"Sevk Şekli: {sevk_val}")

        aciklama_m = re.search(r'\b(?:açıklama|aciklama|not|notu|açıklaması|aciklamasi)\s*[:=]?\s*([a-zA-ZğüşıöçĞÜŞİÖÇ0-9\s\-\.,\(\)]+)$', clean_t, re.I)
        if aciklama_m:
            acik_val = aciklama_m.group(1).strip()
            prefill['sales-aciklama'] = acik_val
            filled_fields.append(f"Açıklama: {acik_val}")

        if any(w in clean_t for w in ['başlamadı', 'başlanmamış', 'bekleniyor']):
            prefill['sales-status'] = 'Üretime Başlanmamış'
            filled_fields.append("Durum: Başlanmamış")
        elif any(w in clean_t for w in ['başladı', 'devam', 'üretimde']):
            prefill['sales-status'] = 'Üretime Başlamış'
            filled_fields.append("Durum: Üretimde")
        elif any(w in clean_t for w in ['tamamlandı', 'bitti', 'hazır']):
            prefill['sales-status'] = 'Üretimi Tamamlanmış'
            filled_fields.append("Durum: Tamamlandı")

        if prefill:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": "🛒 **Sipariş formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "🛒 Sipariş formu alanları güncellendi."
            }

   
    if active_form == 'purchasing':
        filled_fields = []

        _, _, _, SUPPLIERS, _ = get_db_master_lists(conn_func)
        clean_sup_t = re.sub(r'\b(?:tedarikçi|tedarikçisi|satıcı|firma|firması)\b', '', clean_t).strip()
        matched_sup, sup_score = fuzzy_match_list(clean_sup_t if clean_sup_t else clean_t, [s.lower() for s in SUPPLIERS], threshold=0.5)
        if matched_sup:
            proper = next((s for s in SUPPLIERS if s.lower() == matched_sup), matched_sup.title())
            prefill['purchasing-supplier'] = proper
            filled_fields.append(f"Tedarikçi: {proper}")

        clean_mat_t = re.sub(r'\b(?:malzeme|materyal|ürün|ürünü)\b', '', raw_text, re.I).strip()
        mat_m = re.search(r'\b([a-zA-ZğüşıöçĞÜŞİÖÇ0-9\s\-]{2,30})\b', clean_mat_t)
        if mat_m and not prefill.get('purchasing-supplier'):
            prefill['purchasing-material'] = mat_m.group(1).strip().title()
            filled_fields.append(f"Malzeme: {mat_m.group(1).strip()}")

        qty = extract_number(raw_text)
        if qty:
            prefill['purchasing-qty'] = qty
            filled_fields.append(f"Miktar: {qty}")

        amount_m = re.search(r'\b(\d{4,})\s*(?:tl|₺|lira)?\b', raw_text, re.I)
        if amount_m:
            prefill['purchasing-amount'] = amount_m.group(1)
            filled_fields.append(f"Tutar: {amount_m.group(1)}₺")

        if any(w in clean_t for w in ['acil', 'acilen', 'hemen']):
            prefill['purchasing-urgency'] = 'Acil'
            filled_fields.append("Aciliyet: Acil")
        elif any(w in clean_t for w in ['yüksek', 'önemli', 'öncelikli']):
            prefill['purchasing-urgency'] = 'Yüksek'
            filled_fields.append("Aciliyet: Yüksek")

        date_val = extract_date(raw_text)
        if date_val:
            prefill['purchasing-date'] = date_val
            filled_fields.append(f"Tarih: {date_val}")

        desc_m = re.search(r'\b(?:açıklama|aciklama|not|notu|açıklaması|aciklamasi)\s*[:=]?\s*([a-zA-ZğüşıöçĞÜŞİÖÇ0-9\s\-\.,\(\)]+)$', clean_t, re.I)
        if desc_m:
            desc_val = desc_m.group(1).strip()
            prefill['purchasing-desc'] = desc_val
            filled_fields.append(f"Açıklama: {desc_val}")

        if prefill:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": "🚚 **Satın alma formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "🚚 Satın alma formu güncellendi."
            }

   
    if active_form in ('maintenance', 'maintenance-machines', 'maintenance-logs'):
        filled_fields = []

        code_m = re.search(r'(?:kodu|kod|makine kodu|makine kodunu|etiket)\s*[:=]?\s*([A-Za-z0-9\-]+)', raw_text, re.I)
        if code_m:
            val = code_m.group(1).upper()
            prefill['m-code'] = val
            filled_fields.append(f"Kod: {val}")

        name_m = re.search(
    r'(?:makine adı|makine adını|cihaz adı)\s*[:=]?\s*([A-Za-z0-9ğüşıöçĞÜŞİÖÇ\s\-]+)',
    raw_text,
    re.I,
 )
        if name_m:
            val = name_m.group(1).strip().title()
            if 'türü' not in val.lower() and 'turu' not in val.lower():
                prefill['m-name'] = val
                filled_fields.append(f"Ad: {val}")

        type_m = re.search(r'(?:türü|turu|tipi|tip|makine türü|makine turunu|makine tipi)\s*[:=]?\s*([A-Za-z0-9ğüşıöçĞÜŞİÖÇ\s\-]+)', raw_text, re.I)
        if type_m:
            val = type_m.group(1).strip().title()
            prefill['m-type'] = val
            filled_fields.append(f"Türü: {val}")

        # Makine Firması (m-company)
        comp_m = re.search(r'(?:firması|firmasi|firmasını|model|modeli|marka|markası)\s*[:=]?\s*([A-Za-z0-9ğüşıöçĞÜŞİÖÇ\s\-]+)', raw_text, re.I)
        if comp_m:
            val = comp_m.group(1).strip().title()
            prefill['m-company'] = val
            filled_fields.append(f"Firma: {val}")

        # Kayıt Tarihi (m-date)
        date_val = extract_date(raw_text)
        if date_val:
            prefill['m-date'] = date_val
            filled_fields.append(f"Tarih: {date_val}")

        # Departman (m-dept)
        dept_m = re.search(r'(?:departman|departmanı|bölüm|bölümü)\s*[:=]?\s*([A-Za-z0-9ğüşıöçĞÜŞİÖÇ\s\-]+)', raw_text, re.I)
        if dept_m:
            val = dept_m.group(1).strip().title()
            prefill['m-dept'] = val
            filled_fields.append(f"Departman: {val}")

        if prefill:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": "⚙️ **Makine formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "⚙️ Makine formu güncellendi."
            }

    # DEPO / STOK FORMU
    if active_form in ('warehouse', 'product'):
        # Single keyword prompt checks to prevent single field names from filling product name
        if clean_t in ['açıklama', 'aciklama', 'not', 'notlar', 'depo açıklaması', 'depo aciklamasi']:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA_SOR",
                "message": "📝 **Lütfen eklemek istediğiniz açıklamayı belirtiniz.**\n*(Örn: 'açıklama Palet Rafı' veya 'açıklama koli 1' diyebilirsiniz)*"
            }
        if clean_t in ['miktar', 'miktarı', 'adet', 'tane', 'rulo', 'kg', 'kilogram', 'koli', 'toplam miktar']:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA_SOR",
                "message": "🔢 **Lütfen eklemek istediğiniz miktarı belirtiniz.**\n*(Örn: 'miktar 500' veya '500 adet' diyebilirsiniz)*"
            }
        if clean_t in ['karekod', 'stok kodu', 'etiket', 'kod', 'kodu']:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA_SOR",
                "message": "🔍 **Lütfen karekod numarasını veya stok kodunu belirtiniz.**\n*(Örn: 'karekod PT15' veya 'kod E2' diyebilirsiniz)*"
            }
        if clean_t in ['konum', 'konumu', 'adres', 'adresi', 'raf', 'kat']:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA_SOR",
                "message": "📍 **Lütfen raf ve kat konumunu belirtiniz.**\n*(Örn: 'raf 3 kat 2' veya 'konum A-10' diyebilirsiniz)*"
            }
        if clean_t in ['tarih', 'tarihi', 'üretim tarihi', 'uretim tarihi', 'skt']:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA_SOR",
                "message": "📅 **Lütfen üretim tarihini belirtiniz.**\n*(Örn: 'üretim tarihi 12.02.2025' veya 'tarih 120622' diyebilirsiniz)*"
            }

        filled_fields = []

        entry_m = re.search(r'(?:giriş no|giriş numarası|giriş kalkanı|giriş nolu|giriş)\s*[:=]?\s*([A-Za-z0-9\-]+)', raw_text, re.I)
        if entry_m:
            entry_val = entry_m.group(1).upper()
            prefill['warehouse-entry-no'] = entry_val
            prefill['giris_no'] = entry_val
            filled_fields.append(f"Giriş No: {entry_val}")

        has_code_kw = any(w in clean_t for w in ['karekod', 'stok kodu', 'etiket', 'kod', 'kodu'])
        is_mat_kw = any(w in clean_t for w in ['malzeme', 'ürün', 'materyal', 'ürünü', 'malzemesi', 'ürün adı', 'ürün ada'])
        code_val = None

        if has_code_kw or not is_mat_kw:
            if has_code_kw:
                code_match = re.search(r'(?:karekod|stok kodu|etiket|kod|kodu)\s*(?:numarası|numarali|no|id)?\s*[:=]?\s*([A-Za-z0-9\-]+)', raw_text, re.I)
                if code_match:
                    code_val = code_match.group(1).upper()
            else:
                clean_code_t = re.sub(r'(?:giriş no|giriş numarası|giriş kalkanı|giriş nolu|giriş)\s*[:=]?\s*[A-Za-z0-9\-]+', '', raw_text, flags=re.I)
                code_m = re.search(r'\b([A-Za-z]{1,5}[-]?[0-9]{1,5}|[A-Z]{2,10})\b', clean_code_t)
                if code_m and not code_m.group(1).isdigit():
                    code_val = code_m.group(1).upper()

        if code_val and 'warehouse-entry-no' not in prefill:
            prefill['warehouse-code'] = code_val
            prefill['etiket_kodu'] = code_val
            prefill['karekod'] = code_val
            filled_fields.append(f"Kod: {code_val}")

        if any(w in clean_t for w in ['raf', 'kat', 'konum', 'konumu', 'adres', 'adresi']):
            raf_kat_m = re.search(r'raf\s*[:#-]?\s*(\d+)\s*(?:kat\s*[:#-]?\s*(\d+))?', clean_t, re.I)
            if raf_kat_m:
                r_num = raf_kat_m.group(1)
                k_num = raf_kat_m.group(2)
                loc_str = f"Raf-{r_num}" + (f", Kat-{k_num}" if k_num else "")
                prefill['warehouse_address'] = loc_str
                prefill['warehouse-address'] = loc_str
                prefill['warehouse-location'] = loc_str
                prefill['location'] = loc_str
                prefill['konum'] = loc_str
                filled_fields.append(f"Konum: {loc_str}")
            else:
                loc_raw = re.sub(r'\b(?:konumu|konum|adresi|adres)\b', '', raw_text, flags=re.I).strip()
                if loc_raw:
                    prefill['warehouse_address'] = loc_raw.title()
                    prefill['warehouse-address'] = loc_raw.title()
                    prefill['warehouse-location'] = loc_raw.title()
                    prefill['location'] = loc_raw.title()
                    prefill['konum'] = loc_raw.title()
                    filled_fields.append(f"Konum: {loc_raw.title()}")

        is_qty_kw = any(w in clean_t for w in ['miktar', 'miktarı', 'adet', 'tane', 'rulo', 'rulolar', 'kg', 'kilogram', 'kilo', 'm2', 'm²', 'metrekare', 'koli', 'koliler'])
        is_pure_number = raw_text.strip().isdigit()

        if is_qty_kw or (is_pure_number and not code_val and 'warehouse-location' not in prefill):
            text_for_qty = raw_text
            if code_val:
                text_for_qty = text_for_qty.replace(code_val, '')
            text_for_qty = re.sub(r'\b(?:karekod|stok kodu|etiket|kod|kodu|numarası|no|raf\s*\d+|kat\s*\d+)\b', '', text_for_qty, flags=re.I)
            
            qty_m = re.search(r'\b([1-9]\d{0,5})\b', text_for_qty)
            if qty_m:
                prefill['warehouse-qty'] = qty_m.group(1)
                prefill['total_quantity'] = qty_m.group(1)
                prefill['remaining_quantity'] = qty_m.group(1)
                filled_fields.append(f"Miktar: {qty_m.group(1)}")

        prod_date_val = extract_date(raw_text)
        has_date_kw = any(w in clean_t for w in ['tarih', 'tarihi', 'üretim', 'uretim', 'giriş tarihi', 'giris tarihi', 'skt', 'son kullanma'])

        if not prod_date_val and has_date_kw:
            num_m = re.search(r'\b(\d{2})(\d{2})(\d{2,4})\b', raw_text)
            if num_m:
                d, m, y = int(num_m.group(1)), int(num_m.group(2)), num_m.group(3)
                if 1 <= d <= 31 and 1 <= m <= 12:
                    y_str = f"20{y}" if len(y) == 2 else y
                    prod_date_val = f"{y_str}-{m:02d}-{d:02d}"

        if prod_date_val:
            prefill['production_date'] = prod_date_val
            prefill['production-date'] = prod_date_val
            prefill['warehouse-date'] = prod_date_val
            prefill['uretim_tarihi'] = prod_date_val
            filled_fields.append(f"Üretim Tarihi: {prod_date_val}")

        # Heuristic product name lookup from DB catalog list (Runs first to prevent general regex override)
        _, _, _, _, PRODUCTS = get_db_master_lists_cached(conn_func)
        clean_text_lower = raw_text.lower()
        matched_prod = None
        for p in PRODUCTS:
            p_first_word = p.lower().split()[0] if p.split() else p.lower()
            if p_first_word in clean_text_lower and len(p_first_word) >= 4:
                matched_prod = p
                break
        if matched_prod:
            prefill['warehouse-material'] = matched_prod
            prefill['product_name'] = matched_prod
            filled_fields.append(f"Malzeme: {matched_prod}")

        is_mat_kw = any(w in clean_t for w in ['malzeme', 'ürün', 'materyal', 'ürünü', 'malzemesi', 'ürün adı', 'ürün ada'])
        has_other_intent = bool('warehouse-location' in prefill or 'warehouse-code' in prefill or 'warehouse-entry-no' in prefill or 'warehouse-qty' in prefill or 'production_date' in prefill or has_date_kw)

        clean_mat_t = re.sub(r'\b(?:karekod|stok kodu|etiket|kod|kodu|konum|konumu|adres|adresi|raf|kat|raf\s*\d+|kat\s*\d+|numarası|no|miktar|miktarı|adet|tarih|tarihi|üretim|uretim|skt)\b.*$', '', raw_text, flags=re.I)
        clean_mat_t = re.sub(r'\b(?:malzeme|ürün|materyal|ürünü|malzemesi|ürün adı|ürün ada|adı|adi)\b', '', clean_mat_t, flags=re.I).strip()

        words_in_text = [w.lower() for w in re.findall(r'[a-zA-ZğüşıöçĞÜŞİÖÇ]+', clean_mat_t)]
        conv_count = sum(1 for w in words_in_text if w in CONVERSATIONAL_WORDS)
        is_chat_sentence = (len(words_in_text) > 0 and conv_count / len(words_in_text) >= 0.3) or is_conversational

        if not is_chat_sentence and (is_mat_kw or not has_other_intent):
            mat_m = re.search(r'\b([a-zA-ZğüşıöçĞÜŞİÖÇ0-9\s\-]{2,30})\b', clean_mat_t)
            if mat_m and not prefill.get('warehouse-entry-no'):
                mat_val = mat_m.group(1).strip().title()
                if not any(kw in mat_val.lower() for kw in ['raf', 'kat', 'konum', 'karekod', 'stok kodu', 'numarası', 'depo', 'depolar', 'depolara', 'stok', 'blok', 'tarih', 'tarihi', 'üretim', 'uretim', 'skt']):
                    if 'product_name' not in prefill:
                        prefill['warehouse-material'] = mat_val
                        prefill['product_name'] = mat_val
                        filled_fields.append(f"Malzeme: {mat_val}")

        # Heuristic unit detection (m2, metrekare, kg, kilogram, rulo, adet, koli)
        unit_val = None
        if any(w in clean_t for w in ['m²', 'm2', 'metrekare']):
            unit_val = 'm²'
        elif any(w in clean_t for w in ['kg', 'kilogram', 'kilo']):
            unit_val = 'kg'
        elif any(w in clean_t for w in ['rulo', 'rulolar']):
            unit_val = 'rulo'
        elif any(w in clean_t for w in ['adet', 'tane', 'parça', 'parca']):
            unit_val = 'adet'
        elif any(w in clean_t for w in ['koli', 'koliler']):
            unit_val = 'Koli'

        if unit_val:
            prefill['warehouse-unit'] = unit_val
            prefill['selected_unit'] = unit_val
            filled_fields.append(f"Birim: {unit_val}")

        inv_m = re.search(r'(?:irsaliye|irsaliye no|belge no)\s*[:=]?\s*([A-Z0-9\-]+)', raw_text, re.I)
        if inv_m:
            prefill['warehouse-invoice'] = inv_m.group(1).upper()
            filled_fields.append(f"İrsaliye: {inv_m.group(1).upper()}")

        # Depo Açıklaması / Notlar Parsing ("depo açıklamasını koli 1 olarak düzenle", "açıklama koli 1")
        desc_m = re.search(r'(?:depo açıklaması|depo açıklamasını|açıklamayı|açıklama|açıklamasını|notlar|not)\s*[:=]?\s*(.+)', raw_text, re.I)
        if desc_m:
            desc_val = desc_m.group(1).strip()
            desc_val = re.sub(r'^(?:nı|ni|nu|nü|sı|si|su|sü)\s+', '', desc_val, flags=re.I).strip()
            desc_val = re.sub(r'\b(?:olarak|yap|düzenle|duzenle|güncelle|guncelle|yaz)\b', '', desc_val, flags=re.I).strip()
            if desc_val:
                prefill['block_description'] = desc_val
                prefill['block-description'] = desc_val
                prefill['description'] = desc_val
                prefill['aciklama'] = desc_val
                filled_fields.append(f"Açıklama: {desc_val}")

        # Raf Sayısı, Kat Sayısı ve Kapasite Parsing (Blok Düzenle Formu)
        shelf_m = re.search(r'(?:raf sayısı|raf sayisi)\s*[:=]?\s*(\d+)', clean_t)
        if shelf_m:
            prefill['shelf_count'] = shelf_m.group(1)
            filled_fields.append(f"Raf Sayısı: {shelf_m.group(1)}")

        floor_m = re.search(r'(?:kat sayısı|kat sayisi)\s*[:=]?\s*(\d+)', clean_t)
        if floor_m:
            prefill['floor_count'] = floor_m.group(1)
            filled_fields.append(f"Kat Sayısı: {floor_m.group(1)}")

        cap_m = re.search(r'(?:kapasite|toplam kapasite)\s*[:=]?\s*(\d+)', clean_t)
        if cap_m:
            prefill['total_capacity'] = cap_m.group(1)
            filled_fields.append(f"Kapasite: {cap_m.group(1)}")

        if prefill:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": "📦 **Stok formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "📦 Stok formu güncellendi."
            }

    # ÜRETİM / İŞ EMRİ FORMU
    if active_form == 'production':
        filled_fields = []

        _, _, _, _, PRODUCTS = get_db_master_lists_cached(conn_func)
        clean_prod_t = re.sub(r'\b(?:ürün|ürünü|malzeme|materyal|iş emri)\b', '', clean_t).strip()
        matched_prod, prod_score = fuzzy_match_list(clean_prod_t if clean_prod_t else clean_t, [p.lower() for p in PRODUCTS], threshold=0.5)
        if matched_prod:
            proper = next((p for p in PRODUCTS if p.lower() == matched_prod), matched_prod.title())
            prefill['production-product'] = proper
            filled_fields.append(f"Ürün: {proper}")

        hat_m = re.search(r'hat\s*[-]?\s*(\d)', clean_t, re.I)
        if hat_m:
            hat_no = hat_m.group(1)
            HAT_MAP = {'1': 'Hat-1 (Thinsulate)', '2': 'Hat-2 (Bant/Tape)', '3': 'Hat-3 (Köpük)'}
            if hat_no in HAT_MAP:
                prefill['production-line'] = HAT_MAP[hat_no]
                filled_fields.append(f"Hat: {HAT_MAP[hat_no]}")

        prod_date_val = extract_date(raw_text)

        is_qty_kw = any(w in clean_t for w in ['hedef', 'miktar', 'miktarı', 'adet', 'm2', 'm²', 'tane', 'rulo', 'kg', 'üretim miktarı'])
        is_pure_number = raw_text.strip().isdigit()

        if is_qty_kw or (is_pure_number and not prod_date_val):
            text_for_qty = raw_text
            if prod_date_val:
                text_for_qty = re.sub(r'\b\d{4}-\d{2}-\d{2}\b|\b\d{1,4}[-./\s]\d{1,2}[-./\s]\d{2,4}\b|\b\d{3,4}\s+\d{4}\b', '', text_for_qty)
            text_for_qty = re.sub(r'\bhat\s*[-]?\s*\d', '', text_for_qty, flags=re.I)
            qty_m = re.search(r'\b([1-9]\d{0,5})\b', text_for_qty)
            if qty_m:
                prefill['production-qty'] = qty_m.group(1)
                filled_fields.append(f"Hedef Miktar: {qty_m.group(1)} m²")

        date_val = prod_date_val
        if date_val:
            if any(w in clean_t for w in ['bitiş', 'son', 'bitir', 'tamamlanma', 'bitti']):
                prefill['production-end'] = date_val
                filled_fields.append(f"Bitiş: {date_val}")
            else:
                prefill['production-start'] = date_val
                filled_fields.append(f"Başlangıç: {date_val}")

        if any(w in clean_t for w in ['acil', 'acilen', 'hemen']):
            prefill['production-priority'] = 'Acil'
            filled_fields.append("Öncelik: Acil")
        elif any(w in clean_t for w in ['yüksek', 'önemli', 'öncelikli']):
            prefill['production-priority'] = 'Yüksek'
            filled_fields.append("Öncelik: Yüksek")

        if prefill:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": "⚙️ **İş emri formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "⚙️ İş emri formu güncellendi."
            }

        if any(w in clean_t for w in ['bitiş tarihi', 'bitiş', 'başlangıç tarihi', 'başlangıç']) and not date_val:
            label = "Bitiş Tarihi" if 'bitiş' in clean_t or 'son' in clean_t else "Başlangıç Tarihi"
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": {},
                "message": f"⚙️ **İş Emri Formu:** Lütfen {label} için bir tarih giriniz (Örn: 1606 2026 veya 16.06.2026)."
            }

    # FİNANS / FATURA FORMU
    if active_form == 'finance':
        filled_fields = []

        if any(w in clean_t for w in ['satış', 'giden', 'müşteri']):
            prefill['finance-type'] = 'Satış Faturası'
            filled_fields.append("Tür: Satış Faturası")
        elif any(w in clean_t for w in ['alış', 'alınan', 'gelen', 'tedarikçi']):
            prefill['finance-type'] = 'Alış Faturası'
            filled_fields.append("Tür: Alış Faturası")
        elif any(w in clean_t for w in ['iade', 'geri']):
            prefill['finance-type'] = 'İade Faturası'
            filled_fields.append("Tür: İade Faturası")

        ACCOUNTS = ['Ford Otosan A.Ş.', '3M Türkiye', 'TOGG', 'BASF Kimya']
        clean_acc_t = re.sub(r'\b(?:cari|cari hesap|firma|firması|hesap|müşteri|tedarikçi)\b', '', clean_t).strip()
        matched_acc = None
        for acc in ACCOUNTS:
            acc_words = set(re.findall(r'\w+', acc.lower()))
            target_words = set(re.findall(r'\w+', (clean_acc_t if clean_acc_t else clean_t).lower()))
            if target_words & acc_words:
                matched_acc = acc
                break
        if not matched_acc:
            m_acc, acc_score = fuzzy_match_list(clean_acc_t if clean_acc_t else clean_t, [a.lower() for a in ACCOUNTS], threshold=0.4)
            if m_acc:
                matched_acc = next((a for a in ACCOUNTS if a.lower() == m_acc), m_acc.title())
        if matched_acc:
            prefill['finance-account'] = matched_acc
            filled_fields.append(f"Cari: {matched_acc}")

        amount_m = re.search(r'\b(\d{3,}(?:[.,]\d{2})?)\s*(?:tl|₺|lira)?\b', raw_text, re.I)
        if amount_m:
            prefill['finance-amount'] = amount_m.group(1).replace(',', '.')
            filled_fields.append(f"Tutar: {amount_m.group(1)}₺")

        kdv_m = re.search(r'(?:kdv|vergi)\s*%?\s*(\d+)', clean_t, re.I)
        if kdv_m:
            kdv_val = f"%{kdv_m.group(1)}"
            prefill['finance-tax'] = kdv_val
            filled_fields.append(f"KDV: {kdv_val}")

        date_val = extract_date(raw_text)
        if date_val:
            if 'vade' in clean_t or 'son' in clean_t:
                prefill['finance-due'] = date_val
                filled_fields.append(f"Vade: {date_val}")
            else:
                prefill['finance-date'] = date_val
                filled_fields.append(f"Tarih: {date_val}")

        if prefill:
            return {
                "success": True, "command": raw_text, "intent": "FORM_DOLDURMA",
                "prefill_data": prefill,
                "message": "💰 **Fatura formu dolduruldu:** " + " | ".join(filled_fields) if filled_fields else "💰 Fatura formu güncellendi."
            }

    # ================================================================
    # 8. YEDEK KATMAN (YEREL OLLAMA QWEN FALLBACK)
    # Kendi kurallarınız çözemediyse yerel Ollama Qwen devreye girer.
    # ================================================================
    llm_result = call_ollama_qwen_assistant(raw_text, active_form=active_form)
    if llm_result:
        llm_result["command"] = raw_text
        if "navigate_section" not in llm_result:
            llm_result["navigate_section"] = None
        if "navigate_iframe_url" not in llm_result:
            llm_result["navigate_iframe_url"] = None
        return llm_result

    # 9. LLM DE CEVAP VEREMEDİYSE VEYA API KEY YOKSA
    return {
        "success": True,
        "command": raw_text,
        "intent": "ANLASILMADI",
        "navigate_section": None,
        "message": f"💡 **'{raw_text}'** komutu anlaşılamadı. Lütfen yapmak istediğiniz işlemi veya form alanlarını belirtiniz."
    }