---
name: sdi_impor_baca
description: Langkah 2 entri massal — baca berkas hasil unduhan di workspace dengan tool MCP sdi_bulk per format (baca_xlsx / baca_csv / baca_json / baca_xml) menjadi tabel seragam (kolom, profil, 10 baris pratinjau) tanpa memasukkan seluruh isi ke percakapan; sheet/header/pemisah ditanyakan hanya bila tebakan gagal.
---
# sdi_impor_baca — berkas → tabel seragam (MCP sdi_bulk)

Tiket uji I. Masukan: path relatif workspace dari `sdi_impor_unduh` (mis. `sdi/.impor/20261016-1200/stunting_2025.xlsx`).

1. Pilih tool dari ekstensi (`cek_berkas path=…` → `tool`): `.xlsx/.xlsm` → `baca_xlsx`; `.csv/.tsv/.txt` → `baca_csv`; `.json` → `baca_json`; `.xml` → `baca_xml`.
   Ekstensi lain → `FORMAT_TIDAK_DIDUKUNG` + `alternatif` (MCP konversi berbayar, skill `sdi_konversi`) — jangan dipanggil tanpa konfirmasi biaya.
2. Panggil tanpa opsi dulu. Balasan: `tabel_id`, `kolom`, `jumlah_baris`, `profil` (tipe angka/teks/campuran/kosong, unik, kosong, contoh, `tahun` bila header = tahun, `perorangan`), `pratinjau` (≤ 10 baris), keterangan (`sheet`, `sheet_tersedia`, `baris_header`, `pemisah`, `encoding`, `jalur`, `elemen_baris`).
   Tampilkan ke pengguna: nama berkas, jumlah baris, daftar kolom + tipe + contoh, dan pratinjau — **bukan** seluruh tabel (`tabel_lihat` hanya untuk memeriksa baris tertentu).
3. Bila tebakan salah, tanyakan lewat dialog `question` lalu ulangi dengan opsi:
   - xlsx: `sheet_tersedia` > 1 dan pengguna tidak menyebut sheet → Pola B pilih sheet; header bukan baris 1 (kolom bernama `kolom_1`, `kolom_2`…) → `baris_header=<n>`.
   - csv: kolom cuma satu berisi `;` → `pemisah=";"`; karakter aneh → `encoding="cp1252"`.
   - json: `JSON_TANPA_ARRAY` → `jalur="<kunci.ke.array>"` (balasan menyebut `kunci`); ekspor portal `dcat/data/{id}` (`{kolom, baris}`) dikenali otomatis.
   - xml: `elemen_baris="<tag>"` bila elemen baris tertebak salah (`tag_tersedia`); DOCTYPE/ENTITY ditolak — minta simpan ulang tanpa DTD.
4. Peringatan `perorangan` (nik, no_kk, nama_anak, nama_ibu, alamat, telepon…) → beri tahu: kolom itu tidak boleh menjadi sumber entri; nanti di `kemas` wajib `abaikan` atau berkas dibersihkan.
   `TERLALU_BANYAK_SEL` (> 50.000) / `BERKAS_TERLALU_BESAR` → minta pecah berkas. `PATH_DI_LUAR_ROOT` → path harus di bawah workspace.
5. Catat `tabel_id` dan lanjut ke `sdi_impor_petakan`. Baca ulang (tabel_id baru) bila berkas diganti.
