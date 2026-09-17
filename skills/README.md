# Skill `sdi_*` untuk gov3code/kancil

Skill = `SKILL.md` per folder (format opencode: frontmatter `name` + `description`, isi = prosedur).
Pasang di venue kancil: salin folder-folder ini ke `workspace/<slug>/.opencode/skills/` (per project) atau
`~/.config/opencode/skills/` di container (global). Semua skill memakai tool MCP `gov3sdi` (prefix `sdi_`); `sdi_help` juga memakai MCP `gov3sdi-help` (prefix `sdi_help_`, basis pengetahuan `knowledge/`)
dan berperilaku seperti pengguna menjalankan portal: cek identitas/role dulu, konfirmasi sebelum menulis,
laporkan balasan portal apa adanya.

| Skill | Peran | Inti |
|---|---|---|
| `sdi_mulai` | semua | orientasi: whoami, konteks, katalog, aturan umum |
| `sdi_webmaster_role` | webmaster/admin | ubah role pengguna (`sdi_role`), penugasan OPD/wilayah/data (`sdi_penugasan`), monitoring petugas (`sdi_sekretariat`) |
| `sdi_produsen_entri` | member ber-OPD (Produsen Data); admin/webmaster hanya uji (`peringatan_role`) | entri nilai per desa dari prompt/Excel → Hitung Rekap → Snapshot (`sdi_rekap_snapshot`) |
| `sdi_walidata_pemeriksaan` | admin (Walidata Pendukung → Walidata Daerah) | periksa & setujui/tolak data sektoral berjenjang (`sdi_walidata_telaah jenis=sektoral`) |
| `sdi_pembina_telaah` | admin (Pembina Data bps/bappeda) | telaah metadata + saran |
| `sdi_kueri_data` | semua | "tampilkan data X n tahun terakhir" (Penyebarluasan/Pemanfaatan) |
| `sdi_spasial_kml` | member (unggah), admin putr/diskominfo (telaah) | SHP → KML → unggah; Spasial Circle (metadata jenis_spasial); telaah spasial dua tahap (`sdi_walidata_telaah jenis=spasial`) |
| `sdi_help` | semua | panduan & diagnosa: "kenapa tidak bisa…", "bagaimana cara…", field/menu tidak ada — memakai MCP `gov3sdi-help` (`sdi_help_*`) + `sdi_whoami` |
