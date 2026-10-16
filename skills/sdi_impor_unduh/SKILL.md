---
name: sdi_impor_unduh
description: Langkah 1 entri massal dari berkas — cari berkas open data (xlsx/csv/json/xml) yang sudah diunggah pengguna ke kambing (akun instansi, folder SDI/impor/) lewat MCP kambing, minta tautan unduh sekali-pakai, lalu unduh ke workspace kancil dengan gov3bulk `unduh_url` tanpa memasukkan isinya ke percakapan; tolak yang terlalu besar/format lain. Dilanjutkan sdi_impor_baca → sdi_impor_petakan → sdi_impor_tulis.
---
# sdi_impor_unduh — temukan & unduh berkas dari kambing ke workspace

Rencana & kriteria terima: `rencana/sdi-impor-opendata.md` (repo sdi), tiket uji H (#11024). Prasyarat: MCP **kambing** (akun instansi `instansi-contoh`,
tool `cari` + `tautan_unduh`) dan MCP **gov3bulk** (stdio, root workspace, `unduh_url` aktif — `bulk_info` → `unduh_url: true`) terdaftar di sesi;
`sdi_whoami` (member ber-OPD = Produsen Data; admin/webmaster hanya uji).

1. Pengguna menyebut nama berkas (+ folder). Cari di kambing: `cari nama=<nama atau sebagian> folder=SDI/impor` (rekursif).
   - 1 hasil → tampilkan nama, folder, ukuran, tanggal ubah.
   - > 1 hasil → dialog `question` Pola B (`<nama berkas> (<folder>)`, description = ukuran + tanggal). Jangan memilih sendiri.
   - 0 hasil → `list_folder SDI/impor/` dan tunjukkan isinya (maks 20); jelaskan cara unggah: Nextcloud web/klien ke akun instansi atau *share* ke akun `instansi-contoh`.
   - Tool `cari` belum ada di MCP kambing → pakai `list_folder` pada folder yang disebut pengguna.
2. Sebelum unduh: ekstensi harus xlsx/xlsm/csv/tsv/txt/json/xml dan ukuran ≤ 50 MB (dari hasil `cari`/`list_folder`; gov3bulk memeriksa ulang saat mengunduh).
   - .docx/.pdf/.xls/.shp/.zip/.geojson → **tolak**: sebutkan pembaca/konverter berbayar yang cocok (gov3bulk `cek_berkas path=<nama>` → `alternatif`) dan skill `sdi_konversi`; **jangan** memanggil MCP berbayar tanpa konfirmasi biaya.
   - > 50 MB → tolak, sarankan pecah per kecamatan/daftar data. Berkas ≤ 50 MB tetap bisa ditolak saat dibaca bila > 50.000 sel.
3. Unduh: `tautan_unduh remote_path="SDI/impor/<…>"` (MCP kambing → url sekali-pakai berumur pendek) lalu langsung `unduh_url url=<url>` (gov3bulk).
   Isi berkas tidak lewat percakapan; **jangan menampilkan url** ke pengguna (tiket sekali-pakai). Balasan `unduh_url`: `path` (mis. `sdi/.impor/20261016-1200/stunting-2025.xlsx`), `ukuran`, `tool_baca`.
   - `TAUTAN_KEDALUWARSA` → minta tautan baru sekali, lalu ulangi; gagal lagi → laporkan.
   - `UNDUH_TIDAK_DIKONFIGURASI` / `URL_TIDAK_DIIZINKAN` → konfigurasi venue belum lengkap (admin: `GOV3BULK_UNDUH_PREFIX`); laporkan, jangan mencari jalan lain.
   - **Dilarang** memakai `read_file` (base64) kambing untuk berkas data, walau kecil.
4. Rumah tangga: `bersihkan hari=7` (gov3bulk) sekali per sesi impor; folder `sdi/.impor/` ada di `.gitignore` workspace.
5. Lanjut ke `sdi_impor_baca` dengan `path` dari langkah 3.
