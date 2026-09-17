#!/usr/bin/env python3
"""Bangkitkan halaman "Referensi Katalog MVC" (Markdown) dari catalog.mvcs() + curated.py.

Keluaran = salinan lokal wiki `hasil/mcp/gov3sdi_Referensi_Katalog_MVC.md` (repo sdi); konversi ke Textile
Redmine dengan `perangkat/md2textile.py` lalu `perangkat/fixtextile.py`. Jalankan setiap kali catalog.json /
curated.py berubah supaya wiki tidak tertinggal dari deskripsi tool yang dilihat agen.

Pakai (dari akar repo gov3sdi):  .venv/bin/python tools/gen_wiki_katalog.py [--commit 9243c18] [--tanggal 2026-09-17]
"""
from __future__ import annotations

import argparse
import datetime as dt
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gov3sdi import __version__, catalog, curated  # noqa: E402

GROUP_ORDER = ["Beranda", "Sekretariat", "Perencanaan", "Perencanaan > Data Dasar", "Pengumpulan", "Pemeriksaan",
               "Penyebarluasan", "Pemanfaatan", "Tematik", "API", "Alat", "Alat webmaster"]
SCOPE = {"ctor": "diperiksa setiap cmd", "index": "hanya saat membuka halaman (cmd JSON mengikuti data sesi)", "none": "tanpa pemeriksaan"}


def esc(t: str) -> str:
    """Aman untuk sel tabel Markdown & konversi Textile: pipa → ' / ', [[ ]] (wiki-link Textile) → [ [ ] ], _x_ → kode."""
    t = t.replace("|", " / ").replace("[[", "[ [").replace("]]", "] ]").replace("{kec}_{kel}_", "`{kec}_{kel}_`")
    return t


def code_list(items: list[str]) -> str:
    return ", ".join(f"`{x}`" for x in items) if items else "—"


def keterangan(mvc: str, cmd: str, spec: dict) -> str:
    r = (spec.get("ringkas") or "").strip()
    if not r:
        return "—"
    umum = (curated.CMD_UMUM.get(cmd) or {}).get("ringkas", "")
    khusus = (curated.MVC.get(mvc, {}).get("cmd", {}).get(cmd) or {}).get("ringkas")
    if umum and r == umum and not khusus:
        return "*standar*"
    return esc(r)


def metode(spec: dict) -> str:
    return spec["method"] + ("+file" if spec.get("upload") else "") + ("→berkas" if spec.get("download") else "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", default=None)
    ap.add_argument("--tanggal", default=dt.date.today().isoformat())
    a = ap.parse_args()
    commit = a.commit or subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1]).stdout.strip() or "?"
    mv = catalog.mvcs()
    total_cmd = sum(len(m["cmds"]) for m in mv.values())
    groups: dict[str, list[str]] = {}
    for name, m in mv.items():
        groups.setdefault(m["menu"] or "Tanpa menu", []).append(name)
    order = [g for g in GROUP_ORDER if g in groups] + sorted(g for g in groups if g not in GROUP_ORDER)

    out: list[str] = []
    w = out.append
    w("# gov3sdi — Referensi Katalog MVC (50 tool sdi_&lt;mvc&gt;)")
    w("")
    w(f"> Versi lokal halaman wiki [Gov3sdi_Referensi_Katalog_MVC](https://lebah.gov3.id/projects/sdi/wiki/Gov3sdi_Referensi_Katalog_MVC) (project SDI) — isi sama dengan wiki; didokumentasikan dari gov3sdi commit {commit}, {a.tanggal}.")
    w("")
    w("« [Beranda gov3sdi](gov3sdi.md) · [Cara pakai tool per MVC](gov3sdi_Tool_per_MVC.md) · [Tool komposit](gov3sdi_Tool_Komposit.md)")
    w("")
    w(f"Halaman ini **dibangkitkan otomatis** (`tools/gen_wiki_katalog.py`) dari `gov3sdi/catalog.json` (hasil `tools/gen_catalog.py` membaca controller sdi-staging) dan anotasi `gov3sdi/curated.py` — isinya sama dengan deskripsi yang dilihat agen pada setiap tool `sdi_<mvc>`. Total **{len(mv)} MVC** dan **{total_cmd} cmd** (gov3sdi {__version__}, commit {commit}, {a.tanggal}).")
    w("")
    w("Cara membaca kolom:")
    w("")
    w("- **Metode** — `GET` atau `POST`; tanda `+file` = menerima unggahan (argumen `file`), `→berkas` = balasan berupa unduhan (`result.download.base64`).")
    w("- **Wajib / Opsional** — notasi titik: `id` dan `scroll` = segmen URL GET; `fields.X` = kunci body POST; `data.X` = kunci di dalam `data`; `query.X` = query string; `file` = berkas.")
    w("- **Akses** — level `authenticate()` controller: `public` (tanpa login) < `guest` < `member` (Produsen Data) < `admin` (Walidata/Pembina) < `webmaster`. Lingkup **ctor** = diperiksa setiap cmd; **index** = hanya saat membuka halaman (cmd JSON mengikuti data sesi); **none** = tanpa pemeriksaan.")
    w("- **Keterangan** bertanda *standar* — cmd mengikuti pola crudHandler phpVB (count, table, fields, edit, detail, add, update, del, breadcrumb, search, resetSearch, setTag, unSetTag, getTags, xls/csv, bulk); maknanya dijelaskan di [Tool per MVC › Pola cmd standar](gov3sdi_Tool_per_MVC.md). Keterangan — = belum dianotasi.")
    w("- **getTags** (penugasan) — semantik framework: `getTags/{id}` = tagging semua *anak* dari induk `id` (saring `source_id`); lihat keterangan cmd. Lebih mudah lewat tool komposit `sdi_penugasan`.")
    w("")
    w("Katalog dapat dilihat langsung dari agen: `sdi_katalog` (ringkas) atau `sdi_katalog mvc=<nama>` (rinci). Regenerasi bila controller berubah: `python3 tools/gen_catalog.py <path sdi-staging> > gov3sdi/catalog.json`, lalu halaman ini: `python3 tools/gen_wiki_katalog.py`.")
    w("")
    w("## Ringkasan per tahap SDI")
    w("")
    w("| Tahap / Menu | Tool | Judul halaman | Akses | Jumlah cmd |")
    w("|---|---|---|---|---|")
    for g in order:
        for name in sorted(groups[g]):
            m = mv[name]
            w(f"| {g} | `sdi_{name}` | {m['judul']} | `{m['auth']}` ({m['auth_scope']}) | {len(m['cmds'])} |")
    for g in order:
        w("")
        w(f"## {g}")
        for name in sorted(groups[g]):
            m = mv[name]
            w("")
            w(f"### sdi_{name}")
            w("")
            w(f"**Menu:** {g} › {m['judul']} · **Akses:** `{m['auth']}` — {curated.LEVEL_KETERANGAN.get(m['auth'], m['auth'])} (lingkup {m['auth_scope']})")
            w("")
            if m["ringkas"]:
                w(esc(m["ringkas"]))
                w("")
            if not m["cmds"]:
                w("Tidak ada cmd JSON di katalog — controller hanya merender halaman HTML di browser; memanggil tool ini membalas `CMD_UNKNOWN`.")
                continue
            w("| cmd | Metode | Keterangan | Wajib | Opsional |")
            w("|---|---|---|---|---|")
            for cmd, spec in m["cmds"].items():
                w(f"| `{cmd}` | {metode(spec)} | {keterangan(name, cmd, spec)} | {code_list(spec['wajib'])} | {code_list(spec['opsional'])} |")
            if m["fields"]:
                fl = ", ".join(f"`{f['name']}`" + (" (wajib)" if str(f.get("required", "")).lower() == "true" else "") for f in m["fields"])
                w("")
                w(f"**Field form** (dari `json/{name}.json`; dipakai cmd `add`/`update`): {fl}")
    print("\n".join(out))


if __name__ == "__main__":
    main()
