"""Katalog MVC = catalog.json (hasil generator) + anotasi curated.py → deskripsi & validasi tool."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any

from . import curated

_HERE = os.path.dirname(__file__)


@lru_cache(maxsize=1)
def raw() -> dict:
    with open(os.path.join(_HERE, "catalog.json"), encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=1)
def mvcs() -> dict[str, dict]:
    """Gabungan per MVC: {auth, auth_scope, menu, ringkas, cmds:{name:{method,...,ringkas,wajib,opsional}}, fields}."""
    out: dict[str, dict] = {}
    for mvc, entry in raw()["mvc"].items():
        cur = curated.MVC.get(mvc, {})
        cmds: dict[str, dict] = {}
        for name, spec in entry["cmds"].items():
            d = dict(spec)
            ann = dict(curated.CMD_UMUM.get(name, {}))
            ann.update(cur.get("cmd", {}).get(name, {}))
            d["ringkas"] = ann.get("ringkas", "")
            if ann.get("method"):  # kurasi boleh menimpa tebakan generator (mis. kueri.jalankan: POST body tingkat atas)
                d["method"] = ann["method"]
            wajib = list(ann.get("wajib", []))
            opsional = list(ann.get("opsional", []))
            # nama dasar penanda berketerangan ("id (slug tema: …)" → "id") supaya turunan otomatis tidak menggandakannya
            dasar = {_nama(x) for x in wajib + opsional}
            # turunan otomatis dari kode PHP
            if d["method"] == "GET":
                for v in d.get("vars", []):
                    if v not in dasar:
                        opsional.append(v)
                for g in d.get("get", []):
                    k = f"query.{g}"
                    if k not in dasar:
                        opsional.append(k)
            else:
                for pkey in d.get("post", []):
                    if pkey == "data":
                        for dk in d.get("post_data", []) + d.get("data", []):
                            k = f"data.{dk}"
                            if k not in wajib and k not in opsional and not any(w.startswith("data") for w in wajib):
                                opsional.append(k)
                        if "data" not in wajib and not any(w.startswith("data.") for w in wajib) and "data" not in opsional:
                            opsional.append("data")
                    else:
                        k = f"fields.{pkey}"
                        if k not in wajib and k not in opsional:
                            opsional.append(k)
                if d.get("upload") and "file" not in wajib:
                    wajib.append("file")
            d["wajib"], d["opsional"] = wajib, opsional
            cmds[name] = d
        # cmd trait HistoryMetadataEndpoints (daftardata/metadata) tidak terbaca generator → tambah dari kurasi
        for name, ann in cur.get("cmd", {}).items():
            if name not in cmds and name in ("getHistory", "pulihkanHistory"):
                cmds[name] = {"method": "GET" if name == "getHistory" else "POST", "vars": ["id"], "post": [], "post_data": [], "get": [], "data": [], "item": [], "upload": False, "download": False, "redirect": False, "ringkas": ann.get("ringkas", ""), "wajib": ann.get("wajib", []), "opsional": ann.get("opsional", [])}
        menu = curated.MENU.get(mvc, ("", ""))
        out[mvc] = {
            "auth": entry["auth"], "auth_scope": entry["auth_scope"],
            "menu": menu[0], "judul": menu[1] or mvc,
            "ringkas": cur.get("ringkas", ""),
            "cmds": cmds,
            "fields": entry.get("fields", []),
        }
    return out


def get(mvc: str) -> dict:
    m = mvcs().get(mvc)
    if not m:
        raise KeyError(mvc)
    return m


def tool_description(mvc: str) -> str:
    m = get(mvc)
    ket = curated.LEVEL_KETERANGAN.get(m["auth"], m["auth"])
    scope = {"ctor": "diperiksa di setiap cmd", "index": "diperiksa saat membuka halaman; cmd JSON mengikuti data sesi (opd_id/role)", "none": "tanpa authenticate()"}[m["auth_scope"]]
    lines = [f"[{m['menu']} > {m['judul']}] {m['ringkas']}".strip(),
             f"Akses: {m['auth']} ({ket}; {scope}). Panggil dengan cmd + argumen; balasan = JSON controller apa adanya.",
             "Cmd yang tersedia:"]
    for name, c in m["cmds"].items():
        tag = c["method"] + ("+file" if c.get("upload") else "") + ("→berkas" if c.get("download") else "")
        need = f" wajib: {', '.join(c['wajib'])}." if c["wajib"] else ""
        opt = f" opsional: {', '.join(c['opsional'])}." if c["opsional"] else ""
        lines.append(f"- {name} ({tag}){(': ' + c['ringkas']) if c['ringkas'] else ''}{need}{opt}")
    if m["fields"]:
        fl = ", ".join(f"{f['name']}{'*' if str(f.get('required', '')).lower() == 'true' else ''}" for f in m["fields"])
        lines.append(f"Field form (cmd fields; * = wajib): {fl}")
    return "\n".join(lines)


def _nama(path: str) -> str:
    # penanda kurasi boleh berketerangan: "id (grup: a|b)", "scroll (grup)", "query.kunci (…)" → "id"/"scroll"/"query.kunci"
    return path.strip().split(" ", 1)[0].split("(", 1)[0]


def _has(path: str, args: dict) -> bool:
    path = _nama(path)
    head, _, rest = path.partition(".")
    v = args.get(head)
    if not rest:
        return v not in (None, "", [], {})
    if isinstance(v, dict):
        return _has(rest, v)
    return False


def validate(mvc: str, cmd: str, args: dict) -> tuple[dict, list[str]]:
    """Kembalikan (spec cmd, daftar var wajib yang belum diisi). KeyError bila cmd tak ada."""
    m = get(mvc)
    spec = m["cmds"].get(cmd)
    if spec is None:
        raise KeyError(cmd)
    missing = [w for w in spec["wajib"] if not _has(w, args)]
    return spec, missing


def summary() -> list[dict]:
    return [{"mvc": k, "menu": v["menu"], "judul": v["judul"], "auth": v["auth"], "cmd": list(v["cmds"])} for k, v in mvcs().items()]
