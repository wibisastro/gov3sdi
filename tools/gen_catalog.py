#!/usr/bin/env python3
"""Bangun gov3sdi/catalog.json dari controller app SDI (phpVB v5.1.x).

Sumber kebenaran = kode controller `apps/sdi/*.php` (repo sdi-staging). Setiap method
publik controller = satu `cmd`. Aturan pemetaan (hasil telaah core/init/route.php +
core/init/index.php framework):

* GET  /sdi/{mvc}/{cmd}[/{id}]  dan  /sdi/{mvc}/{cmd}/{scroll}/[{id}]  -> $cmd($vars)
  ($vars = variabel rute: id, scroll). JSON hanya bila header Accept diawali
  application/json.
* POST /sdi/{mvc}  body JSON {"cmd": ..., ...}  -> $cmd($_POST)  (payload = seluruh body).

Metode ditebak dari kode: method yang membaca $_POST[...] / $vars['data'] / $_FILES
= POST; selain itu GET. `index` = halaman HTML (bukan tool). Helper privat (parameter
bukan $vars) dilewati.

Pakai:  python3 tools/gen_catalog.py /path/ke/sdi-staging  > gov3sdi/catalog.json
"""
import glob
import json
import os
import re
import sys

SKIP_NAMES = {
    "__construct", "index", "validate", "formatResponse", "emitJson", "bersihkanBuffer",
    "namaBerkas", "generateCircleCoordinates", "generateColorOpacityGradation", "searchFile",
    "saveApproval", "resaveStatus", "download_process", "getFilesTematik", "calculator",
    "qrCode", "accessPage", "phpinfo", "version", "getHeaders", "getPageroles",
    "changePortal", "option_reset",  # legacy: header Location + exit, tak dipakai UI
}
SKIP_MVC = {"payment", "chatgpt", "copy", "fix_db_data", "agen"}  # tak relevan / berbahaya utk agen (agen = pertukaran sesi, butuh rahasia)

RE_FUNC = re.compile(r"\n\s*(?:(public|private|protected|static)\s+)*function\s+([A-Za-z_0-9]+)\s*\(([^)]*)\)")


def parse_controller(path: str) -> dict:
    src = open(path, encoding="utf-8", errors="replace").read()
    marks = list(RE_FUNC.finditer(src))
    ctor_auth: list[str] = []
    index_auth: list[str] = []
    cmds: dict[str, dict] = {}
    for i, m in enumerate(marks):
        vis, name, params = m.group(1) or "public", m.group(2), m.group(3).strip()
        body = src[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(src)]
        auth = re.findall(r"authenticate\('([a-z]+)'\)", body)
        if name == "__construct":
            ctor_auth = auth
            continue
        if name == "index":
            index_auth = auth
            continue
        if vis in ("private", "protected") or name in SKIP_NAMES:
            continue
        if params not in ("", "$vars", "$vars = []", "$vars=[]", "array $vars"):
            continue
        vars_ = sorted(set(re.findall(r"\$vars\['([A-Za-z_0-9]+)'\]", body)))
        post = sorted(set(re.findall(r"\$_POST\['([A-Za-z_0-9]+)'\]", body)))
        post_data = sorted(set(re.findall(r"\$_POST\['data'\]\['([A-Za-z_0-9]+)'\]", body)))
        get_ = sorted(set(re.findall(r"\$_GET\['([A-Za-z_0-9]+)'\]", body)))
        data_keys = sorted(set(re.findall(r"\$(?:data|params|vars)\['([A-Za-z_0-9]+)'\]", body)) - set(vars_))
        item_keys = sorted(set(re.findall(r"\$item\['([A-Za-z_0-9]+)'\]", body)))
        files = "$_FILES" in body
        download = bool(re.search(r"Content-[Dd]isposition|writeToStdOut|readfile\(", body))
        redirect = bool(re.search(r"header\(\s*['\"][Ll]ocation", body))
        is_post = bool(post) or files or "data" in vars_ or name in {"setTag", "unSetTag", "unsetTag", "del", "add", "update", "save"}
        cmds[name] = {
            "method": "POST" if is_post else "GET",
            "vars": [v for v in vars_ if v in ("id", "scroll")],
            "post": post,
            "post_data": post_data,
            "get": get_,
            "data": data_keys,
            "item": item_keys,
            "upload": files,
            "download": download,
            "redirect": redirect,
        }
    # Trait framework Gov2lib\Traits\FilterPanel (panel filter M9, #10870): cmd-nya tidak ada di controller.
    if re.search(r"use\s+\\Gov2lib\\Traits\\FilterPanel", src):
        kosong = {"vars": [], "post": [], "post_data": [], "get": [], "data": [], "item": [], "upload": False, "download": False, "redirect": False}
        cmds.setdefault("filterFields", {"method": "GET", **kosong, "get": ["instance"]})
        cmds.setdefault("filterApply", {"method": "POST", **kosong, "post": ["data"], "post_data": ["nilai", "teks", "instance"]})
        cmds.setdefault("filterReset", {"method": "POST", **kosong})
        cmds.setdefault("filterResetAll", {"method": "POST", **kosong})
        cmds.setdefault("filterPanelChips", {"method": "GET", **kosong})
    return {"ctor_auth": ctor_auth, "index_auth": index_auth, "cmds": cmds}


def load_fields(app_dir: str, mvc: str) -> list | None:
    path = os.path.join(app_dir, "json", f"{mvc}.json")
    if not os.path.exists(path):
        return None
    try:
        raw = json.load(open(path, encoding="utf-8"))
    except Exception:
        return None
    out = []
    for f in raw if isinstance(raw, list) else []:
        if not isinstance(f, dict) or f.get("name") in (None, "cmd"):
            continue
        out.append({k: f.get(k) for k in ("name", "label", "type", "required", "options", "placeholder", "source", "url") if f.get(k) not in (None, "")})
    return out


def main() -> None:
    app_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Documents/projects/sdi/aplikasi/sdi-staging")
    routes = open(os.path.join(app_dir, "xml", "route.xml"), encoding="utf-8").read()
    routed = set(re.findall(r"sdi\\model\\([a-z_0-9]+)", routes))
    catalog = {"_generated_from": os.path.abspath(app_dir), "app": "sdi", "mvc": {}}
    for f in sorted(glob.glob(os.path.join(app_dir, "*.php"))):
        mvc = os.path.basename(f)[:-4]
        if mvc in SKIP_MVC or mvc not in routed:
            continue
        info = parse_controller(f)
        auth = (info["ctor_auth"] or info["index_auth"] or ["public"])[0]
        entry = {
            "auth": auth,                       # level authenticate() yang dijalankan controller
            "auth_scope": "ctor" if info["ctor_auth"] else ("index" if info["index_auth"] else "none"),
            "cmds": info["cmds"],
        }
        fields = load_fields(app_dir, mvc)
        if fields:
            entry["fields"] = fields
        catalog["mvc"][mvc] = entry
    json.dump(catalog, sys.stdout, indent=1, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
