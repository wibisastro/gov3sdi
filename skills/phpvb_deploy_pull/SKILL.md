---
name: phpvb_deploy_pull
description: "Naikkan app phpVB yang sudah di-push dari proyek kancil ke server live portal — inisialisasi pertama app di server (checkout, basis data, kredensial), tarik commit terbaru, jalankan berkas sql/ satu per satu dengan persetujuan, lalu cek status. Dipakai untuk deploy, pull ke server live, pasang atau init app di server, naikkan ke live, jalankan migrasi atau sql, dan saat pull ke server live gagal karena app belum ada di server. Commit dan push dikerjakan phpvb_deploy_push."
---
# phpvb_deploy_pull — repo ke server live

Proyek di `/workspace/<app>` hanyalah clone. Situs live adalah checkout terpisah `/var/www/<app>` di server portal,
**di luar** kontainer ini. Satu-satunya jalan ke sana adalah kunci deploy terbatas yang disiapkan admin per server di
**`/workspace/.opencode/deploy-live.env`**:

```sh
. /workspace/.opencode/deploy-live.env   # mengisi DEPLOY_SSH (perintah ssh lengkap) dan DEPLOY_URL (https://portal)
$DEPLOY_SSH apps
```

Berkas itu tidak ada → **berhenti** dan laporkan: server ini belum punya jalur deploy. Jangan menebak host, kunci, atau
URL, dan jangan menambah opsi ssh apa pun. Kunci ini hanya meloloskan perintah di tabel berikut; shell bebas, `..`, dan
`/` di nama berkas ditolak di server.

| Perintah | Arti |
|---|---|
| `$DEPLOY_SSH apps` | app yang sudah terpasang dan yang boleh di-init |
| `$DEPLOY_SSH init:<app>` | **sekali per app**: clone ke `/var/www/<app>`, pasang di `apps/<app>` framework, buat DB `<app>_staging` + user + kredensial |
| `$DEPLOY_SSH pull:<app>` | `git pull --ff-only` di `/var/www/<app>`, lalu daftar `sql/*.sql` yang berubah |
| `$DEPLOY_SSH sql:<app>:<berkas>` | jalankan **satu** berkas `sql/<berkas>` ke `<app>_staging` |
| `$DEPLOY_SSH status:<app>` | HEAD vs origin, belum di-pull, berkas `sql/`, tabel di DB, kode HTTP halaman |
| `$DEPLOY_SSH pull` / `$DEPLOY_SSH sql:<berkas>` | jalur lama khusus `sdi` (tetap berlaku) |

`<app>` = nama folder proyek ini (`basename` dari direktori kerja), sama dengan nama repo dan prefiks URL.

## Alur

0. **Pastikan sedang di proyek yang benar** — `<app>` diambil dari direktori kerja sesi ini; jangan men-deploy proyek
   lain. Pastikan pengguna memang meminta deploy.
1. **Pastikan sudah di-push.** `git fetch origin` lalu `git status -sb` dan `git log origin/master..HEAD`: harus bersih
   dan kosong. Kalau masih ada perubahan atau commit yang belum di-push, kerjakan dulu skill `phpvb_deploy_push`
   (server hanya menarik dari repo).
2. **Cek keadaan server:** `$DEPLOY_SSH apps`.
   - `<app>` di "belum init" → langkah 3.
   - `<app>` di "terpasang" → langkah 4.
   - `<app>` tidak muncul sama sekali → **berhenti**. App belum diizinkan admin (allowlist di server dan wrapper
     git). Laporkan ke pengguna; jangan mencoba nama lain.
3. **Init (sekali).** Minta persetujuan pengguna — langkah ini membuat basis data dan user MySQL baru — lalu
   `$DEPLOY_SSH init:<app>`. Keluaran berurutan `== 1.` sampai `== selesai`; password tidak pernah tampil (dan jangan
   pernah diminta/dicari). Init juga menyalin tabel framework (`member`, `instansi`, `wilayah`, `kementerian`,
   `options`) ke DB app — akun login sama dengan portal. Aman diulang: bagian yang sudah ada dilewati. Init sudah berisi clone terbaru, jadi
   lanjut ke langkah 5.
4. **Pull:** `$DEPLOY_SSH pull:<app>` → hash lama → baru dan daftar `sql/` yang berubah.
5. **Migrasi SQL — tidak pernah otomatis.**
   - Setelah init: semua berkas `sql/` perlu dijalankan (DB masih kosong). Setelah pull: hanya yang terdaftar berubah.
   - Tunjukkan daftar berkasnya ke pengguna dan jelaskan isinya dari salinan di workspace (`sql/<berkas>`: tabel apa,
     `CREATE`/`ALTER`/`DROP`?). Tentukan urutan: tabel rujukan dulu (mis. jenis/kategori/master), baru tabel yang
     merujuknya.
   - **Minta persetujuan eksplisit per berkas**, lalu `$DEPLOY_SSH sql:<app>:<berkas>` satu per satu. Berhenti di galat
     pertama dan laporkan pesannya persis.
   - Berkas yang berisi `DROP TABLE`/`TRUNCATE`/`DELETE` tanpa `WHERE` di app yang sudah berisi data: peringatkan
     pengguna secara khusus sebelum minta persetujuan.
   - Berkas sql yang sudah pernah dijalankan jangan diulang tanpa alasan — `CREATE TABLE` tanpa `IF NOT EXISTS`
     akan galat "already exists"; itu tanda sudah terpasang, bukan kerusakan.
6. **Verifikasi:** `$DEPLOY_SSH status:<app>` → `belum di-pull: 0`, `ubahan lokal: 0`, tabel yang diharapkan ada, kode HTTP.
   Lalu buka/curl halaman `$DEPLOY_URL/<app>/<mvc>` (dengan `-H "Accept: application/json"` untuk
   endpoint data). `200` belum tentu sukses — baca isinya (`class`/`notification`). 302/401 ke halaman login = app
   termuat, butuh sesi. 500 → laporkan; penyebab umum: `NoDSNConfigFile` (init belum jalan), `Table … doesn't exist`
   (sql belum dijalankan), `Class … not found` (model hilang/salah namespace).
7. **Laporkan** ke pengguna: commit yang ter-deploy (hash), berkas sql yang dijalankan, hasil verifikasi, dan
   langkah yang tertunda. Catat di tiket Redmine proyek bila ada.

## Galat yang sering muncul

| Pesan | Arti / tindakan |
|---|---|
| `app '<app>' belum dipasang di server live — jalankan init:<app> dulu` | langkah 3 |
| `app '<app>' tidak dikenal` | belum diizinkan admin — berhenti, laporkan |
| `Already up to date` padahal baru push | commit belum sampai ke repo — kerjakan `phpvb_deploy_push`, jangan ulang pull |
| `Not possible to fast-forward` / `diverged` | ada ubahan langsung di server; **jangan** dipaksa — laporkan ke admin |
| `... tidak ada (harus sudah ke-pull lewat commit)` | berkas sql belum di-commit/push/pull |
| `Table '<app>_staging.member' doesn't exist` (atau `instansi`/`wilayah`/`options`) di halaman app | tabel framework belum ada di DB app — jalankan `$DEPLOY_SSH init:<app>` lagi (idempoten; menyalin tabel framework dari DB rujukan) |
| `Permission denied (publickey)` / host key | kunci/known_hosts kontainer bermasalah — laporkan ke admin |

## Larangan

- Jangan menjalankan `sql:` atas inisiatif sendiri, jangan menggabungkan beberapa berkas jadi satu perintah.
- Jangan mencari, membaca, atau menampilkan kredensial (dsnSource, `.my_*.cnf`); semuanya dibuat dan dipegang server.
- Jangan men-deploy proyek selain yang sedang dibuka, dan jangan menyentuh `sdi` dari proyek lain.
- Framework (`/workspace/framework`, read-only) dan tema tidak di-deploy dari kancil.
