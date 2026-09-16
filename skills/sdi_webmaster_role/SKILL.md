---
name: sdi_webmaster_role
description: Webmaster/admin mengelola pengguna portal SDI dari prompt — ubah role (guest/member/admin), penugasan OPD, wilayah, dan daftar data, serta monitoring Sekretariat; mengikuti narasi wiki PENGUBAHAN ROLE GUEST/MEMBER/ADMIN, PENUGASAN OPD/WILAYAH/DATA, SEKRETARIAT - MONITORING.
---
# sdi_webmaster_role

Prasyarat: `sdi_whoami` → `member.role` = `webmaster` (semua) atau `admin` (penugasan; ubah role hanya guest↔member).

## Ubah role (narasi PENGUBAHAN ROLE GUEST / MEMBER / ADMIN)
1. Temukan pengguna: `sdi_role aksi=cari email=…` (atau `nama=`); tool menyisir halaman Roles guest→webmaster beberapa scroll. Tampilkan id, nama, email, role sekarang.
2. Konfirmasi: "ubah <nama> dari <role> menjadi <role_baru>?"
3. `sdi_role aksi=ubah email=… role_baru=member|admin|guest` (opsional `status=active|suspended`).
   Matriks portal: webmaster → guest jadi member/admin, member jadi guest/admin, admin jadi guest/member; role webmaster hanya lewat Super User (`xml/superuser.xml`). Admin hanya guest↔member. `ROLE_FORBIDDEN` → jelaskan.
4. Balasan sukses = "Operasi UPDATE berhasil" (portal: akun hilang dari halaman role lama + "Update Berhasil"). Ingatkan pengguna login ulang.

## Penugasan (narasi PENUGASAN OPD / WILAYAH / DATA) — admin atau webmaster
Alur portal: pastikan akun ada (cari di tabel Akun) → pilih induk (Eselon 1 - Bupati → OPD; Kecamatan → Kelurahan; Data) → tombol Tags → cari akun → "Tagging Berhasil".
- Satu tool: `sdi_penugasan jenis=opd|wilayah|data aksi=daftar|tag|lepas target=<id atau nama OPD/wilayah/daftar data> pengguna=<email atau nama>`.
  - `aksi=daftar target=…` → siapa yang sudah ditugaskan (getTags).
  - `aksi=tag` → setTag; balasan sukses `is-primary`; 409/AlreadyTagged bila sudah ada.
  - `aksi=lepas` → unSetTag pada baris tagging pengguna itu.
  - Wilayah: kecamatan atau kelurahan (tool mencari lewat pencarian wilayah); Data: nama daftar data (substring unik).
- Aturan portal: member OPD hanya boleh tag guest; admin OPD tag guest/member; webmaster bebas. Pengguna yang ditugaskan OPD harus refresh/login ulang agar OPD-nya aktif.
- Tool per-MVC bila perlu detail: `sdi_opdmember`, `sdi_wilayahmember`, `sdi_datamember` (cmd table/getTags/setTag/unSetTag).

## Monitoring (narasi SEKRETARIAT - MONITORING)
`sdi_sekretariat cmd=table scroll=1 id=0` → daftar petugas + role + tagging OPD/wilayah; `cmd=detail id=<account_id>` → login terakhir, jumlah login, daftar data yang ditugaskan (padanan tombol "+" di portal).
