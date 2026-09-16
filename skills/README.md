# Skill `sdi_*` untuk gov3code/kancil

Skill = `SKILL.md` per folder (format opencode: frontmatter `name` + `description`, isi = prosedur).
Pasang di venue kancil: salin folder-folder ini ke `workspace/<slug>/.opencode/skills/` (per project) atau
`~/.config/opencode/skills/` di container (global). Semua skill memakai tool MCP `gov3sdi` (prefix `sdi_`)
dan berperilaku seperti pengguna menjalankan portal: cek identitas/role dulu, konfirmasi sebelum menulis,
laporkan balasan portal apa adanya.

| Skill | Peran | Inti |
|---|---|---|
| `sdi_mulai` | semua | orientasi: whoami, konteks, katalog, aturan umum |
| `sdi_webmaster_role` | webmaster/admin | ubah role pengguna & penugasan OPD/wilayah |
| `sdi_produsen_entri` | member (Produsen Data) | entri nilai per desa dari prompt/Excel |
| `sdi_walidata_pemeriksaan` | admin (Walidata) | periksa & setujui/tolak data sektoral |
| `sdi_pembina_telaah` | admin (Pembina Data bps/bappeda) | telaah metadata + saran |
| `sdi_kueri_data` | semua | "tampilkan data X n tahun terakhir" (Penyebarluasan/Pemanfaatan) |
| `sdi_spasial_kml` | member | SHP → KML → unggah ke daftar data spasial |
