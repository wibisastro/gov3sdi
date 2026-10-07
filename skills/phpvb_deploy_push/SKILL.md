---
name: phpvb_deploy_push
description: "Simpan hasil kerja app phpVB dari proyek kancil Kukar ke repo git di lebah — periksa perubahan, phpvb_periksa sampai lulus, commit dengan persetujuan, dan push ke master tanpa memaksa. Dipakai untuk commit, push, simpan ke repo, sebelum deploy ke becik, dan saat push ditolak atau bentrok. Untuk menaikkan ke server live sesudahnya pakai phpvb_deploy_pull."
---
# phpvb_deploy_push — workspace kancil ke repo lebah

Proyek di `/workspace/<app>` adalah clone repo `git@redmine.cybergl.co.id:/var/git/<app>.git` (branch `master`).
`<app>` = nama folder proyek ini. Server live **tidak** membaca workspace ini — hanya repo. Jadi push adalah syarat
setiap deploy; menaikkan ke becik sesudahnya dikerjakan skill **`phpvb_deploy_pull`**.

## Alur

0. Pastikan sedang di proyek yang benar: `git remote get-url origin` berakhiran `/<app>.git`. Jangan menyentuh
   proyek lain.
1. **Periksa dan commit:**
   - `git status` — tunjukkan berkas yang berubah ke pengguna. Jangan ikutkan kredensial (`xml/dsnSource.*.xml`,
     `.env`, kunci); kalau tak sengaja ter-stage, keluarkan dulu.
   - Bila ada perubahan kode: jalankan `phpvb_periksa dir_app=/workspace/<app> app=<app>` sampai `lulus=true`,
     usulkan pesan commit (satu baris ringkas, bahasa Indonesia), dan commit **setelah pengguna setuju**.
2. **Push:** `git push origin master`. Ditolak non-fast-forward → `git pull --rebase origin master` dulu,
   selesaikan bentrok bersama pengguna, lalu push lagi. **Jangan** `--force`.
3. **Pastikan** `git log origin/master..HEAD` kosong.
4. **Laporkan** hash yang di-push (`git log -1 --format='%h %s'`). Bila pengguna ingin hasilnya tampil di
   `portal-sdi-instansi-contoh.go.id/<app>`, lanjutkan dengan skill `phpvb_deploy_pull`.

## Galat yang sering muncul

| Pesan | Arti / tindakan |
|---|---|
| `rejected … non-fast-forward` / `fetch first` | ada commit lain di repo — `git pull --rebase origin master`, lalu push lagi |
| `Permission denied (publickey)` / repo tidak diizinkan | kunci kancil belum boleh menyentuh repo ini — laporkan ke admin |
| `denying non-fast-forward` setelah rebase/amend | riwayat yang sudah di-push diubah — jangan dipaksa; buat commit baru |

## Larangan

- Jangan `git push --force`; jangan mengubah commit yang sudah di-push (`commit --amend`, `rebase` atas riwayat lama).
- Jangan meng-commit kredensial atau berkas hasil build yang tidak perlu.
- Jangan mengganti `git remote` (host git = `redmine.cybergl.co.id`, bukan `lebah.gov3.id`).
