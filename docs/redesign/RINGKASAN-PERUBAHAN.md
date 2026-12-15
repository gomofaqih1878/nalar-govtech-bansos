# Ringkasan perubahan redesign NALAR

Cabang: `redesign/ui-ux`. Acuan desain: [`DESIGN.md`](../../DESIGN.md). Audit awal dan rencana: [`AUDIT-DAN-RENCANA.md`](AUDIT-DAN-RENCANA.md).

Tangkapan layar ada di `docs/redesign/before/` (sebelum) dan `docs/redesign/after/` (sesudah, desktop 1280 px dan HP 375 px). Contoh lembar warga siap cetak: `docs/redesign/after/lembar-warga-contoh.pdf` (1 halaman A4).

## Yang berubah per halaman

| Halaman | Sebelum | Sesudah |
|---|---|---|
| Beranda publik `/` | Hero "Keadilan Bantuan Sosial Berbasis AI", deretan kartu fitur, klaim "Portal resmi". | Halaman layanan biasa: apa itu NALAR, tiga langkah, tombol masuk petugas, Command Center Kemensos 021-171. Label purwarupa di setiap halaman. |
| Masuk `/login` | Kartu besar dengan bayangan. | Formulir berlabel jelas, tabel akun demo. Alamat `next` dibatasi ke tautan internal. |
| Cari warga `/cari` (baru) | Belum ada. Petugas langsung masuk ke formulir panjang. | Pencarian NIK atau nama, tabel bisa diurutkan dengan header lengket, keadaan kosong yang jelas. Menjadi halaman awal petugas. |
| Periksa baru `/periksa` | Formulir dan hasil berdempet dalam satu layar, select tanpa label, toast. | Satu kolom bergrup (identitas, data DTSEN, kondisi keluarga, catatan petugas). Ringkasan galat di atas, pesan galat per kolom, catatan aturan langsung (PNS dan listrik), hitungan per orang. `/verifikasi` dialihkan ke sini. |
| Hasil `/hasil/<id>` (baru) | Hasil muncul di panel kanan dalam paragraf panjang. Label LIME berisi kode angka. | Urutan sesuai brief: status tegas dengan ringkasan satu kalimat, faktor penentu teratas, rincian kriteria (data warga, syarat, hasil, sumber), apa yang bisa dilakukan, jejak keputusan. Tanda Data, Aturan, Kesimpulan sistem. Status ketiga "Perlu verifikasi petugas" bila DTSEN berbeda, keyakinan di bawah 70%, atau aturan dan model tidak sepakat. Rincian teknis dilipat untuk auditor. |
| Jelaskan ke warga `/hasil/<id>/warga` (baru) | Belum ada. | Satu lembar berhuruf besar, bahasa sederhana, maksimal tiga alasan, langkah berikutnya, dokumen yang perlu dibawa. Muat satu halaman A4 saat dicetak. |
| Unggah massal `/massal` | Kontras rendah, tanpa keadaan memuat atau galat. | Area tarik berkas dengan label, daftar kolom wajib, skeleton saat memproses, ringkasan angka, filter, tabel bisa diurutkan, catatan DTSEN dalam bahasa awam. |
| Simulasi kuota `/simulasi` | Grafik Chart.js dari CDN. | Isian angka dan penggeser, ringkasan, tabel penerima dan daftar tunggu. Tanpa pustaka luar. |
| Rekap dan audit `/audit` | 43 temuan kontras, istilah teknis. | Rekap pola alasan keputusan, tabel aturan dengan catatan jujur soal garis kemiskinan, kinerja model dalam bahasa netral, riwayat aktivitas yang bisa difilter. |
| PDF unduhan | Berjudul seperti SK resmi, titik dua tidak sejajar, bagian D hilang, tanggal berbahasa Inggris, klaim "diterbitkan sah". | Disusun ulang dari penjelasan yang sama dengan halaman hasil: identitas, kotak status, tabel kriteria, faktor penentu, langkah dan dokumen, catatan, jejak keputusan, tanda tangan pemohon dan petugas. Dua halaman A4, bernomor halaman, berlabel purwarupa. |

Fondasi: Tailwind dikompilasi (bukan Play CDN), token warna di CSS variable, font Atkinson Hyperlegible Next dan Mono disimpan sendiri, ikon Lucide sebagai sprite SVG, `@media print`, favicon.

## Hasil pengujian

- `python -m unittest test_app`: 26 dari 26 lulus (sebelumnya 21, ditambah 5 tes alur baru).
- axe-core (WCAG 2.0/2.1 A dan AA): 0 pelanggaran di 12 halaman (beranda, masuk, cari, periksa, 4 jenis hasil, lembar warga, massal, simulasi, audit). Sebelum redesign: 83 temuan, termasuk 8 kritis (select dan input tanpa label).
- Lighthouse (mobile dan desktop): Aksesibilitas 100 di semua halaman, Performa 100 (audit versi HP 99), Praktik terbaik 100 setelah favicon ditambahkan (diuji ulang di beranda). Bobot halaman 92 sampai 237 KiB.
- Alur utama diuji otomatis di 375, 768, dan 1280 px: petugas masuk, isi formulir, lihat hasil dan alasan, buka lembar warga, cetak ke PDF.

## Yang belum selesai dan saran berikutnya

1. Di Vercel, SQLite disimpan di `/tmp` yang tidak dibagi antar server. Tautan hasil, Jelaskan ke warga, dan PDF sekarang membawa salinan data yang ditandatangani (`?k=`) sehingga tetap bisa dibuka di server mana pun. Daftar di halaman Cari warga tetap hanya berisi data server yang sedang melayani. Untuk pemakaian nyata, riwayat sebaiknya dibaca dari Supabase. Salinan di tautan ditandatangani tetapi tidak dienkripsi, jadi tautan berisi NIK dan nama. Jangan bagikan tautan ke luar petugas.
2. Model dilatih dengan garis kemiskinan sintetis Rp550.000, sedangkan GK BPS Maret 2026 Rp669.235 per kapita per bulan. Halaman sudah menampilkan keduanya, tetapi angka model belum disesuaikan (butuh keputusan karena mengubah logika penilaian).
3. Rujukan Kepmensos No. 262/HUK/2022 dan Surat Edaran KPK yang tertulis di `model_service.py` belum dicocokkan dengan dokumen aslinya. UI menyebutnya "rujukan yang dicantumkan sistem".
4. Lembar warga baru bisa disimpan sebagai PDF lewat cetak browser. Ekspor gambar dan kode QR menuju halaman hasil belum dibuat.
5. CSV hasil unggah massal masih membawa emoji dari backend di kolom `Status_Audit_DTSEN`. Tampilan layar sudah bersih.
6. Commit `c87aa08` (unggah massal) ikut memuat penghapusan `templates/verifikasi.html` dan `custom.css`.
7. Belum ada uji pengguna dengan petugas desa dan warga lansia. Disarankan uji singkat 5 orang per kelompok sebelum dipakai di skripsi.
