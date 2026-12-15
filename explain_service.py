"""
explain_service.py
Menyusun penjelasan terstruktur dari hasil `engine.predict_single`, untuk halaman hasil dan lembar warga.

Modul ini TIDAK menghitung ulang kelayakan dan tidak mengubah status. Ia hanya:
  1. memisahkan Data (isian warga), Aturan (syarat rujukan), dan Kesimpulan sistem (model),
  2. menerjemahkan faktor LIME menjadi kalimat yang bisa dibaca orang awam,
  3. menandai keadaan yang perlu dicek ulang oleh petugas ("Perlu verifikasi").
"""
from datetime import datetime

# --- Konstanta rujukan (dibaca dari logika yang sudah ada di model_service.ensure_dataset) ---
GK_MODEL = 550_000                 # Garis kemiskinan yang dipakai untuk membentuk data latih NALAR (sintetis)
BATAS_PER_KAPITA = int(GK_MODEL * 1.35)   # 742.500, batas penghasilan per orang pada aturan pelabelan data latih
BATAS_LISTRIK_VA = 900
GK_BPS_TERBARU = 669_235           # BPS, Garis Kemiskinan Maret 2026, per kapita per bulan
GK_BPS_PERIODE = 'Maret 2026'
AMBANG_KEYAKINAN = 0.70            # di bawah ini hasil ditandai "Perlu verifikasi"

VERSI_ATURAN = 'Aturan NALAR 2026.1'
VERSI_MODEL = 'Random Forest 100 pohon (kedalaman 5), data latih 2.000 keluarga sintetis'
METODE_PENJELASAN = 'LIME (Local Interpretable Model-agnostic Explanations), 3.000 sampel'

RUJUKAN_HUKUM = 'Rujukan yang dicantumkan sistem: UU No. 13 Tahun 2011 dan Kepmensos No. 262/HUK/2022'
SUMBER_ISIAN = 'Diisi petugas saat pemeriksaan'

ASN_KEYS = ('PNS', 'TNI', 'POLRI', 'ASN')


def rupiah(n):
    """Format rupiah gaya Indonesia: Rp1.200.000"""
    try:
        return 'Rp' + f"{int(round(float(n))):,}".replace(',', '.')
    except (TypeError, ValueError):
        return 'Rp0'


def is_asn(pekerjaan):
    return any(k in str(pekerjaan).upper() for k in ASN_KEYS)


def nomor_registrasi(record_id, created_at=None):
    tgl = (created_at or datetime.now().strftime('%Y-%m-%d'))[:10].replace('-', '')
    return f"NLR-{tgl}-{int(record_id):06d}" if record_id else f"NLR-{tgl}-BARU"


BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus',
         'September', 'Oktober', 'November', 'Desember']


def tanggal_id(created_at):
    """'2026-12-15 08:15:37' -> '15 Desember 2026, 08.15'"""
    try:
        dt = datetime.strptime(str(created_at)[:19], '%Y-%m-%d %H:%M:%S')
    except ValueError:
        dt = datetime.now()
    return f"{dt.day} {BULAN[dt.month - 1]} {dt.year}, {dt.strftime('%H.%M')}"


def _desil_tinggi(desil):
    d = str(desil or '').lower()
    return any(k in d for k in ('desil 10', 'desil 9', 'desil 8', 'desil 7'))


def build_explanation(inp, result):
    """
    inp: dict berisi pekerjaan, pendapatan, tanggungan, rumah, listrik, desil_dtsen, jalur_sanggahan
    result: keluaran engine.predict_single (tidak diubah)
    """
    pekerjaan = inp['pekerjaan']
    pendapatan = float(inp['pendapatan'])
    tanggungan = max(1, int(inp['tanggungan']))
    rumah = inp['rumah']
    listrik = int(inp['listrik'])
    desil = inp.get('desil_dtsen') or 'Belum Terdaftar / Non-DTKS'
    per_kapita = pendapatan / tanggungan

    asn = bool(result.get('is_pns_blocked')) or is_asn(pekerjaan)
    status_sistem = result['status']          # 'LAYAK' / 'TIDAK LAYAK'
    layak = status_sistem == 'LAYAK'
    keyakinan = float(result.get('confidence', 0))
    cx = result.get('complex_xai') or {}

    # ---------- 1. Baris kriteria: Data | Aturan | Hasil | Sumber ----------
    kriteria = []
    kriteria.append({
        'kunci': 'pekerjaan', 'nama': 'Pekerjaan kepala keluarga', 'ikon': 'briefcase', 'jenis': 'Wajib',
        'nilai': pekerjaan,
        'syarat': 'Bukan PNS, TNI, atau POLRI',
        'hasil': 'tidak' if asn else 'ya',
        'hasil_teks': 'Tidak terpenuhi' if asn else 'Terpenuhi',
        'sumber': SUMBER_ISIAN,
    })
    kriteria.append({
        'kunci': 'pendapatan', 'nama': 'Penghasilan per orang per bulan', 'ikon': 'wallet', 'jenis': 'Wajib',
        'nilai': f"{rupiah(per_kapita)}",
        'nilai_detail': f"{rupiah(pendapatan)} dibagi {tanggungan} orang",
        'syarat': f"Paling banyak {rupiah(BATAS_PER_KAPITA)}",
        'syarat_detail': f"1,35 × garis kemiskinan rujukan model {rupiah(GK_MODEL)}. Sebagai pembanding, garis kemiskinan BPS {GK_BPS_PERIODE}: {rupiah(GK_BPS_TERBARU)}.",
        'hasil': 'ya' if per_kapita <= BATAS_PER_KAPITA else 'tidak',
        'hasil_teks': 'Terpenuhi' if per_kapita <= BATAS_PER_KAPITA else 'Tidak terpenuhi',
        'sumber': SUMBER_ISIAN + ' (penghasilan dan jumlah tanggungan)',
    })
    kriteria.append({
        'kunci': 'listrik', 'nama': 'Daya listrik rumah', 'ikon': 'zap', 'jenis': 'Wajib',
        'nilai': f"{listrik:,} VA".replace(',', '.'),
        'syarat': f"Paling tinggi {BATAS_LISTRIK_VA} VA (golongan bersubsidi)",
        'hasil': 'ya' if listrik <= BATAS_LISTRIK_VA else 'tidak',
        'hasil_teks': 'Terpenuhi' if listrik <= BATAS_LISTRIK_VA else 'Tidak terpenuhi',
        'sumber': SUMBER_ISIAN,
    })
    rumah_menguatkan = rumah in ('Tidak Permanen', 'Semi Permanen')
    kriteria.append({
        'kunci': 'rumah', 'nama': 'Kondisi rumah', 'ikon': 'house', 'jenis': 'Pertimbangan',
        'nilai': rumah,
        'syarat': 'Rumah tidak permanen atau semi permanen menguatkan kelayakan',
        'hasil': 'plus' if rumah_menguatkan else 'minus',
        'hasil_teks': 'Menguatkan' if rumah_menguatkan else 'Melemahkan',
        'sumber': SUMBER_ISIAN,
    })
    tanggungan_menguatkan = tanggungan > 3
    kriteria.append({
        'kunci': 'tanggungan', 'nama': 'Jumlah tanggungan', 'ikon': 'users', 'jenis': 'Pertimbangan',
        'nilai': f"{tanggungan} orang",
        'syarat': 'Lebih dari 3 orang menguatkan kelayakan',
        'hasil': 'plus' if tanggungan_menguatkan else ('netral' if tanggungan == 3 else 'minus'),
        'hasil_teks': 'Menguatkan' if tanggungan_menguatkan else ('Netral' if tanggungan == 3 else 'Melemahkan'),
        'sumber': SUMBER_ISIAN,
    })
    kriteria.append({
        'kunci': 'dtsen', 'nama': 'Desil di DTSEN', 'ikon': 'database', 'jenis': 'Pembanding',
        'nilai': desil,
        'syarat': 'Tidak dipakai model. Dipakai untuk mendeteksi selisih data pusat dengan kondisi lapangan',
        'hasil': 'info',
        'hasil_teks': 'Tidak dinilai',
        'sumber': 'Dipilih petugas, belum dicocokkan otomatis dengan DTSEN',
    })

    wajib_gagal = [k for k in kriteria if k['jenis'] == 'Wajib' and k['hasil'] == 'tidak']
    aturan_layak = not wajib_gagal

    # ---------- 2. Faktor penentu (LIME), urut dari pengaruh terbesar ----------
    nilai_manusia = {
        'Pekerjaan': f"Pekerjaan: {pekerjaan}",
        'Pendapatan': f"Penghasilan keluarga {rupiah(pendapatan)} per bulan",
        'Tanggungan': f"Tanggungan {tanggungan} orang",
        'Kondisi Rumah': f"Rumah {rumah.lower()}",
        'Daya Listrik': f"Daya listrik {listrik} VA",
    }
    faktor = []
    if asn:
        faktor.append({
            'label': f"Pekerjaan: {pekerjaan}",
            'arah': 'minus', 'arah_teks': 'Menutup kelayakan', 'porsi': 100,
            'kalimat': 'Aturan pengecualian berlaku untuk aparatur negara. Faktor lain tidak lagi dipertimbangkan.',
            'aturan': True,
        })
    else:
        items = result.get('explanation') or []
        total = sum(abs(float(i.get('weight', 0))) for i in items) or 1.0
        for i in sorted(items, key=lambda x: abs(float(x.get('weight', 0))), reverse=True):
            w = float(i.get('weight', 0))
            teks = str(i.get('feature', ''))
            nama = next((k for k in ('Kondisi Rumah', 'Daya Listrik', 'Pekerjaan', 'Pendapatan', 'Tanggungan') if k in teks), None)
            if not nama:
                continue
            plus = w > 0
            faktor.append({
                'label': nilai_manusia[nama],
                'arah': 'plus' if plus else 'minus',
                'arah_teks': 'Menguatkan kelayakan' if plus else 'Melemahkan kelayakan',
                'porsi': round(abs(w) / total * 100),
                'bobot': round(w, 3),
                'kalimat': None,
                'aturan': False,
                'lime_mentah': teks,
            })

    # ---------- 3. Perlu verifikasi? ----------
    alasan_cek = []
    if cx.get('is_dtsen_anomaly'):
        alasan_cek.append(f"Data pusat mencatat keluarga ini di \"{desil}\", tetapi isian lapangan menunjukkan kondisi tidak mampu.")
    if not asn and keyakinan < AMBANG_KEYAKINAN:
        alasan_cek.append(f"Keyakinan sistem hanya {round(keyakinan * 100)}%, di bawah batas {round(AMBANG_KEYAKINAN * 100)}%. Hasilnya dekat garis batas.")
    if not asn and aturan_layak != layak:
        if layak:
            alasan_cek.append('Sistem menilai layak, padahal ada syarat wajib yang tidak terpenuhi. Hasil sistem dan aturan rujukan berbeda arah.')
        else:
            alasan_cek.append('Semua syarat wajib terpenuhi, tetapi sistem menilai belum layak. Hasil sistem dan aturan rujukan berbeda arah.')
    perlu_cek = bool(alasan_cek)

    if perlu_cek:
        tampil = 'cek'
    else:
        tampil = 'layak' if layak else 'tolak'

    # ---------- 4. Kalimat ringkasan (satu alasan utama) ----------
    plus_utama = next((f for f in faktor if f['arah'] == 'plus'), None)
    minus_utama = next((f for f in faktor if f['arah'] == 'minus'), None)
    if asn:
        ringkasan = f"Belum memenuhi syarat karena kepala keluarga bekerja sebagai {pekerjaan}."
        ringkasan_warga = 'Keluarga Bapak/Ibu belum bisa menerima bantuan sosial karena kepala keluarga bekerja sebagai aparatur negara (PNS, TNI, atau POLRI).'
    elif layak:
        if per_kapita <= BATAS_PER_KAPITA:
            ringkasan = f"Layak karena penghasilan per orang {rupiah(per_kapita)} per bulan, di bawah batas {rupiah(BATAS_PER_KAPITA)}."
        else:
            ringkasan = f"Layak menurut sistem, terutama karena {plus_utama['label'].lower() if plus_utama else 'kondisi keluarga'}."
        ringkasan_warga = 'Keluarga Bapak/Ibu memenuhi syarat untuk menerima bantuan sosial.'
    else:
        if wajib_gagal and wajib_gagal[0]['kunci'] == 'pendapatan':
            ringkasan = f"Belum memenuhi syarat karena penghasilan per orang {rupiah(per_kapita)} per bulan, di atas batas {rupiah(BATAS_PER_KAPITA)}."
            ringkasan_warga = 'Keluarga Bapak/Ibu belum memenuhi syarat karena penghasilan keluarga dibagi jumlah anggota keluarga masih di atas batas.'
        elif wajib_gagal and wajib_gagal[0]['kunci'] == 'listrik':
            ringkasan = f"Belum memenuhi syarat karena daya listrik rumah {listrik} VA, di atas batas {BATAS_LISTRIK_VA} VA."
            ringkasan_warga = f"Keluarga Bapak/Ibu belum memenuhi syarat karena daya listrik rumah {listrik} VA, di atas batas {BATAS_LISTRIK_VA} VA."
        else:
            alasan = minus_utama['label'].lower() if minus_utama else 'gabungan kondisi keluarga'
            ringkasan = f"Belum memenuhi syarat menurut sistem, terutama karena {alasan}."
            ringkasan_warga = 'Keluarga Bapak/Ibu belum memenuhi syarat menurut penilaian sistem. Petugas akan memeriksa ulang data Bapak/Ibu.'
    if perlu_cek:
        ringkasan = 'Kesimpulan sementara: ' + ringkasan[0].lower() + ringkasan[1:]
        ringkasan_warga = 'Hasil pemeriksaan keluarga Bapak/Ibu masih perlu dicek ulang oleh petugas sebelum diputuskan.'

    judul_status = {
        'layak': 'Layak menerima bantuan',
        'tolak': 'Belum memenuhi syarat',
        'cek': 'Perlu verifikasi petugas',
    }[tampil]
    judul_status_warga = {
        'layak': 'Memenuhi syarat',
        'tolak': 'Belum memenuhi syarat',
        'cek': 'Perlu dicek ulang',
    }[tampil]

    # ---------- 5. Alasan untuk warga (maksimal 3, bahasa sehari-hari) ----------
    alasan_warga = []
    if asn:
        alasan_warga.append('Bantuan sosial dari negara tidak diberikan kepada keluarga yang kepala keluarganya PNS, TNI, atau POLRI aktif.')
    else:
        alasan_warga.append(
            f"Penghasilan keluarga {rupiah(pendapatan)} per bulan untuk {tanggungan} orang. Artinya sekitar {rupiah(per_kapita)} per orang per bulan. "
            + ('Angka ini di bawah batas.' if per_kapita <= BATAS_PER_KAPITA else f"Angka ini di atas batas {rupiah(BATAS_PER_KAPITA)}.")
        )
        alasan_warga.append(
            f"Daya listrik rumah {listrik} VA. "
            + ('Ini termasuk golongan listrik bersubsidi.' if listrik <= BATAS_LISTRIK_VA else 'Ini di atas batas 900 VA untuk keluarga penerima.')
        )
        alasan_warga.append(
            f"Kondisi rumah tercatat {rumah.lower()}. "
            + ('Kondisi ini menguatkan kelayakan.' if rumah_menguatkan else 'Kondisi ini mengurangi kelayakan.')
        )

    if perlu_cek:
        if cx.get('is_dtsen_anomaly'):
            alasan_warga.insert(0, 'Data keluarga di catatan pusat (DTSEN) berbeda dengan kondisi yang dilihat petugas, jadi perlu dicocokkan dulu.')
        else:
            alasan_warga.insert(0, 'Kondisi keluarga dekat dengan batas syarat, jadi petugas perlu memastikan datanya sekali lagi.')

    # ---------- 6. Apa yang bisa dilakukan ----------
    if asn:
        langkah = [
            'Aturan pekerjaan ini tidak bisa disanggah selama kepala keluarga masih aktif sebagai PNS, TNI, atau POLRI.',
            'Jika status pekerjaan sudah berubah (pensiun, berhenti, atau diberhentikan), datang ke kantor desa/kelurahan untuk memperbarui data.',
            'Bawa surat keputusan pensiun atau pemberhentian sebagai bukti perubahan.',
        ]
        dokumen = ['KTP elektronik kepala keluarga', 'Kartu Keluarga (KK)', 'SK pensiun atau surat pemberhentian']
    elif tampil == 'cek':
        langkah = [
            'Hasil belum final. Petugas desa/kelurahan akan mencocokkan ulang data dengan kondisi di rumah.',
            'Siapkan dokumen di bawah agar pengecekan ulang lebih cepat.',
            'Jika ada data yang salah, sampaikan langsung kepada petugas saat pengecekan.',
        ]
        dokumen = ['KTP elektronik kepala keluarga', 'Kartu Keluarga (KK)', 'Bukti penghasilan atau surat keterangan dari RT/RW', 'Rekening atau token listrik terakhir']
    elif layak:
        langkah = [
            'Tunggu pengumuman penyaluran dari desa/kelurahan atau pendamping sosial.',
            'Laporkan ke desa/kelurahan jika kondisi keluarga berubah, misalnya penghasilan naik atau daya listrik ditambah.',
            f"Perkiraan batas: bantuan bisa dialihkan bila penghasilan keluarga naik di atas sekitar {rupiah(BATAS_PER_KAPITA * tanggungan)} per bulan untuk {tanggungan} orang, atau daya listrik ditambah menjadi lebih dari {BATAS_LISTRIK_VA} VA.",
        ]
        dokumen = ['KTP elektronik kepala keluarga', 'Kartu Keluarga (KK)']
    else:
        langkah = [
            'Jika data di atas tidak sesuai kenyataan, Bapak/Ibu berhak mengajukan sanggahan atau perbaikan data.',
            'Datang ke kantor desa/kelurahan dan sampaikan bagian data yang keliru.',
            'Data akan diperiksa ulang oleh petugas dan dibahas dalam musyawarah desa/kelurahan.',
        ]
        dokumen = ['KTP elektronik kepala keluarga', 'Kartu Keluarga (KK)', 'Bukti penghasilan atau surat keterangan dari RT/RW', 'Rekening atau token listrik terakhir']
    langkah = [l for l in langkah if l]

    return {
        'tampil': tampil,                     # 'layak' | 'tolak' | 'cek'
        'judul_status': judul_status,
        'judul_status_warga': judul_status_warga,
        'status_sistem': status_sistem,
        'status_sistem_teks': 'Layak' if layak else 'Tidak layak',
        'keyakinan_pct': round(keyakinan * 100),
        'ringkasan': ringkasan,
        'ringkasan_warga': ringkasan_warga,
        'perlu_cek': perlu_cek,
        'alasan_cek': alasan_cek,
        'kriteria': kriteria,
        'aturan_layak': aturan_layak,
        'faktor': faktor[:5],
        'alasan_warga': alasan_warga[:3],
        'langkah': langkah,
        'dokumen': dokumen,
        'asn': asn,
        'per_kapita': per_kapita,
        'gk_model': GK_MODEL,
        'gk_bps': GK_BPS_TERBARU,
        'gk_bps_periode': GK_BPS_PERIODE,
        'batas_per_kapita': BATAS_PER_KAPITA,
        'versi_aturan': VERSI_ATURAN,
        'versi_model': VERSI_MODEL,
        'metode_penjelasan': METODE_PENJELASAN,
        'rujukan_hukum': RUJUKAN_HUKUM,
        'dtsen_narasi': cx.get('dtsen_anomaly_narrative', ''),
        'berita_acara': cx.get('scientific_justification', ''),
    }


ALASAN_LABEL = {
    'asn': 'Pekerjaan PNS/TNI/POLRI (aturan pengecualian)',
    'pendapatan': 'Penghasilan per orang di atas batas',
    'listrik': 'Daya listrik di atas 900 VA',
    'model': 'Penilaian model (syarat wajib terpenuhi)',
}


def alasan_utama(rec):
    """Alasan utama untuk satu catatan TIDAK LAYAK, dibaca dari aturan rujukan (tanpa menjalankan model)."""
    if is_asn(rec.get('pekerjaan')):
        return 'asn'
    try:
        per_kapita = float(rec.get('pendapatan') or 0) / max(1, int(rec.get('tanggungan') or 1))
    except (TypeError, ValueError):
        per_kapita = 0
    if per_kapita > BATAS_PER_KAPITA:
        return 'pendapatan'
    if int(rec.get('daya_listrik') or 0) > BATAS_LISTRIK_VA:
        return 'listrik'
    return 'model'


def rekap_alasan(records):
    total = len(records)
    layak = sum(1 for r in records if r.get('status_kelayakan') == 'LAYAK')
    tolak = [r for r in records if r.get('status_kelayakan') != 'LAYAK']
    hitung = {k: 0 for k in ALASAN_LABEL}
    for r in tolak:
        hitung[alasan_utama(r)] += 1
    baris = [
        {'kunci': k, 'label': ALASAN_LABEL[k], 'jumlah': n, 'porsi': round(n / len(tolak) * 100) if tolak else 0}
        for k, n in sorted(hitung.items(), key=lambda kv: kv[1], reverse=True)
    ]
    return {'total': total, 'layak': layak, 'tolak': len(tolak), 'baris': baris}
