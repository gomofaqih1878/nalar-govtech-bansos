-- ==============================================================================
-- NALAR - GovTech AI: Supabase Database Schema
-- Standar Integritas & Akuntabilitas Bantuan Sosial Nasional
-- Sesuai UU No. 13 Tahun 2011 & Kepmensos No. 262/HUK/2022
-- ==============================================================================

-- 1. TABEL PENGGUNA SISTEM (PEMBAGIAN AKUN PER JABATAN RESMI)
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    nama_lengkap VARCHAR(150) NOT NULL,
    nip VARCHAR(30) NOT NULL,
    jabatan VARCHAR(100) NOT NULL,
    role VARCHAR(30) NOT NULL, -- kadis, supervisor, verifikator, auditor, admin
    instansi VARCHAR(150) NOT NULL,
    avatar_color VARCHAR(20) DEFAULT '#D97706',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. TABEL REKAM JEJAK AUDIT (AUDIT LOG TRAIL PERSISTEN)
CREATE TABLE IF NOT EXISTS audit_logs (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    operator_username VARCHAR(50) NOT NULL,
    operator_name VARCHAR(150) NOT NULL,
    operator_role VARCHAR(30) NOT NULL,
    jabatan VARCHAR(100) NOT NULL,
    action_type VARCHAR(50) NOT NULL, -- LOGIN, PREDIKSI_INDIVIDU, BATCH_CSV, SIMULASI_APBN, UNDUH_SK_PDF, SANGGAHAN
    nik_target VARCHAR(30),
    nama_target VARCHAR(150),
    hasil_status VARCHAR(100),
    detail_json JSONB,
    ip_address VARCHAR(50)
);

-- 3. TABEL ARSIP KEPUTUSAN VERIFIKASI BANSOS
CREATE TABLE IF NOT EXISTS verification_records (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    nik VARCHAR(30) NOT NULL,
    nama VARCHAR(150) NOT NULL,
    pekerjaan VARCHAR(100) NOT NULL,
    pendapatan NUMERIC(15, 2) NOT NULL,
    tanggungan INT NOT NULL,
    kondisi_rumah VARCHAR(50) NOT NULL,
    daya_listrik INT NOT NULL,
    status_kelayakan VARCHAR(50) NOT NULL,
    skor_kemiskinan NUMERIC(5, 3) NOT NULL,
    jalur_verifikasi VARCHAR(100),
    catatan_sanggahan TEXT,
    operator_nip VARCHAR(30),
    operator_name VARCHAR(150),
    desil_dtsen VARCHAR(100),
    catatan_petugas TEXT
);

-- Migrasi untuk tabel yang sudah ada (redesign 2026-12): kolom tambahan agar penjelasan bisa dibuka ulang
ALTER TABLE verification_records ADD COLUMN IF NOT EXISTS desil_dtsen VARCHAR(100);
ALTER TABLE verification_records ADD COLUMN IF NOT EXISTS catatan_petugas TEXT;

-- INDEX UNTUK OPTIMASI QUERY
CREATE INDEX IF NOT EXISTS idx_audit_logs_created_at ON audit_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action_type);
CREATE INDEX IF NOT EXISTS idx_audit_logs_nik ON audit_logs(nik_target);
CREATE INDEX IF NOT EXISTS idx_verification_nik ON verification_records(nik);

-- DATA AWAL AKUN RESMI PEMERINTAH (SEED USERS)
INSERT INTO users (username, password_hash, nama_lengkap, nip, jabatan, role, instansi, avatar_color)
VALUES 
    ('kadis', 'kadis123', 'Dr. Ir. H. Ahmad Fauzi, M.Si', '19720815 199803 1 002', 'Kepala Dinas Sosial', 'kadis', 'Dinas Sosial Provinsi / Kementerian Sosial RI', '#D97706'),
    ('supervisor', 'super123', 'Dra. Hj. Nurul Hidayati, M.M', '19810412 200604 2 005', 'Kasi Penanganan Fakir Miskin & Jamsos', 'supervisor', 'Bidang Perlindungan & Jaminan Sosial', '#059669'),
    ('verifikator', 'petugas123', 'Drs. Hendro Wibowo, M.Si', '19850412 201001 1 003', 'Petugas Verifikator Lapangan DTKS', 'verifikator', 'Seksi Data & Informasi Kesejahteraan Sosial', '#2563EB'),
    ('desa', 'desa123', 'Surya Pratama, S.AP', '19881120 201201 1 005', 'Perangkat Desa / Kasi Kesejahteraan', 'desa', 'Pemerintah Desa / Kelurahan Setempat', '#0D9488'),
    ('auditor', 'audit123', 'Bambang Sutrisno, Ak., CA', '19790610 200312 1 004', 'Auditor Pengawasan Bansos (Inspektorat)', 'auditor', 'Inspektorat Jenderal Bidang Akuntabilitas', '#7C3AED'),
    ('admin', 'admin123', 'Faqih Kurniawan, S.Kom', '19920311 201802 1 001', 'Administrator Pusat Data GovTech', 'admin', 'Pusdatin Kesejahteraan Sosial', '#0F172A')
ON CONFLICT (username) DO NOTHING;
