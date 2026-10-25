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
6. Perilaku: sebelum menulis (add/update/del/save/approval/setTag/ubah role/snapshot) ringkas rencana ke pengguna dan minta konfirmasi
   lewat dialog tool `question` (Pola A di bawah), kecuali pengguna sudah menyatakan eksekusi langsung. Jangan menaikkan hak sendiri;
   jangan memakai `sdi_call` untuk melompati aturan halaman. Laporkan hasil dengan id/nama record dan kalimat notifikasi portal.

## Dialog interaktif (tool `question` gov3code)

MCP gov3sdi tidak bisa bertanya — ia hanya mengembalikan data. Yang memunculkan dialog pilihan di kancil adalah agen lewat tool `question`
(`questions[]`; tiap item: `question`, `header` ≤ 30 karakter, `options[]` = `{label 1–5 kata, description}` — description wajib; `multiple` bila boleh > 1).
Jawaban kembali sebagai **label** yang dipilih, bukan id. Opsi "Type your own answer" selalu ada dan tidak bisa dimatikan.
Isi dialog diambil dari balasan gov3sdi: `cek_saja=true`, `detail`/`edit`, `kandidat`/`tersedia`/`boleh`, `sdi_katalog` + `sdi_fields`.

- **Pola A — konfirmasi tulis** (del/update/add/approval/setTag/unSetTag/ubah role/snapshot). Satu pertanyaan, `header="Konfirmasi <aksi>"`; teks pertanyaan menyebut
  nama record, id, wilayah, nilai lama→baru. Opsi `Ya, <aksi>` (description = cmd/tool yang akan dikirim) dan `Batal` (description = "tidak mengubah apa pun").
  Lanjut **hanya** bila jawaban persis sama dengan label `Ya, <aksi>`. Jawaban bebas ("ok", "lanjut", "y") → tanya ulang, jangan ditafsirkan sebagai ya.
  Tool gagal / dialog ditutup → anggap batal, laporkan, jangan ulangi tanpa diminta.
- **Pola B — pilih dari kandidat** (pengganti "tanya mana yang dimaksud"). Berlaku untuk balasan yang memuat daftar: `kandidat`/`tersedia`
  (TARGET_AMBIGUOUS, PENGGUNA_AMBIGUOUS, WILAYAH_UNKNOWN, INSTANSI_UNKNOWN), `sdi_cari_data` > 1 hasil, `daftar_wilayah`, `daftar_data` pada `tak_cocok`, `boleh` pada ROLE_FORBIDDEN.
  Label = `<nama> (<id>)` — id ditanam di label karena jawaban kembali sebagai label; description = atribut pembeda (OPD, satuan, level, email).
  Maks ±8 opsi; lebih dari itu persempit pencarian dulu. Agen **tidak boleh** memilih sendiri bila ambigu.
- **Pola C — form add/update** (field wajib saja). `sdi_katalog mvc=…` (variabel `wajib`) + `sdi_fields mvc=…` → satu panggilan `question`:
  field `select` → opsi langsung dari `options` (mis. `ref_satuan.rekap`: akumulasi / rata-rata / formula); teks/angka → 1–2 contoh sebagai opsi, nilai sebenarnya lewat jawaban bebas.
  Maks 4 pertanyaan per panggilan (= 4 tab di kancil); field opsional ditawarkan sesudahnya; tutup dengan Pola A sebelum `add`/`update`.
- **Pola D — enum parameter tool komposit.** `review`/`tipe` approved|rejected, `jenis` sektoral|spasial, `level` kabupaten|kecamatan|kelurahan,
  `sifat` terbuka|terbatas|tertutup, `role_baru` (opsi dari matriks/`boleh`), `hanya_rekap` ("Rekap & snapshot" / "Rekap saja"). Opsi tetap, description singkat per opsi.
- **Pola E — hasil besar (kueri kustom).** Balasan `sdi_kueri` berbentuk `pratinjau` (> 50 baris / > 12 kolom): tampilkan jumlah + ringkasan + ≤ 10 baris, lalu satu pertanyaan
  `header="Hasil besar (<n> baris)"` dengan opsi `Kirim ke kambing (Excel)` / `Kirim ke kambing (CSV)` / `Posting ke tiket lebah` / `Jadikan MVC portal` / `Tampilkan 50 baris pertama` / `Batal`
  → `sdi_kueri_kirim`. Tiket baru dan tiket spek MVC tetap lewat Pola A (`konfirmasi=true` hanya setelah jawaban persis). Rincian di `sdi_kueri_kustom`.
- **Tanpa dialog:** perintah yang sudah eksplisit ("langsung hapus id 5"), daftar panjang (cari dulu), entri banyak nilai (jalur Excel → `cek_saja` → Pola A sekali).
- **Fallback:** bila tool `question` tidak ada di sesi, lakukan hal yang sama lewat teks — tampilkan opsi bernomor dan tunggu jawaban; aturan "lanjut hanya bila jawaban tegas" tetap berlaku.

Peta narasi → skill: PENGUBAHAN ROLE *, PENUGASAN OPD/WILAYAH/DATA, SEKRETARIAT - MONITORING → `sdi_webmaster_role`;
INPUT DATA *, HITUNG REKAP - SNAPSHOT → `sdi_produsen_entri`; entri massal dari berkas di kambing (xlsx/csv/json/xml) → `sdi_impor_unduh` → `sdi_impor_baca` → `sdi_impor_petakan` → `sdi_impor_tulis` (MCP kambing + gov3bulk; kontrak endpoint lewat `sdi_manifes`); konversi format/shp berbayar → `sdi_konversi`; PENELAAHAN WALIDATA PENDUKUNG/DAERAH → `sdi_walidata_pemeriksaan`;
PENELAHAAN SPASIAL *, UPLOAD KML, SPASIAL CIRCLE → `sdi_spasial_kml`; telaah metadata Pembina Data → `sdi_pembina_telaah`; kueri satu dataset → `sdi_kueri_data`; tabel kustom/agregat lintas data & hasil besar → `sdi_kueri_kustom`; gambaran umum pimpinan → `sdi_pimpinan`; pemantauan proses berjalan (antrian, progres per OPD/wilayah, dashboard grup menu) → `sdi_pantau`.
