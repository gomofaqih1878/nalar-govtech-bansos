import os
import io
import json
import unittest
from app import app

class FlaskAppTestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def login_officer(self, role='verifikator'):
        return self.app.get(f'/quick-login-demo?role={role}', follow_redirects=True)

    def test_predict_and_pdf_unauthorized_blocked(self):
        """Test strict access restriction: non-logged in users CANNOT check eligibility or download official documents."""
        payload = {'pekerjaan': 'Buruh Harian', 'pendapatan': 1200000}
        
        # 1. Prediction API returns 403 Forbidden
        res_predict = self.app.post('/api/predict', json=payload)
        self.assertEqual(res_predict.status_code, 403)
        self.assertIn(b'Akses ditolak', res_predict.data)

        # 2. PDF Download returns 302 redirect to login
        res_pdf = self.app.post('/api/download-pdf', data=payload)
        self.assertEqual(res_pdf.status_code, 302)

        # 3. Halaman kerja petugas tertutup bagi publik
        res_home = self.app.get('/')
        self.assertIn('Informasi status bantuan sosial'.encode(), res_home.data)
        self.assertNotIn(b'id="formPeriksa"', res_home.data)
        self.assertEqual(self.app.get('/periksa').status_code, 302)
        self.assertEqual(self.app.get('/cari').status_code, 302)

        # 4. Setelah masuk sebagai petugas, formulir terbuka
        self.login_officer('verifikator')
        self.assertEqual(self.app.get('/').status_code, 302)  # beranda petugas = cari warga
        res_form = self.app.get('/periksa')
        self.assertIn(b'id="formPeriksa"', res_form.data)

        # 5. Perangkat Desa juga bisa membuka formulir
        self.login_officer('desa')
        res_desa = self.app.get('/periksa')
        self.assertIn(b'Perangkat Desa', res_desa.data)
        self.assertIn(b'id="formPeriksa"', res_desa.data)
        print(" [PASS] Strict RBAC: Unauthenticated public self-service check is completely blocked.")

    def test_homepage(self):
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Masuk petugas', response.data)
        self.assertIn(b'021-171', response.data)
        self.assertIn(b'NALAR', response.data)
        self.assertIn('Purwarupa penelitian'.encode(), response.data)
        print(" [PASS] Homepage rendered as public service page.")

    def test_verifikasi_page(self):
        response = self.app.get('/verifikasi')
        self.assertEqual(response.status_code, 301)
        self.assertTrue(response.headers['Location'].endswith('/periksa'))
        print(" [PASS] /verifikasi redirects to /periksa.")

    def _periksa(self, **override):
        data = dict(nik='3673892100450012', nama='Ahmad Supardi', pekerjaan='Buruh Harian', pendapatan='1200000',
                    tanggungan='4', rumah='Tidak Permanen', listrik='450', desil_dtsen='Desil 2 (Fakir Miskin)',
                    jalur_sanggahan='Pemeriksaan Reguler', sanggahan='', catatan_petugas='Sudah dikunjungi')
        data.update(override)
        return self.app.post('/periksa', data=data)

    def test_periksa_to_hasil_flow(self):
        self.login_officer('desa')
        res = self._periksa()
        self.assertEqual(res.status_code, 302)
        loc = res.headers['Location']
        self.assertIn('/hasil/', loc)
        page = self.app.get(loc).data.decode()
        for text in ('Layak menerima bantuan', 'Faktor yang paling menentukan', 'Rincian kriteria',
                     'Apa yang bisa dilakukan', 'Jejak keputusan', 'Data belum terverifikasi', 'Rp742.500'):
            self.assertIn(text, page)
        self.assertNotIn('Pekerjaan &lt;= 0.00', page.split('Rincian teknis')[0])
        path, _, query = loc.partition('?')
        warga = self.app.get(path + '/warga?' + query).data.decode()
        self.assertIn('Kenapa?', warga)
        self.assertIn('Apa yang bisa Bapak/Ibu lakukan?', warga)
        # Hasil bisa ditemukan lewat pencarian
        cari = self.app.get('/cari?q=3673892100450012').data.decode()
        self.assertIn(path + '?k=', cari)
        print(" [PASS] Periksa -> hasil -> lembar warga -> cari.")

    def test_hasil_tetap_terbuka_di_server_lain(self):
        # Di Vercel tiap server punya SQLite sendiri. Tautan bertanda tangan harus tetap bisa dibuka.
        import re, sqlite3
        from urllib.parse import unquote
        from db_service import SQLITE_DB_PATH
        self.login_officer('desa')
        loc = self._periksa().headers['Location']
        rid = int(re.search(r'/hasil/(\d+)', loc).group(1))
        k = unquote(re.search(r'k=([^&]+)', loc).group(1))
        db = sqlite3.connect(SQLITE_DB_PATH)
        db.execute('DELETE FROM verification_records WHERE id = ?', (rid,))
        db.commit()
        db.close()
        warga = self.app.get(f'/hasil/{rid}/warga', query_string={'k': k})
        self.assertEqual(warga.status_code, 200)
        self.assertIn('Ahmad Supardi', warga.data.decode())
        self.assertEqual(self.app.get(f'/hasil/{rid}/warga', query_string={'k': k + 'x'}).status_code, 404)
        self.assertEqual(self.app.get(f'/hasil/{rid + 1000}/warga', query_string={'k': k}).status_code, 404)
        pdf = self.app.post('/api/download-pdf', data={'record_id': rid, 'k': k})
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf.mimetype, 'application/pdf')
        self.assertTrue(pdf.data.startswith(b'%PDF'))
        print(" [PASS] Signed result link works without the local database row, PDF downloads.")

    def test_hasil_pns_and_perlu_verifikasi(self):
        self.login_officer('desa')
        pns = self.app.get(self._periksa(pekerjaan='PNS/TNI/POLRI', pendapatan='7500000', tanggungan='2',
                                         rumah='Permanen Mewah', listrik='2200').headers['Location']).data.decode()
        self.assertIn('Belum memenuhi syarat karena kepala keluarga bekerja sebagai PNS/TNI/POLRI', pns)
        cek = self.app.get(self._periksa(nama='Siti Rohayah', pendapatan='900000', tanggungan='5',
                                         desil_dtsen='Desil 10 (Sangat Mampu / 10% Teratas)',
                                         jalur_sanggahan='Sanggahan / Koreksi Exclusion Error DTSEN').headers['Location']).data.decode()
        self.assertIn('Perlu verifikasi petugas', cek)
        print(" [PASS] PNS exclusion and Perlu verifikasi states rendered.")

    def test_periksa_validation(self):
        self.login_officer('desa')
        res = self._periksa(nik='123', pendapatan='abc')
        self.assertEqual(res.status_code, 422)
        self.assertIn('NIK harus 16 angka', res.data.decode())
        self.assertIn('ringkasan-galat', res.data.decode())
        print(" [PASS] Form validation errors shown near fields.")

    def test_hasil_requires_login_and_404(self):
        self.assertEqual(self.app.get('/hasil/1').status_code, 302)
        self.login_officer('desa')
        self.assertEqual(self.app.get('/hasil/999999').status_code, 404)
        print(" [PASS] Hasil requires login, unknown id gives 404.")

    def test_predict_api_layak(self):
        self.login_officer('verifikator')
        payload = {
            'pekerjaan': 'Buruh Harian',
            'pendapatan': 1200000,
            'tanggungan': 4,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'sanggahan': 'Mohon bantuannya untuk keluarga kami'
        }
        response = self.app.post('/api/predict', json=payload)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['status'], 'LAYAK')
        self.assertTrue(len(data['data']['explanation']) > 0)
        print(" [PASS] Predict API (Layak + LIME explanation) works as expected.")

    def test_predict_api_pns(self):
        self.login_officer('verifikator')
        # Scenario 1: PNS with low income (Rp 1.000.000) - MUST still be strictly TIDAK LAYAK
        payload_low_income = {
            'pekerjaan': 'PNS/TNI/POLRI',
            'pendapatan': 1000000,
            'tanggungan': 4,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'sanggahan': 'Mohon dipertimbangkan'
        }
        response = self.app.post('/api/predict', json=payload_low_income)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['data']['status'], 'TIDAK LAYAK')
        self.assertEqual(data['data']['prob_layak'], 0.0)
        self.assertEqual(data['data']['prob_tidak_layak'], 1.0)
        self.assertTrue(any(n['type'] == 'danger' for n in data['data']['policy_notes']))
        self.assertIn('Diskualifikasi', data['data']['complex_xai']['poverty_category'])
        self.assertIn('UU No. 13', data['data']['complex_xai']['executive_summary_narrative'])

        # Scenario 2: PNS with standard high income
        payload_standard = {
            'pekerjaan': 'PNS/TNI/POLRI',
            'pendapatan': 8000000,
            'tanggungan': 2,
            'rumah': 'Permanen Mewah',
            'listrik': 2200,
            'sanggahan': 'Tolong evaluasi'
        }
        response2 = self.app.post('/api/predict', json=payload_standard)
        self.assertEqual(response2.status_code, 200)
        data2 = json.loads(response2.data)
        self.assertEqual(data2['data']['status'], 'TIDAK LAYAK')
        self.assertEqual(data2['data']['prob_layak'], 0.0)
        print(" [PASS] Predict API (PNS automatic policy check with low income Rp 1.000.000) strictly enforces TIDAK LAYAK.")

    def test_pdf_generation(self):
        self.login_officer('verifikator')
        payload = {
            'nik': '3673123456789012',
            'nama': 'Budi Santoso',
            'pekerjaan': 'Buruh Harian',
            'pendapatan': 1200000,
            'tanggungan': 4,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'hasil': 'LAYAK',
            'sanggahan': 'Mohon bantuan pangan'
        }
        response = self.app.post('/api/download-pdf', data=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'application/pdf')
        self.assertTrue(len(response.data) > 1000)
        print(" [PASS] PDF generation produces valid PDF document.")

    def test_simulasi_api(self):
        response = self.app.post('/api/simulasi', json={'quota': 250})
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['quota'], 250)
        print(" [PASS] Simulasi APBN API functions correctly.")

    def test_batch_template(self):
        response = self.app.get('/api/download-template')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'NIK_Keluarga', response.data)
        print(" [PASS] CSV template download works.")

    def test_batch_process(self):
        csv_content = (
            "NIK_Keluarga,Pekerjaan_Kepala_Keluarga,Pendapatan_Bln_Rp,Jml_Tanggungan,Kondisi_Rumah,Daya_Listrik_VA\n"
            "36730001,Buruh Harian,1000000,4,Tidak Permanen,450\n"
            "36730002,PNS/TNI/POLRI,9000000,2,Permanen Mewah,2200\n"
        )
        data = {
            'file': (io.BytesIO(csv_content.encode('utf-8')), 'test_batch.csv')
        }
        response = self.app.post('/api/batch-process', data=data, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 200)
        res_json = json.loads(response.data)
        self.assertEqual(res_json['summary']['total_rows'], 2)
        print(" [PASS] Batch CSV processing works seamlessly.")

    def test_predict_api_dtsen_anomaly(self):
        self.login_officer('verifikator')
        payload = {
            'nik': '3673091100230004',
            'nama': 'Siti Rohayah',
            'pekerjaan': 'Buruh Harian',
            'pendapatan': 900000,
            'tanggungan': 5,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'desil_dtsen': 'Desil 10 (Sangat Mampu / 10% Teratas)',
            'jalur_sanggahan': 'Sanggahan / Koreksi Exclusion Error DTSEN',
            'sanggahan': 'Di data DTSEN tertulis Desil 10 padahal rumah kami beralas tanah dan suami meninggal.'
        }
        response = self.app.post('/api/predict', json=payload)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['data']['status'], 'LAYAK')
        cx = data['data']['complex_xai']
        self.assertTrue(cx['is_dtsen_anomaly'])
        self.assertTrue(len(cx['executive_summary_narrative']) > 200)
        self.assertTrue(len(cx['income_assessment']) > 150)
        self.assertTrue(len(cx['housing_assessment']) > 150)
        self.assertTrue(len(cx['electricity_assessment']) > 150)
        self.assertTrue(len(cx['profession_assessment']) > 150)
        self.assertTrue(len(cx['dtsen_anomaly_narrative']) > 150)
        print(" [PASS] Predict API DTSEN Exclusion Error Anomaly & Extended Narratives verified.")

    def test_batch_dtsen_anomaly_and_sanggahan(self):
        csv_content = (
            "NIK_Keluarga,Pekerjaan_Kepala_Keluarga,Pendapatan_Bln_Rp,Jml_Tanggungan,Kondisi_Rumah,Daya_Listrik_VA,Desil_DTSEN,Status_Sanggahan\n"
            "36730001,Buruh Harian,900000,5,Tidak Permanen,450,Desil 10,Sanggahan_Faktual_Disetujui\n"
            "36730002,Buruh Harian,1100000,4,Tidak Permanen,450,Desil 2,Normal\n"
            "36730003,PNS/TNI/POLRI,9000000,2,Permanen Mewah,2200,Desil 10,Normal\n"
        )
        data = {
            'file': (io.BytesIO(csv_content.encode('utf-8')), 'test_batch_dtsen.csv')
        }
        response = self.app.post('/api/batch-process', data=data, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 200)
        res_json = json.loads(response.data)
        self.assertEqual(res_json['summary']['total_rows'], 3)
        self.assertGreaterEqual(res_json['summary']['anomaly_dtsen_count'], 1)
        self.assertGreaterEqual(res_json['summary']['sanggahan_approved_count'], 1)
        print(" [PASS] Batch DTSEN Anomaly & Sanggahan detection works.")

    def test_pdf_with_dtsen_sanggahan(self):
        self.login_officer('verifikator')
        payload = {
            'nik': '3673091100230004',
            'nama': 'Siti Rohayah',
            'pekerjaan': 'Buruh Harian',
            'pendapatan': 900000,
            'tanggungan': 5,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'hasil': 'LAYAK',
            'desil_dtsen': 'Desil 10 (Sangat Mampu / 10% Teratas)',
            'jalur_sanggahan': 'Sanggahan / Koreksi Exclusion Error DTSEN',
            'sanggahan': 'Mohon verifikasi faktual lapangan'
        }
        response = self.app.post('/api/download-pdf', data=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, 'application/pdf')
        self.assertTrue(len(response.data) > 1000)
        print(" [PASS] PDF generation with DTSEN Sanggahan produces valid document.")

    def test_audit_page(self):
        response = self.app.get('/audit')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Pola alasan keputusan', response.data)
        print(" [PASS] Audit page rendered.")

    def test_custom_batch_to_simulasi_flow(self):
        # 1. Upload CSV to batch
        csv_content = (
            "NIK_Keluarga,Pekerjaan_Kepala_Keluarga,Pendapatan_Bln_Rp,Jml_Tanggungan,Kondisi_Rumah,Daya_Listrik_VA,Desil_DTSEN,Status_Sanggahan\n"
            "36730001,Buruh Harian,700000,5,Tidak Permanen,450,Desil 1,Normal\n"
            "36730002,Buruh Harian,900000,4,Tidak Permanen,450,Desil 2,Normal\n"
            "36730003,Petani/Nelayan,1200000,4,Semi Permanen,450,Desil 2,Normal\n"
            "36730004,Wiraswasta Kecil,2000000,3,Semi Permanen,900,Desil 4,Normal\n"
            "36730005,PNS/TNI/POLRI,8000000,2,Permanen Mewah,2200,Desil 10,Normal\n"
        )
        data = {
            'file': (io.BytesIO(csv_content.encode('utf-8')), 'warga_rt05.csv')
        }
        res_batch = self.app.post('/api/batch-process', data=data, content_type='multipart/form-data')
        self.assertEqual(res_batch.status_code, 200)

        # 2. Access Simulasi page - should recognize custom batch mode
        res_page = self.app.get('/simulasi')
        self.assertEqual(res_page.status_code, 200)
        self.assertIn('Mode data wilayah aktif'.encode(), res_page.data)
        self.assertIn(b'warga_rt05.csv', res_page.data)

        # 3. Call Simulasi API with quota=3
        res_sim = self.app.post('/api/simulasi', json={'quota': 3})
        self.assertEqual(res_sim.status_code, 200)
        sim_data = json.loads(res_sim.data)['data']
        self.assertEqual(sim_data['total_applicants'], 5)
        self.assertEqual(sim_data['quota'], 3)
        self.assertEqual(len(sim_data['admitted_preview']), 3)
        self.assertEqual(sim_data['is_custom'], True)

        # 4. Reset simulation
        res_reset = self.app.get('/simulasi/reset', follow_redirects=True)
        self.assertEqual(res_reset.status_code, 200)
        self.assertNotIn(b'Mode Data Wilayah Aktif', res_reset.data)
        print(" [PASS] Custom Batch to Simulasi seamless integration verified.")

    def test_humanized_narrative_no_jargon(self):
        self.login_officer('verifikator')
        payload = {
            'nik': '3673091100230004',
            'nama': 'Siti Rohayah',
            'pekerjaan': 'Buruh Harian',
            'pendapatan': 900000,
            'tanggungan': 5,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'desil_dtsen': 'Desil 10 (Sangat Mampu / 10% Teratas)',
            'jalur_sanggahan': 'Sanggahan / Koreksi Exclusion Error DTSEN',
            'sanggahan': 'Verifikasi faktual lapangan'
        }
        response = self.app.post('/api/predict', json=payload)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        cx = data['data']['complex_xai']
        
        all_narratives = " ".join([
            cx.get('executive_summary_narrative', ''),
            cx.get('income_assessment', ''),
            cx.get('housing_assessment', ''),
            cx.get('electricity_assessment', ''),
            cx.get('profession_assessment', ''),
            cx.get('dtsen_anomaly_narrative', ''),
            cx.get('counterfactual', {}).get('headline', ''),
            cx.get('counterfactual', {}).get('details', ''),
            cx.get('scientific_justification', '')
        ]).lower()

        forbidden_terms = [
            'random forest',
            'lime',
            'decision tree',
            'algoritma',
            'probabilitas p =',
            'dekonstruksi',
            'koefisien',
            'permanent wealth index'
        ]

        for term in forbidden_terms:
            self.assertNotIn(term, all_narratives, f"Forbidden jargon '{term}' found in humanized XAI narrative!")

        print(" [PASS] XAI narrative is fully humanized without IT/AI jargon.")

    def test_health_endpoint(self):
        response = self.app.get('/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertEqual(data['status'], 'ok')
        print(" [PASS] Health endpoint returns 200 OK.")

    def test_large_batch_no_cookie_overflow(self):
        header = "NIK_Keluarga,Pekerjaan_Kepala_Keluarga,Pendapatan_Bln_Rp,Jml_Tanggungan,Kondisi_Rumah,Daya_Listrik_VA,Desil_DTSEN,Status_Sanggahan\n"
        rows = [
            f"36730001{i:08d},Buruh Harian,1000000,4,Tidak Permanen,450,Desil 2,Normal"
            for i in range(150)
        ]
        csv_content = header + "\n".join(rows)
        data = {
            'file': (io.BytesIO(csv_content.encode('utf-8')), 'large_warga_150.csv')
        }
        res_batch = self.app.post('/api/batch-process', data=data, content_type='multipart/form-data')
        self.assertEqual(res_batch.status_code, 200)

        res_sim = self.app.post('/api/simulasi', json={'quota': 50})
        self.assertEqual(res_sim.status_code, 200)
        sim_data = json.loads(res_sim.data)['data']
        self.assertEqual(sim_data['total_applicants'], 150)
        self.assertEqual(sim_data['quota'], 50)
        self.assertTrue(sim_data['is_custom'])

        res_export = self.app.get('/api/export-batch')
        self.assertEqual(res_export.status_code, 200)
        exported_lines = res_export.data.decode('utf-8').strip().splitlines()
        self.assertEqual(len(exported_lines), 151)  # header + 150 rows

        res_reset = self.app.get('/simulasi/reset', follow_redirects=True)
        self.assertEqual(res_reset.status_code, 200)
        print(" [PASS] Large 150-row CSV batch works seamlessly without cookie overflow.")

    def test_static_assets_served(self):
        res_css = self.app.get('/static/css/app.css')
        self.assertEqual(res_css.status_code, 200)
        res_css.close()

        res_font = self.app.get('/static/fonts/atkinson-next-latin.woff2')
        self.assertEqual(res_font.status_code, 200)
        res_font.close()

        res_js = self.app.get('/static/js/app.js')
        self.assertEqual(res_js.status_code, 200)
        res_js.close()
        print(" [PASS] Static CSS and JS assets served cleanly from public/static.")

    def test_lime_factor_stability(self):
        """Test Point (3): LIME factor weights for small and large factors must be 100% stable/deterministic."""
        self.login_officer('verifikator')
        payload = {
            'pekerjaan': 'Buruh Harian',
            'pendapatan': 1200000,
            'tanggungan': 4,
            'rumah': 'Tidak Permanen',
            'listrik': 450,
            'sanggahan': 'Permohonan bantuan keluarga prasejahtera'
        }
        res1 = self.app.post('/api/predict', json=payload)
        data1 = json.loads(res1.data)['data']['explanation']

        res2 = self.app.post('/api/predict', json=payload)
        data2 = json.loads(res2.data)['data']['explanation']

        res3 = self.app.post('/api/predict', json=payload)
        data3 = json.loads(res3.data)['data']['explanation']

        self.assertEqual(len(data1), len(data2))
        self.assertEqual(len(data2), len(data3))

        for f1, f2, f3 in zip(data1, data2, data3):
            self.assertEqual(f1['feature'], f2['feature'])
            self.assertEqual(f2['feature'], f3['feature'])
            self.assertAlmostEqual(f1['weight'], f2['weight'], places=4)
            self.assertAlmostEqual(f2['weight'], f3['weight'], places=4)

        print(" [PASS] LIME factor weights are 100% deterministic and stable across multiple consecutive calls.")

    def test_model_benchmark_rf_vs_dt(self):
        """Test Point (4): Empirical 5-fold CV comparison proving Random Forest superiority over Single Decision Tree."""
        response = self.app.get('/api/benchmark')
        self.assertEqual(response.status_code, 200)
        res_json = json.loads(response.data)
        self.assertEqual(res_json['status'], 'success')
        
        bench = res_json['data']
        rf = bench['random_forest']
        dt = bench['decision_tree']
        delta = bench['delta']

        # Random Forest should have higher or equal ROC-AUC and accuracy, and lower variance
        self.assertGreaterEqual(rf['roc_auc'], dt['roc_auc'])
        self.assertGreaterEqual(rf['accuracy'], dt['accuracy'])
        self.assertGreater(delta['variance_reduction_percent'], 0)
        self.assertLess(rf['std_dev'], dt['std_dev'])
        print(f" [PASS] Benchmark verified: RF ROC-AUC ({rf['roc_auc']}) >= DT ROC-AUC ({dt['roc_auc']}), Variance reduction: {delta['variance_reduction_percent']}%.")

    def test_database_audit_logs_and_rbac(self):
        """Test Point (5): Supabase/SQLite audit log persistence and Role-Based Access Control."""
        # 1. Quick login as Auditor via 1-Click Role Switcher
        login_res = self.app.get('/quick-login-demo?role=auditor', follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)

        # 2. Query audit logs API
        logs_res = self.app.get('/api/audit-logs')
        self.assertEqual(logs_res.status_code, 200)
        logs_json = json.loads(logs_res.data)
        self.assertEqual(logs_json['status'], 'success')
        self.assertTrue(len(logs_json['data']) > 0)
        
        # Verify the login action was logged
        latest_action = logs_json['data'][0]
        self.assertIn('operator_role', latest_action)

        # 3. Export audit logs CSV
        export_res = self.app.get('/api/export-audit-logs')
        self.assertEqual(export_res.status_code, 200)
        self.assertIn('text/csv', export_res.content_type)
        csv_text = export_res.data.decode('utf-8')
        self.assertIn('ID', csv_text)
        self.assertIn('Aksi', csv_text)

        # 4. Logout
        logout_res = self.app.get('/logout', follow_redirects=True)
        self.assertEqual(logout_res.status_code, 200)
        print(" [PASS] Audit logs and RBAC verified with persistent database logging.")

if __name__ == '__main__':
    unittest.main()
