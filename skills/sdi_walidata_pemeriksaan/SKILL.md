---
name: sdi_walidata_pemeriksaan
description: Walidata (role admin) memeriksa data sektoral di menu Pemeriksaan > Sektoral dari prompt — daftar data pending per wilayah, lihat nilai/riwayat telaah, setujui atau tolak dengan alasan.
---
# sdi_walidata_pemeriksaan

Prasyarat: `sdi_whoami` → role `admin`. Peran ditentukan OPD sesi: OPD penugasan non-BPS = Walidata Pendukung; tanpa OPD = Walidata Daerah (diskominfo); OPD bps = Pembina Data.

1. Wilayah pemeriksaan: default kabupaten (konteks). Untuk kecamatan/desa: `sdi_konteks aksi=pilih_wilayah id=…` atau beri `wilayah_id` langsung.
2. Daftar yang menunggu: `sdi_walidata cmd=table scroll=1 id=<wilayah_id>` → saring `status` = pending; tampilkan id, nama, OPD, nilai, `detail_telaah` (siapa sudah menelaah).
   Rincian metadata: `sdi_walidata cmd=detail id=<daftar_data_id>`; riwayat: `cmd=history id=<daftar_data_id>`; deret nilai: `sdi_data_nilai`.
3. Keputusan: `sdi_walidata_telaah daftar_data_id=… review=approved|rejected catatan="alasan" cek_saja=true` → tampilkan baris + cmd level (kabupaten/kecamatan/kelurahan), minta konfirmasi.
4. Eksekusi tanpa `cek_saja` → laporkan `balasan.notification` ("… berhasil di (approved)"). Catatan wajib — tanpa alasan portal menolak.
5. Aturan status portal: approved oleh ≥2 penelaah → status approved; ada rejected → rejected (produsen memperbaiki → "Revised by Produsen Data").
   Data yang disetujui tampil di Dataset/Penyebarluasan sesuai sifat data.
