---
name: sdi_spasial_kml
description: Data spasial SDI dari prompt — unggah KML (konversi SHP → KML dengan ogr2ogr), Spasial Circle, dan telaah spasial dua tahap (Admin Pendukung Dinas Pertanahan → Admin Global Diskominfo) — narasi wiki UPLOAD KML, SPASIAL CIRCLE, PENELAHAAN SPASIAL - ADMIN PENDUKUNG/GLOBAL.
---
# sdi_spasial_kml

Dialog `question` (pola di `sdi_mulai`): lanjut hanya bila jawaban **persis** label `Ya, …`; jawaban bebas → tanya ulang; dialog ditutup/gagal → batal. Tanpa tool `question` → opsi bernomor lewat teks.

## Unggah KML (narasi UPLOAD KML — admin/webmaster, menu Produsen)
1. Berkas: dari tautan kambing (`kambing` MCP `read_file`/`share_public_link`) atau path lokal. SHP butuh set lengkap (.shp .shx .dbf .prj); zip → ekstrak.
2. Konversi (shell): `ogr2ogr -f KML -t_srs EPSG:4326 <keluaran>.kml <masukan>.shp` (pasang `gdal-bin` bila belum ada); cek `ogrinfo -so <keluaran>.kml`. Nama berkas tanpa spasi; portal memberi prefiks `{kec}_{kel}_`.
3. Sasaran: data bertipe `jenis=Spasial` — cari dengan `sdi_cari_data "SPASIAL"` atau `sdi_produsendata cmd=table scroll=1 id=<wilayah_id>` lalu saring jenis Spasial (portal: ketik "SPASIAL" di kolom search). Tingkat: kabupaten → `wilayah_id` kabupaten; kecamatan/desa → id wilayah itu (`sdi_konteks cari_wilayah`).
   > 1 daftar data Spasial yang cocok → dialog pilih (Pola B): label `<nama> (<id>)`, description = OPD + level.
4. Cek dulu `sdi_produsendata cmd=getFiles data={id, wilayah_id}`; lalu dialog konfirmasi (Pola A) `header="Konfirmasi unggah"` menyebut daftar data, wilayah, nama berkas,
   dan berkas yang **sudah ada** di wilayah itu (bila ada — unggahan menggantikannya); opsi `Ya, unggah` (description = `sdi_unggah_berkas …`) / `Batal`.
   `sdi_unggah_berkas daftar_data_id=… wilayah_id=… file={name:"batas_desa.kml", base64:"<isi>"}` (atau `url`). Balasan = nama tersimpan + `berkas_sekarang` (padanan "file kml berhasil di upload").
5. Verifikasi: `sdi_produsendata cmd=getFiles data={id, wilayah_id}`; lapisan peta: `sdi_index cmd=downloadFileKml id=…` / `sdi_apispatial cmd=getMap query={filename}`.

## Spasial Circle (narasi SPASIAL CIRCLE — Admin Global, menu Metadata > Daftar)
1. Pilih OPD (`sdi_konteks pilih_instansi`). Cari data spasial titik yang sudah punya KML: `sdi_metadata cmd=getDataSpasialPoint`; data statistik pendamping: `cmd=getDataStatistik`.
2. Ubah jenis spasial jadi lingkaran: `sdi_metadata cmd=edit id=<id>` → `cmd=update fields={...record, jenis_spasial:"lingkaran"}` (nilai persis lihat `sdi_fields mvc=metadata` / dropdown portal).
3. Dialog konfirmasi (Pola A) `header="Konfirmasi circle"` menyebut data titik (id), radius meter, dan data statistik pendamping (nama + id); opsi `Ya, buat circle` / `Batal`.
   Lalu `sdi_metadata cmd=saveSpasialLingkaran data={id:<id data titik>, row:<record hasil edit>, radius:<meter>, statistikId:[<id data statistik>]}` → portal membuat formula `#id+radius+(#stat…)` dan KML lingkaran.
4. Lihat hasil: `sdi_pembinaspasial cmd=table scroll=1 id=<wilayah_id>` lalu peta via KML.

## Telaah spasial dua tahap (narasi PENELAHAAN SPASIAL — menu Pemeriksaan > Spasial)
- Tahap 1 **Admin Pendukung** = admin ber-tagging OPD Dinas Pertanahan dan Penataan Ruang; tahap 2 **Admin Global** = admin diskominfo (pilih OPD dulu).
- Tingkat kabupaten/kecamatan/kelurahan = konteks wilayah (`sdi_konteks pilih_wilayah`).
- Cek peta dulu (KML), riwayat: `sdi_pembinaspasial cmd=history id=…`.
- Keputusan: sama dengan `sdi_walidata_pemeriksaan` — keputusan/catatan belum disebut → dialog `Keputusan` (Setujui/Tolak) + `Catatan telaah` (bebas, wajib);
  `sdi_walidata_telaah jenis=spasial daftar_data_id=… review=approved|rejected catatan="…" cek_saja=true` → dialog konfirmasi (Pola A) `Ya, setujui` / `Ya, tolak` / `Batal` → eksekusi.
