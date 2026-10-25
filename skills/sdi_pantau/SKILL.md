---
name: sdi_pantau
description: Memantau proses SDI yang sedang berjalan lewat dashboard grup menu (Sekretariat, Perencanaan, Pengumpulan, Pemeriksaan, Penyebarluasan) — "siapa yang belum mengisi", "berapa yang mengantre di Walidata Daerah", "kecamatan mana yang tertinggal", "data Terbuka yang belum disetujui" — dibaca live dari sdi_pantau, bisa disaring Instansi dan/atau Wilayah lewat sdi_konteks.
---
# sdi_pantau — dashboard pemantauan proses (live)

Dashboard dihitung langsung dari basis data (kartu "live" tiap panggilan, kartu lain disimpan sementara 60 detik). Isinya **jumlah dan status**,
bukan isi nilai — semua sifat data ikut dihitung. Untuk nilai indikator pakai `sdi_kueri_data`; untuk gambaran pimpinan satu tahun pakai `sdi_pimpinan`.

| Grup (`id`) | Pertanyaan yang dijawab | Siapa boleh |
|---|---|---|
| `pengumpulan` | progres pengisian per OPD, OPD yang lama tidak menyimpan, denyut simpan, rekap/formula tertunda, ditolak menunggu perbaikan, cakupan desa | member ke atas |
| `pemeriksaan` | antrian per meja (Walidata Pendukung / Walidata Daerah / ditolak / disetujui), status per OPD, umur antrian, alasan penolakan, penelaah, telaah Pembina | member ke atas |
| `penyebarluasan` | layak terbit, **Terbuka belum disetujui**, per OPD & per tahun, kelengkapan DCAT, pengiriman e-Walidata | member ke atas |
| `perencanaan` | kelengkapan metadata (kode indikator, satuan, urusan, standar, deskripsi), kecocokan DSSD, anomali, perubahan daftar data | member ke atas |
| `sekretariat` | akun aktif, login terakhir, OPD tanpa petugas aktif, member tanpa penugasan, penyimpan nilai terbanyak, kesehatan snapshot Pemanfaatan | **admin/webmaster** |

## Urutan kerja

1. `sdi_whoami` → role & OPD. Member ber-penugasan OPD selalu melihat OPD-nya saja (`konteks.opd_terkunci = true`); grup `sekretariat` ditolak untuk member (403).
2. Konteks = filter. Dashboard memakai **konteks sesi**, sama dengan topbar portal: Instansi **dan** Wilayah berlaku sekaligus.
   - Lihat dulu: `sdi_konteks aksi=lihat`.
   - Saring OPD: `sdi_konteks aksi=daftar_instansi` → `aksi=pilih_instansi id=<id>` (bukan untuk member terkunci). Semua OPD: `aksi=reset_instansi`.
   - Saring wilayah: `sdi_konteks aksi=cari_wilayah cari="<nama>"` atau `aksi=daftar_wilayah` → `aksi=pilih_wilayah id=<id kecamatan/desa>`. Seluruh kabupaten: `aksi=reset_wilayah`.
   - Konteks ini juga dipakai halaman lain (produsen, walidata) di sesi yang sama — sebutkan ke pengguna konteks apa yang sedang aktif, dan kembalikan
     (`reset_*` atau pilihan semula) bila pengguna hanya ingin melihat sekali.
3. `sdi_pantau cmd=data id=<grup> query={tahun: <tahun>}` (tahun opsional; bawaan tahun aktif portal).
   - Balasan: `konteks` (opd/opd_nama, wilayah_jalur, wilayah_level, tahun) + `bagian[].widget[]` dengan `kolom` + `baris`.
   - Kolom per jenis kartu: `angka`/`progress` = label, jumlah, total, ket, kunci, nada · `status` = status, jumlah · `kolom` = label, seri, jumlah ·
     `denyut` = hari, seri, jumlah · `daftar` = id, judul, ket · `tabel` = kolom bebas.
   - Kartu `lazy: true` belum dihitung → `sdi_pantau cmd=widget scroll=<grup> id=<slug>`. Data segar sekarang juga (abaikan cache): tambah `query={segar: 1}`.
4. Rincian di balik satu angka (kartu ber-`rinci: true` dan baris ber-`kunci`): `sdi_pantau cmd=rinci scroll=<grup> id=<slug> query={kunci: "<kunci>"}`.
   Contoh: `scroll=pemeriksaan id=antrian kunci=pending` (menunggu Walidata Daerah), `scroll=pengumpulan id=ringkas kunci=belum`,
   `scroll=pengumpulan id=progres_opd kunci=<opd_id>`. Rincian maksimal 500 baris dan hanya memuat daftar data yang boleh dilihat akun
   (judul data Tertutup OPD lain tidak muncul walau terhitung di kartu) — katakan bila angka kartu ≠ jumlah baris rincian.
5. Sajikan ringkas: angka utama + 3–5 temuan yang bisa ditindaklanjuti (siapa, berapa, sejak kapan). Selalu sebut **konteks** (instansi, wilayah, tahun).

## Membaca angka dengan benar

- Tanpa wilayah: angka tingkat kabupaten. Wilayah kecamatan/desa: angka **pada wilayah itu**, dan penyebutnya hanya daftar data yang memang
  dikumpulkan di tingkat itu (mis. Sumenep 2025: 542 daftar data tingkat kecamatan, 80 tingkat desa) — jangan bandingkan langsung dengan angka kabupaten.
- Kartu `saring_wilayah: false` / `saring_opd: false` tidak terpengaruh filter (mis. e-Walidata = tingkat kabupaten, Perencanaan & Sekretariat
  seluruh portal) — sebutkan bila pengguna sedang menyaring.
- `pending` = sudah ditelaah Walidata Pendukung, menunggu Walidata Daerah; `belum` = belum ada telaah sama sekali.
- "Terisi" = nilai pada wilayah konteks tidak kosong. "Diisi angka nol" adalah peringatan kewajaran, bukan kesalahan pasti.
- Kartu `galat` → laporkan apa adanya (nama kartu + pesan), jangan menebak angkanya.
