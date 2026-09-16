---
name: sdi_webmaster_role
description: Webmaster/admin mengelola pengguna portal SDI dari prompt — ubah role (guest/member/admin), penugasan OPD, wilayah, dan daftar data, sesuai matriks izin halaman Pengaturan > Role dan menu Penugasan.
---
# sdi_webmaster_role

Prasyarat: `sdi_whoami` → `member.role` = `webmaster` (semua) atau `admin` (hanya guest↔member).

## Ubah role
1. Temukan pengguna: `sdi_role aksi=cari email=…` (atau `nama=`). Tampilkan id, nama, email, role sekarang.
2. Konfirmasi ke pengguna: "ubah <nama> dari <role> menjadi <role_baru>?"
3. `sdi_role aksi=ubah email=… role_baru=member|admin|guest` (opsional `status=active|suspended`).
   - `ROLE_FORBIDDEN` → jelaskan matriks: webmaster boleh guest/member/admin → role lain kecuali webmaster (hanya superuser di `xml/superuser.xml`);
     admin hanya guest→member dan member→guest.
4. Ingatkan: pengguna harus logout/login ulang di portal agar role baru dibaca.

## Penugasan (tagging) — alur portal: role dulu, baru penugasan
- OPD: `sdi_opdmember cmd=table scroll=1 id=0` (pohon OPD) → pilih `opd_id`; `cmd=getTags id=<opd_id>` (siapa saja yang sudah ditugaskan);
  `cmd=setTag fields={source_id:<opd_id>, target_id:<member.id>}`; lepas: `cmd=unSetTag fields={id:<id tagging>}`.
  Aturan portal: member OPD hanya boleh tag guest; admin OPD tag guest/member; webmaster bebas.
- Wilayah (kec/desa): `sdi_wilayahmember` pola sama (`source_id` = wilayah_id; `sdi_konteks aksi=daftar_wilayah` untuk id).
- Daftar data (produsen tematik): `sdi_datamember` pola sama (`source_id` = daftar_data_id; `cmd=table2` = daftar data).
- `member.id` (bukan account_id) diambil dari `sdi_role aksi=cari`.

## Rujukan probis
Wiki SDI KUKAR: Roles, Membership, Manual §ROLE MANAGEMENT/PENUGASAN — guest → (webmaster) → member/admin → penugasan OPD → refresh.
