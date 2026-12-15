"""Lembar hasil pemeriksaan (PDF) yang isinya sama dengan halaman /hasil/<id>.

Disusun dari ``build_explanation`` supaya PDF dan layar tidak pernah berbeda.
Memakai fpdf 1.7.2 dengan huruf Helvetica bawaan (Latin-1), jadi semua teks
dibersihkan dulu lewat ``_t``.
"""
from fpdf import FPDF

from explain_service import rupiah

# Warna dari DESIGN.md. Status selalu ditulis dengan kata, warna hanya penegas.
INK = (15, 23, 42)
INK_2 = (51, 65, 85)
MUTED = (82, 96, 117)
LINE = (213, 220, 229)
SURFACE_2 = (238, 241, 245)
STATUS = {'layak': (20, 108, 46), 'tolak': (180, 35, 24), 'cek': (138, 75, 0)}
STATUS_SOFT = {'layak': (232, 245, 236), 'tolak': (253, 236, 234), 'cek': (255, 244, 224)}

GANTI = {
    '×': 'x', '–': '-', '—': '-', '‘': "'", '’': "'",
    '“': '"', '”': '"', '…': '...', '≤': '<=', '≥': '>=', ' ': ' ',
}

KIRI, KANAN, LEBAR = 20, 20, 170  # mm, A4 210 mm


def _t(teks):
    s = '' if teks is None else str(teks)
    for a, b in GANTI.items():
        s = s.replace(a, b)
    return s.encode('latin-1', 'replace').decode('latin-1')


class _Lembar(FPDF):
    def __init__(self, no_reg):
        super().__init__('P', 'mm', 'A4')
        self.no_reg = no_reg
        self.set_margins(KIRI, 16, KANAN)
        self.set_auto_page_break(True, 20)
        self.alias_nb_pages()
        self.set_title(_t(f'Lembar hasil pemeriksaan {no_reg}'))
        self.set_author('NALAR (purwarupa penelitian)')

    def header(self):
        self.set_text_color(*INK)
        self.set_font('Helvetica', 'B', 10)
        self.cell(40, 5, 'NALAR', 0, 0, 'L')
        self.set_font('Helvetica', '', 8)
        self.set_text_color(*MUTED)
        self.cell(LEBAR - 40, 5, _t('Purwarupa penelitian. Bukan dokumen resmi pemerintah.'), 0, 1, 'R')
        self.set_draw_color(*LINE)
        self.set_line_width(0.3)
        self.line(KIRI, self.get_y() + 1.5, KIRI + LEBAR, self.get_y() + 1.5)
        self.ln(6)

    def footer(self):
        self.set_y(-14)
        self.set_draw_color(*LINE)
        self.line(KIRI, self.get_y(), KIRI + LEBAR, self.get_y())
        self.ln(1.5)
        self.set_font('Helvetica', '', 8)
        self.set_text_color(*MUTED)
        self.cell(LEBAR / 2, 4, _t(f'Nomor {self.no_reg}'), 0, 0, 'L')
        self.cell(LEBAR / 2, 4, _t(f'Halaman {self.page_no()} dari {{nb}}'), 0, 0, 'R')

    # ---------- alat bantu ----------
    def baris_teks(self, teks, lebar):
        """Pecah teks menjadi baris yang muat pada lebar tertentu (fpdf 1.7 tidak punya split_only)."""
        hasil = []
        for paragraf in _t(teks).split('\n'):
            kata = paragraf.split(' ')
            baris = ''
            for k in kata:
                coba = (baris + ' ' + k).strip()
                if self.get_string_width(coba) <= lebar - 2 or not baris:
                    baris = coba
                else:
                    hasil.append(baris)
                    baris = k
            hasil.append(baris)
        return hasil

    def pastikan_ruang(self, tinggi):
        if self.get_y() + tinggi > self.h - 20:
            self.add_page()

    def judul_bagian(self, nomor, teks, butuh=18):
        self.pastikan_ruang(butuh)
        self.ln(2.5)
        self.set_font('Helvetica', 'B', 11)
        self.set_text_color(*INK)
        self.cell(0, 6, _t(f'{nomor}. {teks}'), 0, 1)
        self.ln(1)

    def paragraf(self, teks, ukuran=10, warna=INK_2, gaya=''):
        self.set_font('Helvetica', gaya, ukuran)
        self.set_text_color(*warna)
        self.multi_cell(0, ukuran * 0.48, _t(teks), 0, 'L')

    def pasangan(self, data, lebar_label=46):
        """Label dan isi sejajar rapi, titik dua di kolom yang sama."""
        for label, isi in data:
            self.set_font('Helvetica', '', 10)
            baris = self.baris_teks(isi, LEBAR - lebar_label - 4)
            self.pastikan_ruang(5.2 * len(baris))
            self.set_text_color(*MUTED)
            self.cell(lebar_label, 5.2, _t(label), 0, 0)
            self.cell(4, 5.2, ':', 0, 0)
            self.set_text_color(*INK)
            x = self.get_x()
            for i, b in enumerate(baris):
                if i:
                    self.set_x(x)
                self.cell(0, 5.2, b, 0, 1)

    def daftar(self, butir, bernomor=False, ukuran=10):
        self.set_font('Helvetica', '', ukuran)
        self.set_text_color(*INK_2)
        tinggi = ukuran * 0.5
        for i, b in enumerate(butir, 1):
            penanda = f'{i}.' if bernomor else '-'
            baris = self.baris_teks(b, LEBAR - 7)
            self.pastikan_ruang(tinggi * len(baris))
            for j, t in enumerate(baris):
                self.set_x(KIRI)
                self.cell(7, tinggi, penanda if j == 0 else '', 0, 0)
                self.cell(0, tinggi, t, 0, 1)
            self.ln(0.4)

    def tabel(self, kolom, baris, warna_kolom=None):
        """kolom: [(judul, lebar, rata)]. baris: list of list teks. warna_kolom: {indeks: fungsi(baris)->rgb}."""
        tinggi = 4.3
        pad = 1.5

        def kepala():
            self.set_font('Helvetica', 'B', 8.5)
            self.set_fill_color(*SURFACE_2)
            self.set_draw_color(*LINE)
            self.set_text_color(*INK_2)
            y = self.get_y()
            self.rect(KIRI, y, LEBAR, 7, 'F')
            x = KIRI
            for judul, lebar, rata in kolom:
                self.set_xy(x + pad, y)
                self.cell(lebar - 2 * pad, 7, _t(judul.upper()), 0, 0, rata)
                x += lebar
            self.line(KIRI, y + 7, KIRI + LEBAR, y + 7)
            self.set_xy(KIRI, y + 7)

        self.pastikan_ruang(20)
        kepala()
        for isi in baris:
            self.set_font('Helvetica', '', 9)
            pecah = [self.baris_teks(t, k[1] - 2 * pad) for t, k in zip(isi, kolom)]
            n = max(len(p) for p in pecah)
            h = n * tinggi + 2 * pad
            if self.get_y() + h > self.h - 20:
                self.add_page()
                kepala()
            y0 = self.get_y()
            x = KIRI
            for i, (p, (judul, lebar, rata)) in enumerate(zip(pecah, kolom)):
                tebal = warna_kolom and i in warna_kolom
                self.set_font('Helvetica', 'B' if tebal or i == 0 else '', 9)
                self.set_text_color(*(warna_kolom[i](isi) if tebal else INK))
                for j, t in enumerate(p):
                    self.set_xy(x + pad, y0 + pad + j * tinggi)
                    self.cell(lebar - 2 * pad, tinggi, t, 0, 0, rata)
                x += lebar
            self.set_draw_color(*LINE)
            self.line(KIRI, y0 + h, KIRI + LEBAR, y0 + h)
            self.set_xy(KIRI, y0 + h)


def buat_lembar_pdf(h, operator_nip=''):
    """h adalah hasil ``_hasil_dari_rec``: rec, inp, result, ex, tanggal, no_reg. Mengembalikan bytes PDF."""
    rec, inp, ex = h['rec'], h['inp'], h['ex']
    tampil = ex['tampil']
    warna = STATUS[tampil]

    pdf = _Lembar(h['no_reg'])
    pdf.add_page()

    # ---------- Judul ----------
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_text_color(*INK)
    pdf.cell(0, 7, _t('LEMBAR HASIL PEMERIKSAAN KELAYAKAN BANTUAN SOSIAL'), 0, 1, 'C')
    pdf.set_font('Helvetica', '', 9.5)
    pdf.set_text_color(*INK_2)
    pdf.cell(0, 5, _t(f"Nomor {h['no_reg']}   |   Diperiksa {h['tanggal']} WIB"), 0, 1, 'C')
    pdf.ln(4)

    # ---------- 1. Identitas ----------
    pdf.judul_bagian(1, 'Identitas keluarga')
    pdf.pasangan([
        ('NIK kepala keluarga', rec.get('nik')),
        ('Nama kepala keluarga', rec.get('nama')),
        ('Desil DTSEN', f"{inp.get('desil_dtsen')}, dipilih petugas"),
        ('Jalur pemeriksaan', inp.get('jalur_sanggahan')),
    ])

    # ---------- 2. Hasil ----------
    pdf.judul_bagian(2, 'Hasil pemeriksaan')
    teks_ringkas = pdf.baris_teks(ex['ringkasan'], LEBAR - 14)
    alasan_cek = ex.get('alasan_cek') or []
    baris_cek = sum(len(pdf.baris_teks('- ' + a, LEBAR - 18)) for a in alasan_cek)
    tinggi_kotak = 8 + 7 + len(teks_ringkas) * 5 + (6 + baris_cek * 4.8 if alasan_cek else 0) + 9
    pdf.pastikan_ruang(tinggi_kotak + 2)
    y0 = pdf.get_y()
    pdf.set_fill_color(*STATUS_SOFT[tampil])
    pdf.set_draw_color(*warna)
    pdf.set_line_width(0.4)
    pdf.rect(KIRI, y0, LEBAR, tinggi_kotak, 'DF')
    pdf.set_fill_color(*warna)
    pdf.rect(KIRI, y0, 2.2, tinggi_kotak, 'F')
    pdf.set_line_width(0.2)
    pdf.set_xy(KIRI + 7, y0 + 5)
    pdf.set_font('Helvetica', 'B', 13)
    pdf.set_text_color(*warna)
    pdf.cell(0, 7, _t(ex['judul_status'].upper()), 0, 1)
    pdf.set_font('Helvetica', '', 10.5)
    pdf.set_text_color(*INK)
    for t in teks_ringkas:
        pdf.set_x(KIRI + 7)
        pdf.cell(0, 5, t, 0, 1)
    if alasan_cek:
        pdf.ln(1.5)
        pdf.set_x(KIRI + 7)
        pdf.set_font('Helvetica', 'B', 9.5)
        pdf.cell(0, 4.8, _t('Kenapa perlu dicek ulang:'), 0, 1)
        pdf.set_font('Helvetica', '', 9.5)
        for a in alasan_cek:
            for j, t in enumerate(pdf.baris_teks(a, LEBAR - 18)):
                pdf.set_x(KIRI + 7)
                pdf.cell(4, 4.8, '-' if j == 0 else '', 0, 0)
                pdf.cell(0, 4.8, t, 0, 1)
    pdf.ln(2)
    pdf.set_x(KIRI + 7)
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*INK_2)
    pdf.cell(0, 5, _t(f"Kesimpulan sistem: model menilai {ex['status_sistem_teks'].lower()} dengan keyakinan {ex['keyakinan_pct']}%."), 0, 1)
    pdf.set_y(y0 + tinggi_kotak + 2)

    # ---------- 3. Rincian kriteria ----------
    pdf.judul_bagian(3, 'Rincian kriteria', butuh=45)
    pdf.paragraf('Data warga dibandingkan dengan syarat. "Wajib" harus terpenuhi semua. "Pertimbangan" hanya menguatkan atau melemahkan.', 9, MUTED)
    pdf.ln(1.5)
    warna_hasil = {'ya': STATUS['layak'], 'plus': STATUS['layak'], 'tidak': STATUS['tolak'], 'minus': STATUS['tolak']}
    kunci_hasil = {k['hasil_teks']: k['hasil'] for k in ex['kriteria']}
    baris = []
    for k in ex['kriteria']:
        nilai = k['nilai'] + (f"\n({k['nilai_detail']})" if k.get('nilai_detail') else '')
        baris.append([k['nama'], k['jenis'], nilai, k['syarat'], k['hasil_teks']])
    pdf.tabel(
        [('Kriteria', 36, 'L'), ('Jenis', 22, 'L'), ('Data warga', 35, 'L'), ('Syarat', 47, 'L'), ('Hasil', 30, 'L')],
        baris,
        {4: lambda r: warna_hasil.get(kunci_hasil.get(r[4]), INK_2)},
    )
    pdf.ln(1.5)
    pdf.paragraf(
        f"Sumber data: semua nilai diisi petugas saat pemeriksaan. Desil DTSEN belum dicocokkan otomatis. "
        f"Batas penghasilan {rupiah(ex['batas_per_kapita'])} per orang adalah 1,35 x garis kemiskinan rujukan model "
        f"{rupiah(ex['gk_model'])}. Sebagai pembanding, garis kemiskinan BPS {ex['gk_bps_periode']} adalah {rupiah(ex['gk_bps'])} per orang per bulan.",
        8.5, MUTED)

    # ---------- 4. Faktor ----------
    pdf.judul_bagian(4, 'Faktor yang paling menentukan', butuh=40)
    pdf.paragraf('Diurutkan dari yang paling berpengaruh pada kesimpulan sistem. Porsi adalah perbandingan antar faktor, bukan peluang.', 9, MUTED)
    pdf.ln(1.5)
    pdf.tabel(
        [('No.', 12, 'L'), ('Faktor', 98, 'L'), ('Pengaruh', 40, 'L'), ('Porsi', 20, 'R')],
        [[str(i), f['label'], f['arah_teks'], f"{f['porsi']}%"] for i, f in enumerate(ex['faktor'], 1)],
        {2: lambda r: STATUS['layak'] if r[2].startswith('Menguat') else STATUS['tolak']},
    )

    # ---------- 5. Langkah ----------
    pdf.judul_bagian(5, 'Apa yang bisa dilakukan')
    pdf.daftar(ex['langkah'], bernomor=True)
    pdf.ln(1)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_text_color(*INK)
    pdf.cell(0, 5.5, _t('Dokumen yang perlu dibawa'), 0, 1)
    pdf.daftar(ex['dokumen'])
    pdf.ln(1)
    pdf.paragraf('Tempat: kantor desa/kelurahan setempat. Usul dan sanggah bansos resmi juga bisa lewat Command Center Kemensos 021-171 (24 jam) atau aplikasi Cek Bansos.', 9.5)

    # ---------- 6. Catatan ----------
    pdf.judul_bagian(6, 'Catatan pemeriksaan')
    pdf.pasangan([
        ('Keterangan warga', rec.get('catatan_sanggahan') or 'Tidak ada'),
        ('Catatan petugas', rec.get('catatan_petugas') or 'Tidak ada'),
    ])

    # ---------- 7. Jejak ----------
    pdf.judul_bagian(7, 'Jejak keputusan')
    nip = rec.get('operator_nip') or operator_nip
    pdf.pasangan([
        ('Tanggal pemeriksaan', f"{h['tanggal']} WIB"),
        ('Diperiksa oleh', f"{rec.get('operator_name') or '-'}" + (f", NIP {nip}" if nip and nip != 'N/A' else '')),
        ('Aturan', ex['versi_aturan']),
        ('Model', ex['versi_model']),
        ('Metode penjelasan', ex['metode_penjelasan']),
        ('Rujukan', ex['rujukan_hukum'].replace('Rujukan yang dicantumkan sistem: ', '') + ' (dicantumkan sistem, belum diverifikasi ke dokumen asli)'),
    ])

    # ---------- Tanda tangan ----------
    pdf.pastikan_ruang(42)
    pdf.ln(6)
    y = pdf.get_y()
    kol = LEBAR / 2
    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(*INK)
    pdf.set_xy(KIRI, y)
    pdf.cell(kol, 5, _t('Pemohon / kepala keluarga,'), 0, 0, 'C')
    pdf.cell(kol, 5, _t('Petugas pemeriksa,'), 0, 1, 'C')
    pdf.ln(17)
    pdf.set_font('Helvetica', 'B', 10)
    pdf.cell(kol, 5, _t(rec.get('nama') or ''), 0, 0, 'C')
    pdf.cell(kol, 5, _t(rec.get('operator_name') or ''), 0, 1, 'C')
    pdf.set_font('Helvetica', '', 9)
    pdf.set_text_color(*INK_2)
    pdf.cell(kol, 4.5, _t(f"NIK {rec.get('nik')}"), 0, 0, 'C')
    pdf.cell(kol, 4.5, _t(f"NIP {nip}" if nip and nip != 'N/A' else ''), 0, 1, 'C')

    pdf.ln(4)
    pdf.paragraf('Lembar ini bukan surat keputusan. Penetapan penerima bansos tetap mengikuti mekanisme resmi Kementerian Sosial.', 8.5, MUTED)

    out = pdf.output(dest='S')
    return out.encode('latin-1') if isinstance(out, str) else bytes(out)
