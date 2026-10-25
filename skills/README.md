# Skill `sdi_*` untuk gov3code/kancil

Skill = `SKILL.md` per folder (format opencode: frontmatter `name` + `description`, isi = prosedur).
Pasang di venue kancil: salin folder-folder ini ke `workspace/<slug>/.opencode/skills/` (per project) atau
`~/.config/opencode/skills/` di container (global). Semua skill memakai tool MCP `gov3sdi` (prefix `sdi_`); `sdi_help` juga memakai MCP `gov3sdi-help` (prefix `sdi_help_`, basis pengetahuan `knowledge/`)
dan berperilaku seperti pengguna menjalankan portal: cek identitas/role dulu, konfirmasi sebelum menulis,
laporkan balasan portal apa adanya.

Konvensi dialog (`question` gov3code, #10997): konfirmasi tulis, pilihan kandidat, form field wajib, dan enum parameter
ditampilkan sebagai dialog pilihan di kancil lewat tool `question` — pola A–D lengkap di `sdi_mulai`, tiap skill penulis
membawa aturan minimalnya sendiri. Jawaban kembali sebagai *label* (bukan id), maka label kandidat = `<nama> (<id>)`; aksi
tulis berjalan hanya bila jawaban *persis* label `Ya, <aksi>` (jawaban bebas → tanya ulang; dialog ditutup → batal). Bila
tool `question` tidak ada di sesi (lihat prasyarat runbook), skill jatuh ke teks: opsi bernomor + tunggu jawaban tegas.

| Skill | Peran | Inti |
|---|---|---|
| `sdi_mulai` | semua | orientasi: whoami, konteks, katalog, aturan umum |
| `sdi_webmaster_role` | webmaster/admin | ubah role pengguna (`sdi_role`), penugasan OPD/wilayah/data (`sdi_penugasan`), monitoring petugas (`sdi_sekretariat`) |
| `sdi_produsen_entri` | member ber-OPD (Produsen Data); admin/webmaster hanya uji (`peringatan_role`) | entri nilai per desa dari prompt/Excel → Hitung Rekap → Snapshot (`sdi_rekap_snapshot`) |
| `sdi_impor_unduh` → `sdi_impor_baca` → `sdi_impor_petakan` → `sdi_impor_tulis` | member ber-OPD (Produsen Data) | entri massal dari berkas open data (xlsx/csv/json/xml) di kambing `SDI/impor/`: unduh (MCP kambing) → baca (MCP `gov3bulk` stdio) → kemas payload persis endpoint berdasarkan manifest (`sdi_manifes`) + acuan portal → tulis lewat `sdi_produsendata`/`sdi_perdataset`; field wajib kosong → konfirmasi "data tidak lengkap" |
| `sdi_konversi` | semua | konversi format / pembaca khusus (shp, pdf) lewat MCP berbayar terpisah — konfirmasi biaya dulu |
| `sdi_walidata_pemeriksaan` | admin (Walidata Pendukung → Walidata Daerah) | periksa & setujui/tolak data sektoral berjenjang (`sdi_walidata_telaah jenis=sektoral`) |
| `sdi_pembina_telaah` | admin (Pembina Data bps/bappeda) | telaah metadata + saran |
| `sdi_kueri_data` | semua | "tampilkan data X n tahun terakhir" (Penyebarluasan/Pemanfaatan) |
| `sdi_spasial_kml` | member (unggah), admin putr/diskominfo (telaah) | SHP → KML → unggah; Spasial Circle (metadata jenis_spasial); telaah spasial dua tahap (`sdi_walidata_telaah jenis=spasial`) |
| `sdi_pantau` | member ke atas (grup Sekretariat: admin/webmaster) | pantau proses berjalan lewat dashboard grup menu (`sdi_pantau`): antrian telaah, progres pengisian per OPD/wilayah, data Terbuka belum disetujui; filter Instansi AND Wilayah lewat `sdi_konteks` |
| `sdi_pimpinan` | pimpinan (hak akses akun) | gambaran umum satu tahun dari kueri tetap `sdi_ringkasan_pimpinan` |
| `sdi_help` | semua | panduan & diagnosa: "kenapa tidak bisa…", "bagaimana cara…", field/menu tidak ada — memakai MCP `gov3sdi-help` (`sdi_help_*`) + `sdi_whoami` |
