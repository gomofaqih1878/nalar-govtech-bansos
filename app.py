import os
import io
import csv
import json
import uuid
import zlib
import base64
import tempfile
from datetime import datetime
from flask import (
    Flask, render_template, request, jsonify, 
    send_file, session, redirect, url_for, flash
)
import pandas as pd
from model_service import engine
from db_service import db_engine
from pdf_service import buat_lembar_pdf
from explain_service import build_explanation, rupiah, tanggal_id, nomor_registrasi, rekap_alasan, GK_BPS_TERBARU, GK_BPS_PERIODE, GK_MODEL, BATAS_PER_KAPITA, BATAS_LISTRIK_VA

app = Flask(
    __name__,
    template_folder='templates',
    static_folder='public/static',
    static_url_path='/static'
)
app.secret_key = os.environ.get('SECRET_KEY', 'nalar-govtech-ai-super-secret-key-2026')

# Tautan hasil membawa salinan data yang ditandatangani (kunci ``k``). Di Vercel, SQLite ada di /tmp
# dan tidak dibagi antar server, jadi tanpa ini "Jelaskan ke warga" bisa membuka server lain dan gagal.
from itsdangerous import URLSafeSerializer, BadSignature
_hasil_signer = URLSafeSerializer(app.secret_key, salt='nalar-hasil-v1')
_KOLOM_TOKEN = ('id', 'created_at', 'nik', 'nama', 'pekerjaan', 'pendapatan', 'tanggungan', 'kondisi_rumah',
                'daya_listrik', 'status_kelayakan', 'skor_kemiskinan', 'jalur_verifikasi', 'catatan_sanggahan',
                'operator_nip', 'operator_name', 'desil_dtsen', 'catatan_petugas')


def token_hasil(rec):
    return _hasil_signer.dumps([rec.get(k) for k in _KOLOM_TOKEN])


def _rec_dari_token(token, record_id):
    if not token:
        return None
    try:
        nilai = _hasil_signer.loads(token)
    except BadSignature:
        return None
    if not isinstance(nilai, list) or len(nilai) != len(_KOLOM_TOKEN):
        return None
    rec = dict(zip(_KOLOM_TOKEN, nilai))
    return rec if rec.get('id') == record_id else None


app.jinja_env.globals['token_hasil'] = token_hasil


# --- BATCH STORAGE HELPERS (Stateless compressed cookie for small CSV + /tmp fallback for large CSV) ---
def _get_batch_filepath(batch_id):
    if not batch_id or not str(batch_id).isalnum():
        return None
    return os.path.join(tempfile.gettempdir(), f"nalar_batch_{batch_id}.csv")


def _cleanup_batch_file(batch_id):
    if batch_id:
        old_path = _get_batch_filepath(batch_id)
        if old_path and os.path.exists(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass


def _save_session_batch(csv_str):
    _cleanup_batch_file(session.pop('batch_id', None))
    compressed = base64.urlsafe_b64encode(
        zlib.compress(csv_str.encode('utf-8'), level=9)
    ).decode('ascii')

    if len(compressed) <= 2800:
        session['batch_csv_z'] = compressed
        return

    session.pop('batch_csv_z', None)
    batch_id = uuid.uuid4().hex
    filepath = _get_batch_filepath(batch_id)
    with open(filepath, 'w', encoding='utf-8', newline='') as f:
        f.write(csv_str)
    session['batch_id'] = batch_id


def _load_session_batch_csv():
    compressed = session.get('batch_csv_z')
    if compressed:
        try:
            return zlib.decompress(base64.urlsafe_b64decode(compressed.encode('ascii'))).decode('utf-8')
        except Exception:
            pass
    batch_id = session.get('batch_id')
    filepath = _get_batch_filepath(batch_id)
    if filepath and os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8', newline='') as f:
            return f.read()
    return None


def _clear_session_batch():
    session.pop('batch_csv_z', None)
    _cleanup_batch_file(session.pop('batch_id', None))
    session.pop('has_custom_batch', None)
    session.pop('custom_batch_name', None)
    session.pop('custom_batch_count', None)

def _safe_next(target):
    """Hanya izinkan pengalihan ke halaman di dalam NALAR sendiri."""
    if target and target.startswith('/') and not target.startswith('//'):
        return target
    return url_for('cari')

# Session helper
def is_logged_in():
    return session.get('logged_in', False)

@app.context_processor
def inject_global_data():
    return {
        'is_logged_in': is_logged_in(),
        'operator_name': session.get('operator_name', 'Masyarakat Umum (Akses Publik)'),
        'operator_nip': session.get('operator_nip', 'N/A'),
        'operator_role': session.get('operator_role', 'publik'),
        'operator_jabatan': session.get('operator_jabatan', 'Akses Publik / Warga'),
        'operator_instansi': session.get('operator_instansi', 'Kementerian Sosial RI'),
        'operator_avatar_color': session.get('operator_avatar_color', '#D97706'),
        'db_status': db_engine.get_status(),
        'official_roles': db_engine.get_official_roles(),
        'options': engine.get_dropdown_options()
    }

# --- ROUTES ---

@app.template_filter('rupiah')
def rupiah_filter(value):
    if isinstance(value, str):
        value = ''.join(c for c in value if c.isdigit()) or 0
    return rupiah(value)


@app.template_filter('angka')
def angka_filter(value, desimal=0):
    try:
        teks = f"{float(value):,.{desimal}f}"
    except (TypeError, ValueError):
        return value
    return teks.replace(',', '_').replace('.', ',').replace('_', '.')


def _login_required_redirect():
    flash('Silakan masuk dengan akun petugas untuk membuka halaman ini.', 'info')
    return redirect(url_for('login', next=request.full_path.rstrip('?')))


def _form_defaults():
    return {
        'nik': '', 'nama': '', 'pekerjaan': '', 'pendapatan': '', 'tanggungan': '',
        'rumah': '', 'listrik': '', 'desil_dtsen': 'Belum Terdaftar / Non-DTKS',
        'jalur_sanggahan': 'Pemeriksaan Reguler', 'sanggahan': '', 'catatan_petugas': ''
    }


def _validate_periksa(form):
    """Validasi isian formulir periksa. Mengembalikan (data_bersih, galat_per_field)."""
    opts = engine.get_dropdown_options()
    data = {k: (form.get(k) or '').strip() for k in _form_defaults()}
    errors = {}
    nik_digits = ''.join(c for c in data['nik'] if c.isdigit())
    if len(nik_digits) != 16:
        errors['nik'] = 'NIK harus 16 angka. Periksa kembali dari KTP atau KK.'
    data['nik'] = nik_digits or data['nik']
    if len(data['nama']) < 2:
        errors['nama'] = 'Tulis nama kepala keluarga sesuai KTP.'
    if data['pekerjaan'] not in opts['pekerjaan']:
        errors['pekerjaan'] = 'Pilih pekerjaan kepala keluarga.'
    try:
        pend = float(data['pendapatan'].replace('.', '').replace(',', '').replace('Rp', '').strip())
        if pend < 0:
            raise ValueError
        data['pendapatan'] = pend
    except ValueError:
        errors['pendapatan'] = 'Tulis penghasilan keluarga per bulan dalam angka, misalnya 1200000.'
    try:
        tang = int(data['tanggungan'])
        if not 1 <= tang <= 15:
            raise ValueError
        data['tanggungan'] = tang
    except ValueError:
        errors['tanggungan'] = 'Isi jumlah anggota keluarga yang ditanggung, antara 1 dan 15 orang.'
    if data['rumah'] not in opts['kondisi_rumah']:
        errors['rumah'] = 'Pilih kondisi rumah.'
    try:
        data['listrik'] = int(data['listrik'])
        if data['listrik'] not in opts['daya_listrik']:
            raise ValueError
    except ValueError:
        errors['listrik'] = 'Pilih daya listrik terpasang.'
    if data['desil_dtsen'] not in opts['desil_dtsen']:
        data['desil_dtsen'] = 'Belum Terdaftar / Non-DTKS'
    if data['jalur_sanggahan'] not in opts['jalur_verifikasi']:
        data['jalur_sanggahan'] = 'Pemeriksaan Reguler'
    return data, errors


def _run_and_save(data):
    """Jalankan penilaian (logika lama, tidak diubah), catat audit, simpan, kembalikan (hasil, record_id)."""
    result = engine.predict_single(
        data['pekerjaan'], data['pendapatan'], data['tanggungan'], data['rumah'], data['listrik'], data['sanggahan'],
        desil_dtsen=data['desil_dtsen'], jalur_sanggahan=data['jalur_sanggahan'],
        nama=data['nama'], nik=data['nik']
    )
    db_engine.log_audit(
        operator_username=session.get('username', 'petugas'),
        operator_name=session.get('operator_name', 'Petugas Dinas Sosial'),
        operator_role=session.get('operator_role', 'verifikator'),
        jabatan=session.get('operator_jabatan', 'Petugas Verifikator Lapangan'),
        action_type='PREDIKSI_INDIVIDU',
        nik_target=data['nik'],
        nama_target=data['nama'],
        hasil_status=result['status'],
        detail_json={
            'pekerjaan': data['pekerjaan'], 'pendapatan': data['pendapatan'], 'tanggungan': data['tanggungan'],
            'rumah': data['rumah'], 'listrik': data['listrik'],
            'prob_layak': result['prob_layak'], 'confidence': result['confidence']
        },
        ip_address=request.remote_addr or '127.0.0.1'
    )
    record_id = db_engine.save_verification_record({
        'nik': data['nik'], 'nama': data['nama'], 'pekerjaan': data['pekerjaan'],
        'pendapatan': data['pendapatan'], 'tanggungan': data['tanggungan'],
        'kondisi_rumah': data['rumah'], 'daya_listrik': data['listrik'],
        'status_kelayakan': result['status'], 'skor_kemiskinan': result['prob_layak'],
        'jalur_verifikasi': data['jalur_sanggahan'], 'catatan_sanggahan': data['sanggahan'],
        'operator_nip': session.get('operator_nip', 'N/A'),
        'operator_name': session.get('operator_name', 'Petugas Verifikator Lapangan'),
        'desil_dtsen': data['desil_dtsen'], 'catatan_petugas': data['catatan_petugas']
    })
    return result, record_id


def _load_hasil(record_id, token=None):
    """Bangun ulang penjelasan dari data yang tersimpan. Penilaian deterministik (seed tetap).

    Salinan bertanda tangan di tautan dipakai lebih dulu karena nomor SQLite di Vercel bisa
    menunjuk data lain di server lain. Kalau tidak ada, baru dicari di database lokal.
    """
    rec = _rec_dari_token(token, record_id) or db_engine.get_verification_record(record_id)
    if not rec:
        return None
    return _hasil_dari_rec(rec)


def _hasil_url(record_id):
    if not record_id:
        return None
    rec = db_engine.get_verification_record(record_id)
    return url_for('hasil', record_id=record_id, k=token_hasil(rec) if rec else None)


def _hasil_dari_rec(rec):
    inp = {
        'pekerjaan': rec['pekerjaan'], 'pendapatan': rec['pendapatan'], 'tanggungan': rec['tanggungan'],
        'rumah': rec['kondisi_rumah'], 'listrik': rec['daya_listrik'],
        'desil_dtsen': rec.get('desil_dtsen') or 'Belum Terdaftar / Non-DTKS',
        'jalur_sanggahan': rec.get('jalur_verifikasi') or 'Pemeriksaan Reguler',
    }
    result = engine.predict_single(
        inp['pekerjaan'], inp['pendapatan'], inp['tanggungan'], inp['rumah'], inp['listrik'],
        rec.get('catatan_sanggahan') or '', desil_dtsen=inp['desil_dtsen'], jalur_sanggahan=inp['jalur_sanggahan'],
        nama=rec['nama'], nik=rec['nik']
    )
    ex = build_explanation(inp, result)
    return {
        'rec': rec, 'inp': inp, 'result': result, 'ex': ex,
        'tanggal': tanggal_id(rec.get('created_at')),
        'no_reg': nomor_registrasi(rec['id'], rec.get('created_at')),
        'status_berubah': rec.get('status_kelayakan') != result['status'],
        'k': token_hasil(rec) if rec.get('id') else '',
    }


@app.route('/')
def index():
    if is_logged_in():
        return redirect(url_for('cari'))
    return render_template('index.html')


@app.route('/cari')
def cari():
    if not is_logged_in():
        return _login_required_redirect()
    q = request.args.get('q', '').strip()
    status = request.args.get('status', '').strip()
    records = db_engine.search_verification_records(q, status, limit=200)
    for r in records:
        r['tanggal'] = tanggal_id(r.get('created_at'))
    return render_template('cari.html', records=records, q=q, status=status)


@app.route('/periksa', methods=['GET', 'POST'])
def periksa():
    if not is_logged_in():
        return _login_required_redirect()
    if request.method == 'POST':
        data, errors = _validate_periksa(request.form)
        if errors:
            return render_template('periksa.html', form=request.form, errors=errors), 422
        try:
            _, record_id = _run_and_save(data)
        except Exception as e:
            print(f"[periksa] gagal menilai: {e}")
            return render_template('periksa.html', form=request.form, errors={},
                                   fatal='Pemeriksaan belum bisa diproses. Data yang Anda isi masih ada di formulir. Silakan coba lagi.'), 500
        if not record_id:
            flash('Hasil tidak tersimpan di database lokal, jadi tidak bisa dibuka ulang. Silakan coba lagi.', 'error')
            return render_template('periksa.html', form=request.form, errors={}), 500
        rec = db_engine.get_verification_record(record_id)
        return redirect(url_for('hasil', record_id=record_id, k=token_hasil(rec) if rec else None))
    form = _form_defaults()
    nik = request.args.get('nik', '').strip()
    if nik:
        form['nik'] = nik
    return render_template('periksa.html', form=form, errors={})


@app.route('/verifikasi')
def verifikasi():
    return redirect(url_for('periksa'), code=301)


@app.route('/hasil/<int:record_id>')
def hasil(record_id):
    if not is_logged_in():
        return _login_required_redirect()
    h = _load_hasil(record_id, request.args.get('k'))
    if not h:
        return render_template('not_found.html', record_id=record_id), 404
    return render_template('hasil.html', **h)


@app.route('/hasil/<int:record_id>/warga')
def hasil_warga(record_id):
    if not is_logged_in():
        return _login_required_redirect()
    h = _load_hasil(record_id, request.args.get('k'))
    if not h:
        return render_template('not_found.html', record_id=record_id), 404
    return render_template('warga.html', **h)

@app.route('/massal')
def massal():
    return render_template('massal.html')

@app.route('/simulasi')
def simulasi():
    has_custom = session.get('has_custom_batch', False)
    custom_csv = _load_session_batch_csv() if has_custom else None
    custom_name = session.get('custom_batch_name', 'File CSV Warga')
    
    if has_custom and custom_csv:
        try:
            df_custom = pd.read_csv(io.StringIO(custom_csv))
            initial_quota = max(1, min(len(df_custom), int(len(df_custom) * 0.4)))
            initial_sim = engine.simulate_budget(initial_quota, custom_df=df_custom)
            return render_template(
                'simulasi.html', 
                initial_sim=initial_sim,
                is_custom=True,
                custom_name=custom_name,
                custom_count=len(df_custom)
            )
        except Exception as e:
            print(f"Error loading custom batch into simulation: {e}")
    elif has_custom and not custom_csv:
        _clear_session_batch()
            
    initial_sim = engine.simulate_budget(300)
    return render_template('simulasi.html', initial_sim=initial_sim, is_custom=False)

@app.route('/simulasi/reset')
def reset_simulasi():
    _clear_session_batch()
    flash('Data simulasi telah dikembalikan ke data sampel standar nasional.', 'info')
    return redirect(url_for('simulasi'))

@app.route('/audit')
def audit():
    feature_importances = engine.get_feature_importances()
    benchmark = engine.get_model_benchmark()
    recent_logs = db_engine.get_audit_logs(limit=200)
    for log in recent_logs:
        log['tanggal'] = tanggal_id(str(log.get('created_at', ''))[:19].replace('T', ' '))
    db_status = db_engine.get_status()
    rekap = rekap_alasan(db_engine.search_verification_records(limit=5000))
    return render_template(
        'audit.html',
        feature_importances=feature_importances,
        benchmark=benchmark,
        recent_logs=recent_logs,
        db_status=db_status,
        rekap=rekap,
        rujukan={'gk_model': GK_MODEL, 'gk_bps': GK_BPS_TERBARU, 'gk_bps_periode': GK_BPS_PERIODE,
                 'batas_per_kapita': BATAS_PER_KAPITA, 'batas_listrik': BATAS_LISTRIK_VA}
    )

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        user = db_engine.authenticate(username, password)
        if user:
            session['logged_in'] = True
            session['username'] = user['username']
            session['operator_name'] = user['nama_lengkap']
            session['operator_nip'] = user['nip']
            session['operator_role'] = user['role']
            session['operator_jabatan'] = user['jabatan']
            session['operator_instansi'] = user['instansi']
            session['operator_avatar_color'] = user.get('avatar_color', '#D97706')

            db_engine.log_audit(
                operator_username=user['username'],
                operator_name=user['nama_lengkap'],
                operator_role=user['role'],
                jabatan=user['jabatan'],
                action_type='LOGIN_BERHASIL',
                hasil_status='SUKSES',
                detail_json={'instansi': user['instansi']},
                ip_address=request.remote_addr or '127.0.0.1'
            )

            flash(f"Berhasil masuk sebagai {user['jabatan']} ({user['nama_lengkap']}).", 'success')
            next_url = _safe_next(request.args.get('next'))
            return redirect(next_url)
        else:
            flash('Kredensial pegawai tidak valid. Silakan pilih akun jabatan resmi di bawah.', 'error')
    return render_template('login.html', official_roles=db_engine.get_official_roles(), db_status=db_engine.get_status())

@app.route('/quick-login-demo')
def quick_login_demo():
    role_req = request.args.get('role', 'kadis').strip().lower()
    roles = db_engine.get_official_roles()
    selected_role = next((r for r in roles if r['role'] == role_req or r['username'] == role_req), roles[0])
    
    session['logged_in'] = True
    session['username'] = selected_role['username']
    session['operator_name'] = selected_role['nama_lengkap']
    session['operator_nip'] = selected_role['nip']
    session['operator_role'] = selected_role['role']
    session['operator_jabatan'] = selected_role['jabatan']
    session['operator_instansi'] = selected_role['instansi']
    session['operator_avatar_color'] = selected_role.get('avatar_color', '#D97706')

    db_engine.log_audit(
        operator_username=selected_role['username'],
        operator_name=selected_role['nama_lengkap'],
        operator_role=selected_role['role'],
        jabatan=selected_role['jabatan'],
        action_type='LOGIN_BERHASIL',
        hasil_status='SUKSES (DEMO 1-KLIK)',
        detail_json={'instansi': selected_role['instansi'], 'mode': '1-Click Role Switcher'},
        ip_address=request.remote_addr or '127.0.0.1'
    )

    flash(f"Sesi resmi {selected_role['jabatan']} aktif: {selected_role['nama_lengkap']}.", 'success')
    next_url = _safe_next(request.args.get('next'))
    return redirect(next_url)

@app.route('/logout')
def logout():
    if session.get('logged_in'):
        db_engine.log_audit(
            operator_username=session.get('username', 'operator'),
            operator_name=session.get('operator_name', 'Operator'),
            operator_role=session.get('operator_role', 'publik'),
            jabatan=session.get('operator_jabatan', 'Petugas'),
            action_type='LOGOUT',
            hasil_status='SUKSES',
            ip_address=request.remote_addr or '127.0.0.1'
        )
    session.clear()
    flash('Anda telah keluar dari Sesi Petugas Resmi.', 'info')
    return redirect(url_for('index'))

# --- API ENDPOINTS ---

@app.route('/api/predict', methods=['POST'])
def api_predict():
    if not is_logged_in():
        return jsonify({
            'status': 'error',
            'message': 'Akses ditolak: Pengecekan kelayakan bantuan sosial hanya dapat dilaksanakan oleh perangkat desa atau petugas dinas sosial yang telah masuk akun resmi.'
        }), 403

    try:
        data = request.get_json() if request.is_json else request.form
        nik = data.get('nik', '3673000000000000')
        nama = data.get('nama', 'Warga Pemohon')
        pekerjaan = data.get('pekerjaan')
        pendapatan = float(data.get('pendapatan', 0))
        tanggungan = int(data.get('tanggungan', 1))
        rumah = data.get('rumah')
        listrik = int(data.get('listrik', 900))
        sanggahan = data.get('sanggahan', '')
        desil_dtsen = data.get('desil_dtsen', 'Belum Terdaftar / Non-DTKS')
        jalur_sanggahan = data.get('jalur_sanggahan', 'Normal')
        
        result = engine.predict_single(
            pekerjaan, pendapatan, tanggungan, rumah, listrik, sanggahan,
            desil_dtsen=desil_dtsen, jalur_sanggahan=jalur_sanggahan,
            nama=nama, nik=nik
        )

        # Audit Logging & Verification Archival
        db_engine.log_audit(
            operator_username=session.get('username', 'petugas'),
            operator_name=session.get('operator_name', 'Petugas Dinas Sosial'),
            operator_role=session.get('operator_role', 'verifikator'),
            jabatan=session.get('operator_jabatan', 'Petugas Verifikator Lapangan'),
            action_type='PREDIKSI_INDIVIDU',
            nik_target=nik,
            nama_target=nama,
            hasil_status=result['status'],
            detail_json={
                'pekerjaan': pekerjaan,
                'pendapatan': pendapatan,
                'tanggungan': tanggungan,
                'rumah': rumah,
                'listrik': listrik,
                'prob_layak': result['prob_layak'],
                'confidence': result['confidence']
            },
            ip_address=request.remote_addr or '127.0.0.1'
        )

        record_id = db_engine.save_verification_record({
            'nik': nik,
            'nama': nama,
            'pekerjaan': pekerjaan,
            'pendapatan': pendapatan,
            'tanggungan': tanggungan,
            'kondisi_rumah': rumah,
            'daya_listrik': listrik,
            'status_kelayakan': result['status'],
            'skor_kemiskinan': result['prob_layak'],
            'jalur_verifikasi': jalur_sanggahan,
            'catatan_sanggahan': sanggahan,
            'operator_nip': session.get('operator_nip', 'N/A'),
            'operator_name': session.get('operator_name', 'Petugas Verifikator Lapangan'),
            'desil_dtsen': desil_dtsen,
            'catatan_petugas': data.get('catatan_petugas', '')
        })

        return jsonify({
            'status': 'success',
            'data': result,
            'record_id': record_id,
            'hasil_url': _hasil_url(record_id)
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/api/download-pdf', methods=['GET', 'POST'])
def api_download_pdf():
    if not is_logged_in():
        flash('Silakan masuk sebagai petugas untuk mengunduh lembar hasil pemeriksaan.', 'error')
        return redirect(url_for('login'))

    data = request.form if request.method == 'POST' else request.args
    try:
        h = None
        record_id = data.get('record_id', type=int)
        if record_id:
            h = _load_hasil(record_id, data.get('k'))
            if not h:
                return render_template('not_found.html', record_id=record_id), 404
        else:
            # Jalur lama (formulir tanpa nomor): bangun data dari isian, tanpa menyimpan.
            def angka(nama, bawaan):
                try:
                    return int(float(str(data.get(nama, '')).replace('Rp', '').replace('.', '').replace(',', '').strip()))
                except ValueError:
                    return bawaan
            rec = {
                'id': None, 'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'nik': data.get('nik') or '3673000000000000', 'nama': data.get('nama') or 'Warga Pemohon',
                'pekerjaan': data.get('pekerjaan') or 'Buruh Harian', 'pendapatan': angka('pendapatan', 1500000),
                'tanggungan': angka('tanggungan', 3), 'kondisi_rumah': data.get('rumah') or 'Semi Permanen',
                'daya_listrik': angka('listrik', 900), 'status_kelayakan': '',
                'jalur_verifikasi': data.get('jalur_sanggahan') or 'Pemeriksaan Reguler',
                'catatan_sanggahan': data.get('sanggahan') or '', 'catatan_petugas': data.get('catatan_petugas') or '',
                'desil_dtsen': data.get('desil_dtsen') or 'Belum Terdaftar / Non-DTKS',
                'operator_name': session.get('operator_name', ''), 'operator_nip': session.get('operator_nip', ''),
            }
            h = _hasil_dari_rec(rec)
            h['no_reg'] = 'NLR-' + rec['created_at'][:10].replace('-', '') + '-DRAF'

        rec = h['rec']
        pdf_bytes = buat_lembar_pdf(h, operator_nip=session.get('operator_nip', ''))
        safe_nik = "".join(c for c in str(rec.get('nik')) if c.isalnum()) or 'warga'
        nama_berkas = f"Hasil_Pemeriksaan_NALAR_{safe_nik}.pdf"

        db_engine.log_audit(
            operator_username=session.get('username', 'petugas'),
            operator_name=session.get('operator_name', ''),
            operator_role=session.get('operator_role', ''),
            jabatan=session.get('operator_jabatan', ''),
            action_type='UNDUH_SK_PDF',
            nik_target=rec.get('nik'),
            nama_target=rec.get('nama'),
            hasil_status=h['result']['status'],
            detail_json={'pekerjaan': rec.get('pekerjaan'), 'dokumen': nama_berkas, 'nomor': h['no_reg']},
            ip_address=request.remote_addr or '127.0.0.1'
        )
        return send_file(io.BytesIO(pdf_bytes), as_attachment=True, download_name=nama_berkas, mimetype='application/pdf')
    except Exception as e:
        import traceback
        traceback.print_exc()
        flash('PDF belum bisa dibuat. Silakan coba lagi, atau pakai "Jelaskan ke warga" lalu simpan sebagai PDF.', 'error')
        return redirect(request.referrer or url_for('cari'))

@app.route('/api/batch-process', methods=['POST'])
def api_batch_process():
    if 'file' not in request.files:
        return jsonify({'status': 'error', 'message': 'Tidak ada file CSV yang diunggah'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Nama file kosong'}), 400
    
    try:
        df_upload = pd.read_csv(file)
        batch_res = engine.process_batch(df_upload)
        
        # Save processed data on server temp storage to avoid 4KB browser cookie limits
        _save_session_batch(batch_res['full_df'].to_csv(index=False))
        session['has_custom_batch'] = True
        session['custom_batch_name'] = getattr(file, 'filename', 'data_warga.csv')
        session['custom_batch_count'] = batch_res['total_rows']

        # Audit Log Batch Processing
        db_engine.log_audit(
            operator_username=session.get('username', 'operator_batch'),
            operator_name=session.get('operator_name', 'Operator Data Massal'),
            operator_role=session.get('operator_role', 'supervisor'),
            jabatan=session.get('operator_jabatan', 'Supervisor Validasi Bansos'),
            action_type='UPLOAD_BATCH_CSV',
            hasil_status=f"Berhasil: {batch_res['layak_count']} Layak / {batch_res['total_rows']} Total",
            detail_json={
                'filename': getattr(file, 'filename', 'data_warga.csv'),
                'total_rows': batch_res['total_rows'],
                'layak_count': batch_res['layak_count'],
                'tidak_layak_count': batch_res['tidak_layak_count'],
                'layak_percentage': batch_res['layak_percentage']
            },
            ip_address=request.remote_addr or '127.0.0.1'
        )
        
        return jsonify({
            'status': 'success',
            'summary': {
                'total_rows': batch_res['total_rows'],
                'layak_count': batch_res['layak_count'],
                'tidak_layak_count': batch_res['tidak_layak_count'],
                'layak_percentage': batch_res['layak_percentage'],
                'anomaly_dtsen_count': batch_res.get('anomaly_dtsen_count', 0),
                'sanggahan_approved_count': batch_res.get('sanggahan_approved_count', 0)
            },
            'preview': batch_res['preview'],
            'has_custom_batch': True,
            'custom_batch_count': batch_res['total_rows']
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/api/download-template')
def api_download_template():
    # Return sample CSV with DTSEN Decile and Sanggahan Status support
    sample_data = """NIK_Keluarga,Pekerjaan_Kepala_Keluarga,Pendapatan_Bln_Rp,Jml_Tanggungan,Kondisi_Rumah,Daya_Listrik_VA,Desil_DTSEN,Status_Sanggahan
3673100100200001,Buruh Harian,1200000,4,Tidak Permanen,450,Desil 2,Normal
3673100100200002,Buruh Harian,950000,5,Tidak Permanen,450,Desil 10,Sanggahan_Faktual_Disetujui
3673100100200003,Petani/Nelayan,1800000,3,Semi Permanen,900,Desil 3,Normal
3673100100200004,Karyawan Swasta,6500000,2,Permanen Layak,1300,Desil 8,Normal
3673100100200005,Tidak Bekerja,800000,5,Tidak Permanen,450,Desil 1,Normal
3673100100200006,PNS/TNI/POLRI,8000000,2,Permanen Mewah,2200,Desil 10,Normal"""
    output = io.BytesIO()
    output.write(sample_data.encode('utf-8'))
    output.seek(0)
    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name="template_batch_bansos_dtsen.csv"
    )

@app.route('/api/export-batch')
def api_export_batch():
    csv_data = _load_session_batch_csv()
    if not csv_data:
        return "Tidak ada hasil pemrosesan massal yang tersimpan.", 404
    output = io.BytesIO()
    output.write(csv_data.encode('utf-8'))
    output.seek(0)
    return send_file(
        output,
        mimetype="text/csv",
        as_attachment=True,
        download_name="rekap_hasil_verifikasi_bansos.csv"
    )

@app.route('/api/simulasi', methods=['POST'])
def api_simulasi():
    try:
        data = request.get_json() if request.is_json else request.form
        quota = int(data.get('quota', 300))
        
        has_custom = session.get('has_custom_batch', False)
        custom_csv = _load_session_batch_csv() if has_custom else None
        if has_custom and custom_csv:
            df_custom = pd.read_csv(io.StringIO(custom_csv))
            result = engine.simulate_budget(quota, custom_df=df_custom)
            result['is_custom'] = True
            result['custom_batch_name'] = session.get('custom_batch_name', '')
        else:
            if has_custom and not custom_csv:
                _clear_session_batch()
            result = engine.simulate_budget(quota)
            result['is_custom'] = False

        # Audit Log Simulation
        db_engine.log_audit(
            operator_username=session.get('username', 'perencana_anggaran'),
            operator_name=session.get('operator_name', 'Perencana Anggaran Dinsos'),
            operator_role=session.get('operator_role', 'kadis'),
            jabatan=session.get('operator_jabatan', 'Kepala Dinas Sosial / Perencana'),
            action_type='SIMULASI_APBN',
            hasil_status=f"Kuota: {quota} KK | Pagu: {result.get('total_monthly_budget', '-')}/bln",
            detail_json={
                'quota': quota,
                'total_monthly_budget': result.get('total_monthly_budget', ''),
                'total_annual_budget': result.get('total_annual_budget', ''),
                'cutoff_score': result.get('cutoff_score', 0.0)
            },
            ip_address=request.remote_addr or '127.0.0.1'
        )
            
        return jsonify({'status': 'success', 'data': result})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 400

@app.route('/api/benchmark', methods=['GET'])
def api_benchmark():
    try:
        bm = engine.get_model_benchmark()
        return jsonify({'status': 'success', 'data': bm})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/audit-logs', methods=['GET'])
def api_audit_logs():
    try:
        limit = int(request.args.get('limit', 50))
        action_type = request.args.get('action_type', '')
        search = request.args.get('search', '')
        logs = db_engine.get_audit_logs(limit=limit, action_type=action_type, search=search)
        return jsonify({
            'status': 'success',
            'data': logs,
            'db_status': db_engine.get_status()
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/export-audit-logs', methods=['GET'])
def api_export_audit_logs():
    try:
        logs = db_engine.get_audit_logs(limit=500)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Waktu', 'Operator_Username', 'Nama_Operator', 'Jabatan', 'Role', 'Aksi', 'NIK_Target', 'Nama_Target', 'Hasil_Status', 'IP_Address'])
        for item in logs:
            writer.writerow([
                item.get('id', ''),
                item.get('created_at', ''),
                item.get('operator_username', ''),
                item.get('operator_name', ''),
                item.get('jabatan', ''),
                item.get('operator_role', ''),
                item.get('action_type', ''),
                item.get('nik_target', ''),
                item.get('nama_target', ''),
                item.get('hasil_status', ''),
                item.get('ip_address', '')
            ])
        output.seek(0)
        mem = io.BytesIO()
        mem.write(output.getvalue().encode('utf-8'))
        mem.seek(0)
        return send_file(
            mem,
            mimetype="text/csv",
            as_attachment=True,
            download_name=f"audit_trail_nalar_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
        )
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/quick-search-nik', methods=['GET'])
def api_quick_search_nik():
    nik = request.args.get('nik', '').strip()
    df = engine.df
    if nik:
        match = df[df['NIK_Keluarga'].astype(str).str.contains(nik)]
        if not match.empty:
            row = match.iloc[0].to_dict()
            return jsonify({'found': True, 'data': row})
    # Return random row as demo
    sample = df.sample(1).iloc[0].to_dict()
    return jsonify({'found': False, 'sample': sample})

@app.route('/favicon.ico')
def favicon():
    return redirect(url_for('static', filename='favicon.svg'), code=301)

@app.route('/health')
def health():
    return jsonify({'status': 'ok'}), 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"[*] NALAR GovTech AI running on http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)
