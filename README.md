# gov3sdi — MCP server portal SDI (phpVB) per identitas pengguna kancil

`gov3sdi` membuat portal SDI (`portal-sdi-instansi-contoh.go.id`, app phpVB v5.1.x `sdi`) bisa dijalankan dari
gov3code/kancil lewat prompt: setiap panggilan tool dieksekusi **sebagai pengguna yang sedang login di
kancil** (email Beo), dengan role, OPD penugasan, dan konteks wilayah persis seperti ia membuka portal
di browser. Satu tool per MVC controller (`sdi_<mvc>`) + tool komposit untuk alur kerja per role.

## Cara kerja (hasil telaah framework phpVB)

```
browser ─Beo─▶ oauth2-proxy ─▶ gov3code (kancil)  ── tool call ──▶  gov3sdi ── HTTP ──▶ becik (phpVB app sdi)
                 X-Forwarded-Email     identity:true           Authorization: Bearer   POST /sdi/agen (X-Sdi-Agen-Secret)
                                       X-Gov3-Session          X-Gov3-Venue            → JWT Gov2Session member
                                       X-Gov3-User (email)                              lalu GET/POST /sdi/{mvc}/... + Cookie
```

Konvensi transport phpVB yang ditiru (`core/init/route.php`, `core/init/index.php`, `public/index.php`):

| Hal | Aturan |
|---|---|
| JSON vs HTML | JSON hanya bila `Accept` **diawali** `application/json`; selain itu Twig merender halaman. |
| GET | `/{app}/{mvc}/{cmd}[/{id}]` dan `/{app}/{mvc}/{cmd}/{scroll}/[{id}]` → `controller::$cmd($vars)`. Segmen ke-2 = `id`, jadi tabel selalu `/{cmd}/{scroll}/{id}` (id 0 = tanpa induk). |
| POST | `/{app}/{mvc}` body JSON `{"cmd": "...", ...}` → `controller::$cmd($_POST)`; multipart (`$_FILES`) juga diterima. |
| Sesi | cookie `Gov2Session` = JWT HS256 (kunci `publickey` server). `sesSave()` menerbitkan ulang cookie pada banyak cmd (setRememberId, konteks) → jar per pengguna wajib menyerap `Set-Cookie`. `PHPSESSID` menyimpan filter pencarian. |
| Auth | `authenticate('<level>')` di konstruktor atau `index()`; level `pageroles.xml` guest<member<admin<webmaster. Belum login → **401** `{class:'is-danger', notification:'NotLogin: …'}`; role kurang / gerbang MVC → **401** juga (`responseAuth()` phpVB memakai 401 untuk semua error konstruktor) dengan `Unauthorized: …` / `AccessDenied: …` — klien hanya menukar ulang sesi bila notifikasi diawali `NotLogin`. |
| Konteks | `opd_id`/`opd` (instansi), `wilayah_id`, `unit_*`, `data_tagging_opd` hidup di cookie; diisi `autoFillTagging()`/`syncRole()` di konstruktor controller dan panel topbar (`gov2wilayah/sidepanel`, `gov2option/index`). Model SDI memfilter `opd_id` dari cookie. |
| Tahun aktif | `index/setYear/{tahun}` (atribut member) → dipakai entri & telaah. |
| CSRF | `csrf::guard()` hanya di `gov2option` option/controlpanel/connection; gov3sdi tetap mengirim `X-Gov2-Csrf` dari hasil pertukaran. |

Identitas (paritas `lebah-mcp-user` mode venue, #10842) — semua **fail-closed**:

| Mode | Header | Sesi becik |
|---|---|---|
| venue | `Authorization: Bearer` + `X-Gov3-Venue` (opsional) + `X-Gov3-Session` + `X-Gov3-User` | ditukar lewat `POST /sdi/agen` cmd `sesi` (rahasia `X-Sdi-Agen-Secret`) → JWT member portal (8 jam), cache per email |
| personal | `Authorization: Bearer` + `X-Gov2-Session: <cookie Gov2Session Anda>` | dipakai apa adanya (uji dari laptop) |
| dev | env `GOV3SDI_DEV_USER` | hanya pengembangan lokal |

Kode penolakan: `BLOCKED_NO_IDENTITY`, `BLOCKED_UNKNOWN_VENUE`, `BLOCKED_NOBECIKACCOUNT` (email belum pernah
login ke portal), `BLOCKED_SUSPENDED`, `BLOCKED_BADSECRET`, `NOT_LOGIN`, `MISSING_VARS`, `CMD_UNKNOWN`.
Audit satu baris JSON per pertukaran/panggilan di logger `gov3sdi.audit` (email, sesi kancil, mvc, cmd, hasil).

## Tool

* `sdi_whoami` — identitas, member/role, konteks wilayah & instansi, peran SDI.
* `sdi_katalog` / `sdi_fields` / `sdi_menu` — penemuan: MVC, cmd, variabel wajib/opsional, field form, menu per role.
* `sdi_<mvc>` (50 tool) — satu cmd controller: `cmd`, `id`, `scroll`, `data` (kunci POST `data`), `fields`
  (kunci POST lain), `query` (query string), `file` ({name, base64|url} multipart), `method`. Validasi dari katalog.
* `sdi_konteks` — topbar Wilayah/Instansi + tahun aktif (daftar/cari/pilih/reset wilayah, daftar/pilih/reset instansi, set_tahun).
* `sdi_role` — Pengaturan > Role (`/gov2login/user/{role}`): daftar, cari, ubah (matriks izin portal ditegakkan).
* `sdi_penugasan` — tagging OPD/wilayah/daftar data (`jenis=opd|wilayah|data`, `aksi=daftar|tag|lepas`; semantik `getTags` induk + saring `source_id`).
* `sdi_rekap_snapshot` — Hitung Rekap kecamatan/kabupaten lalu Snapshot dataset terbatas/tertutup (narasi HITUNG REKAP - SNAPSHOT).
* `sdi_produsen_entri` — entri nilai per desa/kelurahan (webgridData → save), cocokkan id/nama, `cek_saja`.
* `sdi_cari_data` / `sdi_data_nilai` — kueri dataset (DCAT publik untuk terbuka; search+table untuk terbatas/tertutup;
  deret nilai per wilayah/tahun dengan filter tahun/level/wilayah).
* `sdi_manifes` — kontrak API satu MVC dari artefak portal (`GET /sdi/{mvc}/artefak/manifes`, phpVB ≥ 5.1.9): per cmd method/uri/wajib/body/balasan + `baris`
  {kolom, wajib, tahun|sumber} untuk cmd tulis massal. Dipakai pengemas **gov3bulk** (repo terpisah, MCP stdio di kontainer kancil) pada alur entri massal dari berkas
  di kambing: skill `sdi_impor_unduh` → `sdi_impor_baca` → `sdi_impor_petakan` → `sdi_impor_tulis` (tulis tetap lewat `sdi_produsendata`/`sdi_perdataset`);
  konversi format berbayar = MCP terpisah (`sdi_konversi`). Rencana: `rencana/sdi-impor-opendata.md`; uji #11022; deploy #11021; pengembangan #11020.
* `sdi_walidata_telaah` (`jenis=sektoral|spasial`) / `sdi_pembina_telaah` — pemeriksaan sektoral/spasial (approval per level wilayah) & telaah metadata.
* `sdi_unggah_berkas` — unggah KML/PDF/XLSX ke daftar data + wilayah (`produsendata/uploadHandler`).
* `sdi_excel_baca` — xlsx → baris JSON (untuk "kasih file excel → entri").
* `sdi_call` — panggilan mentah ke app `sdi`/`gov2login`/`gov2wilayah`/`gov2option` (tanpa validasi; method & segmen GET tetap dari katalog untuk app `sdi`).
* `sdi_help_*` (server **gov3sdi-help**) — basis pengetahuan proses bisnis: diagnosa keluhan, prosedur task + prasyarat, kamus error, persona, aturan field, syarat halaman.

Katalog dibangun otomatis dari controller: `python3 tools/gen_catalog.py <path sdi-staging> > gov3sdi/catalog.json`,
lalu dianotasi di `gov3sdi/curated.py` (deskripsi, variabel wajib, matriks role). Regenerasi tiap kali controller berubah.

Tujuan kirim hasil kueri (env, lihat `berkas contoh env (tidak disertakan)`): `GOV3SDI_KAMBING_URL/USER/PASS` (akun kabupaten `instansi-contoh`; satu akun per
instansi bernama slug-nya, OPD lewat `GOV3SDI_KAMBING_AKUN` JSON; `GOV3SDI_KAMBING_PENGGUNA` email→login), `GOV3SDI_LEBAH_URL/ADMIN_KEY` (key admin: setiap tulisan ke lebah **selalu atas nama pengguna kancil** lewat
`X-Redmine-Switch-User`, tanpa akun layanan; pengguna harus anggota proyek home instansinya), `GOV3SDI_LEBAH_PROYEK`
(home project instansi = slug, default `instansi-contoh`), `GOV3SDI_LEBAH_PROYEK_POLA` (`{portal}` = slug OPD), `GOV3SDI_LEBAH_PROYEK_DEV`
(tiket spek MVC → proyek SDI `sdi-instansi-contoh`). Kosong = tujuan itu dimatikan (tool membalas
`*_TIDAK_DIKONFIGURASI` dan menawarkan jalur lain).

## gov3sdi-help — basis pengetahuan proses bisnis (skill `sdi_help`)

Server MCP kedua di repo yang sama (`python -m gov3sdi.help`, port 8231, `/mcp`, `/health`) yang **hanya membaca** folder
`knowledge/` — tidak menyentuh portal. Dipakai skill `skills/sdi_help` untuk menjawab "bagaimana cara …", "kenapa saya tidak bisa …",
"field X tidak ada", "urutan/syarat/data apa" dalam konteks role/persona pengguna (konteks diambil dari `sdi_whoami` server gov3sdi dan
diberikan sebagai argumen `whoami`).

| Berkas | Isi |
|---|---|
| `knowledge/panduan/*.md` | narasi: peta proses, akun/role/penugasan, perencanaan, pengumpulan, pemeriksaan, penyebarluasan, troubleshooting, peta tool |
| `knowledge/roles.json`, `menu.json`, `data_model.json` | persona (role × penugasan), matriks ubah role, gerbang tiap MVC (`gerbang_cek`), aturan type/jenis/sifat/rekap/status, field kondisional form metadata |
| `knowledge/tasks.json`, `errors.json`, `diagnosa.json` | tugas (prasyarat terukur, input, langkah + tool), kamus error (pola regex → sebab/solusi/berwenang), pohon diagnosa gejala → cek konteks |
| `gov3sdi/help/kb.py`, `server.py` | mesin: pencarian, evaluasi prasyarat, diagnosa; tool `sdi_help_daftar|baca|cari|task|error|diagnosa|persona|field|halaman|aturan` |

Gerbang: `Authorization: Bearer` cocok `GOV3SDI_HELP_BEARER_TOKENS` (jatuh ke `GOV3SDI_BEARER_TOKENS`); keduanya kosong = terbuka.
`GOV3SDI_KNOWLEDGE_DIR` bila folder dipindah. Uji: `pytest tests/test_help.py` (konsistensi id/tool/rujukan + contoh diagnosa + e2e MCP).

## Menjalankan

```sh
uv venv -p 3.11 .venv && VIRTUAL_ENV=.venv uv pip install -e ".[dev]"
cp berkas contoh env (tidak disertakan) /etc/gov3sdi/gov3sdi.env   # isi rahasia
set -a; . /etc/gov3sdi/gov3sdi.env; set +a
.venv/bin/python -m gov3sdi            # http://127.0.0.1:8230/mcp  (GET /health tanpa bearer)
.venv/bin/python -m gov3sdi.help       # http://127.0.0.1:8231/mcp  basis pengetahuan sdi_help (knowledge/)
.venv/bin/python -m pytest tests -q    # 60 uji: 29 ujung-ke-ujung klien MCP → gov3sdi → becik tiruan (tests/fake_becik.py) + 21 basis pengetahuan/help
```

Uji cepat dari laptop dengan cookie sendiri (mode personal):

```sh
curl -s http://127.0.0.1:8230/mcp -H "Authorization: Bearer $T" -H 'Accept: application/json, text/event-stream' \
  -H 'Content-Type: application/json' -H "X-Gov2-Session: $COOKIE" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"sdi_whoami","arguments":{}}}'
```

Deploy: `berkas pemasangan (tidak disertakan)` (env contoh, systemd, Dockerfile + potongan compose kancil, entri `opencode.json`, sisi app SDI
`berkas pemasangan (tidak disertakan)sdi-app/`), runbook `berkas pemasangan (tidak disertakan)RUNBOOK-kukar.md`. Skill agen (`sdi_*`) di `skills/`.

## Batas yang diterima sadar

* Pengguna harus **pernah login sekali** ke portal (SSO Beo) supaya ada baris `member` — pertukaran tidak membuat member.
* Rahasia agen memberi kemampuan menerbitkan sesi untuk member mana pun yang emailnya diketahui → simpan hanya di
  host gov3sdi (env 600) dan di server portal (`xml/agen.secret`/SetEnv); rotasi = ganti keduanya. Audit `error_log`
  portal + logger gov3sdi mencatat setiap pertukaran (email, sesi kancil).
* Sama seperti lebah-user mode `trust-header`: `X-Gov3-User` dipercaya karena oauth2-proxy menimpa
  `X-Forwarded-Email`; pengguna ber-shell di container bersama bisa memalsukan header untuk sesama pengguna
  portal (tertutup penuh hanya oleh sandbox per user).

## Lisensi dan status karya

Hak Cipta (c) 2026 Wibisono Sastrodiwiryo (Cyber Gov Labs). Program ini dilindungi Undang-Undang
Nomor 28 Tahun 2014 tentang Hak Cipta dan diberikan di bawah **GNU AGPL-3.0** (lihat `LICENSE`).

Repositori ini adalah mirror publik dengan riwayat commit sebagai bukti penciptaan dan kronologi
pengerjaan karya (keperluan hak cipta). Komponen kueri (`gov3sdi_kueri`) dan berkas pemasangan
(`deploy/`) sengaja tidak disertakan dalam rilis publik.

- **Pencipta / pemegang hak cipta:** Wibisono Sastrodiwiryo (Cyber Gov Labs).
- **Kontribusi agen** (tercatat sebagai author commit): `gov3code`, `Agen Sandbox`, `Agen Pesut`.
- Sebagian pengerjaan dibantu asisten AI; tercatat pada trailer `Co-Authored-By` di commit terkait.
  Perumusan arsitektur, keputusan desain, dan pertanggungjawaban hasil ada pada pencipta.
