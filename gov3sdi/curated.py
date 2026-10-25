"""Anotasi kurasi katalog MVC SDI — dibaca bersama catalog.json (hasil generator).

Tujuan: deskripsi tool yang dimengerti agen (kancil/gov3code) + daftar variabel wajib /
opsional per cmd yang TIDAK bisa diturunkan otomatis dari kode PHP (bentuk payload
webgrid, item approval, dsb). Kunci `wajib`/`opsional` memakai notasi titik:
  id            -> segmen {id} rute GET
  scroll        -> segmen {scroll} rute GET (halaman, mulai 1)
  fields.X      -> kunci tingkat atas body POST (selain cmd/data)
  data.X        -> kunci di dalam body POST `data`
  query.X       -> query string GET (?X=)
  file          -> berkas unggahan (multipart)
"""

# Peran minimal per level authenticate() phpVB (pageroles.xml SDI: guest 1 < member 2 < admin 3 < webmaster 4)
LEVEL_KETERANGAN = {
    "public": "tanpa login",
    "guest": "login (role apa saja)",
    "member": "role member ke atas (Produsen Data)",
    "admin": "role admin ke atas (Walidata / Pembina Data)",
    "webmaster": "role webmaster",
}

# Menu portal (xml/menu_all.xml) -> tahap SDI; dipakai deskripsi tool
MENU = {
    "sekretariat": ("Sekretariat", "Petugas"),
    "opdmember": ("Sekretariat", "Penugasan OPD"),
    "wilayahmember": ("Sekretariat", "Penugasan Wilayah"),
    "datamember": ("Sekretariat", "Penugasan Data"),
    "opd": ("Sekretariat", "OPD"),
    "forumdata": ("Sekretariat", "Forum"),
    "ref_wilayah": ("Sekretariat", "Wilayah"),
    "daftardata": ("Perencanaan", "Daftar Data"),
    "klasifikasidata": ("Perencanaan", "Klasifikasi"),
    "standardata": ("Perencanaan", "Standar Data"),
    "metadata": ("Perencanaan", "Metadata"),
    "interopdata": ("Perencanaan", "Interoperabilitas"),
    "ref_satuan": ("Perencanaan > Data Dasar", "Satuan"),
    "ref_referensi": ("Perencanaan > Data Dasar", "Referensi"),
    "ref_urusan": ("Perencanaan > Data Dasar", "Urusan"),
    "sifatdata": ("Perencanaan > Data Dasar", "Sifat Data"),
    "koderef": ("Perencanaan > Data Dasar", "Kode Referensi"),
    "produsendata": ("Pengumpulan", "Per Wilayah (Produsen Data)"),
    "perdataset": ("Pengumpulan", "Per Dataset"),
    "walidata": ("Pemeriksaan", "Sektoral (Walidata)"),
    "pembinadata": ("Pemeriksaan", "Metadata (Pembina Data)"),
    "pembinaspasial": ("Pemeriksaan", "Spasial (Pembina Data)"),
    "terbuka": ("Penyebarluasan", "Dataset Terbuka"),
    "dcat": ("Penyebarluasan", "DCAT / data.json"),
    "terbatas": ("Penyebarluasan", "Dataset Terbatas"),
    "tertutup": ("Penyebarluasan", "Dataset Tertutup"),
    "pemanfaatan": ("Pemanfaatan", "Chart per tema (IKU, IPM, PE, Kemiskinan, TPT, IKS, IKLI, IKLH) dari kueri tetap portal"),
    "dataset": ("Pemanfaatan", "Dataset (per kecamatan/tahun)"),
    "ewalidata": ("Pemanfaatan", "e-Walidata (push ke BPS)"),
    "ewalidata_ref_dssd": ("Pemanfaatan", "Referensi DSSD e-Walidata"),
    "stunting": ("Tematik", "Stunting (BNBA)"),
    "p3kebnba": ("Tematik", "P3KE BNBA"),
    "p3kekeluarga": ("Tematik", "P3KE Keluarga"),
    "spatial": ("Tematik", "Peta / spasial"),
    "wilayah": ("Tematik", "Peta wilayah"),
    "apispatial": ("API", "Layer peta (KML)"),
    "apidata": ("API", "Puskesmas"),
    "importxls": ("Alat", "Impor XLS tematik"),
    "datadelete": ("Alat webmaster", "Arsip daftar data terhapus"),
    "document": ("Alat", "Dokumen"),
    "member": ("Alat", "Member"),
    "index": ("Beranda", "Konteks, menu, konfigurasi"),
    "pantau": ("Semua grup", "Dashboard per grup menu (Sekretariat, Perencanaan, Pengumpulan, Pemeriksaan, Penyebarluasan) — live, pemantauan proses"),
    "webgrid_statistik": ("Alat", "Webgrid statistik"),
}

# Pola cmd standar phpVB (crudHandler) — berlaku lintas MVC bila ada di katalog
CMD_UMUM = {
    "count": {"ringkas": "Jumlah baris (totalRecord). GET /{mvc}/count/{id}; id = induk/wilayah (0 = semua).", "opsional": ["id"]},
    "table": {"ringkas": "Daftar baris per halaman. GET /{mvc}/table/{scroll}/{id}; scroll = halaman mulai 1 (300 baris/hal), id = induk/wilayah (0 = akar).", "opsional": ["scroll", "id"]},
    "fields": {"ringkas": "Definisi field form (nama, label, type, required, options) — pakai sebelum add/update.", "opsional": []},
    "edit": {"ringkas": "Ambil satu record untuk diubah. GET /{mvc}/edit/{id}.", "wajib": ["id"]},
    "detail": {"ringkas": "Rincian satu record (metadata daftar data). GET /{mvc}/detail/{id}.", "wajib": ["id"]},
    "add": {"ringkas": "Tambah record. POST fields = kolom form (lihat cmd fields). Balasan class is-primary = sukses, id baru di `id`.", "wajib": ["fields"]},
    "update": {"ringkas": "Ubah record. POST fields = kolom form + id.", "wajib": ["fields.id"]},
    "del": {"ringkas": "Hapus record. POST fields.id.", "wajib": ["fields.id"]},
    "breadcrumb": {"ringkas": "Jalur induk record hierarkis. GET /{mvc}/breadcrumb/{id}.", "opsional": ["id"]},
    "search": {"ringkas": "Set filter pencarian di sesi (berlaku untuk count/table berikutnya). POST data = {keyword, search_referensi:[id..], search_type:[..], search_jenis}.", "wajib": ["data"], "opsional": ["data.keyword", "data.search_referensi", "data.search_type", "data.search_jenis"]},
    "resetSearch": {"ringkas": "Hapus filter pencarian sesi.", "opsional": []},
    "filterFields": {"ringkas": "Panel filter M9 (#10870): definisi field filter + nilai aktif + chip. GET /{mvc}/filterFields.", "opsional": ["query.instance"]},
    "filterApply": {"ringkas": "Terapkan filter sesi (pengganti search): POST data = {nilai: {keyword: '...', referensi: [id..], type: [..], jenis: '...'}, teks?: {name: [label..]}}. Berlaku untuk count/table berikutnya; akhiri dengan filterReset.", "wajib": ["data.nilai"], "opsional": ["data.teks", "data.instance"]},
    "filterReset": {"ringkas": "Kosongkan filter MVC ini di sesi (pengganti resetSearch).", "opsional": []},
    "filterResetAll": {"ringkas": "Kosongkan semua filter semua MVC di sesi.", "opsional": []},
    "filterPanelChips": {"ringkas": "Chip filter aktif.", "opsional": []},
    "setTag": {"ringkas": "Tagging/penugasan: fields = {source_id: id induk (opd/wilayah/data), target_id: id member}. 409 bila sudah ada.", "wajib": ["fields.source_id", "fields.target_id"]},
    "unSetTag": {"ringkas": "Lepas tagging: fields.id = id baris tagging (dari getTags induk, baris dengan source_id = target).", "wajib": ["fields.id"]},
    "getTags": {"ringkas": "Semantik framework (crudHandler::doBrowseTags): GET /{mvc}/getTags/{id} = tagging semua ANAK dari induk id (WHERE {source}_parent = id), BUKAN tagging untuk id itu sendiri. Panggil dengan id INDUK (opd: eselon1/parent OPD; wilayah: kabupaten untuk kecamatan, kecamatan untuk desa) lalu saring baris source_id = id target. datamember menimpa tanpa filter (semua baris; saring source_id). Lebih mudah: sdi_penugasan aksi=daftar.", "wajib": ["id"]},
    "xlsAll": {"ringkas": "Unduh XLSX seluruh data (berkas base64).", "opsional": []},
    "xlsPerPage": {"ringkas": "Unduh XLSX halaman terakhir yang dimuat lewat table.", "opsional": []},
    "csvAll": {"ringkas": "Unduh CSV seluruh data.", "opsional": []},
    "csvPerPage": {"ringkas": "Unduh CSV halaman terakhir yang dimuat lewat table.", "opsional": []},
    "bulk": {"ringkas": "Operasi massal internal (hati-hati).", "opsional": ["id", "scroll"]},
}

# Anotasi khusus per MVC (menimpa CMD_UMUM bila nama sama)
MVC = {
    "index": {
        "ringkas": "Konteks portal: wilayah/instansi aktif (konteks), menu sesuai role (getMenus), konfigurasi tagging (getListConfig), tahun aktif (setYear/{tahun}), unduh KML/XLS/CSV dataset.",
        "cmd": {
            "konteks": {"ringkas": "Konteks sesi: wilayah aktif + jalur (kab→kec→desa), instansi/OPD aktif, role, locked. Panggil ini dulu."},
            "getMenus": {"ringkas": "Menu sidebar yang boleh diakses role sesi (menu_all.xml untuk member/admin/webmaster, menu_guest.xml untuk guest)."},
            "getListConfig": {"ringkas": "{tagging_opd, userRole} — OPD penugasan pengguna."},
            "setYear": {"ringkas": "Set tahun aktif pengguna (disimpan di atribut member). GET /index/setYear/{tahun}. Balasan redirect (302) = sukses.", "wajib": ["id"]},
            "downloadFileKml": {"ringkas": "Unduh KML dataset spasial id.", "wajib": ["id"]},
            "downloadFileXls": {"ringkas": "Unduh XLSX dataset id.", "wajib": ["id"]},
            "downloadFileCsv": {"ringkas": "Unduh CSV dataset id.", "wajib": ["id"]},
            "portal": {"ringkas": "Daftar OPD/unit kerja akar (id, nama, kode, portal)."},
            "breadcrumb": {"ringkas": "Breadcrumb menu (internal UI).", "opsional": ["query.pageID", "query.className", "query.xml"]},
        },
    },
    "daftardata": {
        "ringkas": "Daftar Data (Perencanaan): CRUD nama daftar data + pencarian, webgrid edit massal, ekspor. Model memfilter opd_id dari konteks instansi sesi.",
        "cmd": {
            "add": {"ringkas": "Tambah daftar data baru: fields = {nama}. Metadata lengkap diisi lewat mvc metadata.", "wajib": ["fields.nama"]},
            "update": {"ringkas": "Ubah nama: fields = {id, nama}.", "wajib": ["fields.id", "fields.nama"]},
            "del": {"ringkas": "Hapus (diarsipkan ke history_daftar_data, bisa dipulihkan webmaster via datadelete/rollbackData). fields.id.", "wajib": ["fields.id"]},
            "save": {"ringkas": "Simpan webgrid: data = {type: 'create'|'edit', data: [[id, nama, ...]]} (bentuk baris = getListEditWebgrid).", "wajib": ["data.type", "data.data"]},
            "getListEditWebgrid": {"ringkas": "Baris webgrid edit [id, nama] halaman terakhir."},
            "getHistory": {"ringkas": "Riwayat versi metadata (history_metadata). GET /daftardata/getHistory/{id}.", "wajib": ["id"]},
            "pulihkanHistory": {"ringkas": "Pulihkan versi metadata. POST fields = {id: id daftar data, history_id}.", "wajib": ["fields.id", "fields.history_id"]},
        },
    },
    "metadata": {
        "ringkas": "Metadata daftar data (Perencanaan): CRUD kolom metadata lengkap (kodeindikator, opd_id, satuan_id, urusan_id, referensi_id, sifat_data_id, type angka/formula/pertumbuhan, formula, jenis Statistik/Spasial, periode, lisensi, kontak, deskripsi, kata_kunci) + webgrid create/edit + simpan spasial.",
        "cmd": {
            "add": {"ringkas": "Tambah daftar data + metadata. fields = kolom form (cmd fields); minimal nama, opd_id, satuan_id, type.", "wajib": ["fields.nama"], "opsional": ["fields.opd_id", "fields.satuan_id", "fields.urusan_id", "fields.referensi_id", "fields.sifat_data_id", "fields.type", "fields.formula", "fields.jenis", "fields.periode", "fields.kodeindikator", "fields.deskripsi", "fields.kata_kunci", "fields.lisensi", "fields.kontak_nama", "fields.kontak_email", "fields.tanggal_terbit", "fields.jadwal_rilis", "fields.prioritas"]},
            "update": {"ringkas": "Ubah metadata: fields = {id, ...kolom}.", "wajib": ["fields.id"]},
            "getListCreateWebgrid": {"ringkas": "Pilihan dropdown webgrid: {opd[], satuan[], referensi[], urusan[]} (indeks = urutan nama)."},
            "getListEditWebgrid": {"ringkas": "{list: [[id, nama, null, formula, type, cara_hitung, opd, deskripsi, kata_kunci, lisensi]], opd: []}."},
            "save": {"ringkas": "Simpan webgrid metadata: data = {type:'create'|'edit', data:[[...baris seperti getListEditWebgrid]]}.", "wajib": ["data.type", "data.data"]},
            "getUrusanKategori": {"ringkas": "Daftar urusan berkategori untuk dropdown."},
            "getDataSpasialPoint": {"ringkas": "Daftar data spasial titik yang sudah punya berkas KML (untuk Spasial Circle)."},
            "getDataStatistik": {"ringkas": "Daftar data statistik (kandidat 'Data Statistik' Spasial Circle)."},
            "saveSpasialLingkaran": {"ringkas": "Spasial Circle (Narasi SPASIAL CIRCLE, Admin Global): data={id: id data spasial titik (KML), row: baris metadata target (hasil edit), radius, statistikId:[id data statistik]}. Sebelumnya set jenis_spasial='lingkaran' lewat update.", "wajib": ["data.id", "data.row", "data.radius", "data.statistikId"]},
            "saveSpasialKombinasi": {"ringkas": "Gabungkan beberapa KML: data={id:[...], row}.", "wajib": ["data.id", "data.row"]},
        },
    },
    "standardata": {
        "ringkas": "Standar Data per daftar data (definisi, klasifikasi, ukuran, dasar rujukan). update fields = {daftar_data_id, standar_data_id, definisi, klasifikasi, ukuran, dasar_rujukan}; webgrid: getDataWebgrid → save data=[[...]].",
        "cmd": {"update": {"wajib": ["fields.daftar_data_id"]}, "save": {"wajib": ["data"]}},
    },
    "interopdata": {"ringkas": "Interoperabilitas data (webgrid getDataWebgrid → save data=[[...]]).", "cmd": {"save": {"wajib": ["data"]}}},
    "klasifikasidata": {"ringkas": "Klasifikasi data (hierarkis): add fields = {nama_klasifikasi, keterangan, parent_id?}; update fields = {id, nama_klasifikasi, keterangan}.", "cmd": {"add": {"wajib": ["fields.nama_klasifikasi"]}}},
    "koderef": {"ringkas": "Kode referensi arsitektur (hierarkis): add fields = {kode, referensi_arsitektur, deskripsi_referensi, parent_id?, level?}.", "cmd": {"add": {"wajib": ["fields.kode", "fields.referensi_arsitektur"]}}},
    "ref_satuan": {"ringkas": "Referensi satuan: add fields = {nama, rekap: 'sum'|'avg'|..., position}; update fields = {id, nama, rekap, position}.", "cmd": {"add": {"wajib": ["fields.nama"]}}},
    "ref_referensi": {"ringkas": "Referensi/tema data (mis. IKU, SDGs): add fields = {nama}.", "cmd": {"add": {"wajib": ["fields.nama"]}}},
    "ref_urusan": {"ringkas": "Urusan pemerintahan (hierarkis): add fields = {nama, kode, opd_id, parent_id?}; update + id. getUrusanAll = seluruh urusan.", "cmd": {"add": {"wajib": ["fields.nama"]}}},
    "ref_wilayah": {"ringkas": "Wilayah (kab→kec→kel/desa) di DB SDI. listWilayah/{scroll}/{id}, children/{id}, table/{scroll}/{id}.", "cmd": {"listWilayah": {"ringkas": "Anak wilayah dari id (0 = akar).", "opsional": ["scroll", "id"]}, "children": {"ringkas": "Level anak dari id.", "wajib": ["id"]}}},
    "sifatdata": {"ringkas": "Sifat data (terbuka/terbatas/tertutup + matriks akses): add fields = {sifat, ...}.", "cmd": {"add": {"wajib": ["fields.sifat"]}}},
    "ref_puskesmas": {"ringkas": "Referensi puskesmas: add/update fields = kolom form.", "cmd": {}},
    "opd": {"ringkas": "OPD/perangkat daerah (tabel instansi; akar Bupati → OPD, akar Kecamatan → instansi kecamatan ber-wilayah_id, #11183): add fields = {nama, kode, portal (slug), tahun, parent_id?}; getOpd = semua OPD. Halaman webmaster.", "cmd": {"add": {"wajib": ["fields.nama", "fields.portal"]}, "getOpd": {"ringkas": "Semua OPD (id, nama, kode, portal)."}}},
    "sekretariat": {"ringkas": "Monitoring petugas (Narasi SEKRETARIAT - MONITORING: admin/webmaster): table/{scroll}/0 = member + role + tagging OPD/wilayah; detail/{id=account_id} = login terakhir, counter, daftar data yang ditugaskan.", "cmd": {"detail": {"ringkas": "Rincian penugasan satu pengguna. GET /sekretariat/detail/{account_id}.", "wajib": ["id"]}}},
    "opdmember": {
        "ringkas": "Penugasan OPD ke pengguna (tagging_opdmember; Narasi wiki PENUGASAN OPD: admin/webmaster). table/{scroll}/0 = eselon1 (Bupati); table/{scroll}/{eselon1_id} = daftar OPD; getTags/{eselon1_id} = tagging semua OPD anak eselon itu (kolom source_id = opd_id, target_id = member.id, target_fullname) — saring source_id = opd yang dimaksud (semantik doBrowseTags: WHERE opd_parent = id); setTag fields={source_id: opd_id, target_id: member.id}; unSetTag fields.id (id baris tagging hasil saringan). Aturan portal: satu akun satu OPD; member OPD hanya boleh tag guest; admin OPD tag guest/member; webmaster bebas. Lebih mudah: tool sdi_penugasan.",
        "cmd": {},
    },
    "wilayahmember": {"ringkas": "Penugasan wilayah (Narasi PENUGASAN WILAYAH): table/{scroll}/{wilayah_id induk} (kabupaten → kecamatan → kelurahan), getTags/{wilayah_id INDUK} = tagging semua anak (saring source_id = wilayah target), setTag fields={source_id: wilayah_id, target_id: member.id}, unSetTag fields.id. Lebih mudah: sdi_penugasan jenis=wilayah.", "cmd": {}},
    "datamember": {"ringkas": "Penugasan daftar data ke pengguna (Narasi PENUGASAN DATA): table/{scroll}/0 = daftar data, table2/{scroll}/0 = daftar PENGGUNA (member, bukan data), getTags/{apa saja} = semua baris tagging tanpa filter (saring source_id = daftar_data_id), setTag fields={source_id: daftar_data_id, target_id: member.id}, unSetTag fields.id. Lebih mudah: sdi_penugasan jenis=data.", "cmd": {}},
    "produsendata": {
        "ringkas": "Pengumpulan data per wilayah (Produsen Data). Alur entri: (1) konteks wilayah = kelurahan/desa, (2) webgridData/{wilayah_id} → baris [id, nama, nilai, formula, type, cara_hitung], (3) POST save data={id: wilayah_id, data:[baris dengan nilai baru]} — hanya type 'angka' yang disimpan, 'formula' dihitung server, data yang sudah approved tidak ditimpa. Berkas pendukung/spasial: uploadHandler (multipart: fields id=daftar_data_id, wilayah_id + file), getFiles data={id, wilayah_id}, downloadFile data={id, filename}, uploaded_del data={id, filename}.",
        "cmd": {
            "table": {"ringkas": "Daftar data untuk wilayah id (dengan nilai & status). GET /produsendata/table/{scroll}/{wilayah_id}.", "opsional": ["scroll", "id"]},
            "webgridData": {"ringkas": "Baris webgrid entri untuk wilayah id: [[id, nama, nilai, formula, type, cara_hitung]].", "wajib": ["id"]},
            "save": {"ringkas": "Simpan entri webgrid satu kelurahan pada TAHUN AKTIF (sdi_konteks set_tahun): data = {id: wilayah_id (kelurahan), data: [[daftar_data_id, nama, nilai, formula, type, cara_hitung], ...]} — baris persis webgridData/{wilayah_id}, hanya `nilai` baris type=angka yang diubah (numerik), formula/pertumbuhan dihitung server, approved dilewati diam-diam. Jalur entri massal berkas satu tahun (skill sdi_impor_*).", "wajib": ["data.id", "data.data"]},
            "uploadHandler": {"ringkas": "Unggah berkas (KML/PDF/XLSX) untuk daftar data: fields = {id: daftar_data_id, wilayah_id}, file = {name, base64|url}. Nama berkas diprefiks {kec}_{kel}_.", "wajib": ["fields.id", "fields.wilayah_id", "file"]},
            "getFiles": {"ringkas": "Daftar berkas terunggah: data = {id: daftar_data_id, wilayah_id}.", "wajib": ["data.id", "data.wilayah_id"]},
            "downloadFile": {"ringkas": "Unduh berkas: data = {id, filename}.", "wajib": ["data.id", "data.filename"]},
            "uploaded_del": {"ringkas": "Hapus berkas: data = {id, filename}.", "wajib": ["data.id", "data.filename"]},
            "getHistory": {"ringkas": "Riwayat nilai: data = {id, wilayah_id, wilayah_level}.", "wajib": ["data.id", "data.wilayah_id", "data.wilayah_level"]},
            "hitungUlangFormula": {"ringkas": "Hitung ulang formula: data = {list:[id..], wilayah_id}.", "wajib": ["data.list", "data.wilayah_id"]},
            "getKelurahan": {"ringkas": "Kelurahan/desa anak kecamatan id.", "wajib": ["id"]},
            "getKecamatan": {"ringkas": "Semua kecamatan kabupaten portal."},
            "hitungRekapKecamatan": {"ringkas": "Hitung Rekap kecamatan id dari nilai kelurahan (sum/avg per satuan; Narasi HITUNG REKAP - SNAPSHOT langkah 1).", "wajib": ["id"]},
            "hitungRekapKabupaten": {"ringkas": "Hitung Rekap kabupaten dari kecamatan (Narasi HITUNG REKAP; lanjutkan dengan snapshot di terbatas/tertutup/terbuka). Tool komposit: sdi_rekap_snapshot."},
            "bulk": {"ringkas": "Rekap massal: /produsendata/bulk/{opd_id}/{tahun} (scroll = opd_id, id = tahun).", "wajib": ["scroll", "id"]},
        },
    },
    "perdataset": {
        "ringkas": "Pengumpulan per dataset (satu daftar data untuk banyak wilayah × SEMUA tahun sekaligus): table/{scroll}/0, detail/{id} (nilai per kecamatan/tahun + bentuk webgrid), getDetailKelurahan data={id, wilayah_id}, getDataWebgrid (kabupaten), saveWebgrid / saveWebgridKabupaten (tulis). Daftar tahun = kolom balasan detail/{id} (`column`) atau getDataWebgrid (`column[2:]`) — tidak ada cmd getOptionsTahun. Entri massal dari berkas: skill sdi_impor_* + sdi_manifes mvc=perdataset cmd=saveWebgrid.",
        "cmd": {
            "detail": {"ringkas": "Matriks nilai kecamatan × tahun satu daftar data: {id, data:[[kecamatan, nilai…]], column:[tahun…], list_kecamatan, column_webgrid:['id','kecamatan', tahun…], data_webgrid:[[kec_id, nama, nilai…]]} — acuan daftar tahun & baris wilayah untuk saveWebgrid.", "wajib": ["id"]},
            "getDetailKelurahan": {"ringkas": "Matriks nilai desa/kelurahan × tahun dalam satu kecamatan: {list, list_webgrid:[[kel_id, nama, nilai…]], column_webgrid:['id','desa/kelurahan', tahun…]}.", "wajib": ["data.id", "data.wilayah_id"]},
            "getDataWebgrid": {"ringkas": "Webgrid tingkat kabupaten untuk halaman table terakhir (scroll dari sesi; panggil table dulu): {list:[[daftar_data_id, nama, nilai per tahun…]], column:['id','nama', tahun…]} — acuan saveWebgridKabupaten."},
            "saveWebgrid": {"ringkas": "TULIS satu daftar data untuk banyak wilayah × SEMUA tahun: data = {id: daftar_data_id, data: [[wilayah_id, nama, nilai_tahun1, nilai_tahun2, …]]}; urutan & jumlah kolom nilai = kolom tahun detail/{id}.column — kolom tahun yang tidak dikirim ditulis NULL (semua wajib), tahun approved dilewati diam-diam, teks non-angka jadi NULL. Kirim nilai sebagai string seperti balasan detail agar nilai sama tidak dicatat ulang ke history.", "wajib": ["data.id", "data.data"]},
            "saveWebgridKabupaten": {"ringkas": "TULIS nilai kabupaten banyak daftar data × SEMUA tahun: data = {data: [[daftar_data_id, nama, nilai_tahun…]]}; kolom tahun = getDataWebgrid.column[2:] — semua wajib (yang tidak dikirim ditulis NULL); approved dilewati.", "wajib": ["data.data"]},
        },
    },
    "walidata": {
        "ringkas": "Pemeriksaan sektoral oleh Walidata (admin). table/{scroll}/{wilayah_id} → baris berisi id, opd_id, nama, status, nilai, wilayah_id, wilayah_level, wilayah_parent_id, penelaah_id, penelaah, penelaah_nama, detail_telaah. Telaah: POST approvalKabupaten|approvalKecamatan|approvalKelurahan data={item: <baris table>, review: 'approved'|'rejected', notes} — sejak #11193 satu keputusan disimpan sekali di level item.wilayah_id dan diwariskan ke wilayah bawah; level & penelaah ditentukan server dari wilayah & sesi (tiga cmd = jalur sama); keputusan kabupaten mencabut keputusan jenjang sama di bawahnya. history/{id} = keputusan yang berlaku di wilayah aktif & induknya (kolom jenjang, tingkat); getApproval data={item:{id, wilayah_id}}.",
        "cmd": {
            "approvalKabupaten": {"ringkas": "Telaah level kabupaten (berlaku ke semua wilayah; mencabut keputusan jenjang sama di kecamatan/desa).", "wajib": ["data.item", "data.review", "data.notes"]},
            "approvalKecamatan": {"ringkas": "Telaah level kecamatan (item.wilayah_id = kec; berlaku ke desanya; semua kecamatan diputus → promosi ke kabupaten).", "wajib": ["data.item", "data.review", "data.notes"]},
            "approvalKelurahan": {"ringkas": "Telaah satu desa (item.wilayah_id; semua desa satu kecamatan diputus → promosi ke kecamatan).", "wajib": ["data.item", "data.review", "data.notes"]},
            "getApproval": {"wajib": ["data.item"]},
            "history": {"wajib": ["id"]},
        },
    },
    "pembinadata": {
        "ringkas": "Telaah metadata oleh Pembina Data (admin ber-tagging OPD bps/bappeda). table/{scroll}/0 → baris {id, opd_id, nama, jenis, opd, satuan, status, approval, approval_note, detail_telaah, ...}. Keputusan = tabel telaah jenjang pembina tingkat kabupaten (#11193). Tombol UI: getApproval + approvalKabupaten data={item:{id, nama}, review:'approved'|'advise'|'rejected', notes}; cmd lama approval data={item:{id, nama, opd_id}, type, note} tetap diterima (diteruskan ke jalur sama; catatan wajib bila rejected). history/{id}; getColumnTelaah data=[{id}].",
        "cmd": {"approval": {"wajib": ["data.item", "data.type", "data.note"]}, "getColumnTelaah": {"wajib": ["data"]}},
    },
    "pembinaspasial": {"ringkas": "Telaah data spasial dua tahap (Narasi PENELAHAAN SPASIAL): Admin Pendukung = admin ber-tagging OPD Dinas Pertanahan & Penataan Ruang, lalu Admin Global = diskominfo. table/{scroll}/{wilayah_id}; cek peta via index/downloadFileKml/{id} atau apispatial; payload approval sama dengan walidata (approvalKabupaten/Kecamatan/Kelurahan data={item, review, notes}); history/{id}. Tool komposit: sdi_walidata_telaah jenis=spasial.", "cmd": {"approvalKabupaten": {"wajib": ["data.item", "data.review", "data.notes"]}, "approvalKecamatan": {"wajib": ["data.item", "data.review", "data.notes"]}, "approvalKelurahan": {"wajib": ["data.item", "data.review", "data.notes"]}}},
    "terbuka": {
        "ringkas": "Dataset terbuka (publik). search data={keyword,...} lalu count/0 + table/{scroll}/{wilayah_id} (kolom per tahun); detail/{id} = metadata; xlsAll/csvAll unduh. Untuk deret nilai per wilayah/tahun lebih mudah pakai tool sdi_data_nilai (DCAT).",
        "cmd": {"snapshotData": {"ringkas": "Snapshot satu dataset terbuka: data={item: <baris table terbuka>} (Narasi HITUNG REKAP - SNAPSHOT).", "wajib": ["data.item"]}, "dataAll": {"ringkas": "Semua baris terbuka untuk wilayah aktif (besar)."}},
    },
    "terbatas": {"ringkas": "Dataset terbatas (member+). search/count/table/detail/ekspor seperti terbuka. snapshotKabupaten|snapshotKecamatan|snapshotKelurahan = Snapshot (Narasi HITUNG REKAP - SNAPSHOT langkah 2: memperbarui nilai tampilan dari rekap; OPD sesi membatasi cakupan, tanpa OPD = semua data, bisa lama).", "cmd": {"snapshotKabupaten": {"ringkas": "Snapshot nilai level kabupaten (semua daftar data OPD sesi)."}, "snapshotKecamatan": {"ringkas": "Snapshot nilai level kecamatan."}, "snapshotKelurahan": {"ringkas": "Snapshot nilai level kelurahan."}}},
    "tertutup": {"ringkas": "Dataset tertutup (member ber-OPD/admin). search/count/table/detail/ekspor seperti terbuka; snapshotKabupaten|Kecamatan|Kelurahan seperti terbatas.", "cmd": {"snapshotKabupaten": {"ringkas": "Snapshot nilai level kabupaten."}}},
    "dcat": {
        "ringkas": "Katalog DCAT-US data.json (publik): catalog = seluruh dataset terbuka {dataset:[{identifier, title, keyword, publisher, distribution...}]}; dataset/{id} = satu dataset; data/{id} = tabel panjang {kolom:[level, kode_wilayah, wilayah, tahun, nilai], baris}; csv/{id}, xlsx/{id} unduh. table/{scroll}/0 + search data={keyword} = katalog berhalaman.",
        "cmd": {"dataset": {"wajib": ["id"]}, "data": {"wajib": ["id"]}, "csv": {"wajib": ["id"]}, "xlsx": {"wajib": ["id"]}, "catalog": {"ringkas": "data.json lengkap (besar, ±4.500 dataset)."}, "filterOptions": {"ringkas": "Pilihan filter (tema/publisher)."}},
    },
    "dataset": {"ringkas": "Pemanfaatan: nilai dataset per kecamatan per tahun. detail/{id} → {data:[[kecamatan, nilai tahun...]], column:[tahun...]}; getDetail/{id} metadata; getDetailKelurahan data={id, wilayah_id}; downloadFileXls/{id}.", "cmd": {"getDetailKelurahan": {"wajib": ["data.id", "data.wilayah_id"]}}},
    "pemanfaatan": {"ringkas": "Pemanfaatan + data beranda: chart per tema dari SNAPSHOT JSON statis (registry xml/pemanfaatan.<id domain>.xml; #11158). tema → daftar tema {slug,judul}; data/{tema} → snapshot {tema, widget:[{slug,judul,chart,kolom,baris,sumber}], tahun_aktif, snapshot{dibuat_pada}} — tema beranda = dashboard landing; 404 SnapshotBelumAda bila belum dibangkitkan. bangkitkan (POST, HANYA admin/webmaster, aksi tulis berkas) data={tema: slug|semua} menghitung ulang dengan kebijakan publik. Halaman: /sdi/pemanfaatan/index/{tema}; Data Kecamatan /sdi/pemanfaatan/kecamatan.", "cmd": {"data": {"wajib": ["id (slug tema: beranda|iku|ipm|pe|kemiskinan|tpt|iks|ikli|iklh|gender)"]}, "tema": {"opsional": []}, "bangkitkan": {"opsional": ["tema (slug atau semua; default semua)"]}, "kecamatan": {"ringkas": "Halaman HTML Data Kecamatan (untuk manusia) — agen pakai kecdaftar/kecnilai."}, "kecdaftar": {"ringkas": "Data Kecamatan (#11170): daftar data Terbuka yang punya nilai per kecamatan pada satu tahun, dikelompokkan per urusan → {tahun_list:[{tahun,jumlah}], tahun, urusan:[{nama,n,data:[{id,nama,opd,satuan,n_kec}]}]}. Tahun kosong = tahun terbaru yang berisi. Cache 1 jam."}, "kecnilai": {"ringkas": "Nilai satu daftar data (id) per kecamatan (query.kec=0, + data.kabupaten) atau per desa/kelurahan di satu kecamatan (query.kec=<id kecamatan>) → {data:{nama,opd,satuan,kabupaten,tahun_kecamatan}, wilayah:[{id,nama,nilai}]}; nilai null = kosong, bukan 0.", "wajib": ["id (id daftar_data)", "query.tahun"]}}},
    "pantau": {"ringkas": "Dashboard per grup menu, dibaca LIVE untuk memantau proses (#11162; registry xml/pantau.<grup>.xml). Grup: sekretariat (HANYA admin/webmaster) | perencanaan | pengumpulan | pemeriksaan | penyebarluasan (member ke atas). data/{grup} → {grup, konteks{opd, opd_nama, opd_terkunci, wilayah, wilayah_nama, wilayah_level, wilayah_jalur, wilayah_diabaikan, tahun, tahun_aktif}, bagian:[{judul, ket, widget:[{slug, judul, chart, tier, saring_opd, saring_wilayah, kolom, baris, catatan, galat?, lazy?}]}], meta{dibuat_pada, durasi_ms}}. Kolom widget: angka/progress = label, jumlah, total, ket, kunci, nada; status = status, jumlah; kolom = label, seri, jumlah; denyut = hari, seri, jumlah; daftar = id, judul, ket. Hanya jumlah & status (semua sifat dihitung, tanpa isi nilai). rinci/{grup}/{slug}?kunci= → daftar baris di balik satu angka (kunci dari kolom kunci widget). wilayahdata + wilayah/{id} = panel nilai per kecamatan/desa (hak sifat biasa). Filter Instansi & Wilayah = konteks sesi (topbar; agen: sdi_konteks pilih_instansi / pilih_wilayah), digabung AND; ?opd= tidak dibaca. Di kecamatan/desa angka = pada wilayah itu dan semesta = daftar data yang dikumpulkan di tingkat itu. Kartu ber-saring_opd/saring_wilayah false tidak terpengaruh filter. Contoh: cmd=data id=pengumpulan query={tahun:2025}; cmd=rinci scroll=pemeriksaan id=antrian query={kunci:'pending'}; cmd=widget scroll=pengumpulan id=denyut query={segar:1}.", "cmd": {"data": {"wajib": ["id (grup: sekretariat|perencanaan|pengumpulan|pemeriksaan|penyebarluasan)"], "opsional": ["query.tahun"]}, "widget": {"wajib": ["scroll (grup)", "id (slug widget)"], "opsional": ["query.tahun", "query.segar (1 = abaikan cache)"]}, "rinci": {"wajib": ["scroll (grup)", "id (slug widget)", "query.kunci"], "opsional": ["query.tahun"]}, "wilayahdata": {"opsional": ["query.tahun"]}, "wilayah": {"wajib": ["id (daftar_data.id)"], "opsional": ["query.kec (id kecamatan; 0/kosong = per kecamatan)", "query.tahun"]}}},
    "ewalidata": {"ringkas": "e-Walidata BPS: table/{scroll}/0, push/{id} (kirim ke e-Walidata), disable data={id, notes}.", "cmd": {"push": {"wajib": ["id"]}, "disable": {"wajib": ["data.id", "data.notes"]}}},
    "ewalidata_ref_dssd": {"ringkas": "Referensi DSSD: table/{scroll}/0 (data.status), sync, copy data={start,end}.", "cmd": {}},
    "stunting": {"ringkas": "Data stunting BNBA per wilayah: table/{scroll}/{wilayah_id}, getWilayah/{kec_id}, save data={id: wilayah_id, data:[[...kolom fields]]}, saveStatus data={id, status}.", "cmd": {"save": {"wajib": ["data.id", "data.data"]}, "saveStatus": {"wajib": ["data.id", "data.status"]}}},
    "p3kebnba": {"ringkas": "P3KE BNBA: table/{scroll}/{wilayah_id}, save data=[[...]], getWilayahWebgrid.", "cmd": {"save": {"wajib": ["data"]}}},
    "p3kekeluarga": {"ringkas": "P3KE keluarga: table/{scroll}/{wilayah_id}, save data=[[...]].", "cmd": {"save": {"wajib": ["data"]}}},
    "spatial": {"ringkas": "Peta: getMenuSidebarWilayah; getListStunting data={wilayah_id, color, detail}.", "cmd": {"getListStunting": {"wajib": ["data.wilayah_id"]}}},
    "wilayah": {"ringkas": "Peta wilayah: getMenuSidebar; getMap?filename= (KML).", "cmd": {"getMap": {"wajib": ["query.filename"]}}},
    "apispatial": {"ringkas": "Layer KML: getMap?filename=, getLayerStunting?nama=&color=, getLayerPuskesmas?filename=&id=.", "cmd": {"getMap": {"wajib": ["query.filename"]}}},
    "apidata": {"ringkas": "getPuskesmas = daftar puskesmas.", "cmd": {}},
    "importxls": {"ringkas": "Impor data tematik dari baris XLS: importData/importDataStunting/importDataDesa/importDataPuskesmas data=[[...]].", "cmd": {"importData": {"wajib": ["data"]}, "importDataStunting": {"wajib": ["data"]}, "importDataDesa": {"wajib": ["data"]}, "importDataPuskesmas": {"wajib": ["data"]}}},
    "datadelete": {"ringkas": "Arsip daftar data terhapus (webmaster): table/{scroll}/0, detail/{id}, rollbackData/{id} = pulihkan.", "cmd": {"rollbackData": {"wajib": ["id"]}}},
    "document": {"ringkas": "Dokumen: table.", "cmd": {}},
    "member": {"ringkas": "Member DB SDI: count/{id}, table/{scroll}/{id}, children/{id}.", "cmd": {}},
    "webgrid_statistik": {"ringkas": "Halaman webgrid statistik (HTML saja).", "cmd": {}},
    "forumdata": {"ringkas": "Forum (HTML saja).", "cmd": {}},
}

# Matriks ubah role di halaman Pengaturan > Role (gov2login member::permission + manual wiki SDI KUKAR)
ROLE_MATRIX = {
    "webmaster": {"guest": ["member", "admin"], "member": ["guest", "admin"], "admin": ["member", "guest"], "webmaster": []},
    "admin": {"guest": ["member"], "member": ["guest"], "admin": [], "webmaster": []},
    "member": {"guest": [], "member": [], "admin": [], "webmaster": []},
    "guest": {"guest": [], "member": [], "admin": [], "webmaster": []},
}
ROLE_ORDER = ["guest", "member", "admin", "webmaster"]
