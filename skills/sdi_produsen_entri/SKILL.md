---
name: sdi_produsen_entri
description: Produsen Data (member/admin OPD) mengentri nilai daftar data per desa (atau operator kecamatan: data tingkat kecamatan langsung di kecamatannya) dari prompt atau berkas Excel tanpa membuka portal, lalu Hitung Rekap dan Snapshot agar nilai tampil terbarui — narasi wiki INPUT DATA - MEMBER/ADMIN OPD|WILAYAH dan HITUNG REKAP - SNAPSHOT.
---
# sdi_produsen_entri

Prasyarat: `sdi_whoami` → role `member` dengan `konteks.instansi` terisi (OPD penugasan = Produsen Data). Admin/webmaster: halaman portal read-only; tool tetap bisa dipakai untuk pengujian tetapi mengembalikan `peringatan_role` — tampilkan isinya lalu dialog `question` (Pola A `sdi_mulai`): `header="Konfirmasi uji"`, opsi `Ya, tetap simpan` / `Batal`. Tanpa OPD → minta admin menugaskan (skill sdi_webmaster_role / `sdi_penugasan jenis=opd`).
Aturan dialog: lanjut hanya bila jawaban **persis** label `Ya, …`; jawaban bebas → tanya ulang; dialog ditutup/gagal → batal. Tanpa tool `question` → opsi bernomor lewat teks.

## Operator kecamatan (#11183) — cek dulu
Bila `sdi_konteks aksi=lihat` mengembalikan `wilayah_kunci` (akun ditugaskan ke instansi kecamatan, slug `kec-*`, persona *Produsen Data Kecamatan*):
- Isi **langsung di kecamatan**: `wilayah_id = wilayah_kunci.id`, bukan desa. Jangan menawarkan pilihan desa atau kecamatan lain (portal mengunci; id lain → `WILAYAH_BUKAN_KELURAHAN`).
- Baris yang tersedia hanya data *Tingkat Produsen Nilai = Kecamatan*: dataset bersama (pengampu OPD, mis. Tapem) dan data khas kecamatannya.
- Langkah 3–5 di bawah sama; di dialog konfirmasi sebut "Kecamatan <nama> (<id>)". Lewati langkah 6 (rekap kecamatan tidak berlaku untuk data tingkat kecamatan; rekap kabupaten oleh pengampu).
- Setelah simpan: yang menelaah **admin kecamatan** (Walidata Pendukung kecamatan), lalu Walidata Daerah — bukan pengampu.

## Entri (narasi INPUT DATA: listbox Kecamatan → Kelurahan → Edit Webgrid → isi kolom Angka → Simpan)
1. Desa/kelurahan: `sdi_konteks aksi=cari_wilayah cari=<nama desa>` → pastikan `level_label` = kelurahan; simpan `id`. Bila pengguna menyebut kecamatan saja: `daftar_wilayah id=<kec_id>` lalu dialog pilih desa (Pola B): label `<nama desa> (<id>)`, description = level_label; `cari_wilayah` > 1 hasil → dialog yang sama (maks ±8, lebih → minta nama lebih spesifik).
2. Tahun: bila disebut, `sdi_konteks aksi=set_tahun tahun=<tahun>` (tahun aktif dipakai portal saat menyimpan).
3. Nilai:
   - Dari prompt: `nilai=[{nama:"…", nilai:…}]` atau dengan `id` daftar data.
   - Dari Excel kecil (1 desa, ≤ 50 baris): `sdi_excel_baca file={name, base64|url}` → tunjukkan kolom; petakan kolom nama/id dan nilai.
   - **Berkas besar / > 1 desa / banyak tahun / csv-json-xml** (berkas diunggah ke kambing `SDI/impor/`): pakai alur entri massal `sdi_impor_unduh` → `sdi_impor_baca` → `sdi_impor_petakan` → `sdi_impor_tulis` (MCP gov3bulk mengemas payload persis `webgridData`/`saveWebgrid` berdasarkan manifest portal; tulis tetap lewat tool ini/`sdi_perdataset`).
4. `sdi_produsen_entri wilayah_id=<id> nilai=[…] cek_saja=true` → tampilkan `cocok` (lama→baru), `tak_cocok`, `dilewati` (formula dihitung server).
   Tiap item `tak_cocok` → dialog pilih (Pola B) dari `daftar_data` yang mirip: label `<nama> (<id>)`, description = nilai sekarang + type, plus opsi `Lewati`; ulangi `cek_saja` sampai bersih.
   Lalu dialog konfirmasi (Pola A) `header="Konfirmasi simpan"`: desa (id), tahun aktif, n nilai lama→baru; opsi `Ya, simpan` (description = `sdi_produsen_entri wilayah_id=… nilai=[…]`) / `Batal`.
5. `sdi_produsen_entri wilayah_id=<id> nilai=[…]` → laporkan `balasan.notification` ("Webgrid berhasil…"). Portal tidak menimpa nilai yang sudah `approved`; nilai bukan angka ditolak.

## Hitung Rekap → Snapshot (narasi HITUNG REKAP - SNAPSHOT)
Nilai di halaman Daftar Data/Dataset belum terbarui sebelum rekap + snapshot.
6. `sdi_rekap_snapshot kecamatan_id=<kec dari desa yang diisi>` → menjalankan Hitung Rekap kecamatan, Hitung Rekap kabupaten, lalu Snapshot kabupaten pada dataset terbatas & tertutup (OPD sesi). Sebelum memanggil: dialog (Pola D) `header="Rekap & snapshot"` opsi `Ya, rekap & snapshot` / `Rekap saja` (→ `hanya_rekap=true`, bila snapshot belum diperlukan) / `Batal`, menyebut kecamatan dan OPD sesi.
   Tanpa OPD sesi cakupannya semua data dan bisa lama — dialog ini **wajib** dan description-nya harus menyebut cakupan "semua data".
7. Berkas pendukung: `sdi_unggah_berkas daftar_data_id=… wilayah_id=… file={…}`.
8. Setelah entri, status di Pemeriksaan = pending; Walidata Pendukung (admin OPD) lalu Walidata Daerah menelaah (`sdi_walidata cmd=table scroll=1 id=<wilayah_id>` untuk memantau).
