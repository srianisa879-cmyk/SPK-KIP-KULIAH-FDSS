# Sistem Pendukung Keputusan KIP Kuliah Menggunakan FDSS

## Universitas Lembah Dempo

### Deskripsi Proyek
Sistem Pendukung Keputusan (SPK) KIP Kuliah merupakan aplikasi berbasis web untuk membantu proses evaluasi dan rekomendasi calon penerima KIP Kuliah menggunakan metode **Fuzzy Decision Support System (FDSS)**.

Sistem menggunakan metode Fuzzy Inference System Mamdani dengan defuzzifikasi Centroid untuk menghasilkan indeks kelayakan calon penerima.

Seluruh data pendaftar yang digunakan merupakan **data simulasi untuk keperluan akademik**, bukan data pribadi penduduk asli.

### Teknologi
- Python
- Streamlit
- SQLite
- Pandas
- NumPy
- Plotly
- OpenPyXL
- Fuzzy Inference System Mamdani

### Fitur Sistem

1. Portal Publik: informasi dan transparansi hasil seleksi.
2. Portal Pendaftar: registrasi dan pemantauan status pendaftaran.
3. Portal Operator: verifikasi data pendaftar.
4. Portal Admin: pengelolaan pengguna dan sistem.
5. Evaluasi kelayakan menggunakan FDSS.
6. Analisis What-If dan sensitivitas bobot.
7. Perbandingan FDSS dengan SAW.
8. Analisis perubahan peringkat (Rank Reversal).
9. Ekspor rekomendasi ke Excel dan CSV.
10. Pengelolaan penetapan penerima dan SK.

### Struktur File

- `app.py` — aplikasi utama Streamlit.
- `fdss_engine.py` — mesin evaluasi FDSS.
- `rules_config.json` — konfigurasi aturan dan bobot.
- `requirements.txt` — daftar dependensi.
- `data_kip_publik.db` — database untuk kebutuhan portal publik.
- `data_kip_operasional.db` — database operasional simulasi.

### Cara Menjalankan Secara Lokal

1. Clone repository:

   `git clone https://github.com/srianisa879-cmyk/SPK-KIP-KULIAH-FDSS.git`

2. Masuk ke folder proyek.

3. Instal dependensi:

   `pip install -r requirements.txt`

4. Jalankan aplikasi:

   `streamlit run app.py`

### Deployment

Aplikasi dideploy menggunakan Streamlit Community Cloud.

Repository GitHub:
https://github.com/srianisa879-cmyk/SPK-KIP-KULIAH-FDSS

Aplikasi Streamlit:
https://spk-kip-kuliah-fdss-bfqwwoma5xjets4weveumh.streamlit.app/

### Tujuan Akademik
Proyek ini dikembangkan sebagai pemenuhan tugas Ujian Akhir Semester mata kuliah Sistem Pendukung Keputusan (SPK), dengan fokus pada penerapan metode FDSS untuk membantu evaluasi kelayakan calon penerima KIP Kuliah.
