import os
import json
import sqlite3
import tempfile
from datetime import datetime
from typing import Optional, Dict, Any, List

# Supabase configuration from environment variables
SUPABASE_URL = os.environ.get('SUPABASE_URL', '').strip()
SUPABASE_KEY = (os.environ.get('SUPABASE_KEY') or os.environ.get('SUPABASE_ANON_KEY') or os.environ.get('SUPABASE_SERVICE_ROLE_KEY') or '').strip()

# Local SQLite fallback path (Use temp directory on serverless / read-only filesystem such as Vercel)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if os.environ.get('VERCEL') or not os.access(BASE_DIR, os.W_OK):
    SQLITE_DB_PATH = os.path.join(tempfile.gettempdir(), 'nalar_govtech.db')
else:
    SQLITE_DB_PATH = os.path.join(BASE_DIR, 'nalar_govtech.db')

# Official Pre-Configured Government Roles
OFFICIAL_USERS_SEED = [
    {
        'username': 'kadis',
        'password_hash': 'kadis123',
        'nama_lengkap': 'Dr. Ir. H. Ahmad Fauzi, M.Si',
        'nip': '19720815 199803 1 002',
        'jabatan': 'Kepala Dinas Sosial',
        'role': 'kadis',
        'instansi': 'Dinas Sosial Provinsi / Kementerian Sosial RI',
        'avatar_color': '#D97706',
        'badge_color': 'amber',
        'kewenangan': 'Pengesahan & Otorisasi Akhir SK Bansos, Persetujuan Sengketa DTSEN, Pengawasan Kuota APBN'
    },
    {
        'username': 'supervisor',
        'password_hash': 'super123',
        'nama_lengkap': 'Dra. Hj. Nurul Hidayati, M.M',
        'nip': '19810412 200604 2 005',
        'jabatan': 'Kasi Penanganan Fakir Miskin & Jamsos',
        'role': 'supervisor',
        'instansi': 'Bidang Perlindungan & Jaminan Sosial',
        'avatar_color': '#059669',
        'badge_color': 'emerald',
        'kewenangan': 'Supervisi Validasi CSV Massal, Verifikasi Exclusion Error, Rekomendasi Berita Acara'
    },
    {
        'username': 'verifikator',
        'password_hash': 'petugas123',
        'nama_lengkap': 'Drs. Hendro Wibowo, M.Si',
        'nip': '19850412 201001 1 003',
        'jabatan': 'Petugas Verifikator Lapangan DTKS',
        'role': 'verifikator',
        'instansi': 'Seksi Data & Informasi Kesejahteraan Sosial',
        'avatar_color': '#2563EB',
        'badge_color': 'blue',
        'kewenangan': 'Input Hasil Survei Lapangan Faktual, Pemeriksaan NIK Mandiri, Penerbitan Draf SK'
    },
    {
        'username': 'desa',
        'password_hash': 'desa123',
        'nama_lengkap': 'Surya Pratama, S.AP',
        'nip': '19881120 201201 1 005',
        'jabatan': 'Perangkat Desa / Kasi Kesejahteraan',
        'role': 'desa',
        'instansi': 'Pemerintah Desa / Kelurahan Setempat',
        'avatar_color': '#0D9488',
        'badge_color': 'teal',
        'kewenangan': 'Pemeriksaan Awal Pemohon Warga Desa, Fasilitasi Musyawarah Desa (Musdes), Verifikasi Administrasi RT/RW'
    },
    {
        'username': 'auditor',
        'password_hash': 'audit123',
        'nama_lengkap': 'Bambang Sutrisno, Ak., CA',
        'nip': '19790610 200312 1 004',
        'jabatan': 'Auditor Pengawasan Bansos (Inspektorat)',
        'role': 'auditor',
        'instansi': 'Inspektorat Jenderal Bidang Akuntabilitas',
        'avatar_color': '#7C3AED',
        'badge_color': 'purple',
        'kewenangan': 'Audit Trail Rekam Jejak Sistem, Pemantauan Integritas Algoritma, Pemeriksaan Fraud Bansos'
    },
    {
        'username': 'admin',
        'password_hash': 'admin123',
        'nama_lengkap': 'Faqih Kurniawan, S.Kom',
        'nip': '19920311 201802 1 001',
        'jabatan': 'Administrator Pusat Data GovTech',
        'role': 'admin',
        'instansi': 'Pusdatin Kesejahteraan Sosial',
        'avatar_color': '#0F172A',
        'badge_color': 'stone',
        'kewenangan': 'Manajemen Akun Pengguna, Konfigurasi Koneksi Supabase, Pemeliharaan Model AI'
    }
]

class DatabaseService:
    def __init__(self):
        self.supabase_client = None
        self.mode = "sqlite"
        self._init_client()
        self._init_sqlite()

    def _init_client(self):
        if SUPABASE_URL and SUPABASE_KEY:
            try:
                from supabase import create_client, Client
                self.supabase_client: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
                self.mode = "supabase"
            except Exception as e:
                print(f"[DatabaseService] Gagal inisialisasi Supabase ({e}). Beralih ke fallback SQLite.")
                self.supabase_client = None
                self.mode = "sqlite"
        else:
            self.mode = "sqlite"

    def _get_sqlite_conn(self):
        try:
            conn = sqlite3.connect(SQLITE_DB_PATH)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception:
            conn = sqlite3.connect(':memory:')
            conn.row_factory = sqlite3.Row
            return conn

    def _init_sqlite(self):
        try:
            conn = self._get_sqlite_conn()
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    nama_lengkap TEXT NOT NULL,
                    nip TEXT NOT NULL,
                    jabatan TEXT NOT NULL,
                    role TEXT NOT NULL,
                    instansi TEXT NOT NULL,
                    avatar_color TEXT DEFAULT '#D97706',
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    operator_username TEXT NOT NULL,
                    operator_name TEXT NOT NULL,
                    operator_role TEXT NOT NULL,
                    jabatan TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    nik_target TEXT,
                    nama_target TEXT,
                    hasil_status TEXT,
                    detail_json TEXT,
                    ip_address TEXT
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS verification_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    nik TEXT NOT NULL,
                    nama TEXT NOT NULL,
                    pekerjaan TEXT NOT NULL,
                    pendapatan REAL NOT NULL,
                    tanggungan INTEGER NOT NULL,
                    kondisi_rumah TEXT NOT NULL,
                    daya_listrik INTEGER NOT NULL,
                    status_kelayakan TEXT NOT NULL,
                    skor_kemiskinan REAL NOT NULL,
                    jalur_verifikasi TEXT,
                    catatan_sanggahan TEXT,
                    operator_nip TEXT,
                    operator_name TEXT
                )
            ''')

            # Migrasi ringan: kolom tambahan agar penjelasan bisa dibuka ulang (redesign 2026-12)
            existing_cols = {row[1] for row in cursor.execute("PRAGMA table_info(verification_records)").fetchall()}
            for col_name, col_type in (('desil_dtsen', 'TEXT'), ('catatan_petugas', 'TEXT')):
                if col_name not in existing_cols:
                    cursor.execute(f"ALTER TABLE verification_records ADD COLUMN {col_name} {col_type}")

            # Seed official users if not present
            for u in OFFICIAL_USERS_SEED:
                cursor.execute('''
                    INSERT OR IGNORE INTO users (username, password_hash, nama_lengkap, nip, jabatan, role, instansi, avatar_color)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (u['username'], u['password_hash'], u['nama_lengkap'], u['nip'], u['jabatan'], u['role'], u['instansi'], u['avatar_color']))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[DatabaseService] SQLite init warning: {e}")

    def get_status(self) -> Dict[str, Any]:
        return {
            'mode': self.mode,
            'is_supabase': self.mode == 'supabase',
            'label': 'Supabase Cloud (PostgreSQL)' if self.mode == 'supabase' else 'SQLite Local (Siap Migrasi Supabase)',
            'url': SUPABASE_URL if self.mode == 'supabase' else 'nalar_govtech.db'
        }

    def get_official_roles(self) -> List[Dict[str, Any]]:
        return OFFICIAL_USERS_SEED

    def authenticate(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        username = (username or '').strip().lower()
        password = (password or '').strip()

        # 1. Try Supabase if connected
        if self.mode == 'supabase' and self.supabase_client:
            try:
                res = self.supabase_client.table('users').select('*').eq('username', username).execute()
                if res.data and len(res.data) > 0:
                    user = res.data[0]
                    if user.get('password_hash') == password:
                        return user
            except Exception as e:
                print(f"[DatabaseService] Supabase auth error: {e}")

        # 2. Local fallback
        try:
            conn = self._get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE LOWER(username) = ?', (username,))
            row = cursor.fetchone()
            conn.close()

            if row and row['password_hash'] == password:
                return dict(row)
        except Exception as e:
            print(f"[DatabaseService] SQLite auth error: {e}")

        # 3. In-memory static fallback for official seed users
        for u in OFFICIAL_USERS_SEED:
            if u['username'].lower() == username and u['password_hash'] == password:
                return u

        return None

    def log_audit(self, operator_username: str, operator_name: str, operator_role: str, jabatan: str,
                  action_type: str, nik_target: str = '', nama_target: str = '',
                  hasil_status: str = '', detail_json: Optional[Dict[str, Any]] = None,
                  ip_address: str = '') -> bool:
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        detail_str = json.dumps(detail_json or {}, ensure_ascii=False)

        # 1. Write to Supabase if available
        if self.mode == 'supabase' and self.supabase_client:
            try:
                self.supabase_client.table('audit_logs').insert({
                    'operator_username': operator_username,
                    'operator_name': operator_name,
                    'operator_role': operator_role,
                    'jabatan': jabatan,
                    'action_type': action_type,
                    'nik_target': nik_target,
                    'nama_target': nama_target,
                    'hasil_status': hasil_status,
                    'detail_json': detail_json or {},
                    'ip_address': ip_address
                }).execute()
            except Exception as e:
                print(f"[DatabaseService] Supabase log audit error: {e}")

        # 2. Always persist to SQLite for local reliability
        try:
            conn = self._get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO audit_logs (created_at, operator_username, operator_name, operator_role, jabatan,
                                        action_type, nik_target, nama_target, hasil_status, detail_json, ip_address)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (now_iso, operator_username, operator_name, operator_role, jabatan,
                  action_type, nik_target, nama_target, hasil_status, detail_str, ip_address))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"[DatabaseService] SQLite audit log error: {e}")
            return False

    def get_audit_logs(self, limit: int = 50, action_type: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
        # 1. Try Supabase if connected
        if self.mode == 'supabase' and self.supabase_client:
            try:
                query = self.supabase_client.table('audit_logs').select('*').order('created_at', desc=True).limit(limit)
                if action_type:
                    query = query.eq('action_type', action_type)
                res = query.execute()
                if res.data:
                    return res.data
            except Exception as e:
                print(f"[DatabaseService] Supabase get audit logs error: {e}")

        # 2. Fallback to SQLite
        try:
            conn = self._get_sqlite_conn()
            cursor = conn.cursor()
            
            sql = "SELECT * FROM audit_logs"
            params = []
            conditions = []

            if action_type and action_type.strip() and action_type != 'SEMUA':
                conditions.append("action_type = ?")
                params.append(action_type.strip())

            if search and search.strip():
                s = f"%{search.strip()}%"
                conditions.append("(nik_target LIKE ? OR nama_target LIKE ? OR operator_name LIKE ? OR hasil_status LIKE ?)")
                params.extend([s, s, s, s])

            if conditions:
                sql += " WHERE " + " AND ".join(conditions)

            sql += " ORDER BY id DESC LIMIT ?"
            params.append(limit)

            cursor.execute(sql, tuple(params))
            rows = cursor.fetchall()
            conn.close()

            results = []
            for r in rows:
                d = dict(r)
                if isinstance(d.get('detail_json'), str):
                    try:
                        d['detail_parsed'] = json.loads(d['detail_json'])
                    except Exception:
                        d['detail_parsed'] = {}
                results.append(d)
            return results
        except Exception as e:
            print(f"[DatabaseService] Fallback get_audit_logs error: {e}")
            return []
        return results

    def save_verification_record(self, record_data: Dict[str, Any]) -> bool:
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        if self.mode == 'supabase' and self.supabase_client:
            try:
                self.supabase_client.table('verification_records').insert(record_data).execute()
            except Exception as e:
                print(f"[DatabaseService] Supabase save verification error: {e}")

        try:
            conn = self._get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO verification_records (created_at, nik, nama, pekerjaan, pendapatan, tanggungan,
                                                   kondisi_rumah, daya_listrik, status_kelayakan, skor_kemiskinan,
                                                   jalur_verifikasi, catatan_sanggahan, operator_nip, operator_name,
                                                   desil_dtsen, catatan_petugas)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                now_iso,
                record_data.get('nik', '3673000000000000'),
                record_data.get('nama', 'Warga Pemohon'),
                record_data.get('pekerjaan', 'Buruh Harian'),
                float(record_data.get('pendapatan', 0)),
                int(record_data.get('tanggungan', 1)),
                record_data.get('kondisi_rumah', 'Semi Permanen'),
                int(record_data.get('daya_listrik', 900)),
                record_data.get('status_kelayakan', 'TIDAK LAYAK'),
                float(record_data.get('skor_kemiskinan', 0.0)),
                record_data.get('jalur_verifikasi', 'Normal'),
                record_data.get('catatan_sanggahan', ''),
                record_data.get('operator_nip', ''),
                record_data.get('operator_name', ''),
                record_data.get('desil_dtsen', ''),
                record_data.get('catatan_petugas', '')
            ))
            new_id = cursor.lastrowid
            conn.commit()
            conn.close()
            return new_id
        except Exception as e:
            print(f"[DatabaseService] SQLite save verification error: {e}")
            return None

    def get_verification_record(self, record_id: int) -> Optional[Dict[str, Any]]:
        """Ambil satu hasil pemeriksaan (dari SQLite lokal) untuk halaman hasil."""
        try:
            conn = self._get_sqlite_conn()
            row = conn.execute("SELECT * FROM verification_records WHERE id = ?", (int(record_id),)).fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            print(f"[DatabaseService] get verification record error: {e}")
            return None

    def search_verification_records(self, query: str = '', status: str = '', limit: int = 100) -> List[Dict[str, Any]]:
        """Cari hasil pemeriksaan berdasarkan NIK atau nama, terbaru di atas."""
        try:
            conn = self._get_sqlite_conn()
            sql = "SELECT * FROM verification_records WHERE 1=1"
            params: List[Any] = []
            q = (query or '').strip()
            if q:
                sql += " AND (nik LIKE ? OR LOWER(nama) LIKE ?)"
                params += [f"%{q}%", f"%{q.lower()}%"]
            if status in ('LAYAK', 'TIDAK LAYAK'):
                sql += " AND status_kelayakan = ?"
                params.append(status)
            sql += " ORDER BY id DESC LIMIT ?"
            params.append(int(limit))
            rows = conn.execute(sql, params).fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[DatabaseService] search verification records error: {e}")
            return []

# Singleton instance
db_engine = DatabaseService()
