"""Bangun knowledge/menu.json dari catalog.mvcs() (catalog.json + curated.py) + anotasi gerbang halaman dari kode controller.

Jalankan ulang setiap kali catalog.json / curated.py / gerbang controller berubah:
    .venv/bin/python tools/gen_menu.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gov3sdi import catalog, curated  # noqa: E402

GATES = {
    "produsendata": {"gerbang": [{"kondisi": "role member tanpa data_tagging_opd", "pesan": "AccessDenied: Akses Halaman ditolak."}], "izin_tulis": "hanya member ber-OPD (readonly=false); admin/webmaster/guest read-only", "wilayah": "entri sah hanya level kelurahan/desa"},
    "perdataset": {"gerbang": [{"kondisi": "role member tanpa data_tagging_opd", "pesan": "AccessDenied: Akses Halaman ditolak."}], "izin_tulis": "member ber-OPD"},
    "walidata": {"gerbang": [], "izin_tulis": "telaah hanya role admin (approval=true); member lihat; webmaster lihat; UI: penelaah selain Walidata Pendukung baru bisa simpan setelah Pendukung menelaah", "penelaah": "ditentukan OPD sesi: OPD non-bps = Walidata Pendukung; bps = Pembina Data (42); tanpa OPD = Walidata Daerah (14)"},
    "pembinadata": {"tampil": "bps: jenis Statistik; bappeda: jenis Spasial; hanya data yang punya standar_data", "kendala_ui": "tombol Approval memanggil getApproval/approvalKabupaten yang tidak ada di controller; simpan lewat cmd approval (sdi_pembina_telaah)", "gerbang": [{"kondisi": "role != admin (kecuali webmaster)", "pesan": "AccessDenied: Menu ini hanya boleh diakses Role Admin"}, {"kondisi": "data_tagging_opd.portal bukan bps/bappeda (kecuali webmaster)", "pesan": "AccessDenied: Menu ini hanya boleh diakses Role BPS atau BAPPEDA"}], "izin_tulis": "admin bps/bappeda; note wajib"},
    "pembinaspasial": {"gerbang": [], "izin_tulis": "admin; penelaah putr = pendukung (18), diskominfo = global (14); admin OPD lain hanya data OPD-nya"},
    "opdmember": {"gerbang": [{"kondisi": "role member dan (is_tagging_opd != 1 atau tanpa opd sesi)", "pesan": "AccessDenied: Halaman ini hanya dakses jika sudah memilih OPD"}], "aturan": "satu akun satu OPD; member OPD tag guest; admin OPD tag guest/member; webmaster bebas; member/admin OPD hanya melihat OPD-nya; getTags/{parent_id} = tagging semua OPD anak (saring source_id)"},
    "wilayahmember": {"gerbang": [{"kondisi": "role member (kondisi kode: is_tagging_opd == 1 atau tanpa opd)", "pesan": "AccessDenied: Halaman ini hanya dakses jika sudah memilih OPD"}], "aturan": "praktis admin/webmaster; level kecamatan atau kelurahan; getTags/{induk} = tagging semua anak (saring source_id)"},
    "datamember": {"gerbang": [{"kondisi": "role bukan admin/webmaster", "pesan": "AccessDenied: Menu ini hanya boleh diakses oleh Role ADMIN atau WEBMASTER"}], "aturan": "table = daftar data; table2 = daftar pengguna; getTags = semua baris tanpa filter (saring source_id = daftar_data_id)"},
    "tertutup": {"gerbang": [{"kondisi": "data_tagging_opd kosong atau role != member", "pesan": "AccessDenied: Halaman ini bisa akses oleh Member OPD."}]},
    "stunting": {"gerbang": [{"kondisi": "OPD sesi != OPD penugasan (kecuali webmaster)", "pesan": "AccessDenied: Tidak Ada Penugasan. Mohon minta penugasan ke Admin untuk mengakses OPD ini"}]},
    "ewalidata": {"akses_ui": "tidak ada di sidebar; buka /sdi/ewalidata", "gerbang": [{"kondisi": "pengaturan Nama/Email Produsen Data/API Key kosong (saat push/disable)", "pesan": "E-Walidata > <pengaturan> di Pengaturan wajib diisi"}]},
    "metadata": {"izin_tulis": "admin tanpa OPD, admin OPD bps, webmaster (admin ber-OPD lain read-only); field wajib opd_id, nama, jenis, sifat_data_id, type, periode, jadwal_rilis"},
    "daftardata": {"izin_tulis": "admin tanpa OPD, admin OPD bps, webmaster (admin ber-OPD lain read-only); hapus = arsip (datadelete)"},
    "datadelete": {"izin_tulis": "webmaster: rollbackData/{id}"},
    "opd": {"izin_tulis": "webmaster"},
    "terbuka": {"izin_tulis": "snapshotData: admin"},
    "pantau": {"gerbang": [{"kondisi": "grup sekretariat (peran admin) dibuka role selain admin/webmaster", "pesan": "AccessDenied: dashboard Sekretariat hanya untuk admin/webmaster"}], "aturan": "filter = konteks topbar: Instansi (opd_id sesi; member ber-penugasan terkunci) AND Wilayah (wilayah_id sesi; ubah lewat sdi_konteks); dibaca live, tier B cache 60 dtk; tanpa isi nilai kecuali panel wilayah"},
    "index": {"catatan": "konteks, getMenus, loadConfig (profil persona + tahun aktif/tersedia), setYear/{tahun} (tahun aktif), unduh KML/XLS/CSV"},
}
# prasyarat terukur (format tasks.json) untuk sdi_help_halaman
CEK = {
    "produsendata": [{"cek": "role_min", "nilai": "member"}, {"cek": "tagging_opd", "nilai": True, "kecuali_role": ["admin", "webmaster"], "gagal": "AccessDenied: Akses Halaman ditolak."}],
    "perdataset": [{"cek": "role_min", "nilai": "member"}, {"cek": "tagging_opd", "nilai": True, "kecuali_role": ["admin", "webmaster"], "gagal": "AccessDenied: Akses Halaman ditolak."}],
    "opdmember": [{"cek": "role_min", "nilai": "member"}, {"cek": "tagging_opd", "nilai": True, "kecuali_role": ["admin", "webmaster"], "gagal": "AccessDenied: Halaman ini hanya dakses jika sudah memilih OPD"}],
    "wilayahmember": [{"cek": "role_min", "nilai": "admin", "gagal": "AccessDenied: Halaman ini hanya dakses jika sudah memilih OPD (member)"}],
    "datamember": [{"cek": "role_min", "nilai": "admin", "gagal": "AccessDenied: Menu ini hanya boleh diakses oleh Role ADMIN atau WEBMASTER"}],
    "tertutup": [{"cek": "role_in", "nilai": ["member"], "gagal": "AccessDenied: Halaman ini bisa akses oleh Member OPD."}, {"cek": "tagging_opd", "nilai": True, "gagal": "AccessDenied: Halaman ini bisa akses oleh Member OPD."}],
    "pembinadata": [{"cek": "role_in", "nilai": ["admin"], "kecuali_role": ["webmaster"], "gagal": "AccessDenied: Menu ini hanya boleh diakses Role Admin"}, {"cek": "opd_portal_in", "nilai": ["bps", "bappeda"], "kecuali_role": ["webmaster"], "gagal": "AccessDenied: Menu ini hanya boleh diakses Role BPS atau BAPPEDA"}],
    "stunting": [{"cek": "tagging_opd", "nilai": True, "kecuali_role": ["webmaster"], "gagal": "AccessDenied: Tidak Ada Penugasan. Mohon minta penugasan ke Admin untuk mengakses OPD ini"}],
    "p3kebnba": [{"cek": "role_min", "nilai": "member"}], "p3kekeluarga": [{"cek": "role_min", "nilai": "member"}],
}
KOMPOSIT = {
    "sdi_whoami": "identitas + role + konteks + tahun aktif + profil persona", "sdi_katalog": "cmd & variabel per MVC", "sdi_fields": "field form", "sdi_menu": "menu per role",
    "sdi_konteks": "wilayah/instansi/tahun aktif", "sdi_role": "Pengaturan > Role", "sdi_penugasan": "tagging opd/wilayah/data (daftar/tag/lepas)",
    "sdi_produsen_entri": "entri nilai per desa", "sdi_rekap_snapshot": "hitung rekap + snapshot", "sdi_unggah_berkas": "KML/PDF/XLSX", "sdi_excel_baca": "xlsx -> baris",
    "sdi_cari_data": "cari dataset", "sdi_data_nilai": "deret nilai", "sdi_walidata_telaah": "telaah sektoral/spasial (jenis=)", "sdi_pembina_telaah": "telaah metadata", "sdi_call": "mentah (method/segmen dari katalog utk app sdi)",
    "sdi_help_*": "basis pengetahuan (server gov3sdi-help)",
}


def build() -> dict:
    out = {"_catatan": "DIBANGKITKAN tools/gen_menu.py dari gov3sdi/catalog.json + curated.py (auth = level authenticate(); auth_scope ctor = diperiksa tiap cmd, index = hanya saat membuka halaman -> cmd JSON mengikuti data sesi) + anotasi gerbang dari kode controller. gerbang_cek = prasyarat terukur (format sama dengan tasks.json) untuk sdi_help_halaman. tool = nama tool gov3sdi.",
           "level": curated.LEVEL_KETERANGAN, "mvc": {}}
    for mvc, m in catalog.mvcs().items():
        e = {"tahap": m["menu"], "judul": m["judul"], "auth": m["auth"], "auth_scope": m["auth_scope"], "ringkas": m["ringkas"], "tool": f"sdi_{mvc}", "cmd": list(m["cmds"].keys())}
        e.update(GATES.get(mvc, {}))
        base = [{"cek": "login"}] if m["auth"] != "public" else []
        if m["auth"] != "public" and not any(c.get("cek") in ("role_min", "role_in") for c in CEK.get(mvc, [])):
            base.append({"cek": "role_min", "nilai": m["auth"], "gagal": f"Unauthorized: ... PageRole {m['auth'].upper()}"})
        e["gerbang_cek"] = base + CEK.get(mvc, [])
        out["mvc"][mvc] = e
    out["komposit"] = KOMPOSIT
    return out


if __name__ == "__main__":
    dest = ROOT / "knowledge" / "menu.json"
    dest.write_text(json.dumps(build(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{dest}: {len(build()['mvc'])} MVC")
