---
name: sdi_impor_unduh
description: Langkah 1 entri massal dari berkas — cari berkas open data (xlsx/csv/json/xml) yang sudah diunggah pengguna ke kambing (akun instansi, folder SDI/impor/) lewat MCP kambing, unduh ke workspace kancil tanpa memasukkan isinya ke percakapan, tolak yang terlalu besar/format lain. Dilanjutkan sdi_impor_baca → sdi_impor_petakan → sdi_impor_tulis.
---
# sdi_impor_unduh — temukan & unduh berkas dari kambing ke workspace

Rencana & kriteria terima: `rencana/sdi-impor-opendata.md` (repo sdi), tiket uji H. Prasyarat: MCP **kambing** (akun instansi `instansi-contoh`)
dan MCP **gov3bulk** (stdio, root workspace) terdaftar di sesi; `sdi_whoami` (member ber-OPD = Produsen Data; admin/webmaster hanya uji).

1. Pengguna menyebut nama berkas (+ folder). Cari di kambing: `find_by_name` di `SDI/impor/` (atau `list_folder SDI/impor/<folder yang disebut>`).
   - 1 hasil → tampilkan nama, ukuran, tanggal ubah. - > 1 hasil → dialog `question` Pola B (`<nama berkas> (<folder>)`, description = ukuran + tanggal). Jangan memilih sendiri.
   - 0 hasil → `list_folder SDI/impor/` dan tunjukkan isinya (maks 20); jelaskan cara unggah: Nextcloud web/klien ke akun instansi atau *share* ke akun `instansi-contoh`.
2. Sebelum unduh: ekstensi harus xlsx/xlsm/csv/tsv/txt/json/xml dan ukuran ≤ 20 MB (cek dari metadata kambing; `cek_berkas` gov3bulk setelah unduh memeriksa ulang).
   - .docx/.pdf/.xls/.shp/.zip/.geojson → **tolak**: sebutkan pembaca/konverter berbayar yang cocok (`cek_berkas` → `alternatif`) dan skill `sdi_konversi`; **jangan** memanggil MCP berbayar tanpa konfirmasi biaya.
   - > 20 MB → tolak, sarankan pecah per kecamatan/daftar data.
3. Unduh: `download_file(remote_path="SDI/impor/<…>", local_path="/workspace/sdi/.impor/<YYYYMMDD-HHMM>/<nama berkas>")` (MCP kambing menulis ke disk; isi tidak lewat konteks).
   Sebut path lokal relatif workspace (`sdi/.impor/<stamp>/<nama>`) — path inilah argumen `path` tool `baca_*`.
4. Rumah tangga: `bersihkan hari=7` (gov3bulk) sekali per sesi impor; folder `sdi/.impor/` ada di `.gitignore` workspace.
5. Lanjut ke `sdi_impor_baca`. Jangan menampilkan isi berkas, jangan `read_file` (base64) untuk data.
