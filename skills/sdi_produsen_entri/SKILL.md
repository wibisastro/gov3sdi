---
name: sdi_produsen_entri
description: Produsen Data (member/admin OPD) mengentri nilai daftar data per kecamatan/desa dari prompt atau berkas Excel tanpa membuka portal, lalu Hitung Rekap dan Snapshot agar nilai tampil terbarui — narasi wiki INPUT DATA - MEMBER/ADMIN OPD|WILAYAH dan HITUNG REKAP - SNAPSHOT.
---
# sdi_produsen_entri

Prasyarat: `sdi_whoami` → role `member` dengan `konteks.instansi` terisi (OPD penugasan = Produsen Data). Admin/webmaster: halaman portal read-only; tool tetap bisa dipakai untuk pengujian tetapi mengembalikan `peringatan_role` — sebutkan ke pengguna dan minta konfirmasi. Tanpa OPD → minta admin menugaskan (skill sdi_webmaster_role / `sdi_penugasan jenis=opd`).

## Entri (narasi INPUT DATA: listbox Kecamatan → Kelurahan → Edit Webgrid → isi kolom Angka → Simpan)
1. Desa/kelurahan: `sdi_konteks aksi=cari_wilayah cari=<nama desa>` → pastikan `level_label` = kelurahan; simpan `id`. Bila pengguna menyebut kecamatan saja: `daftar_wilayah id=<kec_id>` lalu tanya desanya.
2. Tahun: bila disebut, `sdi_konteks aksi=set_tahun tahun=<tahun>` (tahun aktif dipakai portal saat menyimpan).
3. Nilai:
   - Dari prompt: `nilai=[{nama:"…", nilai:…}]` atau dengan `id` daftar data.
   - Dari Excel: `sdi_excel_baca file={name, base64|url}` → tunjukkan kolom; petakan kolom nama/id dan nilai; banyak desa → kelompokkan per desa, ulangi 4–5.
4. `sdi_produsen_entri wilayah_id=<id> nilai=[…] cek_saja=true` → tampilkan `cocok` (lama→baru), `tak_cocok`, `dilewati` (formula dihitung server). Perbaiki pemetaan (lihat `daftar_data`) sampai pengguna setuju.
5. `sdi_produsen_entri wilayah_id=<id> nilai=[…]` → laporkan `balasan.notification` ("Webgrid berhasil…"). Portal tidak menimpa nilai yang sudah `approved`; nilai bukan angka ditolak.

## Hitung Rekap → Snapshot (narasi HITUNG REKAP - SNAPSHOT)
Nilai di halaman Daftar Data/Dataset belum terbarui sebelum rekap + snapshot.
6. `sdi_rekap_snapshot kecamatan_id=<kec dari desa yang diisi>` → menjalankan Hitung Rekap kecamatan, Hitung Rekap kabupaten, lalu Snapshot kabupaten pada dataset terbatas & tertutup (OPD sesi). Tanpa OPD sesi cakupannya semua data dan bisa lama — konfirmasi dulu. `hanya_rekap=true` bila snapshot belum diperlukan.
7. Berkas pendukung: `sdi_unggah_berkas daftar_data_id=… wilayah_id=… file={…}`.
8. Setelah entri, status di Pemeriksaan = pending; Walidata Pendukung (admin OPD) lalu Walidata Daerah menelaah (`sdi_walidata cmd=table scroll=1 id=<wilayah_id>` untuk memantau).
