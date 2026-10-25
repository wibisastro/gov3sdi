"""Tool komposit gov3sdi — meniru alur kerja pengguna di portal (bukan sekadar satu cmd)."""
from __future__ import annotations

import base64
import io
import json
import re
import time
from typing import Any

from mcp.server.fastmcp import Context

from . import catalog, curated
from .becik import CLIENT, BecikError, UserSession
from .config import SETTINGS
from .identity import IdentityDenied
from .server import err, fetch_file, ident, mcp, run_cmd, sess

APP = SETTINGS.app
META_TOOLS: list[str] = []


def _reg(name: str, description: str):
    def deco(fn):
        META_TOOLS.append(name)
        return mcp.tool(name=name, description=description)(fn)
    return deco


def _rows(result: Any) -> list:
    """Baris tabel phpVB: list of dict; {'data':'empty'} = kosong."""
    if isinstance(result, list):
        return result
    if isinstance(result, dict) and result.get("data") == "empty":
        return []
    if isinstance(result, dict) and isinstance(result.get("list"), list):
        return result["list"]
    return []


async def _konteks(s: UserSession) -> dict:
    out = await CLIENT.call(s, "GET", f"{APP}/index/konteks")
    return out.get("result") if isinstance(out.get("result"), dict) else {}


async def _wilayah(s: UserSession, wilayah_id: int) -> dict:
    out = await CLIENT.call(s, "GET", f"{APP}/ref_wilayah/edit/{int(wilayah_id)}")
    r = out.get("result")
    if not isinstance(r, dict) or not r.get("id"):
        raise BecikError("WILAYAH_UNKNOWN", f"wilayah id {wilayah_id} tidak ditemukan", out.get("http_status", 0), r)
    return r


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


# ------------------------------------------------------------------ whoami / katalog / menu / fields

@_reg("sdi_whoami", "Identitas & konteks pengguna kancil di portal SDI: email, mode identitas, member (id, account_id, role), "
      "konteks wilayah aktif + jalur kab→kec→desa, instansi/OPD aktif (+ tagging), tahun aktif & tahun tersedia (index/loadConfig), "
      "nama profil persona portal (xml/userroles.xml), dan ringkasan peran SDI. Menu yang boleh dibuka: sdi_menu; persona rinci: sdi_help_persona. Panggil pertama kali.")
async def sdi_whoami(ctx: Context) -> dict:
    try:
        s = await sess(ctx)
        k = await _konteks(s)
        cfg = await CLIENT.call(s, "GET", f"{APP}/index/getListConfig")
        lc_out = await CLIENT.call(s, "GET", f"{APP}/index/loadConfig")
        lc = lc_out.get("result") if lc_out.get("ok") and isinstance(lc_out.get("result"), dict) else {}
        profil = (lc.get("profile") or {}) if isinstance(lc.get("profile"), dict) else {}
        cl = s.claims()
        role = k.get("role") or cl.get("userRole") or s.member.get("role")
        return {
            "ok": True,
            "identitas": {"mode": s.identity.mode, "email": s.identity.email or cl.get("email"), "sesi_kancil": s.identity.session_id},
            "member": {"id": cl.get("id") or s.member.get("id"), "account_id": cl.get("account_id") or s.member.get("account_id"),
                       "fullname": cl.get("fullname") or s.member.get("fullname"), "role": role, "status": cl.get("status") or s.member.get("status")},
            "konteks": {"wilayah": k.get("wilayah"), "wilayah_path": k.get("wilayah_path"), "instansi": k.get("instansi"),
                        "locked": k.get("locked"), "tagging_opd": (cfg.get("result") or {}).get("tagging_opd") if isinstance(cfg.get("result"), dict) else None,
                        "opd_sesi": {"opd_id": cl.get("opd_id"), "opd": cl.get("opd"), "unit_nama": cl.get("unit_nama"), "is_tagging_opd": cl.get("is_tagging_opd")}},
            "tahun_aktif": lc.get("active_year"),
            "tahun_tersedia": [t.get("nama") if isinstance(t, dict) else t for t in (lc.get("options_tahun") or [])] or None,
            "profil_portal": profil.get("name"),
            "peran_sdi": _peran(role, cl, profil.get("name")),
            "catatan": "Role diambil dari member portal (bisa naik lewat superuser.xml). Konteks wilayah/instansi mengikuti panel topbar portal; ubah lewat sdi_konteks. Tahun aktif: sdi_konteks aksi=set_tahun.",
        }
    except Exception as e:  # noqa: BLE001
        return err(e)


def _peran(role: str | None, cl: dict, profil: str | None = None) -> str:
    """Ringkasan persona SDI dari role + penugasan OPD sesi (rinci: sdi_help_persona; nama resmi: profil_portal/userroles.xml).

    Aturan kode portal: di sektoral (walidata) admin ber-OPD selain bps = Walidata Pendukung (penelaah = id OPD), admin tanpa OPD =
    Walidata Daerah (14), admin OPD bps = Pembina Data (42, tidak mengubah status). Telaah metadata (pembinadata): bps ATAU bappeda.
    Telaah spasial (pembinaspasial): putr = tahap pertama (18), diskominfo = tahap kedua (14)."""
    tag = cl.get("data_tagging_opd") if isinstance(cl.get("data_tagging_opd"), dict) else {}
    portal = (tag or {}).get("portal")
    tagging = bool(tag) or bool(cl.get("is_tagging_opd"))
    if role == "webmaster":
        teks = "Webmaster: kelola role pengguna (sdi_role), OPD, penugasan (sdi_penugasan), arsip data terhapus; melihat semua tahap, bukan penelaah (tombol telaah tertutup)."
    elif role == "admin":
        if portal == "bps":
            teks = "Pembina Data (bps): telaah metadata (sdi_pembina_telaah); di sektoral tampil sebagai Pembina Data (id 42, tidak mengubah status)."
        elif portal == "bappeda":
            teks = "Pembina Data (bappeda): telaah metadata (sdi_pembina_telaah); di sektoral berperan Walidata Pendukung untuk data OPD-nya (sdi_walidata_telaah)."
        elif portal in ("putr", "diskominfo"):
            tahap = "tahap pertama/pendukung (id 18)" if portal == "putr" else "tahap kedua/global (id 14)"
            teks = f"Walidata Pendukung ({portal}) di sektoral + Pembina Spasial {tahap} di spasial: sdi_walidata_telaah jenis=sektoral|spasial, perencanaan, penugasan OPD/data."
        elif tagging:
            teks = f"Walidata Pendukung (Admin OPD {portal or ''}): telaah sektoral tingkat pertama data OPD-nya (sdi_walidata_telaah), perencanaan, penugasan OPD/data."
        else:
            teks = "Walidata Daerah (Admin Global, penelaah 14): telaah sektoral tingkat kedua semua OPD (pilih OPD via sdi_konteks pilih_instansi), perencanaan, e-Walidata, snapshot."
    elif role == "member":
        if tagging:
            teks = f"Produsen Data OPD ({portal or ''}): entri nilai per desa (sdi_produsen_entri), rekap/snapshot, dataset tertutup; varian Wilayah/UPTD/Tematik bergantung penugasan wilayah/data (sdi_help_persona)."
        else:
            teks = "Pengguna Data (member tanpa OPD): baca dataset terbatas; Produsen/Tertutup ditolak sampai ada penugasan OPD (sdi_penugasan jenis=opd)."
    elif role == "guest":
        teks = "Guest: dataset terbuka (baca). Minta webmaster/admin menaikkan role & penugasan OPD."
    else:
        teks = "Publik: hanya dataset terbuka (sdi_cari_data / sdi_data_nilai)."
    # awalan nama profil portal (xml/userroles.xml) hanya bila berbeda dari label dasar (hindari "Pembina Data: Pembina Data …")
    if profil and not _norm(teks).startswith(_norm(profil)):
        teks = f"{profil}: {teks}"
    return teks


@_reg("sdi_katalog", "Katalog MVC portal SDI (hasil pembacaan controller sdi-staging): menu, level akses, daftar cmd + variabel wajib/opsional. "
      "Tanpa argumen = ringkasan semua MVC; mvc='nama' = rincian satu MVC (sama dengan deskripsi tool sdi_<mvc>).")
async def sdi_katalog(ctx: Context, mvc: str | None = None) -> dict:
    if mvc:
        try:
            m = catalog.get(mvc)
        except KeyError:
            return {"ok": False, "error": "MVC_UNKNOWN", "mvc_tersedia": list(catalog.mvcs())}
        return {"ok": True, "mvc": mvc, "menu": m["menu"], "judul": m["judul"], "auth": m["auth"], "ringkas": m["ringkas"],
                "cmds": {k: {"method": v["method"], "ringkas": v["ringkas"], "wajib": v["wajib"], "opsional": v["opsional"], "upload": v["upload"], "download": v["download"]} for k, v in m["cmds"].items()},
                "fields": m["fields"], "deskripsi_tool": catalog.tool_description(mvc)}
    return {"ok": True, "portal": SETTINGS.becik_url, "app": APP, "level_akses": curated.LEVEL_KETERANGAN, "mvc": catalog.summary()}


@_reg("sdi_fields", "Definisi field form suatu MVC (nama, label, type, required, options) — dari json/<mvc>.json portal; "
      "jika tidak ada di katalog, mencoba GET /<mvc>/fields di portal.")
async def sdi_fields(ctx: Context, mvc: str) -> dict:
    try:
        m = catalog.get(mvc)
    except KeyError:
        return {"ok": False, "error": "MVC_UNKNOWN", "mvc_tersedia": list(catalog.mvcs())}
    if m["fields"]:
        return {"ok": True, "mvc": mvc, "sumber": "catalog", "fields": m["fields"]}
    if "fields" in m["cmds"]:
        try:
            s = await sess(ctx)
            return await run_cmd(s, mvc, "fields")
        except Exception as e:  # noqa: BLE001
            return err(e)
    return {"ok": False, "error": "NO_FIELDS", "message": f"{mvc} tidak punya definisi form (bukan CRUD form)"}


@_reg("sdi_menu", "Menu sidebar portal yang boleh diakses role pengguna saat ini (GET index/getMenus) — untuk tahu tahap SDI mana yang tersedia.")
async def sdi_menu(ctx: Context) -> dict:
    try:
        s = await sess(ctx)
        return await CLIENT.call(s, "GET", f"{APP}/index/getMenus")
    except Exception as e:  # noqa: BLE001
        return err(e)


async def _cari_wilayah(s: UserSession, cari: str) -> dict:
    """Cari wilayah: searchWilayah framework, cadangan sisir kecamatan → desa kabupaten portal."""
    out = await CLIENT.call(s, "GET", "gov2wilayah/sidepanel/searchWilayah", params={"q": cari})
    rows = _rows(out.get("result")) if out["ok"] else []
    if out["ok"] and rows:
        return {"ok": True, "sumber": "gov2wilayah/searchWilayah", "jumlah": len(rows), "wilayah": rows}
    k = await _konteks(s)
    kab = int(((k.get("wilayah_kab") or k.get("wilayah") or {}).get("id")) or 0)
    key = _norm(cari)
    hasil = []
    kec = _rows((await CLIENT.call(s, "GET", f"gov2wilayah/sidepanel/listWilayah/1/{kab}")).get("result"))
    for kc in kec:
        if key in _norm(str(kc.get("nama", ""))):
            hasil.append(kc)
    for kc in kec:
        for d in _rows((await CLIENT.call(s, "GET", f"gov2wilayah/sidepanel/listWilayah/1/{kc.get('id')}")).get("result")):
            if key in _norm(str(d.get("nama", ""))):
                d = dict(d); d["kecamatan_nama"] = kc.get("nama"); hasil.append(d)
        if len(hasil) >= 50:
            break
    return {"ok": True, "sumber": "sisir listWilayah (cadangan)", "jumlah": len(hasil),
            "wilayah": [{kk: r.get(kk) for kk in ("id", "parent_id", "level", "level_label", "nama", "kecamatan_nama")} for r in hasil[:50]],
            "catatan_framework": None if out["ok"] else f"searchWilayah HTTP {out['http_status']}"}


# ------------------------------------------------------------------ konteks (topbar Wilayah / Instansi / Tahun)

async def _instansi_portal(s: UserSession) -> tuple[dict, list]:
    """Instansi panel framework: akar + satu tingkat anak. Sejak #11183 (SDI) tabel instansi berakar dua — *Bupati* →
    OPD dan *Kecamatan* → instansi kecamatan — sehingga getUnitKerjaList/0 saja hanya memberi akar. Akar banyak
    (mode supervisor: registry K/L) tidak ditelusuri agar tidak memanggil puluhan kali."""
    out = await CLIENT.call(s, "GET", "gov2option/index/getUnitKerjaList/0")
    akar = _rows(out.get("result"))
    rows = list(akar)
    if len(akar) <= 5:
        for r in akar:
            if r.get("has_children") and r.get("id") not in (None, ""):
                anak = await CLIENT.call(s, "GET", f"gov2option/index/getUnitKerjaList/{r['id']}")
                rows.extend(_rows(anak.get("result")))
    return out, rows


@_reg("sdi_konteks",
      "Konteks sesi portal (menggantikan topbar Wilayah & Instansi + tahun aktif). aksi: "
      "'lihat' | 'daftar_wilayah' (id = induk; default kabupaten portal → kecamatan; id kecamatan → desa/kelurahan) | "
      "'cari_wilayah' (cari = nama) | 'pilih_wilayah' (id wilayah; model produsen/walidata dan dashboard sdi_pantau memfilter wilayah ini) | 'reset_wilayah' | "
      "'daftar_instansi' | 'pilih_instansi' (id OPD; mengunci opd_id sesi — member terkunci ke OPD penugasan; juga filter Instansi sdi_pantau) | 'reset_instansi' | "
      "'set_tahun' (tahun = 2024 dst; tahun aktif entri/telaah).")
async def sdi_konteks(ctx: Context, aksi: str = "lihat", id: int | None = None, cari: str | None = None, tahun: int | None = None) -> dict:
    try:
        s = await sess(ctx)
        aksi = (aksi or "lihat").strip().lower()
        if aksi == "lihat":
            return {"ok": True, "konteks": await _konteks(s), "tahun_aktif_catatan": "tahun aktif tersimpan di atribut member (setYear)"}
        if aksi == "daftar_wilayah":
            pid = id
            if pid is None:
                k = await _konteks(s)
                pid = int(((k.get("wilayah_kab") or k.get("wilayah") or {}).get("id")) or 0)
            out = await CLIENT.call(s, "GET", f"gov2wilayah/sidepanel/listWilayah/1/{pid}")
            rows = _rows(out.get("result"))
            return {"ok": out["ok"], "induk_id": pid, "jumlah": len(rows),
                    "wilayah": [{k: r.get(k) for k in ("id", "parent_id", "level", "level_label", "nama", "children")} for r in rows], "http_status": out["http_status"]}
        if aksi == "cari_wilayah":
            if not cari:
                return {"ok": False, "error": "MISSING_VARS", "message": "cari = nama wilayah"}
            return await _cari_wilayah(s, cari)
        if aksi == "pilih_wilayah":
            if id is None:
                return {"ok": False, "error": "MISSING_VARS", "message": "id wilayah wajib"}
            w = await _wilayah(s, id)
            out = await CLIENT.call(s, "GET", f"gov2wilayah/sidepanel/changeWilayah/{int(id)}",
                                    params={"nama": w.get("nama", ""), "level": w.get("level_label", ""), "parent_id": w.get("parent_id", 0)})
            return {"ok": out["ok"], "dipilih": w, "balasan": out.get("result"), "konteks": await _konteks(s)}
        if aksi == "reset_wilayah":
            out = await CLIENT.call(s, "GET", "gov2wilayah/sidepanel/resetWilayah")
            return {"ok": out["ok"], "balasan": out.get("result"), "konteks": await _konteks(s)}
        if aksi == "daftar_instansi":
            out, rows = await _instansi_portal(s)
            sumber = "gov2option/instansi"
            if not rows:
                out = await CLIENT.call(s, "GET", f"{APP}/index/portal")
                rows = _rows(out.get("result"))
                sumber = "sdi/index/portal (instansi)"
            return {"ok": out["ok"], "sumber": sumber, "jumlah": len(rows),
                    "instansi": [{k: r.get(k) for k in ("id", "parent_id", "level", "level_label", "nama", "kode", "portal")} for r in rows]}
        if aksi == "pilih_instansi":
            if id is None:
                return {"ok": False, "error": "MISSING_VARS", "message": "id instansi/OPD wajib"}
            out, rows = await _instansi_portal(s)
            if not rows:
                out = await CLIENT.call(s, "GET", f"{APP}/index/portal")
                rows = _rows(out.get("result"))
            row = next((r for r in rows if str(r.get("id")) == str(id)), None)
            if row is None:
                return {"ok": False, "error": "INSTANSI_UNKNOWN", "message": f"id {id} tidak ada di daftar instansi", "tersedia": [{"id": r.get("id"), "nama": r.get("nama")} for r in rows][:60]}
            out = await CLIENT.call(s, "GET", f"gov2option/index/changePortal/{int(id)}",
                                    params={"portal": row.get("portal", ""), "nama": row.get("nama", ""), "parent_id": row.get("parent_id", 0)})
            return {"ok": out["ok"], "dipilih": row, "balasan": out.get("result"), "konteks": await _konteks(s)}
        if aksi == "reset_instansi":
            out = await CLIENT.call(s, "GET", "gov2option/index/resetPortal")
            return {"ok": out["ok"], "balasan": out.get("result"), "konteks": await _konteks(s)}
        if aksi == "set_tahun":
            if not tahun:
                return {"ok": False, "error": "MISSING_VARS", "message": "tahun wajib (mis. 2025)"}
            out = await CLIENT.call(s, "GET", f"{APP}/index/setYear/{int(tahun)}")
            return {"ok": out["ok"], "tahun": tahun, "balasan": out.get("result")}
        return {"ok": False, "error": "AKSI_UNKNOWN", "aksi_tersedia": ["lihat", "daftar_wilayah", "cari_wilayah", "pilih_wilayah", "reset_wilayah", "daftar_instansi", "pilih_instansi", "reset_instansi", "set_tahun"]}
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ panggilan mentah

@_reg("sdi_call", "Panggilan mentah ke controller phpVB mana pun di portal (escape hatch): app ('sdi' | 'gov2login' | 'gov2wilayah' | 'gov2option'), mvc, cmd, "
      "method GET/POST (default: dari katalog utk app sdi), id/scroll (segmen GET), body (kunci POST selain cmd), query, file {name, base64|url}. "
      "Tanpa validasi katalog — gunakan bila tool sdi_<mvc> tidak cukup.")
async def sdi_call(ctx: Context, mvc: str, cmd: str, app: str = "sdi", method: str | None = None, id: int | str | None = None,
                   scroll: int | str | None = None, body: dict[str, Any] | None = None, query: dict[str, Any] | None = None, file: dict[str, Any] | None = None) -> dict:
    try:
        s = await sess(ctx)
        data = (body or {}).get("data")
        fields = {k: v for k, v in (body or {}).items() if k != "data"}
        return await run_cmd(s, mvc, cmd, app=app, id=id, scroll=scroll, data=data, fields=fields, query=query, file=file, method=method, validate=False)
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ role (Pengaturan > Role)

async def _role_rows(s: UserSession, role: str, scroll: int) -> list:
    out = await CLIENT.call(s, "GET", f"gov2login/user/{role}/table/{scroll}/0")
    if not out["ok"]:
        raise BecikError("ROLE_LIST_FAILED", f"tidak bisa membaca daftar {role}: {out.get('result')}", out["http_status"], out.get("result"))
    return _rows(out.get("result"))


async def _cari_pengguna(s: UserSession, email: str | None, nama: str | None, id: Any, account_id: Any, roles: list[str] | None = None, maks_hal: int = 5) -> list[dict]:
    hits = []
    for role in roles or curated.ROLE_ORDER:
        for page in range(1, maks_hal + 1):
            try:
                rows = await _role_rows(s, role, page)
            except BecikError:
                # halaman role di atas role pemanggil ditolak portal (authenticate(role)) — lewati, bukan gagal total
                break
            for r in rows:
                if id is not None and str(r.get("id")) == str(id):
                    hits.append(r)
                elif account_id is not None and str(r.get("account_id")) == str(account_id):
                    hits.append(r)
                elif email and _norm(r.get("email", "")) == _norm(email):
                    hits.append(r)
                elif nama and _norm(nama) in _norm(r.get("fullname", "")):
                    hits.append(r)
            if len(rows) < 100:
                break
    return hits


@_reg("sdi_role",
      "Kelola role pengguna portal (halaman Pengaturan > Role /gov2login/user/{role}). aksi: 'daftar' (role=guest|member|admin|webmaster, scroll) | "
      "'cari' (email | nama | id | account_id, menyisir semua role) | 'ubah' (target: id/account_id/email + role_baru, status opsional active|pending|suspended). "
      "Matriks izin portal: webmaster ubah guest/member/admin ke role lain (bukan ke webmaster — hanya superuser); admin hanya guest↔member. "
      "Pengguna yang diubah harus login ulang agar role baru berlaku.")
async def sdi_role(ctx: Context, aksi: str, role: str | None = None, scroll: int = 1, email: str | None = None, nama: str | None = None,
                   id: int | None = None, account_id: int | None = None, role_baru: str | None = None, status: str | None = None) -> dict:
    try:
        s = await sess(ctx)
        aksi = (aksi or "").strip().lower()
        if aksi == "daftar":
            role = (role or "guest").lower()
            if role not in curated.ROLE_ORDER:
                return {"ok": False, "error": "ROLE_UNKNOWN", "role_tersedia": curated.ROLE_ORDER}
            rows = await _role_rows(s, role, scroll)
            cnt = await CLIENT.call(s, "GET", f"gov2login/user/{role}/count/0")
            return {"ok": True, "role": role, "scroll": scroll, "total": (cnt.get("result") or {}).get("totalRecord") if isinstance(cnt.get("result"), dict) else None,
                    "pengguna": [{k: r.get(k) for k in ("id", "account_id", "fullname", "email", "role", "status", "lastlogin_at")} for r in rows]}
        if aksi == "cari":
            if not any([email, nama, id, account_id]):
                return {"ok": False, "error": "MISSING_VARS", "message": "isi email, nama, id, atau account_id"}
            hits = await _cari_pengguna(s, email, nama, id, account_id)
            return {"ok": True, "jumlah": len(hits), "pengguna": [{k: r.get(k) for k in ("id", "account_id", "fullname", "email", "role", "status")} for r in hits]}
        if aksi == "ubah":
            if not role_baru or role_baru.lower() not in curated.ROLE_ORDER:
                return {"ok": False, "error": "MISSING_VARS", "message": "role_baru wajib: " + "|".join(curated.ROLE_ORDER)}
            role_baru = role_baru.lower()
            k = await _konteks(s)
            saya = (k.get("role") or s.claims().get("userRole") or "").lower()
            hits = await _cari_pengguna(s, email, None, id, account_id)
            if len(hits) != 1:
                return {"ok": False, "error": "TARGET_AMBIGUOUS" if hits else "TARGET_NOT_FOUND", "jumlah": len(hits),
                        "pengguna": [{kk: r.get(kk) for kk in ("id", "account_id", "fullname", "email", "role")} for r in hits]}
            t = hits[0]
            boleh = curated.ROLE_MATRIX.get(saya, {}).get(t.get("role", ""), [])
            if role_baru not in boleh:
                return {"ok": False, "error": "ROLE_FORBIDDEN", "message": f"role Anda ({saya}) tidak boleh mengubah {t.get('role')} → {role_baru} (aturan halaman Role portal)",
                        "boleh": boleh, "target": {kk: t.get(kk) for kk in ("id", "account_id", "fullname", "email", "role")}}
            body = {"cmd": "update", "id": t.get("id"), "account_id": t.get("account_id"), "fullname": t.get("fullname"),
                    "email": t.get("email"), "status": (status or t.get("status") or "active"), "role": role_baru}
            out = await CLIENT.call(s, "POST", f"gov2login/user/{t.get('role')}", json_body=body)
            return {"ok": out["ok"], "sebelum": t.get("role"), "sesudah": role_baru, "target": {kk: t.get(kk) for kk in ("id", "account_id", "fullname", "email")},
                    "balasan": out.get("result"), "catatan": "pengguna harus logout/login ulang di portal agar role baru dibaca"}
        return {"ok": False, "error": "AKSI_UNKNOWN", "aksi_tersedia": ["daftar", "cari", "ubah"]}
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ produsen data: entri nilai per desa/kelurahan

@_reg("sdi_produsen_entri",
      "Entri nilai data oleh Produsen Data untuk satu desa/kelurahan (meniru webgrid Pengumpulan > Per Wilayah). "
      "wilayah_id = id desa/kelurahan (cari via sdi_konteks daftar_wilayah/cari_wilayah); operator kecamatan (penugasan instansi kecamatan) memakai id kecamatannya "
      "sendiri untuk data Tingkat Produsen Nilai = kecamatan. nilai = [{id: daftar_data_id, nilai: angka} | {nama: 'nama daftar data', nilai}]. "
      "Hanya baris type 'angka' yang disimpan; baris 'formula' dihitung server; data yang sudah approved tidak ditimpa portal. "
      "cek_saja=true → hanya mencocokkan & menampilkan rencana tanpa menyimpan. OPD mengikuti konteks/penugasan sesi. "
      "Halaman portal hanya memberi izin tulis kepada member ber-OPD (Produsen Data); untuk admin/webmaster tool tetap jalan tetapi mengembalikan "
      "`peringatan_role` — pakai hanya untuk pengujian/keadaan khusus dan sebutkan peringatan itu ke pengguna.")
async def sdi_produsen_entri(ctx: Context, wilayah_id: int, nilai: list[dict[str, Any]], cek_saja: bool = False) -> dict:
    try:
        s = await sess(ctx)
        role_sesi = (s.claims().get("userRole") or s.member.get("role") or "").lower()
        peringatan = None
        if role_sesi != "member":
            peringatan = (f"role sesi '{role_sesi}': halaman Pengumpulan > Per Wilayah portal read-only untuk admin/webmaster (getPermissionCrud); "
                          "entri adalah tugas Produsen Data (member ber-OPD). Tool tetap mengirim save (aturan halaman dilompati) — pastikan pengguna sadar.")
        w = await _wilayah(s, wilayah_id)
        lvl = (w.get("level_label") or "").lower()
        if lvl not in ("kelurahan", "desa"):
            # #11183: operator kecamatan (penugasan ke instansi kecamatan) mengisi data tingkat kecamatan langsung di
            # kecamatannya — portal mengirim wilayah_kunci di konteks; level lain tetap hanya desa/kelurahan.
            kunci = None
            if lvl == "kecamatan":
                kunci = ((await _konteks(s)).get("wilayah_kunci") or {}).get("id")
            if not kunci or str(kunci) != str(w.get("id")):
                return {"ok": False, "error": "WILAYAH_BUKAN_KELURAHAN",
                        "message": f"wilayah {w.get('nama')} level {w.get('level_label')} — entri hanya di desa/kelurahan; nilai kecamatan hanya diisi "
                                   "operator kecamatan di kecamatan penugasannya (data Tingkat Produsen Nilai = kecamatan)", "wilayah": w}
        grid = await CLIENT.call(s, "GET", f"{APP}/produsendata/webgridData/{int(wilayah_id)}")
        rows = grid.get("result") if isinstance(grid.get("result"), list) else []
        if not rows:
            return {"ok": False, "error": "GRID_EMPTY", "message": "tidak ada daftar data untuk OPD/wilayah ini (cek konteks instansi & penugasan)", "balasan": grid.get("result"), "wilayah": w,
                    **({"peringatan_role": peringatan} if peringatan else {})}
        by_id = {str(r[0]): r for r in rows}
        by_nama = {_norm(str(r[1])): r for r in rows}
        cocok, tak_cocok, dilewati = [], [], []
        kirim: dict[str, list] = {}
        for item in nilai or []:
            row = None
            if item.get("id") is not None:
                row = by_id.get(str(item["id"]))
            if row is None and item.get("nama"):
                key = _norm(str(item["nama"]))
                row = by_nama.get(key)
                if row is None:
                    cand = [r for k, r in by_nama.items() if key in k]
                    row = cand[0] if len(cand) == 1 else None
            if row is None:
                tak_cocok.append(item)
                continue
            if str(row[4]).lower() != "angka":
                dilewati.append({"id": row[0], "nama": row[1], "type": row[4], "alasan": "bukan type angka (formula/pertumbuhan dihitung server)"})
                continue
            v = item.get("nilai")
            try:
                v_num = float(str(v).replace(",", "."))
            except (TypeError, ValueError):
                tak_cocok.append({**item, "alasan": "nilai bukan angka"})
                continue
            v_out = int(v_num) if v_num.is_integer() else round(v_num, 2)
            baru = list(row)
            baru[2] = v_out
            kirim[str(row[0])] = baru
            cocok.append({"id": row[0], "nama": row[1], "lama": row[2], "baru": v_out})
        formula_rows = [r for r in rows if str(r[4]).lower() == "formula"]
        payload_rows = list(kirim.values()) + formula_rows
        rencana = {"wilayah": {k: w.get(k) for k in ("id", "nama", "level_label", "parent_id")}, "cocok": cocok, "tak_cocok": tak_cocok, "dilewati": dilewati,
                   "formula_dihitung_ulang": [{"id": r[0], "nama": r[1]} for r in formula_rows], "baris_tersedia": len(rows)}
        if peringatan:
            rencana["peringatan_role"] = peringatan
        if cek_saja or not cocok:
            out = {"ok": bool(cocok), "cek_saja": True, **rencana, "daftar_data": [{"id": r[0], "nama": r[1], "nilai": r[2], "type": r[4]} for r in rows][:200]}
            if not cocok:
                out["error"] = "TIDAK_COCOK"
                out["message"] = "tidak ada baris daftar data yang cocok dengan id/nama yang diberikan — lihat tak_cocok dan daftar_data (nama harus persis atau substring unik)"
            return out
        out = await CLIENT.call(s, "POST", f"{APP}/produsendata", json_body={"cmd": "save", "data": {"id": int(wilayah_id), "data": payload_rows}})
        return {"ok": out["ok"], **rencana, "balasan": out.get("result"), "http_status": out["http_status"]}
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ kueri dataset (Penyebarluasan / Pemanfaatan)

_CATALOG_CACHE: dict[str, Any] = {"t": 0.0, "data": None}


async def _dcat_catalog(s: UserSession) -> list[dict]:
    if _CATALOG_CACHE["data"] is not None and time.time() - _CATALOG_CACHE["t"] < 600:
        return _CATALOG_CACHE["data"]
    out = await CLIENT.call(s, "GET", f"{APP}/dcat/catalog")
    r = out.get("result")
    ds = r.get("dataset") if isinstance(r, dict) else None
    if not isinstance(ds, list):
        raise BecikError("DCAT_UNAVAILABLE", "katalog DCAT tidak tersedia", out.get("http_status", 0), r if not isinstance(r, dict) else {k: r[k] for k in list(r)[:5]})
    items = []
    for d in ds:
        ident_ = str(d.get("identifier") or "")
        m = re.search(r"/(\d+)\s*$", ident_)
        items.append({
            "id": int(m.group(1)) if m else None, "title": d.get("title"), "keyword": d.get("keyword") or [],
            "publisher": (d.get("publisher") or {}).get("name") if isinstance(d.get("publisher"), dict) else d.get("publisher"),
            "theme": d.get("theme") or [], "satuan": d.get("sdi:satuan"), "modified": d.get("modified"), "temporal": d.get("temporal"),
            "kodeindikator": d.get("sdi:kodeindikator") or d.get("kodeindikator"),
        })
    _CATALOG_CACHE.update({"t": time.time(), "data": items})
    return items


def _match(text: str, words: list[str]) -> bool:
    t = _norm(text)
    return all(w in t for w in words)


@_reg("sdi_cari_data",
      "Cari daftar data/dataset berdasarkan kata kunci. sifat='terbuka' (default; katalog DCAT publik, tanpa login) | 'terbatas' | 'tertutup' "
      "(butuh login; filter pencarian portal + tabel per wilayah aktif) | 'daftar' (menu Perencanaan > Daftar Data; admin). "
      "Hasil: id daftar data, judul, OPD/publisher, satuan, tema, cakupan tahun. Lanjutkan dengan sdi_data_nilai(id) untuk deret nilai per wilayah/tahun.")
async def sdi_cari_data(ctx: Context, kata_kunci: str, sifat: str = "terbuka", batas: int = 50, wilayah_id: int | None = None) -> dict:
    try:
        s = await sess(ctx)
        words = [w for w in _norm(kata_kunci).split(" ") if w]
        sifat = (sifat or "terbuka").lower()
        if sifat == "terbuka":
            items = await _dcat_catalog(s)
            hits = [d for d in items if _match(" ".join([str(d.get("title") or ""), " ".join(map(str, d.get("keyword") or [])), str(d.get("publisher") or ""), " ".join(map(str, d.get("theme") or []))]), words)]
            return {"ok": True, "sifat": sifat, "sumber": "dcat/catalog", "jumlah": len(hits), "dataset": hits[:batas]}
        mvc = {"terbatas": "terbatas", "tertutup": "tertutup", "daftar": "daftardata"}.get(sifat)
        if not mvc:
            return {"ok": False, "error": "SIFAT_UNKNOWN", "sifat_tersedia": ["terbuka", "terbatas", "tertutup", "daftar"]}
        # panel filter M9 (#10870): filterApply menggantikan search; nilai filter hidup di sesi PHP sampai filterReset
        await CLIENT.call(s, "POST", f"{APP}/{mvc}", json_body={"cmd": "filterApply", "data": {"nilai": {"keyword": kata_kunci}}})
        hits: list[dict] = []
        wid = wilayah_id if wilayah_id is not None else 0
        for page in range(1, 11):
            out = await CLIENT.call(s, "GET", f"{APP}/{mvc}/table/{page}/{wid}")
            if not out["ok"]:
                await CLIENT.call(s, "POST", f"{APP}/{mvc}", json_body={"cmd": "filterReset"})
                return {"ok": False, "error": "TABLE_FAILED", "http_status": out["http_status"], "balasan": out.get("result")}
            rows = _rows(out.get("result"))
            for r in rows:
                if _match(" ".join(str(r.get(k) or "") for k in ("nama", "opd", "urusan", "jenis", "type")), words):
                    hits.append(r)
            if len(rows) < 300 or len(hits) >= batas:
                break
        await CLIENT.call(s, "POST", f"{APP}/{mvc}", json_body={"cmd": "filterReset"})
        return {"ok": True, "sifat": sifat, "sumber": f"{mvc}/filterApply+table", "jumlah": len(hits), "dataset": hits[:batas]}
    except Exception as e:  # noqa: BLE001
        return err(e)


@_reg("sdi_data_nilai",
      "Deret nilai satu daftar data per wilayah & tahun. Sumber utama DCAT publik (dcat/data/{id}: level, kode_wilayah, wilayah, tahun, nilai); "
      "bila dataset bukan terbuka → dataset/detail/{id} (login; per kecamatan per tahun). Filter: tahun_dari/tahun_sampai, level (kabupaten|kecamatan|kelurahan), "
      "wilayah (substring nama). Contoh 'stunting 3 tahun terakhir': sdi_cari_data('stunting') → sdi_data_nilai(id, tahun_dari=2023).")
async def sdi_data_nilai(ctx: Context, daftar_data_id: int, tahun_dari: int | None = None, tahun_sampai: int | None = None,
                         level: str | None = None, wilayah: str | None = None, batas: int = 500) -> dict:
    try:
        s = await sess(ctx)
        meta = await CLIENT.call(s, "GET", f"{APP}/dcat/dataset/{int(daftar_data_id)}")
        out = await CLIENT.call(s, "GET", f"{APP}/dcat/data/{int(daftar_data_id)}")
        baris: list[dict] = []
        sumber = "dcat/data"
        r = out.get("result")
        if out["ok"] and isinstance(r, dict) and isinstance(r.get("baris"), list):
            kolom = r.get("kolom") or ["level", "kode_wilayah", "wilayah", "tahun", "nilai"]
            for b in r["baris"]:
                baris.append(dict(zip(kolom, b)) if isinstance(b, list) else b)
            info = r.get("dataset")
        else:
            sumber = "dataset/detail"
            det = await CLIENT.call(s, "GET", f"{APP}/dataset/detail/{int(daftar_data_id)}")
            d = det.get("result")
            if not det["ok"] or not isinstance(d, dict):
                return {"ok": False, "error": "DATA_UNAVAILABLE", "message": "bukan dataset terbuka dan detail per kecamatan gagal (perlu login role member+)", "dcat": out.get("result"), "detail": d}
            col = d.get("column") or []
            for row in d.get("data") or []:
                for i, th in enumerate(col):
                    baris.append({"level": "kecamatan", "kode_wilayah": None, "wilayah": row[0], "tahun": th, "nilai": row[i + 1] if i + 1 < len(row) else None})
            info = {"identifier": daftar_data_id}
        def _th(x):
            try:
                return int(str(x)[:4])
            except ValueError:
                return None
        f = baris
        if tahun_dari is not None:
            f = [b for b in f if (_th(b.get("tahun")) or 0) >= tahun_dari]
        if tahun_sampai is not None:
            f = [b for b in f if (_th(b.get("tahun")) or 9999) <= tahun_sampai]
        if level:
            f = [b for b in f if _norm(str(b.get("level") or "")) == _norm(level)]
        if wilayah:
            f = [b for b in f if _norm(wilayah) in _norm(str(b.get("wilayah") or ""))]
        tahun_ada = sorted({_th(b.get("tahun")) for b in baris if _th(b.get("tahun"))})
        return {"ok": True, "sumber": sumber, "dataset": (meta.get("result") if meta["ok"] and isinstance(meta.get("result"), dict) else info),
                "tahun_tersedia": tahun_ada, "jumlah": len(f), "baris": f[:batas], "terpotong": len(f) > batas}
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ pemeriksaan: walidata & pembina data

async def _find_row(s: UserSession, mvc: str, wid: Any, daftar_data_id: int, maks_hal: int = 10) -> dict | None:
    for page in range(1, maks_hal + 1):
        out = await CLIENT.call(s, "GET", f"{APP}/{mvc}/table/{page}/{wid}")
        if not out["ok"]:
            raise BecikError("TABLE_FAILED", f"{mvc}/table gagal: {out.get('result')}", out["http_status"], out.get("result"))
        rows = _rows(out.get("result"))
        for r in rows:
            if str(r.get("id")) == str(daftar_data_id):
                return r
        if len(rows) < 300:
            break
    return None


@_reg("sdi_walidata_telaah",
      "Pemeriksaan berjenjang oleh Walidata (jenis='sektoral' → Pemeriksaan > Sektoral/walidata; jenis='spasial' → Pembina Spasial/pembinaspasial). Role admin: "
      "Walidata Pendukung = admin OPD menelaah dulu; Walidata Daerah/Admin Global (diskominfo) memilih OPD lewat sdi_konteks pilih_instansi lalu menelaah yang sudah di-approve Pendukung. "
      "Mencari baris daftar data di tabel walidata untuk wilayah_id (default: wilayah konteks/kabupaten), lalu POST approvalKabupaten|Kecamatan|Kelurahan "
      "sesuai level wilayah dengan review 'approved'|'rejected' + catatan (wajib). cek_saja=true → tampilkan baris, status, detail telaah, tanpa menyimpan.")
async def sdi_walidata_telaah(ctx: Context, daftar_data_id: int, review: str = "approved", catatan: str = "", wilayah_id: int | None = None, cek_saja: bool = False, jenis: str = "sektoral") -> dict:
    try:
        s = await sess(ctx)
        mvc = {"sektoral": "walidata", "spasial": "pembinaspasial"}.get((jenis or "sektoral").lower())
        if not mvc:
            return {"ok": False, "error": "JENIS_INVALID", "message": "jenis = sektoral | spasial"}
        review = (review or "").lower()
        if review not in ("approved", "rejected"):
            return {"ok": False, "error": "REVIEW_INVALID", "message": "review = approved | rejected"}
        if wilayah_id is None:
            k = await _konteks(s)
            wilayah_id = int(((k.get("wilayah") or {}).get("id")) or 0)
        item = await _find_row(s, mvc, wilayah_id, daftar_data_id)
        if item is None:
            return {"ok": False, "error": "ITEM_NOT_FOUND", "message": f"daftar data {daftar_data_id} tidak ada di tabel {mvc} wilayah {wilayah_id} (cek OPD konteks/penugasan)"}
        lvl = (item.get("wilayah_level") or "kabupaten").lower()
        cmd = {"kabupaten": "approvalKabupaten", "kecamatan": "approvalKecamatan"}.get(lvl, "approvalKelurahan")
        ringkas = {k: item.get(k) for k in ("id", "nama", "opd", "opd_id", "status", "nilai", "wilayah_id", "wilayah_nama", "wilayah_level", "penelaah", "penelaah_nama", "detail_telaah")}
        if cek_saja:
            return {"ok": True, "cek_saja": True, "cmd": cmd, "item": ringkas}
        if not (catatan or "").strip():
            return {"ok": False, "error": "CATATAN_WAJIB", "message": "catatan/alasan telaah wajib diisi", "item": ringkas}
        out = await CLIENT.call(s, "POST", f"{APP}/{mvc}", json_body={"cmd": cmd, "data": {"item": item, "review": review, "notes": catatan}})
        return {"ok": out["ok"], "mvc": mvc, "cmd": cmd, "review": review, "item": ringkas, "balasan": out.get("result"), "http_status": out["http_status"]}
    except Exception as e:  # noqa: BLE001
        return err(e)


@_reg("sdi_pembina_telaah",
      "Telaah metadata oleh Pembina Data (Pemeriksaan > Metadata; admin ber-tagging OPD bps/bappeda). Mencari baris daftar data di tabel pembinadata "
      "lalu POST approval {item:{id,nama,opd_id}, type:'approved'|'rejected', note} — note (saran/advice) wajib. cek_saja=true → lihat baris & status saja.")
async def sdi_pembina_telaah(ctx: Context, daftar_data_id: int, tipe: str = "approved", catatan: str = "", cek_saja: bool = False) -> dict:
    try:
        s = await sess(ctx)
        tipe = (tipe or "").lower()
        if tipe not in ("approved", "rejected"):
            return {"ok": False, "error": "TIPE_INVALID", "message": "tipe = approved | rejected"}
        item = await _find_row(s, "pembinadata", 0, daftar_data_id)
        if item is None:
            return {"ok": False, "error": "ITEM_NOT_FOUND", "message": f"daftar data {daftar_data_id} tidak ada di tabel pembinadata (cek role/tagging OPD bps/bappeda)"}
        ringkas = {k: item.get(k) for k in ("id", "nama", "opd", "opd_id", "jenis", "satuan", "status")}
        if cek_saja:
            return {"ok": True, "cek_saja": True, "item": ringkas}
        if not (catatan or "").strip():
            return {"ok": False, "error": "CATATAN_WAJIB", "message": "catatan/saran telaah wajib diisi", "item": ringkas}
        out = await CLIENT.call(s, "POST", f"{APP}/pembinadata", json_body={"cmd": "approval", "data": {"item": {"id": item.get("id"), "nama": item.get("nama"), "opd_id": item.get("opd_id")}, "type": tipe, "note": catatan}})
        return {"ok": out["ok"], "tipe": tipe, "item": ringkas, "balasan": out.get("result"), "http_status": out["http_status"]}
    except Exception as e:  # noqa: BLE001
        return err(e)

# ------------------------------------------------------------------ penugasan (tagging OPD / wilayah / data)

async def _cari_opd(s: UserSession, target: str | None, target_id: int | None) -> tuple[dict | None, list]:
    """Pohon OPD halaman Penugasan OPD: eselon1 (Bupati) → OPD (eselon2)."""
    akar = _rows((await CLIENT.call(s, "GET", f"{APP}/opdmember/table/1/0")).get("result"))
    semua = []
    for e1 in akar:
        semua += _rows((await CLIENT.call(s, "GET", f"{APP}/opdmember/table/1/{e1.get('id')}")).get("result"))
    if not semua:
        semua = akar
    if target_id is not None:
        return next((r for r in semua if str(r.get("id")) == str(target_id)), None), semua
    key = _norm(target or "")
    cocok = [r for r in semua if key and key in _norm(str(r.get("nama", "")))] if key else []
    tepat = [r for r in cocok if _norm(str(r.get("nama", ""))) == key]
    if len(tepat) == 1:
        return tepat[0], semua
    return (cocok[0] if len(cocok) == 1 else None), (cocok if len(cocok) > 1 else semua)


async def _cari_daftar_data(s: UserSession, target: str | None, target_id: int | None, maks_hal: int = 6) -> tuple[dict | None, list]:
    key = _norm(target or "")
    cocok = []
    for page in range(1, maks_hal + 1):
        rows = _rows((await CLIENT.call(s, "GET", f"{APP}/datamember/table/{page}/0")).get("result"))
        for r in rows:
            nama = re.sub(r"^\(\d+\)\s*", "", str(r.get("nama", "")))
            if target_id is not None and str(r.get("id")) == str(target_id):
                return r, []
            if key and key in _norm(nama):
                cocok.append(dict(r, nama_bersih=nama))
        if len(rows) < 300:
            break
    tepat = [r for r in cocok if _norm(r["nama_bersih"]) == key]
    if len(tepat) == 1:
        return tepat[0], []
    return (cocok[0] if len(cocok) == 1 else None), cocok


@_reg("sdi_penugasan",
      "Penugasan (tagging) pengguna ke OPD, wilayah (kecamatan/kelurahan), atau daftar data — menu Penugasan portal (narasi wiki PENUGASAN OPD/WILAYAH/DATA; admin atau webmaster). "
      "jenis='opd'|'wilayah'|'data'; aksi='daftar' (siapa yang ditugaskan pada target), 'tag', 'lepas'; target = nama (substring unik) atau target_id; "
      "pengguna = email atau nama akun (dicari di halaman Roles). Tanpa target: daftar OPD / cari wilayah / daftar data tersedia. "
      "Aturan portal: member OPD hanya boleh tag guest, admin OPD tag guest/member, webmaster bebas; satu pengguna hanya boleh satu OPD (portal menolak 'sudah ada ditugaskan di OPD …'); pengguna yang ditugaskan perlu login ulang.")
async def sdi_penugasan(ctx: Context, jenis: str, aksi: str = "daftar", target: str | None = None, target_id: int | None = None,
                        pengguna: str | None = None) -> dict:
    try:
        s = await sess(ctx)
        jenis = (jenis or "").lower(); aksi = (aksi or "daftar").lower()
        mvc = {"opd": "opdmember", "wilayah": "wilayahmember", "data": "datamember"}.get(jenis)
        if not mvc:
            return {"ok": False, "error": "JENIS_INVALID", "message": "jenis = opd | wilayah | data"}
        if aksi not in ("daftar", "tag", "lepas"):
            return {"ok": False, "error": "AKSI_UNKNOWN", "aksi_tersedia": ["daftar", "tag", "lepas"]}
        # --- target
        if jenis == "opd":
            row, kandidat = await _cari_opd(s, target, target_id)
            label = "OPD"
        elif jenis == "wilayah":
            if target_id is not None:
                row, kandidat = await _wilayah(s, target_id), []
            else:
                cw = await _cari_wilayah(s, target or "")
                kandidat = [w for w in (cw.get("wilayah") or []) if (w.get("level_label") or "").lower() in ("kecamatan", "kelurahan", "desa")]
                tepat = [w for w in kandidat if _norm(str(w.get("nama", ""))) == _norm(target or "")]
                row = tepat[0] if len(tepat) == 1 else (kandidat[0] if len(kandidat) == 1 else None)
            label = "wilayah"
        else:
            row, kandidat = await _cari_daftar_data(s, target, target_id)
            label = "daftar data"
        if row is None:
            if not target and target_id is None:
                return {"ok": True, "info": f"sebutkan target {label}", "tersedia": [{"id": r.get("id"), "nama": r.get("nama_bersih") or r.get("nama"), "level_label": r.get("level_label")} for r in kandidat][:80]}
            return {"ok": False, "error": "TARGET_NOT_FOUND" if len(kandidat) <= 1 else "TARGET_AMBIGUOUS",
                    "message": f"{label} '{target or target_id}' tidak ditemukan / tidak unik", "kandidat": [{"id": r.get("id"), "nama": r.get("nama_bersih") or r.get("nama"), "level_label": r.get("level_label")} for r in kandidat][:40]}
        tid = row.get("id")
        target_ringkas = {"id": tid, "nama": row.get("nama_bersih") or row.get("nama"), "level_label": row.get("level_label"), "portal": row.get("portal")}
        # --- yang sudah ditugaskan. Semantik getTags/{id} framework (crudHandler::doBrowseTags) = tag semua ANAK dari induk id
        #     (WHERE {source}_parent = id) — UI memanggilnya dengan id induk tabel lalu mencocokkan per baris via source_id;
        #     datamember menimpa doBrowseTags tanpa filter (semua baris). Jadi: panggil dengan parent_id lalu saring source_id == target.
        induk = row.get("parent_id") if jenis != "data" else 0
        tags_out = await CLIENT.call(s, "GET", f"{APP}/{mvc}/getTags/{int(induk or 0)}")
        tags = [t for t in _rows(tags_out.get("result")) if str(t.get("source_id")) == str(tid)]
        ditugaskan = [{"tagging_id": t.get("id"), "member_id": t.get("target_id"), "nama": t.get("target_fullname"), "account_id": t.get("account_id")} for t in tags]
        if aksi == "daftar":
            return {"ok": True, "jenis": jenis, "target": target_ringkas, "jumlah": len(ditugaskan), "ditugaskan": ditugaskan}
        # --- pengguna
        if not pengguna:
            return {"ok": False, "error": "MISSING_VARS", "message": "pengguna = email atau nama akun", "target": target_ringkas, "ditugaskan": ditugaskan}
        email = pengguna if "@" in pengguna else None
        hits = await _cari_pengguna(s, email, None if email else pengguna, None, None)
        if len(hits) != 1:
            return {"ok": False, "error": "PENGGUNA_AMBIGUOUS" if hits else "PENGGUNA_NOT_FOUND", "jumlah": len(hits),
                    "pengguna": [{k: r.get(k) for k in ("id", "account_id", "fullname", "email", "role")} for r in hits][:20], "target": target_ringkas}
        u = hits[0]
        u_ringkas = {k: u.get(k) for k in ("id", "account_id", "fullname", "email", "role")}
        if aksi == "tag":
            sudah = [d for d in ditugaskan if str(d.get("member_id")) == str(u.get("id"))]
            if sudah:
                return {"ok": True, "sudah_ditugaskan": True, "jenis": jenis, "target": target_ringkas, "pengguna": u_ringkas, "tagging": sudah[0]}
            out = await CLIENT.call(s, "POST", f"{APP}/{mvc}", json_body={"cmd": "setTag", "source_id": int(tid), "target_id": int(u["id"])})
            return {"ok": out["ok"], "jenis": jenis, "aksi": "tag", "target": target_ringkas, "pengguna": u_ringkas, "balasan": out.get("result"), "http_status": out["http_status"],
                    "catatan": "pengguna perlu refresh/login ulang agar penugasan aktif"}
        baris = [d for d in ditugaskan if str(d.get("member_id")) == str(u.get("id"))]
        if not baris:
            return {"ok": False, "error": "TIDAK_DITUGASKAN", "message": f"{u.get('fullname')} tidak ditugaskan pada {label} {target_ringkas['nama']}", "ditugaskan": ditugaskan}
        out = await CLIENT.call(s, "POST", f"{APP}/{mvc}", json_body={"cmd": "unSetTag", "id": int(baris[0]["tagging_id"])})
        return {"ok": out["ok"], "jenis": jenis, "aksi": "lepas", "target": target_ringkas, "pengguna": u_ringkas, "balasan": out.get("result"), "http_status": out["http_status"]}
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ hitung rekap → snapshot

@_reg("sdi_rekap_snapshot",
      "Hitung Rekap lalu Snapshot setelah entri data (narasi wiki HITUNG REKAP - SNAPSHOT): nilai di Daftar Data/Dataset baru terbarui setelah ini. "
      "kecamatan_id (opsional) → Hitung Rekap kecamatan itu dulu; lalu Hitung Rekap kabupaten (produsendata); lalu Snapshot level `level` (kabupaten|kecamatan|kelurahan) "
      "pada dataset terbatas & tertutup (OPD sesi; tanpa OPD = semua data, bisa lama). hanya_rekap=true → tanpa snapshot. Konfirmasi dulu: proses ini menulis rekap & snapshot.")
async def sdi_rekap_snapshot(ctx: Context, kecamatan_id: int | None = None, level: str = "kabupaten", hanya_rekap: bool = False, sifat: list[str] | None = None) -> dict:
    try:
        s = await sess(ctx)
        level = (level or "kabupaten").lower()
        if level not in ("kabupaten", "kecamatan", "kelurahan"):
            return {"ok": False, "error": "LEVEL_INVALID", "message": "level = kabupaten | kecamatan | kelurahan"}
        langkah = []
        def ringkas(nama, out):
            r = out.get("result")
            langkah.append({"langkah": nama, "ok": out.get("ok"), "http_status": out.get("http_status"),
                            "balasan": (r if not isinstance(r, (list, dict)) or len(json.dumps(r)) < 600 else {"ringkas": str(r)[:400]})})
        if kecamatan_id is not None:
            ringkas(f"hitungRekapKecamatan/{kecamatan_id}", await CLIENT.call(s, "GET", f"{APP}/produsendata/hitungRekapKecamatan/{int(kecamatan_id)}"))
        ringkas("hitungRekapKabupaten", await CLIENT.call(s, "GET", f"{APP}/produsendata/hitungRekapKabupaten"))
        if not hanya_rekap:
            for mvc in (sifat or ["terbatas", "tertutup"]):
                if mvc not in ("terbatas", "tertutup"):
                    langkah.append({"langkah": f"snapshot {mvc}", "ok": False, "balasan": "sifat hanya terbatas|tertutup (terbuka memakai snapshotData per item)"}); continue
                ringkas(f"{mvc}/snapshot{level.capitalize()}", await CLIENT.call(s, "GET", f"{APP}/{mvc}/snapshot{level.capitalize()}"))
        return {"ok": all(l.get("ok") for l in langkah), "langkah": langkah,
                "catatan": "Snapshot terbuka per dataset: sdi_terbuka cmd=snapshotData data={item: <baris table terbuka>}"}
    except Exception as e:  # noqa: BLE001
        return err(e)


# ------------------------------------------------------------------ berkas

@_reg("sdi_unggah_berkas",
      "Unggah berkas pendukung/spasial (KML, PDF, XLSX) untuk satu daftar data di wilayah tertentu (produsendata/uploadHandler). "
      "file = {name: 'peta.kml', base64: '...'} atau {name, url: 'https://...'} (mis. tautan publik kambing). Portal menamai ulang {kec}_{kel}_{nama}. "
      "Daftar berkas: sdi_produsendata cmd=getFiles data={id, wilayah_id}.")
async def sdi_unggah_berkas(ctx: Context, daftar_data_id: int, wilayah_id: int, file: dict[str, Any]) -> dict:
    try:
        s = await sess(ctx)
        out = await run_cmd(s, "produsendata", "uploadHandler", fields={"id": int(daftar_data_id), "wilayah_id": int(wilayah_id)}, file=file)
        if out.get("ok"):
            daftar = await CLIENT.call(s, "POST", f"{APP}/produsendata", json_body={"cmd": "getFiles", "data": {"id": int(daftar_data_id), "wilayah_id": int(wilayah_id)}})
            out["berkas_sekarang"] = daftar.get("result")
        return out
    except Exception as e:  # noqa: BLE001
        return err(e)


@_reg("sdi_excel_baca",
      "Baca berkas Excel (.xlsx) menjadi baris JSON untuk dipetakan ke entri data: file = {name, base64} | {url}; sheet (nama/indeks, default aktif); "
      "header=true → baris pertama jadi nama kolom. Hasil: {kolom, baris:[{...}]} maks maks_baris.")
async def sdi_excel_baca(ctx: Context, file: dict[str, Any], sheet: str | int | None = None, header: bool = True, maks_baris: int = 2000) -> dict:
    try:
        ident(ctx)  # gerbang identitas tetap berlaku
        import openpyxl

        name, content = await fetch_file(file)
        wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb[sheet] if isinstance(sheet, str) and sheet in wb.sheetnames else (wb.worksheets[int(sheet)] if isinstance(sheet, int) else wb.active)
        rows = []
        kolom: list[str] = []
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            vals = ["" if v is None else v for v in row]
            if i == 0 and header:
                kolom = [str(v).strip() or f"kolom{j+1}" for j, v in enumerate(vals)]
                continue
            if not any(v != "" for v in vals):
                continue
            rows.append(dict(zip(kolom, vals)) if kolom else vals)
            if len(rows) >= maks_baris:
                break
        return {"ok": True, "berkas": name, "sheet": ws.title, "sheets": wb.sheetnames, "kolom": kolom, "jumlah": len(rows), "baris": rows}
    except Exception as e:  # noqa: BLE001
        return err(e)


