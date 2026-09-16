---
name: sdi_mulai
description: Orientasi wajib sebelum operasi apa pun di portal SDI lewat MCP gov3sdi — cek identitas & role, konteks wilayah/instansi, temukan MVC/cmd yang tepat, aturan berperilaku seperti pengguna portal.
---
# sdi_mulai — orientasi portal SDI via gov3sdi

1. `sdi_whoami` → catat `member.role`, `peran_sdi`, `konteks.wilayah` (jalur kab→kec→desa), `konteks.instansi` (OPD).
   - `BLOCKED_NO_IDENTITY` → sesi kancil tidak membawa email; hentikan, minta pengguna login ulang di kancil.
   - `BLOCKED_NOBECIKACCOUNT` → pengguna belum pernah login ke portal; minta login sekali di becik (SSO Beo).
2. Jika pengguna menyebut wilayah/OPD tertentu: `sdi_konteks aksi=cari_wilayah cari=<nama>` lalu `pilih_wilayah id=…`;
   OPD: `daftar_instansi` → `pilih_instansi id=…` (member terkunci ke OPD penugasan — jangan paksa).
3. Cari cmd: `sdi_katalog` (ringkasan) → `sdi_katalog mvc=<nama>` (cmd + variabel wajib/opsional) → `sdi_fields mvc=…` untuk form.
4. Panggil `sdi_<mvc>` dengan `cmd` + argumen sesuai katalog. Tabel: `cmd=table scroll=1 id=<induk|0>`; hitung: `cmd=count id=0`.
5. Balasan portal:
   - `class` `is-primary`/`is-info`/`success` = sukses (baca `notification`, `id`).
   - `is-danger`/`danger`/`warning` = gagal — tampilkan `notification` apa adanya (mis. `Unauthorized: …` = role tidak cukup, `NotLogin`).
   - `MISSING_VARS` = lengkapi variabel yang disebut; `CMD_UNKNOWN` = lihat `cmd_tersedia`.
6. Perilaku: sebelum menulis (add/update/del/save/approval/setTag/ubah role) ringkas rencana ke pengguna dan minta konfirmasi,
   kecuali pengguna sudah menyatakan eksekusi langsung. Jangan menaikkan hak sendiri; jangan memakai `sdi_call` untuk
   melompati aturan halaman. Laporkan hasil dengan id/nama record dan kalimat notifikasi portal.
