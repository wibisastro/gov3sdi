---
name: sdi_kueri_data
description: Menjawab permintaan data dari prompt ("tampilkan data stunting 3 tahun terakhir", "berapa … per kecamatan") memakai menu Penyebarluasan/Pemanfaatan SDI — cari dataset, ambil deret nilai per wilayah & tahun, sajikan tabel/ringkasan.
---
# sdi_kueri_data

1. Kata kunci: ambil istilah inti (mis. "stunting"). `sdi_cari_data kata_kunci="stunting"` (default sifat terbuka = katalog DCAT publik).
   - Hasil > 1 → dialog pilih lewat tool `question` (Pola B `sdi_mulai`): label `<judul> (<id>)`, description = OPD + satuan; jangan memilih sendiri.
     Hasil > 8 → jangan buat dialog, minta kata kunci tambahan (OPD/tema) lalu cari ulang. Tanpa tool `question` → daftar bernomor lewat teks.
   - Hasil kosong → coba sinonim atau `sifat=terbatas|tertutup` (butuh login/role).
2. Rentang tahun: "3 tahun terakhir" → `tahun_dari = tahun_terbesar_tersedia - 2` (lihat `tahun_tersedia` di balasan pertama, bukan tahun kalender).
3. `sdi_data_nilai daftar_data_id=<id> tahun_dari=… tahun_sampai=… level=kabupaten|kecamatan|kelurahan wilayah="<nama>"`.
   - Sumber `dcat/data` (terbuka) memberi level, kode_wilayah, wilayah, tahun, nilai; sumber `dataset/detail` (bukan terbuka) per kecamatan.
   - `DATA_UNAVAILABLE` = dataset tidak terbuka dan role tidak cukup → jelaskan.
4. Sajikan: tabel wilayah × tahun (pivot), sebut satuan & OPD publisher, tren singkat (naik/turun, selisih). Jangan mengarang nilai; sel kosong = "tidak ada data".
5. Ekspor bila diminta: `sdi_dcat cmd=csv id=<id>` / `cmd=xlsx` (balasan base64 → simpan ke berkas), atau `sdi_terbuka cmd=xlsAll`.
6. Analisis lanjutan (IKU, IPM, PDRB): daftar data bertema itu ada di katalog dengan keyword/tema — pakai `sdi_cari_data` dengan kata kunci tema.
7. Di luar jangkauan skill ini (gabungan beberapa daftar data, rata-rata/peringkat/rasio per wilayah, per kelurahan banyak tahun, "mana yang belum diisi", jumlah per urusan/sifat,
   hasil ratusan baris) → skill `sdi_kueri_kustom` (`sdi_kueri*` → `sdi_kueri` → `sdi_kueri_kirim`). Gambaran umum untuk pimpinan → `sdi_pimpinan`.
   Catatan: `sdi_cari_data sifat=terbatas|tertutup` memakai panel filter M9 (`filterApply`/`filterReset`), bukan `search` lama.
