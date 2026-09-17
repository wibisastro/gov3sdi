---
name: sdi_help
description: Membantu pengguna portal SDI yang tidak paham caranya atau tersandung error — "bagaimana cara…", "kenapa saya tidak bisa edit/approve/entri…", "field formula tidak ada", "urutan langkahnya apa", "data apa yang harus disiapkan" — dengan menjawab dalam konteks role/persona pengguna dan tugas yang ingin dilakukan, memakai basis pengetahuan MCP gov3sdi-help (tool sdi_help_*).
---
# sdi_help — panduan & diagnosa proses bisnis SDI

Gunakan skill ini bila pengguna bertanya cara melakukan sesuatu di SDI, mengeluh tidak bisa/gagal/error, bingung field atau
menu tidak ada, atau ingin tahu syarat/urutan/data yang diperlukan. Jangan menebak role atau menyalahkan pengguna: **pastikan
konteks dulu, lalu jawab dari basis pengetahuan**, sebutkan sebab, siapa yang berwenang, dan langkah berikutnya.

## Urutan kerja

1. **Konteks pengguna**: panggil `sdi_whoami` (server gov3sdi). Simpan balasan mentahnya untuk diberikan ke tool help sebagai
   argumen `whoami`. Bila `BLOCKED_*`, tetap lanjut: `sdi_help_error kode_atau_pesan=<kode>` lalu jelaskan (mis. belum pernah
   login ke portal).
2. **Konteks data** (bila keluhan menyangkut data tertentu): kumpulkan yang relevan dan mudah didapat —
   `type`/`jenis` (`sdi_metadata cmd=detail id=` atau baris `webgridData`), `status` (`sdi_walidata cmd=table scroll=1 id=<wilayah_id>`),
   `wilayah_level` dan tahun (`sdi_konteks aksi=lihat`). Tanyakan ke pengguna bila tidak bisa diambil; jangan berasumsi.
3. **Pilih tool help sesuai bentuk pertanyaan**:
   - Keluhan "kenapa tidak bisa/gagal/tidak muncul" → `sdi_help_diagnosa gejala="<kalimat pengguna>" whoami=<balasan> konteks={type, jenis, status, wilayah_level, tahun_aktif, tahun_dimaksud, mvc, tombol_sinkron}`.
     Baca `sebab_terdeteksi` (sudah pasti dari konteks) dan `perlu_dipastikan` (cek yang belum diketahui + cara memastikannya).
     Lakukan cek yang bisa dilakukan dengan tool gov3sdi, atau tanyakan, lalu panggil ulang dengan konteks yang lebih lengkap.
   - Pesan error/kode (`Unauthorized: …`, `AccessDenied: …`, `GRID_EMPTY`, `ROLE_FORBIDDEN`, `Member X sudah ada ditugaskan…`) → `sdi_help_error`.
   - "Bagaimana cara / langkah / apa yang harus disiapkan" → `sdi_help_task id=<id>|kata_kunci=… whoami=<balasan> konteks=…` → `task.prasyarat`,
     `task.input` (data yang harus disiapkan), `task.langkah` (urutan + tool), `evaluasi` (prasyarat mana yang belum terpenuhi).
   - "Saya ini siapa / boleh apa / kenapa menu tidak ada" → `sdi_help_persona whoami=<balasan>`; halaman tertentu → `sdi_help_halaman mvc=… whoami=<balasan>`.
   - "Field X tidak ada di form metadata" → `sdi_help_field form=metadata type=… jenis=…` (jawaban khas: type masih angka → ubah ke formula
     dan tekan ikon refresh di sebelah Type).
   - Konsep/penjelasan (alur telaah berjenjang, rumus status, rekap satuan, sifat data) → `sdi_help_cari kata_kunci=…` lalu
     `sdi_help_baca topik=… bagian=…`; aturan lengkap → `sdi_help_aturan bagian=roles|data_model|menu|tasks|errors|diagnosa`.
4. **Jawab ringkas dan bertindak**: (a) sebab dalam satu kalimat, (b) siapa yang berwenang memperbaiki (pengguna sendiri /
   admin OPD / webmaster / Walidata), (c) langkah berikutnya berurutan dengan tool yang dipakai. Bila langkah berikutnya bisa
   dijalankan oleh pengguna ini lewat gov3sdi (mis. dia webmaster dan perlu menugaskan OPD), tawarkan untuk mengerjakannya dan
   pindah ke skill terkait (`sdi_webmaster_role`, `sdi_produsen_entri`, `sdi_walidata_pemeriksaan`, `sdi_pembina_telaah`,
   `sdi_spasial_kml`, `sdi_kueri_data`). Bila butuh role lain, katakan siapa yang harus diminta dan apa persisnya (mis.
   "minta webmaster: ubah role ke member, lalu login ulang; lalu admin OPD menugaskan OPD").
5. Ingatkan aturan yang sering terlewat: role baru butuh **login ulang**; penugasan cukup **refresh**; entri hanya di
   **desa/kelurahan** pada **tahun aktif**; nilai **approved terkunci**; status approved butuh **dua** Walidata; type
   **formula/pertumbuhan dihitung server**; jenis **Spasial = unggah KML**; **satu akun satu OPD**.

## Contoh

- "Kenapa saya tidak bisa edit?" → whoami: role guest → `sdi_help_diagnosa` → sebab: guest; berwenang: webmaster/admin ubah role → member,
  login ulang, lalu penugasan OPD → tawarkan `sdi_help_task id=ubah_role`.
- "Field formula di dataset X tidak ada" → `sdi_metadata cmd=detail id=X` → type angka → `sdi_help_field type=angka` → jawab: field Formula
  hanya untuk type formula; ubah Type → Formula lalu klik ikon refresh; simpan; nilai akan dihitung dari rumus `#id`.
- "Sudah saya approve kok masih pending" → `sdi_walidata cmd=table` → `detail_telaah` hanya satu penelaah → `sdi_help_diagnosa` → status
  approved butuh Walidata Pendukung + Walidata Daerah.
