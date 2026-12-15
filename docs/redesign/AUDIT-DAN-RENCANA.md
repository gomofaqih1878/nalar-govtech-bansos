# Audit UI/UX NALAR dan Rencana Redesign per Halaman

Tanggal audit: 15 Desember 2026. Basis: `main` @ `58da752`. Aplikasi dijalankan lokal, semua halaman dibuka di
Chromium (1280px dan 375px), 21 tes `test_app.py` lolos. Screenshot "sebelum" ada di `docs/redesign/before/`.

## 1. Peta aplikasi sekarang

Stack: Flask + Jinja, Tailwind **Play CDN** (CSS disusun di peramban), Lucide dari unpkg (pustaka penuh), Chart.js
dari jsDelivr, Google Fonts (Fraunces + Plus Jakarta Sans). Logika di `model_service.py` (Random Forest 100 pohon +
LIME + aturan keras ASN/TNI/POLRI), data di SQLite/Supabase (`db_service.py`).

| Rute | Isi | Siapa |
|---|---|---|
| `/` publik | Hero "Keadilan Bantuan Sosial Berbasis AI", 3 kartu pilar, portal terkunci, 5 tombol demo login, 3 kartu info warga, CTA gelap | Pengunjung |
| `/` petugas | Bilah mode petugas, 4 tombol skenario demo, formulir (kiri) + hasil (kanan): status + keyakinan, ringkasan, 4 kartu narasi, sengketa DTSEN, batas perubahan, grafik LIME, kutipan berita acara, tombol "Cetak SK" | Petugas |
| `/verifikasi` | **Salinan hampir identik** dari `/` petugas. Tidak ada di menu | |
| `/login` | Form + daftar akun jabatan | Petugas |
| `/massal` | Unggah CSV, rekap, tabel 50 baris pratinjau | Petugas/supervisor |
| `/simulasi` | Slider kuota, 5 kartu KPI, tabel 15 prioritas | Kebijakan |
| `/audit` | Benchmark RF vs pohon tunggal, bobot fitur, dasar hukum, log aktivitas | Kebijakan/auditor |

Alur petugas sekarang: masuk → beranda → **ketik ulang seluruh data warga** di formulir → hasil muncul di kolom
kanan (tanpa URL sendiri) → unduh PDF "SK". Tidak ada cara mencari warga yang pernah diperiksa, tidak ada halaman
hasil yang bisa dibuka ulang atau dibagikan, dan tidak ada lembar penjelasan untuk warga.

## 2. Masalah paling parah (urut dari yang paling penting)

1. **Penjelasan mencampur fakta, aturan, dan kesimpulan.** Hasil berupa 6 blok paragraf rata kanan-kiri. Tidak ada
   satu pun tempat yang menunjukkan "data warga X, syaratnya Y, maka terpenuhi/tidak". Petugas harus membaca ratusan
   kata untuk menemukan alasan utama.
2. **Faktor penentu tampil dalam bahasa mesin.** Grafik LIME menampilkan label mentah seperti
   `Pekerjaan <= 0.00`, `2.00 < Kondisi Rumah <= 3.00`, `1073211.75 < Pendapatan <= 1555711.00`. Angka `0.00` dan
   `3.00` adalah **kode kategori hasil LabelEncoder**, bukan data warga. Ini merusak inti NALAR: penjelasannya tidak
   bisa dipertanggungjawabkan ke orang awam. Warna hijau/merah adalah satu-satunya penanda arah.
3. **Tidak ada alur "cari warga → lihat hasil → cetak".** Hasil hanya hidup di memori halaman. Begitu halaman
   dimuat ulang, hilang. Padahal `verification_records` sudah tersimpan di database, hanya tidak pernah ditampilkan.
4. **Tidak ada lembar penjelasan untuk warga.** Satu-satunya keluaran cetak adalah PDF "Surat Keputusan" yang memakai
   bahasa administrasi dan kop lembaga. Tidak ada versi bahasa awam, huruf besar, satu halaman.
5. **Ketidakpastian disembunyikan.** Semua data adalah isian petugas, tapi UI menyebutnya "kondisi riil" dan
   "terbukti". Persentase "Tingkat Keyakinan AI" tampil tanpa penjelasan. Tidak ada status "perlu verifikasi".
6. **Klaim berlebihan dan berisiko.** "Dokumen resmi berkekuatan hukum", "TTE Resmi", "kop Kemensos RI" pada sebuah
   purwarupa skripsi. Ini bisa disalahpahami sebagai dokumen negara asli.
7. **Rujukan angka usang tanpa penanda.** Narasi menyebut "garis kemiskinan standar pemerintah (Rp 550.000)". Angka
   resmi BPS Maret 2026 adalah Rp669.235/kapita/bulan. Logika tidak perlu diubah sekarang, tapi UI wajib jujur soal
   angka mana yang dipakai model.
8. **Aksesibilitas gagal di dasar.** axe-core (WCAG 2.1 A/AA): `/` petugas 15 pelanggaran (2 `label` kritis,
   5 `select-name` kritis, 8 kontras), `/audit` 43 kontras + 1 region tidak bisa difokus, `/login` 6 kontras,
   `/simulasi` 1 label kritis + 8 kontras. Lebih dari 120 teks berukuran 10 sampai 11px. Tombol skenario dan
   "Keluar" setinggi ±28px (di bawah 44px). Label form tidak tersambung ke input.
9. **Berat untuk koneksi desa.** ±1,2 MB JavaScript pihak ketiga sebelum halaman tampil benar (Tailwind Play CDN
   menyusun CSS di peramban, Lucide penuh ±527 KB, Chart.js ±222 KB). Kalau CDN lambat atau diblokir, halaman tampil
   tanpa gaya sama sekali.
10. **Mobile tidak dipikirkan untuk tugas utama.** Di 375px, hasil keputusan baru muncul setelah ±3.500px formulir,
    total halaman ±7.100px. Status tidak terlihat "sekali pandang".
11. **Kepadatan dan hierarki kacau.** Hampir semua blok berupa kartu bersudut 16 sampai 24px dengan latar berbeda
    (amber, emerald, rose, ungu, krem). Karena semua tampak penting, tidak ada yang menonjol. Ada emoji di tombol
    dan status (📜, 🚨, ⛔, ✅).
12. **Konten ganda dan jargon.** `/verifikasi` duplikat `/`. Istilah campur Inggris (*exclusion error*, *buffer
    pool*, *Right to Contest*, *Human-in-the-Loop*), metafora pemasaran ("Musyawarah 100 Sudut Pandang").
    Rupiah ditulis format Inggris (`Rp 1,200,000`).

## 3. Rencana per halaman

Urutan pengerjaan = urutan commit. Setiap butir satu atau beberapa commit kecil.

### 0. Fondasi (tanpa mengubah tampilan halaman dulu)
- Tambah `tokens.css`, `tailwind.config.js`, `package.json` (skrip `build:css`), hasil `public/static/css/app.css`.
- Font Atkinson Hyperlegible Next + Mono di-*host* sendiri. Sprite SVG Lucide berisi ikon yang dipakai saja.
- `base.html` baru: bilah purwarupa, tautan "Lewati ke konten", header ringkas, notifikasi dalam alur, footer tipis.

### 1. Halaman hasil kelayakan (prioritas utama) · rute baru `/hasil/<id>`
Urutan isi, persis sesuai brief:
1. **Status tegas** (Layak / Belum memenuhi syarat / Perlu verifikasi) + satu kalimat, contoh
   "Belum memenuhi syarat karena kepala keluarga berstatus PNS/TNI/POLRI."
2. **Faktor penentu** paling berpengaruh di atas, diurutkan dari pengaruh LIME terbesar, label diterjemahkan ke
   bahasa manusia ("Daya listrik 450 VA (bersubsidi)", bukan `Daya Listrik <= 450.00`).
3. **Tabel kriteria**: Kriteria · Data warga · Syarat · Hasil · Sumber, dengan tag Data/Aturan/Kesimpulan.
4. **Apa yang bisa dilakukan**: sanggah/perbarui data, dokumen, tempat datang, kontak.
5. **Jejak keputusan**: tanggal, versi aturan, model, petugas, NIP, nomor registrasi.
- Tindakan: "Jelaskan ke warga" (buka mode cetak), "Unduh PDF", "Salin tautan".
- Detail teknis (probabilitas, LIME mentah, berita acara) dipindah ke bagian lipat "Rincian teknis untuk auditor".

### 2. Mode "Jelaskan ke warga" · rute baru `/hasil/<id>/warga`
Satu halaman A4, huruf 20px, tanpa jargon, struktur di DESIGN.md bagian 7. Tombol "Cetak / Simpan PDF".

### 3. Cari warga · rute baru `/cari` (beranda petugas)
Kotak cari NIK/nama (fokus otomatis), tabel pemeriksaan terakhir (tanggal, NIK, nama, status ikon+teks, petugas),
sortir + filter status, header lengket. Klik baris → `/hasil/<id>`. Tombol "Periksa warga baru".

### 4. Periksa kelayakan (formulir) · `/periksa`
Satu kolom, dikelompokkan dalam `fieldset`: Identitas, Data DTSEN, Ekonomi, Rumah & listrik, Catatan.
Label tersambung, teks bantuan, galat di dekat field, peringatan aturan (ASN, listrik ≥1.300 VA) muncul sebagai
"Aturan" sebelum dikirim. Setelah kirim → pindah ke `/hasil/<id>`. Skenario demo dipindah ke menu kecil
"Isi contoh untuk demo". `/verifikasi` dialihkan ke sini.

### 5. Beranda publik `/`
Tanpa hero. Judul biasa "Informasi status bantuan sosial", penjelasan singkat apa itu NALAR, **apa yang perlu warga
lakukan** (datang ke kantor desa, bawa KTP & KK, hotline 1500-299), lalu tautan masuk petugas. Tombol demo
login dipindah ke `/login` dalam bentuk tabel kecil berlabel "Akun demo untuk penguji".

### 6. Masuk `/login`
Form sederhana, label jelas, galat di dekat field, tabel akun demo.

### 7. Unggah massal `/massal`
Zona unggah dengan instruksi kolom dalam tabel, validasi sebelum proses, skeleton saat memproses, ringkasan angka
(tabular), tabel hasil dengan sortir/filter/sticky header, status ikon+teks (emoji dibuang), ekspor CSV.

### 8. Simulasi kuota `/simulasi`
Untuk pengambil kebijakan. Slider + input angka (aksesibel keyboard), ringkasan 4 angka dengan rupiah format
Indonesia, penjelasan "skor ambang" dalam kalimat, tabel prioritas dan antrean cadangan.

### 9. Audit & riwayat `/audit`
Dipisah jadi: (a) **Rekap pola alasan** (berapa yang tidak layak karena ASN, listrik, penghasilan per orang, dll.),
(b) Kinerja model dalam bahasa netral tanpa metafora pemasaran, (c) Dasar aturan dengan tautan sumber,
(d) Riwayat aktivitas sebagai tabel data penuh.

### 10. Verifikasi akhir
Screenshot sebelum/sesudah di 375/768/1280, alur petugas cari → hasil → cetak, cek daftar "JANGAN AI SLOP",
axe-core + Lighthouse, tes `test_app.py`.

## 4. Perubahan di luar tampilan yang perlu persetujuan

Brief melarang mengubah logika penilaian atau struktur data tanpa izin. Agar halaman hasil dan mode warga bisa
dibuat, saya perlu perubahan **tambahan** berikut. Tidak ada satu pun yang mengubah cara skor dan status dihitung.

| # | Perubahan | Kenapa perlu |
|---|---|---|
| A | Rute baru `/cari`, `/hasil/<id>`, `/hasil/<id>/warga`, `/periksa`. `/api/predict` ikut mengembalikan `record_id`. `/verifikasi` dialihkan | Hasil butuh URL tetap agar bisa dicari, dibuka ulang, dicetak, dibagikan |
| B | Kolom baru `desil_dtsen` dan `catatan_petugas` di `verification_records` (SQLite `ALTER TABLE ADD COLUMN`, `supabase_schema.sql` diperbarui) | Tanpa ini, penjelasan sengketa DTSEN tidak bisa direkonstruksi saat hasil dibuka ulang |
| C | Fungsi baru di `model_service.py` yang menyusun penjelasan terstruktur: baris kriteria (nilai, syarat, terpenuhi, sumber), faktor penentu berlabel manusia (menerjemahkan kode `LabelEncoder` kembali ke nama kategori), dan tanda "perlu verifikasi". Fungsi lama tidak disentuh | Tabel kriteria dan faktor penentu butuh data terstruktur, bukan paragraf |
| D | Status tampilan **"Perlu verifikasi"** dengan aturan di DESIGN.md bagian 6 (selisih DTSEN, keyakinan < 70%, atau aturan vs model beda arah) | Brief meminta tiga status. Model hanya punya dua. Ini lapisan tampilan, status asli tetap tercatat |
| E | Teks jujur: bilah "Purwarupa penelitian", "Surat Keputusan Resmi" diganti "Lembar hasil pemeriksaan", hapus klaim "berkekuatan hukum/TTE" di UI. PDF server ikut disesuaikan bila disetujui | Mencegah purwarupa disangka dokumen negara asli |
| F | Tambah Node (dev saja) untuk kompilasi Tailwind. CSS hasil ikut di-*commit*, deploy tidak berubah | Menggantikan Tailwind Play CDN |

Catatan untuk "Syarat" di tabel kriteria: Random Forest tidak punya ambang tunggal per kriteria. Syarat yang
ditampilkan diambil dari aturan yang memang dipakai untuk membentuk label data latih NALAR
(`ensure_dataset`): penghasilan per orang ≤ 1,35 × Rp550.000, daya listrik ≤ 900 VA, bukan ASN/TNI/POLRI,
serta arah pengaruh rumah dan tanggungan. UI akan menyebutnya "aturan rujukan" dan memisahkannya dari
"kesimpulan sistem", supaya tidak ada klaim bahwa model memakai ambang itu persis.
