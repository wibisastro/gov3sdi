---
name: sdi_impor_tulis
description: Langkah 4 entri massal — setelah payload siap (sdi_impor_petakan), minta konfirmasi Pola A lalu kirim tiap payload lewat tool gov3sdi yang sudah ada (sdi_produsendata cmd=save / sdi_perdataset cmd=saveWebgrid|saveWebgridKabupaten) mengikuti aturan sdi_produsen_entri, laporkan balasan portal per kelompok, tulis laporan xlsx ke workspace dan unggah ke kambing, tawarkan Hitung Rekap + Snapshot.
---
# sdi_impor_tulis — kirim payload lewat jalur yang sudah ada

Tiket uji K, L. Otorisasi, tahun aktif, aturan approved, riwayat, formula — semua di handler portal (bukan di agen/MCP). Jalankan hanya bila hasil `kemas` terakhir `siap: true`.

1. **Konfirmasi (Pola A, wajib)** `header="Konfirmasi impor"`: berkas, OPD sesi (`sdi_whoami`), tujuan + cmd, jumlah kelompok & `sel`, wilayah/daftar data & tahun (`tahun_acuan` / tahun aktif), ringkasan laporan (dilewati, tidak_berubah).
   Opsi `Ya, impor` (description = `<tool> cmd=<cmd> ×<n kelompok>`) / `Batal`. Lanjut **hanya** bila jawaban persis `Ya, impor`; jawaban bebas → tanya ulang. Admin/webmaster → `peringatan_role` seperti `sdi_produsen_entri` (uji saja).
2. Untuk `produsendata_save`: pastikan tahun aktif = `kelompok.tahun` (`sdi_konteks aksi=set_tahun`), lalu per kelompok `sdi_produsendata cmd=save data=<payload.data>`.
   Untuk `perdataset_saveWebgrid`: `sdi_perdataset cmd=saveWebgrid data=<payload.data>` per daftar data; `perdataset_saveWebgridKabupaten`: `cmd=saveWebgridKabupaten data=<payload.data>`.
   Kirim **apa adanya** (jangan mengubah/menambah baris). Berhenti pada galat pertama (`is-danger`, `AccessDenied`, `Unauthorized`, `ERROR:Angka baris ke=N Numerik`) — laporkan, jangan mengulang otomatis.
3. Laporkan per kelompok: `result.notification` apa adanya ("Data Berhasil disimpan") + jumlah sel. Ingatkan: sel yang sudah **approved** dilewati portal tanpa pesan (K.3) — nilai di portal tidak berubah; cek lewat `sdi_produsendata cmd=getHistory` / `sdi_perdataset cmd=detail` bila pengguna ragu.
   P1 (member tanpa OPD) → `AccessDenied`/`Unauthorized` dari portal = benar, bukan galat agen (L.1).
4. `laporan_tulis tabel_id=… hasil=[{kelompok, sel, balasan:<balasan tool>}…]` (sdi_bulk) → `path` xlsx; unggah ke kambing `SDI/impor/laporan/<nama>.xlsx` (`upload_file`) dan sebut lokasinya. Komentar ke tiket lebah hanya bila diminta.
5. Status data kini **pending** (Pemeriksaan > Sektoral). Tawarkan Pola D `header="Rekap & snapshot"` → `sdi_rekap_snapshot kecamatan_id=…` (langkah 6 `sdi_produsen_entri`); tanpa OPD sesi cakupannya semua data — sebutkan.
6. Batal di dialog / tool gagal → tidak ada yang ditulis; katakan itu (K.5). Impor ulang berkas yang sama → portal tidak mencatat perubahan untuk nilai yang sama (K.4; `tidak_berubah`).
