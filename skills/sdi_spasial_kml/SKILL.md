---
name: sdi_spasial_kml
description: Mengunggah data spasial ke SDI dari berkas SHP yang diberikan pengguna (mis. lewat kambing) — konversi SHP → KML dengan ogr2ogr, lalu unggah ke daftar data spasial + wilayah lewat gov3sdi tanpa membuka portal.
---
# sdi_spasial_kml

Prasyarat: role `member`+ dengan OPD penugasan; daftar data bertipe `jenis=Spasial` sudah ada (lihat `sdi_metadata cmd=table` / `sdi_cari_data`).

1. Ambil berkas: dari tautan kambing (`kambing` MCP `read_file`/`share_public_link`) atau path lokal. SHP butuh set lengkap (.shp .shx .dbf .prj) — bila zip, ekstrak.
2. Konversi (shell): `ogr2ogr -f KML -t_srs EPSG:4326 <keluaran>.kml <masukan>.shp` (pasang `gdal-bin` bila belum ada). Periksa: `ogrinfo -so <keluaran>.kml`.
   Nama berkas tanpa spasi; portal akan memberi prefiks `{kec}_{kel}_`.
3. Tentukan sasaran: `daftar_data_id` spasial (tanya pengguna / `sdi_cari_data`), `wilayah_id` (kabupaten untuk peta kabupaten; kecamatan/desa untuk tematik) via `sdi_konteks`.
4. `sdi_unggah_berkas daftar_data_id=… wilayah_id=… file={name:"batas_desa.kml", base64:"<isi>"}` (atau `url` publik). Balasan berisi nama tersimpan dan `berkas_sekarang`.
5. Verifikasi: `sdi_produsendata cmd=getFiles data={id, wilayah_id}`; untuk lapisan peta portal: `sdi_metadata cmd=getDataSpasial` / `sdi_apispatial cmd=getMap query={filename}`.
6. Telaah spasial berikutnya dilakukan Pembina Data (`sdi_pembinaspasial`).
