# DESIGN.md · Sistem Desain NALAR

Status: **draf untuk disetujui** (belum ada kode yang diubah).
Cabang: `redesign/ui-ux`.

Dokumen ini menjelaskan bahasa visual NALAR setelah redesign. Setiap pilihan dikaitkan ke tiga pengguna NALAR:
petugas desa/kelurahan, warga (termasuk lansia), dan pengambil kebijakan.

Satu prinsip memandu semuanya: **NALAR adalah alat untuk menjelaskan keputusan.** Kalau sebuah elemen tidak membantu
petugas menjelaskan, atau tidak membantu warga memahami, elemen itu tidak perlu ada.

---

## 1. Dari mana arah desain ini berasal

Saya menjalankan skill `ui-ux-pro-max` (v2.15.0) dengan kata kunci *government public service, social welfare, trust,
transparency, data-dense dashboard, accessible*. Ringkasan rekomendasinya dan apa yang saya ambil:

| Rekomendasi skill | Diambil? | Alasan |
|---|---|---|
| Gaya **Accessible & Ethical** (kontras tinggi, teks 16px+, fokus keyboard jelas, target 44px, hormati *reduced motion*) | Ya, jadi fondasi | Paling cocok untuk warga lansia dan HP murah |
| Gaya **Data-Dense Dashboard** (tabel sortir, *sticky header*, padding rapat 8 sampai 12px) | Ya, khusus layar petugas dan admin | Petugas butuh banyak baris dalam satu layar |
| Palet *Government/Public Service*: navy `#0F172A` + biru `#0369A1` + netral slate | Sebagian | Netral slate dingin saya pakai. Biru aksen saya ganti ke biru yang lebih dalam dan lebih "dinas" agar tidak terasa seperti SaaS |
| Font **Atkinson Hyperlegible** | Ya, versi **Next** + **Mono** | Lihat bagian 3 |
| Pola halaman *Minimal Single Column* dengan hero dan CTA besar | **Ditolak** | Itu pola landing page. NALAR adalah alat kerja, jadi beranda publik dibuat sebagai halaman layanan biasa, bukan hero |
| Font pasangan *Fira Code + Fira Sans* untuk dashboard | Ditolak | Terlalu "teknis/developer" dan tidak membantu pembaca awam |

---

## 2. Warna

Palet sengaja dibatasi: **satu warna utama, satu keluarga netral dingin, tiga warna status**. Warna tidak pernah
menjadi satu-satunya penanda. Setiap status selalu berupa **ikon + teks + warna**.

### 2.1 Warna utama dan netral

| Token | Hex | Peran | Kontras |
|---|---|---|---|
| `--color-primary` | `#1B4F8A` | Tombol utama, tautan, tab aktif, penanda "Aturan" | 8,29 : 1 di putih |
| `--color-primary-hover` | `#153E6E` | Hover/tekan tombol utama | |
| `--color-primary-soft` | `#EAF1F8` | Latar baris terpilih, latar tag "Aturan" | teks primer 7,28 : 1 |
| `--color-ink` | `#0F172A` | Teks utama, judul | 16,6 : 1 di kanvas |
| `--color-ink-2` | `#334155` | Teks sekunder, isi tabel | 10,35 : 1 |
| `--color-muted` | `#526075` | Keterangan, label meta, sumber data | 5,95 : 1 di kanvas |
| `--color-canvas` | `#F5F7FA` | Latar halaman | |
| `--color-surface` | `#FFFFFF` | Panel, tabel, formulir | |
| `--color-line` | `#D5DCE5` | Garis pemisah (dekoratif) | |
| `--color-line-strong` | `#8794A8` | Batas input dan kontrol form | 3,07 : 1 (memenuhi 1.4.11) |
| `--color-focus` | `#0B3B70` | Cincin fokus keyboard 3px | 11,2 : 1 |

Kenapa biru tua dan netral dingin? Biru tua membaca sebagai "lembaga" tanpa harus memakai merah-putih atau emas yang
mudah jadi dekoratif. Netral dingin (slate) membuat hijau, merah, dan kuning status lebih menonjol karena tidak
bersaing dengan latar yang hangat. Palet lama (krem, amber, ungu, emerald, rose sekaligus) membuat hampir semua
kotak terasa penting, jadi tidak ada yang benar-benar menonjol.

### 2.2 Warna status (semantik)

| Status | Ikon (Lucide) | Teks | Latar | Garis | Kapan dipakai |
|---|---|---|---|---|---|
| **Layak** | `circle-check` | `#146C2E` | `#E8F5EC` | `#9FD3AE` | Kesimpulan sistem layak |
| **Tidak layak** | `circle-x` | `#B42318` | `#FDECEA` | `#F2B8B5` | Kesimpulan sistem tidak layak |
| **Perlu verifikasi** | `triangle-alert` | `#8A4B00` | `#FFF4E0` | `#F0C27A` | Keputusan belum bisa dipegang tanpa cek petugas (aturannya di bagian 6) |
| **Belum terverifikasi** (data) | `circle-dashed` | `#526075` | `#FFFFFF` | garis **putus-putus** `#8794A8` | Satu nilai data yang belum dicocokkan ke sumber resmi |

Semua pasangan teks/latar di atas lolos 4,5 : 1 (layak 5,82, tidak layak 5,75, perlu verifikasi 6,24). Garis
putus-putus untuk "belum terverifikasi" adalah penanda bentuk, sehingga tetap terbaca oleh pengguna buta warna
dan saat dicetak hitam-putih.

### 2.3 Penanda jenis informasi: Data, Aturan, Kesimpulan

Masalah inti NALAR lama: narasi mencampur fakta, aturan, dan kesimpulan model dalam satu paragraf. Di sistem baru,
ketiganya punya penanda tetap:

| Jenis | Label | Ikon | Gaya |
|---|---|---|---|
| Fakta data warga | **Data** | `database` | Tag netral, teks `--color-ink-2` |
| Aturan / syarat | **Aturan** | `scale` | Tag `--color-primary-soft`, teks primer |
| Kesimpulan sistem | **Kesimpulan sistem** | `cpu` | Tag putih bergaris tebal, teks `--color-ink` |

Di tabel kriteria, ketiganya juga dipisah per **kolom**, jadi petugas bisa menunjuk dengan jari: "ini data Bapak,
ini syaratnya, ini hasilnya."

---

## 3. Tipografi

**Atkinson Hyperlegible Next** untuk semua teks, **Atkinson Hyperlegible Mono** untuk NIK, nomor registrasi, dan kode.

Alasan:
- Dirancang Braille Institute untuk pembaca dengan penglihatan rendah. Ini relevan untuk warga lansia dan untuk
  layar HP murah yang buram.
- Huruf yang sering tertukar dibuat berbeda jelas: `I l 1`, `0 O`, `5 S`, `8 B`. Penting untuk NIK 16 digit yang
  sering dibacakan ulang di meja pelayanan.
- Punya karakter (bentuk huruf agak "ngotot" dan ramah), jadi tidak terasa generik seperti Inter/Roboto.
- Saya cek langsung file font-nya: mendukung fitur OpenType `tnum` (angka tabular), variabel `wght` 200 sampai 800,
  dan file latin hanya sekitar 34 KB.
- Font di-*host* sendiri (woff2, subset latin + latin-ext) dengan `font-display: swap`. Tidak bergantung ke Google
  Fonts saat koneksi desa lambat.

Angka di tabel, rupiah, persentase, dan tanggal selalu memakai `font-variant-numeric: tabular-nums` agar kolom
rata dan mudah dibandingkan.

Fraunces (serif editorial) dan Plus Jakarta Sans dilepas. Fraunces memberi kesan brosur/majalah, bukan alat kerja.

### Skala (basis 16px, rasio sekitar 1,2)

| Token | Ukuran / tinggi baris | Bobot | Dipakai untuk |
|---|---|---|---|
| `--text-display` | 36 / 44 | 700 | Status di mode "Jelaskan ke warga" |
| `--text-h1` | 30 / 38 | 700 | Judul halaman |
| `--text-h2` | 24 / 32 | 700 | Judul bagian |
| `--text-h3` | 20 / 28 | 650 | Sub-bagian, judul panel |
| `--text-lg` | 18 / 28 | 400 | Kalimat ringkasan keputusan |
| `--text-base` | 16 / 24 | 400 | Teks isi, label form, tombol |
| `--text-sm` | 14 / 20 | 400 sampai 600 | Isi tabel padat, keterangan, sumber data |
| `--text-xs` | 12 / 16 | 600 | Hanya label tag dan header kolom huruf kapital. Tidak untuk kalimat |

Aturan keras: **tidak ada kalimat di bawah 14px.** Versi lama memakai 10 sampai 11px di lebih dari 120 tempat.
Mode "Jelaskan ke warga" memakai basis **20px** dan status 36px.

---

## 4. Spasi, radius, bayangan, gerak

**Spasi** (kelipatan 4px): `4, 8, 12, 16, 24, 32, 48, 64`. Token `--space-1` sampai `--space-8`.
Layar petugas memakai rapat (`12` sampai `16` di dalam panel, baris tabel 44px). Layar warga memakai lega (`24` sampai `32`).

**Radius**: `--radius-sm: 4px` untuk input, tombol, tag. `--radius-md: 8px` untuk panel. `999px` hanya untuk
lencana status kecil. Tidak ada sudut 16 sampai 24px seperti versi lama.

**Bayangan**: default **tidak ada**. Panel dipisah dengan garis 1px. Satu bayangan tipis
(`0 1px 2px rgb(15 23 42 / .08)`) hanya untuk header lengket dan menu yang mengambang.

**Kartu**: dipakai hemat. Informasi tabular masuk tabel, informasi berurutan masuk daftar. Kartu hanya untuk
satu objek yang berdiri sendiri (misalnya ringkasan status).

**Gerak**: 150ms untuk hover/fokus, 200ms untuk buka-tutup panel. Tidak ada animasi `pulse`, `translateY` saat hover,
atau gradien. Semua gerak dimatikan bila `prefers-reduced-motion: reduce`.

---

## 5. Komponen

| Komponen | Keterangan singkat |
|---|---|
| **Bilah purwarupa** | Strip tipis di atas header: "Purwarupa penelitian. Bukan layanan resmi pemerintah." Jujur ke penguji dan ke siapa pun yang membuka tautan |
| **Header** | Logo teks NALAR, 4 sampai 5 menu, nama petugas di menu akun. Di HP jadi tombol "Menu" berlabel teks, bukan ikon saja |
| **Tombol** | Utama (biru padat), Sekunder (garis), Teks. Tinggi minimal 44px. Label kata kerja yang jelas: "Periksa kelayakan", "Cetak penjelasan" |
| **Field form** | Label di atas (tersambung `for`/`id`), teks bantuan di bawah label, pesan galat di dekat field dengan ikon. Tidak ada label huruf kapital kecil |
| **Lencana status** | Ikon + teks + warna. Tiga varian: layak, tidak layak, perlu verifikasi |
| **Panel status keputusan** | Lencana besar + kalimat ringkasan manusiawi + 1 baris jejak (tanggal, petugas) |
| **Tabel kriteria** | Kolom: Kriteria · Data warga · Syarat · Hasil (ikon + teks) · Sumber. Di HP berubah jadi daftar bertumpuk per kriteria, bukan tabel yang digulir ke samping |
| **Daftar faktor penentu** | Diurutkan dari pengaruh terbesar. Batang horizontal HTML/CSS dengan angka di samping, kalimat bahasa manusia di bawahnya. Menggantikan grafik Chart.js |
| **Panel "Apa yang bisa dilakukan"** | Langkah bernomor: cara sanggah/perbarui data, dokumen yang dibawa, tempat datang, kontak |
| **Jejak keputusan** | Daftar definisi: tanggal, versi aturan, model, petugas, NIP, nomor registrasi |
| **Catatan kualitas data** | Kotak bergaris putus-putus: "Data aset belum terverifikasi. Nilai ini diisi petugas dan belum dicocokkan dengan DTSEN." |
| **Tag jenis informasi** | Data / Aturan / Kesimpulan sistem (bagian 2.3) |
| **Tabel data** | Header lengket, sortir per kolom (tombol di header dengan `aria-sort`), filter teks + filter status, angka rata kanan tabular, baris 44px |
| **Skeleton** | Kotak abu-abu statis seukuran konten (tanpa kilau berlebihan) saat memuat hasil |
| **Empty state** | Kalimat apa yang terjadi + satu tombol tindakan. Tanpa ilustrasi besar |
| **Error state** | Apa yang gagal, apakah data aman, dan apa yang bisa dicoba. Bahasa sopan, tanpa kode galat mentah |
| **Notifikasi** | Pesan sukses/galat muncul di bawah header dalam alur halaman (`role="status"`), bukan melayang menutupi konten |

**Ikon**: satu set saja, **Lucide** (lisensi ISC), sebagai *sprite* SVG inline berisi sekitar 25 ikon yang benar-benar
dipakai. Tidak lagi memuat seluruh pustaka Lucide (sekitar 500 KB) dari unpkg. Tidak ada emoji di UI maupun di status data.

---

## 6. Aturan konten dan kejujuran

- Semua teks UI dalam Bahasa Indonesia yang sopan dan tidak menghakimi. Contoh: "Belum memenuhi syarat" lebih baik
  dari "DITOLAK". "Penghasilan per orang di atas batas" lebih baik dari "Keluarga mampu".
- Kalimat ringkasan selalu menyebut **satu alasan utama** dulu, lalu rincian di tabel.
- Angka rupiah memakai format Indonesia: `Rp1.200.000`, bukan `Rp 1,200,000`.
- **Status "Perlu verifikasi"** (usulan, butuh persetujuan): ditampilkan di atas kesimpulan sistem bila salah satu
  terjadi: (a) ada selisih data DTSEN dengan kondisi lapangan, (b) keyakinan model di bawah 70%, atau (c) pembacaan
  aturan dan kesimpulan model berbeda arah. Kesimpulan sistem tetap ditampilkan apa adanya di bawahnya. Logika
  penilaian tidak berubah.
- **Ketidakpastian ditampilkan, bukan disembunyikan.** Di purwarupa ini semua data diisi petugas, jadi setiap
  nilai diberi sumber "Diisi petugas saat survei" dan tanda "belum dicocokkan dengan data resmi".
- **Rujukan garis kemiskinan**: model NALAR dilatih memakai Rp550.000/kapita/bulan (data sintetis). Angka resmi BPS
  terbaru adalah Rp669.235/kapita/bulan (Maret 2026). UI akan menulis keduanya dengan jujur, tanpa mengubah logika.

---

## 7. Cetak dan mode "Jelaskan ke warga"

- `@media print` khusus: A4 potret, margin 15mm, header/menu/tombol disembunyikan, warna status tetap ada tapi
  selalu disertai ikon dan teks, tautan dicetak sebagai teks.
- Mode warga: basis 20px, status 36px, maksimal 1 halaman A4, struktur tetap:
  1. Hasil (layak / belum memenuhi syarat / perlu dicek ulang) dalam satu kalimat.
  2. "Kenapa?" maksimal 3 alasan, bahasa sehari-hari, tanpa istilah seperti LIME, desil, atau probabilitas.
  3. "Apa yang bisa Bapak/Ibu lakukan?" langkah bernomor, dokumen yang dibawa, alamat/jam layanan.
  4. Kaki halaman: tanggal, nama petugas, nomor registrasi, kode QR opsional (tahap berikutnya).
- Disimpan sebagai PDF lewat dialog cetak peramban, dan tetap tersedia PDF dari server yang sudah ada.

---

## 8. Teknis

- Tetap Flask + Jinja + Tailwind. Tailwind **dikompilasi** saat pengembangan (Tailwind CLI v3) menjadi satu file
  `public/static/css/app.css` yang ikut di-*commit*. Tidak lagi memakai Tailwind Play CDN yang menyusun CSS di
  peramban (berat, lambat, dan tidak dianjurkan untuk produksi). Deploy Vercel tidak berubah karena CSS sudah jadi.
- Token desain ditulis sebagai CSS variables di `tokens.css` lalu dipetakan ke `tailwind.config.js`
  (misalnya `bg-surface`, `text-ink`, `text-status-layak`). Tidak ada hex di template.
- Chart.js dilepas. Batang faktor dan rekap dibuat dengan HTML/CSS, sehingga terbaca pembaca layar dan tercetak rapi.
- Target berat halaman petugas di bawah 150 KB (tanpa data), turun dari sekitar 1,2 MB JS pihak ketiga hari ini.
- Diuji di 375, 768, 1280px. Audit axe-core dan Lighthouse aksesibilitas sebelum dan sesudah.

---

## Sumber

- Skill `ui-ux-pro-max` v2.15.0 (`.claude/skills/ui-ux-pro-max`), keluaran `--design-system`, `--domain style`, `color`, `typography`.
- Garis Kemiskinan Maret 2026 Rp669.235/kapita/bulan: rilis BPS 5 Agustus 2026, dikutip
  [CNBC Indonesia](https://www.cnbcindonesia.com/news/20260805123045-4-756741/bps-garis-kemiskinan-ri-naik-jadi-rp-669235-kapita-per-bulan)
  dan [Kontan](https://nasional.kontan.co.id/news/garis-kemiskinan-naik-433-pada-maret-2026-pengeluaran-minimum-rp-669000).
  Rilis resmi: [bps.go.id](https://www.bps.go.id/id/pressrelease/2026/08/05/2594/in-march-2026--the-percentage-of-the-poor-population-decreased-to-8-07--percent-.html).
- Atkinson Hyperlegible Next & Mono: Braille Institute, SIL Open Font License, via Google Fonts.
- Lucide Icons, lisensi ISC.
- Rujukan rasa: GOV.UK Design System (pola status, tombol, panel konfirmasi).
