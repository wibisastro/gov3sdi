---
name: sdi_konversi
description: Arah sebaliknya & format lain — unduh data dari portal (tool gratis yang sudah ada) lalu konversi format (xlsx↔csv↔json↔xml, shp→kml, geojson→kml, pdf-tabel→xlsx) atau baca format khusus lewat MCP konversi BERBAYAR terpisah (billing pesut), hanya setelah konfirmasi biaya; hasil diunggah ke kambing SDI/konversi/ atau dipakai sdi_impor_petakan. Bila MCP berbayar belum terdaftar, jelaskan dan berhenti.
---
# sdi_konversi — konversi format lewat MCP berbayar (terpisah)

Rencana §1#10 (tiket uji M). Yang gratis & sudah ada: unduh dari portal (`sdi_dcat cmd=csv|xlsx id=`, `sdi_terbuka` csv/xls, `sdi_kueri_kirim`), unggah ke kambing (MCP kambing `upload_file`),
pembaca xlsx/csv/json/xml (gov3bulk). Yang berbayar: **konversi antar format** dan **pembaca khusus** (`baca_shp`, `baca_pdf_tabel`) di MCP terpisah (nama kerja `gov3konversi`, pesut; billing tertanam di MCP).

1. Cek MCP berbayar ada di sesi (tool berawalan `konversi_`/`baca_shp`…). Tidak ada → jelaskan: "konversi <dari>→<ke> adalah layanan berbayar yang belum terpasang di venue ini; minta admin venue mengaktifkan MCP konversi" dan berhenti (M.4). Jangan mencoba mengonversi sendiri lewat skrip.
2. Sumber: berkas portal (unduh dulu lewat tool gratis → simpan ke workspace `sdi/.impor/<stamp>/`) atau berkas kambing (`tautan_unduh` → gov3bulk `unduh_url`, seperti `sdi_impor_unduh`).
3. **Konfirmasi biaya (Pola A)** `header="Konversi berbayar"`: berkas, format tujuan, perkiraan biaya/tarif dari deskripsi tool (sebut "tarif menurut MCP konversi"), opsi `Ya, konversi (berbayar)` / `Batal`. Batal → tanpa tagihan, tidak ada panggilan (M.2).
4. Panggil tool konversi dengan kontrak: masukan `path` workspace atau url kambing + `ke=<format>`; keluaran berkas di workspace/kambing + metadata, atau tabel seragam (`tabel_id`) yang bisa langsung ke `kemas`.
5. Hasil: unggah ke kambing `SDI/konversi/<nama>.<ext>` (`upload_file`) dan beri tautan; shp→kml → lanjut `sdi_spasial_kml` / `sdi_unggah_berkas` (M.3); tabel → `sdi_impor_petakan`.
