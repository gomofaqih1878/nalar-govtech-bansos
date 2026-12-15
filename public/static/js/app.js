/* NALAR · interaksi kecil tanpa pustaka. Semua halaman tetap bisa dipakai tanpa JavaScript,
   kecuali unggah massal dan geser kuota yang memang butuh permintaan ke server. */
(function () {
  'use strict';

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const rupiah = (n) => 'Rp' + Math.round(Number(n) || 0).toLocaleString('id-ID');
  const angka = (n) => (Number(n) || 0).toLocaleString('id-ID');
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const icon = (name, cls = 'ikon-sm') => `<svg class="ikon ${cls}" aria-hidden="true" focusable="false"><use href="#i-${name}"></use></svg>`;
  const badge = (kind, text) => {
    const ik = { layak: 'circle-check', tolak: 'circle-x', cek: 'triangle-alert' }[kind];
    return `<span class="status status-${kind}">${icon(ik)}<span>${esc(text)}</span></span>`;
  };
  // Buang emoji dari teks status lama di data (mis. "🚨 Anomali ...")
  const tanpaEmoji = (s) => String(s || '').replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE0F}]/gu, '').trim();

  /* ---------- Umum ---------- */
  function setupCopyLink() {
    $$('[data-copy-link]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const status = $('[data-copy-status]');
        try {
          await navigator.clipboard.writeText(window.location.href);
          if (status) status.textContent = 'Tautan disalin. Tautan hanya bisa dibuka oleh petugas yang sudah masuk.';
        } catch (e) {
          if (status) status.textContent = 'Tidak bisa menyalin otomatis. Salin alamat dari bilah peramban.';
        }
      });
    });
  }

  function setupPrint() {
    $$('[data-print]').forEach((btn) => btn.addEventListener('click', () => window.print()));
  }

  function closeMobileMenuOnNavigate() {
    const menu = $('#menuHp');
    if (!menu) return;
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); } });
  }

  /* ---------- Tabel yang bisa diurutkan ---------- */
  function setupSortable(root = document) {
    $$('table[data-sortable]', root).forEach((table) => {
      $$('thead .sort-btn', table).forEach((btn) => {
        btn.addEventListener('click', () => {
          const th = btn.closest('th');
          const idx = Array.from(th.parentNode.children).indexOf(th);
          const asc = th.getAttribute('aria-sort') !== 'ascending';
          $$('thead th', table).forEach((h) => h.removeAttribute('aria-sort'));
          th.setAttribute('aria-sort', asc ? 'ascending' : 'descending');
          const tbody = table.tBodies[0];
          const rows = Array.from(tbody.rows);
          const val = (r) => {
            const c = r.cells[idx];
            const v = c.dataset.sort ?? c.textContent.trim();
            const n = Number(v);
            return Number.isFinite(n) && v !== '' ? n : v.toLowerCase();
          };
          rows.sort((a, b) => {
            const x = val(a), y = val(b);
            return (x > y ? 1 : x < y ? -1 : 0) * (asc ? 1 : -1);
          });
          rows.forEach((r) => tbody.appendChild(r));
        });
      });
    });
  }

  /* ---------- Formulir periksa ---------- */
  const DEMO = {
    layak: { nik: '3673892100450012', nama: 'Ahmad Supardi', desil_dtsen: 'Desil 2 (Fakir Miskin)', jalur_sanggahan: 'Pemeriksaan Reguler', pekerjaan: 'Buruh Harian', pendapatan: 1200000, tanggungan: 4, rumah: 'Tidak Permanen', listrik: 450, sanggahan: 'Mohon bantuan untuk biaya makan anak-anak dan sekolah dasar.', catatan_petugas: 'Sudah dikunjungi. Kondisi rumah sesuai isian.' },
    pns: { nik: '3673104500980004', nama: 'Hendro Wibowo', desil_dtsen: 'Desil 10 (Sangat Mampu / 10% Teratas)', jalur_sanggahan: 'Pemeriksaan Reguler', pekerjaan: 'PNS/TNI/POLRI', pendapatan: 7500000, tanggungan: 2, rumah: 'Permanen Mewah', listrik: 2200, sanggahan: 'Apakah ada kuota tambahan untuk keluarga kami?', catatan_petugas: '' },
    marjinal: { nik: '3673551200870023', nama: 'Siti Aminah', desil_dtsen: 'Desil 3 (Hampir Miskin Prioritas)', jalur_sanggahan: 'Pemeriksaan Reguler', pekerjaan: 'Petani/Nelayan', pendapatan: 1900000, tanggungan: 5, rumah: 'Semi Permanen', listrik: 900, sanggahan: 'Bantuan beras kami terhenti bulan lalu padahal sedang gagal panen.', catatan_petugas: 'Gagal panen musim ini, perlu dicek hasil panen berikutnya.' },
    sengketa_dtsen: { nik: '3673091100230004', nama: 'Siti Rohayah', desil_dtsen: 'Desil 10 (Sangat Mampu / 10% Teratas)', jalur_sanggahan: 'Sanggahan / Koreksi Exclusion Error DTSEN', pekerjaan: 'Buruh Harian', pendapatan: 900000, tanggungan: 5, rumah: 'Tidak Permanen', listrik: 450, sanggahan: 'Di DTSEN tercatat Desil 10, padahal suami sudah meninggal dan rumah kami berdinding bambu.', catatan_petugas: 'Kunjungan rumah: dinding bambu, lantai tanah.' }
  };

  function setupPeriksaForm() {
    const form = $('#formPeriksa');
    if (!form) return;
    const f = (name) => form.elements[name];
    const ruleAsn = $('[data-rule="asn"]', form);
    const ruleListrik = $('[data-rule="listrik"]', form);
    const perKapita = $('[data-perkapita]', form);

    const update = () => {
      const pek = (f('pekerjaan').value || '').toUpperCase();
      if (ruleAsn) ruleAsn.hidden = !/(PNS|TNI|POLRI|ASN)/.test(pek);
      if (ruleListrik) ruleListrik.hidden = !(Number(f('listrik').value) > 900);
      const pend = Number(String(f('pendapatan').value).replace(/[^\d]/g, ''));
      const tang = Number(f('tanggungan').value);
      if (perKapita) {
        if (pend > 0 && tang > 0) {
          const pk = pend / tang;
          const batas = 742500;
          perKapita.hidden = false;
          perKapita.innerHTML = `${icon('wallet', 'ikon-sm mt-0.5')}<span>Penghasilan per orang: <strong>${rupiah(pk)}</strong> per bulan. Batas rujukan ${rupiah(batas)}, ${pk <= batas ? 'masih di bawah batas' : 'di atas batas'}.`;
        } else {
          perKapita.hidden = true;
        }
      }
    };
    ['pekerjaan', 'listrik', 'pendapatan', 'tanggungan'].forEach((n) => f(n) && f(n).addEventListener('input', update));
    ['pekerjaan', 'listrik'].forEach((n) => f(n) && f(n).addEventListener('change', update));
    update();

    $$('[data-demo]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const d = DEMO[btn.dataset.demo];
        Object.entries(d).forEach(([k, v]) => { if (f(k)) f(k).value = v; });
        update();
        f('nik').focus();
      });
    });

    form.addEventListener('submit', () => {
      const btn = form.querySelector('button[type="submit"]');
      if (!btn) return;
      btn.setAttribute('aria-disabled', 'true');
      btn.disabled = true;
      const label = btn.querySelector('span');
      if (label) label.textContent = btn.dataset.loadingText || 'Memproses…';
    });

    const galat = $('#ringkasan-galat');
    if (galat) galat.focus();
  }

  /* ---------- Unggah massal ---------- */
  function setupBatch() {
    const input = $('#batchFileInput');
    const area = $('#batchDropArea');
    if (!input || !area) return;
    const loading = $('#batchLoading');
    const result = $('#batchResult');
    const errorBox = $('#batchError');

    area.addEventListener('dragover', (e) => { e.preventDefault(); area.classList.add('border-primary', 'bg-primary-soft'); });
    area.addEventListener('dragleave', () => area.classList.remove('border-primary', 'bg-primary-soft'));
    area.addEventListener('drop', (e) => {
      e.preventDefault();
      area.classList.remove('border-primary', 'bg-primary-soft');
      if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; kirim(); }
    });
    input.addEventListener('change', () => { if (input.files.length) kirim(); });

    async function kirim() {
      const file = input.files[0];
      errorBox.hidden = true;
      if (!/\.csv$/i.test(file.name)) {
        tampilGalat('Berkas harus berformat .csv. Unduh templat bila belum punya.');
        return;
      }
      loading.hidden = false;
      result.hidden = true;
      $('#batchFileName').textContent = file.name;
      const fd = new FormData();
      fd.append('file', file);
      try {
        const res = await fetch('/api/batch-process', { method: 'POST', body: fd });
        const json = await res.json();
        if (json.status !== 'success') throw new Error(json.message || 'Format berkas tidak sesuai.');
        tampilHasil(json.summary, json.preview, file.name);
      } catch (err) {
        tampilGalat(`Berkas belum bisa diproses. ${err.message} Data di komputer Anda tidak berubah.`);
      } finally {
        loading.hidden = true;
      }
    }

    function tampilGalat(msg) {
      errorBox.hidden = false;
      $('#batchErrorText').textContent = msg;
      errorBox.focus();
    }

    function tampilHasil(s, rows, name) {
      result.hidden = false;
      $('#bName').textContent = name;
      $('#bTotal').textContent = angka(s.total_rows);
      $('#bLayak').textContent = angka(s.layak_count);
      $('#bTolak').textContent = angka(s.tidak_layak_count);
      $('#bPersen').textContent = String(s.layak_percentage).replace('.', ',') + '%';
      $('#bAnomali').textContent = angka(s.anomaly_dtsen_count || 0);
      const tbody = $('#batchTableBody');
      tbody.innerHTML = (rows || []).map((r, i) => {
        const asli = tanpaEmoji(r.Status_Audit_DTSEN || 'Normal');
        const auditCek = /Anomali|Sanggahan/.test(asli);
        const audit = /Anomali/.test(asli) ? 'Selisih DTSEN: tercatat mampu, kondisi miskin'
          : /Sanggahan/.test(asli) ? 'Sanggahan terbukti di lapangan'
          : /Diskualifikasi/.test(asli) ? 'Dikecualikan: PNS/TNI/POLRI'
          : /Terkonfirmasi Mampu/.test(asli) ? 'Sesuai DTSEN (mampu)'
          : /Terverifikasi Layak/.test(asli) ? 'Sesuai DTSEN'
          : 'Tidak ada catatan';
        return `<tr>
          <td class="r num" data-sort="${i + 1}">${i + 1}</td>
          <td class="font-mono">${esc(r.NIK_Keluarga)}</td>
          <td>${esc(r.Pekerjaan_Kepala_Keluarga)}</td>
          <td class="r num" data-sort="${Number(r.Pendapatan_Bln_Rp)}">${rupiah(r.Pendapatan_Bln_Rp)}</td>
          <td class="r num" data-sort="${Number(r.Jml_Tanggungan)}">${esc(r.Jml_Tanggungan)}</td>
          <td data-sort="${esc(r.Status_Rekomendasi)}">${r.Status_Rekomendasi === 'LAYAK' ? badge('layak', 'Layak') : badge('tolak', 'Tidak layak')}</td>
          <td class="r num" data-sort="${Number(r.Skor_Kemiskinan)}">${Number(r.Skor_Kemiskinan).toLocaleString('id-ID', { minimumFractionDigits: 3 })}</td>
          <td class="min-w-[14rem]">${auditCek ? `<span class="inline-flex items-start gap-1.5 font-semibold text-cek">${icon('triangle-alert', 'ikon-sm mt-0.5 shrink-0')}<span>${esc(audit)}</span></span>` : esc(audit)}</td>
        </tr>`;
      }).join('');
      $('#bShown').textContent = angka((rows || []).length);
      result.focus();
    }

    const filter = $('#batchFilter');
    if (filter) {
      filter.addEventListener('change', () => {
        const v = filter.value;
        $$('#batchTableBody tr').forEach((tr) => {
          const st = tr.cells[5].dataset.sort;
          const cek = /Selisih|Sanggahan/.test(tr.cells[7].textContent);
          tr.hidden = !(v === '' || (v === 'cek' ? cek : st === v));
        });
      });
    }
  }

  /* ---------- Simulasi kuota ---------- */
  function setupSimulasi() {
    const slider = $('#simQuotaSlider');
    const number = $('#simQuotaNumber');
    if (!slider || !number) return;
    let t;
    const sync = (src) => {
      const v = Math.max(Number(slider.min), Math.min(Number(slider.max), Number(src.value) || 1));
      slider.value = v;
      if (src !== number) number.value = v;
      clearTimeout(t);
      t = setTimeout(() => ambil(v), 250);
    };
    slider.addEventListener('input', () => sync(slider));
    number.addEventListener('change', () => sync(number));

    async function ambil(q) {
      const status = $('#simStatus');
      status.textContent = 'Menghitung ulang…';
      try {
        const res = await fetch('/api/simulasi', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ quota: q }) });
        const json = await res.json();
        if (json.status !== 'success') throw new Error(json.message);
        perbarui(json.data);
        status.textContent = `Diperbarui untuk ${angka(json.data.quota)} keluarga.`;
      } catch (e) {
        status.textContent = 'Gagal menghitung ulang. Coba geser lagi.';
      }
    }

    const angkaRp = (s) => rupiah(String(s).replace(/[^\d]/g, ''));
    function perbarui(sim) {
      $('#simCutoff').textContent = Number(sim.cutoff_score).toLocaleString('id-ID', { minimumFractionDigits: 3 });
      $('#simAvgIncome').textContent = angkaRp(sim.avg_income_admitted);
      $('#simMonthly').textContent = angkaRp(sim.total_monthly_budget);
      $('#simAnnual').textContent = angkaRp(sim.total_annual_budget);
      $('#simBuffer').textContent = angka(sim.buffer_quota || 0);
      $('#simRegular').textContent = angka(sim.regular_quota || 0);
      const baris = (rows, start) => (rows || []).map((r, i) => `<tr>
        <td class="r num">${start + i}</td>
        <td class="font-mono">${esc(r.NIK_Keluarga)}</td>
        <td>${esc(r.Pekerjaan_Kepala_Keluarga)}</td>
        <td class="r num">${rupiah(r.Pendapatan_Bln_Rp)}</td>
        <td class="r num">${esc(r.Jml_Tanggungan)}</td>
        <td class="r num">${Number(r.Skor_Kemiskinan).toLocaleString('id-ID', { minimumFractionDigits: 3 })}</td>
        <td>${/Buffer/.test(r.Keputusan || '') ? badge('cek', 'Cadangan sanggahan') : /Antrean/.test(r.Keputusan || '') ? '<span class="text-ink-2">Antrean cadangan</span>' : /Ditolak/.test(r.Keputusan || '') ? badge('tolak', 'Dikecualikan aturan') : badge('layak', 'Masuk kuota')}</td>
      </tr>`).join('');
      $('#simAdmittedBody').innerHTML = baris(sim.admitted_preview, 1);
      const wb = $('#simWaitingBody');
      if (wb) wb.innerHTML = baris(sim.waiting_preview, Number(sim.quota) + 1);
    }
  }

  /* ---------- Filter tabel riwayat audit ---------- */
  function setupTableFilter() {
    $$('[data-table-filter]').forEach((input) => {
      const table = document.getElementById(input.dataset.tableFilter);
      const counter = document.getElementById(input.dataset.counter || '');
      const select = document.getElementById(input.dataset.select || '');
      const run = () => {
        const q = input.value.trim().toLowerCase();
        const s = select ? select.value : '';
        let n = 0;
        $$('tbody tr', table).forEach((tr) => {
          const ok = (!q || tr.textContent.toLowerCase().includes(q)) && (!s || tr.dataset.kind === s);
          tr.hidden = !ok;
          if (ok) n++;
        });
        if (counter) counter.textContent = `${angka(n)} baris ditampilkan`;
      };
      input.addEventListener('input', run);
      if (select) select.addEventListener('change', run);
    });
  }

  document.addEventListener('DOMContentLoaded', () => {
    setupCopyLink();
    setupPrint();
    closeMobileMenuOnNavigate();
    setupSortable();
    setupPeriksaForm();
    setupBatch();
    setupSimulasi();
    setupTableFilter();
  });
})();
