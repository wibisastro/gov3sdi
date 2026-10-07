---
name: sdi_mulai
description: "Orientasi wajib sebelum operasi apa pun di portal SDI lewat MCP gov3sdi — cek identitas & role, konteks wilayah/instansi, temukan MVC/cmd yang tepat, aturan berperilaku seperti pengguna portal. Rujukan proses bisnis: wiki lebah project sdi halaman Narasi."
---
# sdi_mulai — orientasi portal SDI via gov3sdi

Sumber kebenaran proses bisnis = wiki `lebah.gov3.id/projects/sdi/wiki/Narasi` (18 narasi per peran); skill `sdi_*` adalah terjemahannya ke tool.

1. `sdi_whoami` → catat `member.role`, `peran_sdi`, `konteks.wilayah` (jalur kab→kec→desa), `konteks.instansi` (OPD).
   - `BLOCKED_NO_IDENTITY` → sesi kancil tidak membawa email; hentikan, minta pengguna login ulang di kancil.
   - `BLOCKED_NOBECIKACCOUNT` → pengguna belum pernah login ke portal. Aktivasi akun SSO & login pertama (narasi AKTIVASI DAN LOGIN, LUPA PASSWORD) hanya bisa lewat browser: https://portal-sdi-instansi-contoh.go.id → Login → SSO. Setelah itu role awal = guest.
2. Jika pengguna menyebut wilayah/OPD tertentu: `sdi_konteks aksi=cari_wilayah cari=<nama>` lalu `pilih_wilayah id=…`;
   OPD: `daftar_instansi` → `pilih_instansi id=…` (member terkunci ke OPD penugasan — jangan paksa; Walidata Daerah/Admin Global memilih OPD lewat ini, sama dengan dropdown OPD di header portal).
3. Cari cmd: `sdi_katalog` (ringkasan) → `sdi_katalog mvc=<nama>` (cmd + variabel wajib/opsional) → `sdi_fields mvc=…` untuk form.
4. Panggil `sdi_<mvc>` dengan `cmd` + argumen sesuai katalog. Tabel: `cmd=table scroll=1 id=<induk|0>` (scroll 2, 3, … bila belum ketemu — sama dengan "pilih scroll selanjutnya" di portal); hitung: `cmd=count id=0`.
5. Balasan portal:
   - `class` `is-primary`/`is-info`/`success` = sukses (baca `notification`, `id`) — padanan notifikasi "Update Berhasil"/"Tagging Berhasil"/"Webgrid berhasil" di portal.
   - `is-danger`/`danger`/`warning` = gagal — tampilkan `notification` apa adanya (`Unauthorized: …` = role tidak cukup, `NotLogin`, `AccessDenied: …`).
   - `MISSING_VARS` = lengkapi variabel yang disebut; `CMD_UNKNOWN` = lihat `cmd_tersedia`.
6. Perilaku: sebelum menulis (add/update/del/save/approval/setTag/ubah role/snapshot) ringkas rencana ke pengguna dan minta konfirmasi,
   kecuali pengguna sudah menyatakan eksekusi langsung. Jangan menaikkan hak sendiri; jangan memakai `sdi_call` untuk
   melompati aturan halaman. Laporkan hasil dengan id/nama record dan kalimat notifikasi portal.

Peta narasi → skill: PENGUBAHAN ROLE *, PENUGASAN OPD/WILAYAH/DATA, SEKRETARIAT - MONITORING → `sdi_webmaster_role`;
INPUT DATA *, HITUNG REKAP - SNAPSHOT → `sdi_produsen_entri`; PENELAAHAN WALIDATA PENDUKUNG/DAERAH → `sdi_walidata_pemeriksaan`;
PENELAHAAN SPASIAL *, UPLOAD KML, SPASIAL CIRCLE → `sdi_spasial_kml`; telaah metadata Pembina Data → `sdi_pembina_telaah`; kueri → `sdi_kueri_data`.
