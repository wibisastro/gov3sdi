---
name: sdi_produsen_entri
description: Produsen Data mengentri nilai daftar data per desa/kelurahan dari prompt atau berkas Excel tanpa membuka portal (menu Pengumpulan > Per Wilayah) — cocokkan nama/id daftar data, simpan lewat webgrid, laporkan hasil.
---
# sdi_produsen_entri

Prasyarat: `sdi_whoami` → role `member`+ dan `konteks.instansi` terisi (OPD penugasan). Tanpa OPD → minta admin menugaskan (skill sdi_webmaster_role).

1. Tentukan desa/kelurahan: `sdi_konteks aksi=cari_wilayah cari=<nama desa>` → pastikan `level_label` = kelurahan; simpan `id`.
   Bila pengguna menyebut kecamatan saja: `daftar_wilayah id=<kec_id>` lalu tanya desa mana.
2. Tahun: bila disebut, `sdi_konteks aksi=set_tahun tahun=<tahun>` (tahun aktif dipakai portal saat menyimpan).
3. Nilai:
   - Dari prompt: susun `nilai=[{nama:"…", nilai:…}, …]` atau dengan `id` bila diketahui.
   - Dari Excel: `sdi_excel_baca file={name, base64|url}` → tunjukkan kolom; petakan kolom nama/id dan nilai; bila satu berkas berisi
     banyak desa, kelompokkan per desa dan ulangi langkah 4–5 per desa.
4. `sdi_produsen_entri wilayah_id=<id> nilai=[…] cek_saja=true` → tampilkan `cocok` (lama→baru), `tak_cocok`, `dilewati` (formula dihitung server).
   Perbaiki pemetaan yang tak cocok (lihat `daftar_data` dalam balasan) sampai pengguna setuju.
5. `sdi_produsen_entri wilayah_id=<id> nilai=[…]` → laporkan `balasan.notification` ("Webgrid berhasil…") dan ringkasan.
   Catatan portal: nilai yang statusnya sudah `approved` tidak ditimpa; nilai bukan angka ditolak.
6. Berkas pendukung (bukti/lampiran): `sdi_unggah_berkas daftar_data_id=… wilayah_id=… file={…}`.
7. Setelah entri, status di menu Pemeriksaan = pending; beri tahu pengguna bahwa Walidata akan menelaah (`sdi_walidata cmd=table scroll=1 id=<wilayah_id>` untuk memantau).
