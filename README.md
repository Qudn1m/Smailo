# Smailo — Sistem Informasi Penyuratan Elektronik RSUD X

**Judul Capstone Design:**
Pengembangan Sistem Smailo Terintegrasi Berbasis Web dan Mobile View dengan Implementasi AI OCR di RSUD X

**Tim Penyusun (Program Studi S1 Sistem Informasi — Universitas Negeri Surabaya):**
- Klaudio P.H
- Rizqi Nur Hidayat
- Noval Aditya Putra

## Fitur Utama

1. **Implementasi Lengkap 36 Layar Prototipe**:
   - **Layar Desktop 1440×960 px**: Autentikasi & pemilih peran, Dashboard statistik (`61,76%` disposisi), Surat Masuk & Disposisi, Surat Keluar (Nota Dinas, Edaran, Undangan), Verifikasi Berjenjang (Kasubbag → Kabag → Wadir → Tata Usaha), Penomoran Resmi & Cetak PDF, Notifikasi, Laporan Rekapitulasi, dan Manajemen Pengguna (Super Admin).
   - **Layar Mobile View 375×812 px**: Antarmuka khusus Verifikator (Wadir Umum) untuk meninjau, menyetujui, atau meminta revisi surat dari perangkat seluler.
2. **Pilihan Mode Gelap & Mode Terang (Dark / Light Mode)**:
   - Tersedia tombol pengalih tema dengan penyimpanan otomatis (`localStorage`) dan tetap mempertahankan format kertas putih bersih saat dicetak (`@media print`).
3. **AI Scanner (OCR & Typo Detector)**:
   - Simulasi ekstraksi teks dokumen (`1,5 detik`), pendeteksian kata tidak baku sesuai kaidah PUEBI (contoh: `pelayanaan → pelayanan`, `kerjasamanya → kerja samanya`), penerapan koreksi langsung ke editor surat, serta skenario *fallback* ketika layanan AI tidak tersedia (Layar 22).
4. **Lab Pengujian Sistem**:
   - Pelacakan otomatis **50 skenario Black-Box**, ringkasan **UAT (`REQ-01`–`REQ-05`)**, simulator **Stress & Load Test** (50–500 *Virtual Users*), serta ekspor log pengujian.

