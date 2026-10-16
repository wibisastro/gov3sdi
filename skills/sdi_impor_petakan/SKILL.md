---
name: sdi_impor_petakan
description: Langkah 3 entri massal — tentukan endpoint tujuan dari bentuk tabel, ambil kontrak (sdi_manifes) dan acuan isi dari portal (webgridData / perdataset detail, getDetailKelurahan, getDataWebgrid), lalu minta MCP sdi_bulk `kemas` menyusun payload persis bentuk endpoint; selesaikan pertanyaan (entitas ganda/mirip) lewat dialog, tampilkan konfirmasi "data tidak lengkap" bila field wajib kosong, simpan templat pemetaan. Tidak menulis apa pun.
---
# sdi_impor_petakan — tabel → payload endpoint (manifest + acuan portal)

Prinsip (rencana §Prinsip): acuan pemetaan = **kontrak endpoint portal** (manifest MVC) + data acuan dari endpoint; MCP sdi_bulk hanya mengemas;
**semua field yang diminta manifest wajib** — yang kosong tidak ditebak/dipra-isi, tetapi dikonfirmasi ke pengguna. Tiket uji J.

## 1. Tentukan tujuan dari bentuk tabel (`profil`, `kolom`)
| Bentuk tabel | tujuan `kemas` | cmd portal |
|---|---|---|
| banyak **indikator** untuk satu/beberapa desa, **satu tahun** (kolom indikator + nilai [+ desa] [+ tahun tunggal]) | `produsendata_save` | `sdi_produsendata cmd=save` per desa pada **tahun aktif** |
| satu **daftar data** × banyak wilayah × **semua tahun** (kolom wilayah + kolom per tahun `2022, 2023…`, atau wilayah+tahun+nilai bentuk panjang) | `perdataset_saveWebgrid` | `sdi_perdataset cmd=saveWebgrid` |
| nilai **kabupaten** banyak daftar data × semua tahun | `perdataset_saveWebgridKabupaten` | `sdi_perdataset cmd=saveWebgridKabupaten` |
Berkas **hanya satu tahun** untuk satu daftar data banyak desa → tetap `perdataset_saveWebgrid` **tidak boleh** (semua kolom tahun wajib); pilih `produsendata_save` per desa
(tahun aktif) — jalur yang memang per tahun, tahun lain tidak disentuh (L.8). Ragu → dialog Pola D `header="Jalur entri"` dengan dua opsi + description cmd yang dipakai.

## 2. Ambil kontrak & acuan (gov3sdi)
- Manifest: `sdi_manifes mvc=produsendata cmd=save` / `mvc=perdataset cmd=saveWebgrid|saveWebgridKabupaten` → teruskan **utuh** sebagai argumen `manifest`
  (`baris.kolom`, `baris.wajib`, `wajib` dibaca pengemas; `MANIFEST_TANPA_BARIS` = manifest portal belum lengkap → laporkan, minta dilengkapi di portal, jangan menebak).
- Acuan `produsendata_save`: tahun aktif (`sdi_konteks aksi=set_tahun tahun=…` bila berkas menyebut tahun; `sdi_whoami` → tahun aktif), desa (`sdi_konteks aksi=cari_wilayah` → `level_label=kelurahan`, Pola B bila > 1),
  lalu `sdi_produsendata cmd=webgridData id=<wilayah_id>` per desa → `acuan={"wilayah":[{"id":…, "nama":…, "webgrid":<result>}], "tahun":"<tahun aktif>"}`.
- Acuan `perdataset_saveWebgrid`: daftar data (`sdi_cari_data` / `sdi_perdataset cmd=table scroll=1 id=0`, Pola B bila > 1) → kecamatan: `sdi_perdataset cmd=detail id=<daftar_data_id>` → `acuan=<result>` (`column` = tahun, `data_webgrid` = baris);
  desa dalam satu kecamatan: `cmd=getDetailKelurahan data={id, wilayah_id:<kec_id>}` → `acuan={"daftar_data_id":…, "nama":…, ...result}` (`column_webgrid`, `list_webgrid`). Banyak kecamatan → satu `kemas` per kecamatan.
- Acuan `perdataset_saveWebgridKabupaten`: `sdi_perdataset cmd=table scroll=<n> id=0` lalu `cmd=getDataWebgrid` → `acuan=<result>` (`list`, `column`).
  Catatan: tidak ada cmd `getOptionsTahun` — daftar tahun selalu dari `column`/`column_webgrid` balasan di atas.

## 3. `kemas tabel_id=… tujuan=… manifest=… acuan=… [peta=…] [lewati=…]` (sdi_bulk)
Tanpa `peta` pengemas menebak peran dari header (desa/kelurahan/wilayah → `wilayah_nama`; indikator/nama data → `daftar_data_nama`; `2022`… → `nilai[2022]`; tahun; nilai/jumlah).
Peran: `wilayah_id|wilayah_nama|wilayah_kode|daftar_data_id|daftar_data_nama|daftar_data_kode|tahun|nilai|nilai[<tahun>]|abaikan`. Templat tersimpan: `peta_daftar` → `peta_muat nama=…` → `peta=`.
Baca balasan dan tindak lanjuti **sampai `siap: true`** (ulangi `kemas` setelah tiap jawaban):
- `pertanyaan[]` jenis `peran_kolom` → Pola B pilih kolom untuk peran yang diminta → `peta`.
- jenis `pilih_entitas` (nama ganda/mirip: `kandidat` berlabel `<nama> (<id>)`, opsi `Lewati`) → Pola B per entitas (gabungkan ≤ 4 per dialog); dipilih → tambahkan kolom id ke berkas atau `peta` + nilai, atau sebut ke pengguna untuk memperbaiki berkas; `Lewati` → `lewati=["<nama>"]`.
- jenis `tahun` (produsendata_save: berkas > 1 tahun, atau tahun berkas ≠ tahun aktif) → tanyakan: saring satu tahun / ganti tahun aktif (`set_tahun`) / pakai `perdataset_saveWebgrid` bila semua tahun ada.
- `laporan.tak_terpetakan` tanpa kandidat → tunjukkan baris (nomor + nilai) dan minta pengguna memperbaiki berkas atau `lewati=[<nomor baris>]`; `duplikat`, `bukan_angka` ("n/a", teks), `tahun_tidak_dikenal` (tahun di luar `tahun_acuan`) → sama: perbaiki atau lewati. `tidak_berubah` = sel yang nilainya sama dengan portal (informasi; impor ulang berkas sama → semua tidak berubah).
- **`tidak_lengkap`** (field wajib kosong — mis. kolom tahun yang tidak ada di berkas, sel kosong) → dialog Pola A/B `header="Data tidak lengkap"` yang menyebut `field_hilang` dan jumlah `baris`, opsi:
  `Lengkapi berkas dulu` (tidak ada yang ditulis; selesai) / bila `seragam: true` (berkas satu kolom nilai tanpa tahun) `Nilai untuk tahun <pilih dari tahun_acuan>` → ganti jalur ke `produsendata_save` pada tahun itu (`set_tahun`) **atau** ubah peta kolom nilai → `nilai[<tahun>]` dan tetap wajib melengkapi tahun lain sebelum kirim / `Lewati baris itu` (`lewati=[nomor]`).
  **Dilarang** mengisi tahun yang kosong dengan nilai portal atau nilai tebakan.
- `KOLOM_PERORANGAN` → tolak: kolom nik/no_kk/nama_anak/alamat/telepon tidak boleh ikut; `peta={"<kolom>":"abaikan"}` hanya bila kolom itu memang tidak dipakai, atau minta berkas dibersihkan.
- `ACUAN_*` / `MANIFEST_*` → argumen salah bentuk: ulangi langkah 2 sesuai pesan.
4. Setelah `siap: true`: ringkas ke pengguna — tujuan + cmd, jumlah kelompok (desa/daftar data), `sel`, `tahun_acuan`, ringkasan `laporan` (terpetakan, dilewati, tidak_berubah), kolom tanpa peran yang diabaikan.
   Tawarkan `peta_simpan nama="<daftar data/OPD>" peta=<peta_dipakai> tujuan=…` (Pola A kecil) lalu salin ke kambing `SDI/impor/peta/<nama>.json` (`upload_file`). Lanjut `sdi_impor_tulis`.
