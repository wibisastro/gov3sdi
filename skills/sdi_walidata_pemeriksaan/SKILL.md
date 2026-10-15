---
name: sdi_walidata_pemeriksaan
description: Pemeriksaan data sektoral berjenjang oleh Walidata Pendukung (admin OPD) lalu Walidata Daerah/Admin Global (diskominfo) di menu Pemeriksaan > Sektoral — daftar data pending per wilayah, riwayat telaah, setujui/tolak dengan catatan; narasi wiki PENELAHAAN - WALIDATA PENDUKUNG dan PENELAAHAN - WALIDATA DAERAH.
---
# sdi_walidata_pemeriksaan

Prasyarat: `sdi_whoami` → role `admin`. Tahapannya berjenjang:
- **Walidata Pendukung** = admin ber-tagging OPD (portal: "Admin OPD"). Data yang tampil = OPD tagging-nya. Menelaah dulu.
- **Walidata Daerah / Admin Global** = admin diskominfo (tanpa tagging OPD). Harus **memilih OPD** dulu (dropdown OPD di header portal = `sdi_konteks aksi=pilih_instansi id=<opd>`), dan hanya boleh menelaah data yang sudah di-approve Walidata Pendukung.
- Admin ber-tagging OPD bps = Pembina Data (telaah metadata, skill sdi_pembina_telaah).

Dialog `question` (pola di `sdi_mulai`): lanjut hanya bila jawaban **persis** label `Ya, …`; jawaban bebas → tanya ulang; dialog ditutup/gagal → batal. Tanpa tool `question` → opsi bernomor lewat teks.

Langkah:
1. Wilayah: kabupaten (default konteks); kecamatan/kelurahan → `sdi_konteks aksi=pilih_wilayah id=…` atau beri `wilayah_id` langsung (padanan listbox Kecamatan/Kelurahan).
2. Daftar pending: `sdi_walidata cmd=table scroll=1 id=<wilayah_id>` → saring `status` = pending; tampilkan id, nama, OPD, nilai, `detail_telaah` (siapa sudah menelaah — untuk Walidata Daerah pastikan sudah ada approval Pendukung).
   Rincian: `sdi_walidata cmd=detail id=…`; riwayat: `cmd=history id=…`; deret nilai: `sdi_data_nilai`.
   Pending > 1 dan pengguna tidak menunjuk salah satu → dialog pilih (Pola B): label `<nama> (<id>)`, description = OPD + nilai + penelaah; maks ±8, lebih → persempit wilayah/nama.
3. Keputusan/catatan belum disebut → satu panggilan `question` dua pertanyaan (Pola D): `header="Keputusan"` opsi `Setujui` / `Tolak` (description = arti status di portal),
   dan `header="Catatan telaah"` (jawaban bebas, wajib — portal menolak catatan kosong).
   Lalu `sdi_walidata_telaah daftar_data_id=… review=approved|rejected catatan="alasan" cek_saja=true` → baris + cmd level (kabupaten/kecamatan/kelurahan) →
   dialog konfirmasi (Pola A) `header="Konfirmasi telaah"`: opsi `Ya, setujui` atau `Ya, tolak` (sesuai `review`; description = cmd level + catatan) dan `Batal`.
4. Eksekusi tanpa `cek_saja` → `balasan.notification` "… berhasil di (approved)"; status berubah dari Pending menjadi Approved/Rejected. Catatan wajib.
5. Aturan status: approved oleh ≥2 penelaah → approved; ada rejected → rejected (produsen memperbaiki → "Revised by Produsen Data"). Data yang disetujui tampil di Dataset/Penyebarluasan sesuai sifat data.
