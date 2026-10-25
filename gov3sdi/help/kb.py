"""Basis pengetahuan sdi_help: memuat knowledge/*.json + knowledge/panduan/*.md, pencarian, evaluasi prasyarat, diagnosa.

Konteks pengguna (dict) yang dipakai evaluasi: login (bool), role (guest|member|admin|webmaster), tagging_opd (bool),
opd_portal (slug OPD penugasan), tagging_wilayah (bool), tagging_data (bool), wilayah_level (kabupaten|kecamatan|kelurahan),
type (angka|formula|pertumbuhan), jenis (Statistik|Spasial|Keuangan), status (pending|approved|rejected), tahun_aktif,
tahun_dimaksud, sifat (terbuka|terbatas|tertutup), pengaturan (dict nama->terisi), tombol_sinkron (bool), mvc (halaman).
Kunci yang tidak ada = tidak diketahui -> dilaporkan sebagai 'perlu dipastikan', bukan ditebak.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LEVEL = {"public": 0, "guest": 1, "member": 2, "admin": 3, "webmaster": 4}
_BOOL_TRUE = {"1", "true", "ya", "yes", "y"}


def find_dir() -> Path:
    cands = [os.environ.get("GOV3SDI_KNOWLEDGE_DIR"), Path(__file__).resolve().parents[2] / "knowledge", Path("/app/knowledge"), Path.cwd() / "knowledge"]
    for c in cands:
        if c and Path(c).is_dir() and (Path(c) / "tasks.json").exists():
            return Path(c)
    raise FileNotFoundError("folder knowledge tidak ditemukan; set GOV3SDI_KNOWLEDGE_DIR")


def _norm(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def slug(s: str) -> str:
    s = _norm(s)
    s = re.sub(r"[`*_()\[\]{}.,:;/\\\"'|<>=+#]+", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def _as_bool(v: Any) -> bool | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    return _norm(v) in _BOOL_TRUE


@dataclass
class Bagian:
    id: str
    judul: str
    teks: str


@dataclass
class Topik:
    id: str
    judul: str
    path: str
    teks: str
    bagian: list[Bagian] = field(default_factory=list)


class KB:
    def __init__(self, base: Path | None = None):
        self.dir = base or find_dir()
        self.roles = self._json("roles.json")
        self.menu = self._json("menu.json")
        self.data_model = self._json("data_model.json")
        self.tasks: list[dict] = self._json("tasks.json")["tasks"]
        self.errors: list[dict] = self._json("errors.json")["errors"]
        self.diagnosa_rules: list[dict] = self._json("diagnosa.json")["aturan"]
        self.cara_memastikan: dict = self._json("diagnosa.json").get("cara_memastikan", {})
        self.topik: dict[str, Topik] = {}
        for p in sorted((self.dir / "panduan").glob("*.md")):
            t = self._parse_md(p)
            self.topik[t.id] = t
        self._err_re = [(e, [re.compile(pat, re.I) for pat in e.get("pola", [])]) for e in self.errors]

    # ------------------------------------------------------------------ pemuatan
    def _json(self, name: str):
        with open(self.dir / name, encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _parse_md(p: Path) -> Topik:
        text = p.read_text(encoding="utf-8")
        judul = p.stem
        m = re.search(r"^#\s+(.+)$", text, re.M)
        if m:
            judul = m.group(1).strip()
        parts = re.split(r"^(?=##\s+)", text, flags=re.M)
        bagian: list[Bagian] = []
        for part in parts:
            h = re.match(r"^##\s+(.+)$", part, re.M)
            if h:
                bagian.append(Bagian(id=slug(h.group(1)), judul=h.group(1).strip(), teks=part.strip()))
            elif part.strip():
                bagian.append(Bagian(id="pendahuluan", judul=judul, teks=part.strip()))
        return Topik(id=p.stem, judul=judul, path=str(p.relative_to(p.parents[1])), teks=text, bagian=bagian)

    def _topik(self, key: str) -> Topik | None:
        k = _norm(key)
        if k in self.topik:
            return self.topik[k]
        for tid, t in self.topik.items():
            if k and (k in tid or k in _norm(t.judul) or tid.split("-", 1)[-1] == k or slug(k) == tid.split("-", 1)[-1]):
                return t
        return None

    # ------------------------------------------------------------------ daftar / baca / cari
    def daftar(self) -> dict:
        return {
            "topik": [{"id": t.id, "judul": t.judul, "bagian": [b.id for b in t.bagian]} for t in self.topik.values()],
            "task": [{"id": t["id"], "judul": t["judul"], "tahap": t.get("tahap"), "persona": t.get("persona")} for t in self.tasks],
            "persona": [{"id": p["id"], "nama": p["nama"], "role": p.get("role")} for p in self.roles["persona"]],
            "diagnosa": [{"id": r["id"], "judul": r["judul"]} for r in self.diagnosa_rules],
            "jumlah_error": len(self.errors), "jumlah_mvc": len(self.menu["mvc"]),
        }

    def baca(self, topik: str, bagian: str | None = None) -> dict:
        t = self._topik(topik)
        if not t:
            return {"ok": False, "error": "TOPIK_UNKNOWN", "topik_tersedia": list(self.topik)}
        if bagian:
            bk = slug(bagian)
            for b in t.bagian:
                if b.id == bk or bk in b.id or _norm(bagian) in _norm(b.judul):
                    return {"ok": True, "topik": t.id, "judul": t.judul, "bagian": b.id, "judul_bagian": b.judul, "teks": b.teks}
            return {"ok": False, "error": "BAGIAN_UNKNOWN", "topik": t.id, "bagian_tersedia": [{"id": b.id, "judul": b.judul} for b in t.bagian]}
        return {"ok": True, "topik": t.id, "judul": t.judul, "path": t.path, "bagian": [{"id": b.id, "judul": b.judul} for b in t.bagian], "teks": t.teks}

    def _units(self) -> list[dict]:
        units: list[dict] = []
        for t in self.topik.values():
            for b in t.bagian:
                units.append({"jenis": "panduan", "id": f"{t.id}#{b.id}", "judul": f"{t.judul} › {b.judul}", "teks": b.teks})
        for tk in self.tasks:
            units.append({"jenis": "task", "id": tk["id"], "judul": tk["judul"], "teks": json.dumps(tk, ensure_ascii=False)})
        for e in self.errors:
            units.append({"jenis": "error", "id": e["kode"], "judul": e["kode"], "teks": json.dumps(e, ensure_ascii=False)})
        for r in self.diagnosa_rules:
            units.append({"jenis": "diagnosa", "id": r["id"], "judul": r["judul"], "teks": json.dumps(r, ensure_ascii=False)})
        for p in self.roles["persona"]:
            units.append({"jenis": "persona", "id": p["id"], "judul": p["nama"], "teks": json.dumps(p, ensure_ascii=False)})
        for mvc, m in self.menu["mvc"].items():
            units.append({"jenis": "menu", "id": mvc, "judul": f"{m.get('tahap')} > {m.get('judul')} ({mvc})", "teks": json.dumps(m, ensure_ascii=False)})
        return units

    def cari(self, kata_kunci: str, batas: int = 10, jenis: str | None = None) -> dict:
        words = [w for w in re.split(r"[^a-z0-9_#]+", _norm(kata_kunci)) if len(w) > 1]
        if not words:
            return {"ok": False, "error": "MISSING_VARS", "message": "kata_kunci wajib"}
        hits = []
        for u in self._units():
            if jenis and u["jenis"] != jenis:
                continue
            t = _norm(u["teks"]) + " " + _norm(u["judul"])
            found = [w for w in words if w in t]
            if not found:
                continue
            skor = len(found) * 10 + sum(3 for w in found if w in _norm(u["judul"])) - min(len(t) // 2000, 5)
            i = t.find(found[0])
            cuplikan = u["teks"][max(0, i - 120): i + 280].replace("\n", " ") if u["jenis"] == "panduan" else u["teks"][:300]
            hits.append({"jenis": u["jenis"], "id": u["id"], "judul": u["judul"], "skor": skor, "cocok": found, "cuplikan": cuplikan})
        hits.sort(key=lambda h: -h["skor"])
        return {"ok": True, "kata": words, "jumlah": len(hits), "hasil": hits[:batas],
                "lanjut": "panduan: sdi_help_baca topik=<id sebelum #> bagian=<id sesudah #>; task: sdi_help_task id=; error: sdi_help_error kode="}

    # ------------------------------------------------------------------ konteks & evaluasi cek
    @staticmethod
    def konteks_dari_whoami(w: dict | None) -> dict:
        """Ubah balasan sdi_whoami menjadi konteks evaluasi."""
        if not isinstance(w, dict):
            return {}
        k: dict[str, Any] = {}
        if w.get("ok") is False:
            k["login"] = False
            k["kode_error"] = w.get("error")
            return k
        member = w.get("member") or {}
        kon = w.get("konteks") or {}
        inst = kon.get("instansi") or {}
        tag = kon.get("tagging_opd") if isinstance(kon.get("tagging_opd"), dict) else {}
        opd_sesi = kon.get("opd_sesi") or {}
        k["login"] = True
        if member.get("role"):
            k["role"] = _norm(member["role"])
        if member.get("status"):
            k["status_akun"] = member["status"]
        # instansi kosong = tidak ada OPD sesi -> (member/admin) tidak ada penugasan OPD; webmaster mengabaikan penugasan
        tagging = inst.get("tagging") if inst else None
        if tagging is None:
            tagging = bool(tag) or bool(_as_bool(opd_sesi.get("is_tagging_opd")))
        k["tagging_opd"] = bool(tagging)
        portal = tag.get("portal") or tag.get("opd_portal") or (inst.get("portal") if inst.get("tagging") else None) or opd_sesi.get("opd")
        if portal:
            k["opd_portal"] = _norm(portal)
        if inst.get("id"):
            k["opd_id"] = inst.get("id")
        wil = kon.get("wilayah") or {}
        if wil.get("level_label"):
            k["wilayah_level"] = _norm(wil["level_label"])
        if w.get("tahun_aktif"):
            k["tahun_aktif"] = w["tahun_aktif"]
        return k

    @staticmethod
    def normalisasi_konteks(konteks: dict | None, whoami: dict | None = None) -> dict:
        k = dict(KB.konteks_dari_whoami(whoami))
        for kk, v in (konteks or {}).items():
            if v is None or v == "":
                continue
            k[kk] = v
        for b in ("login", "tagging_opd", "tagging_wilayah", "tagging_data", "tombol_sinkron"):
            if b in k:
                k[b] = _as_bool(k[b])
        for s in ("role", "opd_portal", "wilayah_level", "type", "jenis", "status", "sifat", "mvc"):
            if s in k and isinstance(k[s], str):
                k[s] = _norm(k[s])
        if k.get("wilayah_level") == "desa":
            k["wilayah_level"] = "kelurahan"
        if k.get("jenis"):
            k["jenis"] = {"statistik": "Statistik", "spasial": "Spasial", "keuangan": "Keuangan"}.get(k["jenis"], k["jenis"])
        if k.get("role") and "login" not in k:
            k["login"] = True
        return k

    def cek(self, c: dict, k: dict) -> tuple[str, str]:
        """Evaluasi satu cek terhadap konteks. Kembalikan (hasil, keterangan). hasil: terpenuhi | tidak | tidak_diketahui | informasi."""
        nama = c.get("cek")
        nilai = c.get("nilai")
        role = k.get("role")
        if role and role in (c.get("kecuali_role") or []):
            return "terpenuhi", f"dilewati untuk role {role}"
        if c.get("kecuali_opd_portal") and k.get("opd_portal") in [_norm(x) for x in c["kecuali_opd_portal"]]:
            return "terpenuhi", f"dilewati untuk OPD {k.get('opd_portal')}"
        if role and c.get("jika_role_min") and LEVEL.get(role, -1) < LEVEL.get(_norm(c["jika_role_min"]), 99):
            return "terpenuhi", f"dilewati: cek hanya relevan untuk role >= {c['jika_role_min']}"
        if nama == "login":
            if k.get("login") is None:
                return ("terpenuhi", "role diketahui") if role else ("tidak_diketahui", "")
            return ("terpenuhi", "") if k["login"] else ("tidak", "belum login / identitas tidak ada")
        if nama == "role_min":
            if not role:
                return "tidak_diketahui", ""
            return ("terpenuhi", role) if LEVEL.get(role, -1) >= LEVEL.get(_norm(nilai), 99) else ("tidak", f"role {role} < {nilai}")
        if nama == "role_in":
            if not role:
                return "tidak_diketahui", ""
            return ("terpenuhi", role) if role in [_norm(x) for x in (nilai or [])] else ("tidak", f"role {role} bukan {nilai}")
        if nama == "halaman_role":
            mvc = k.get("mvc")
            if not role or not mvc or mvc not in self.menu["mvc"]:
                return "tidak_diketahui", "sebutkan halaman (mvc)"
            need = self.menu["mvc"][mvc]["auth"]
            return ("terpenuhi", f"{role} >= {need}") if LEVEL.get(role, -1) >= LEVEL.get(need, 0) else ("tidak", f"halaman {mvc} butuh {need}, role {role}")
        if nama in ("tagging_opd", "tagging_wilayah", "tagging_data", "tombol_sinkron"):
            v = k.get(nama)
            if v is None:
                return "tidak_diketahui", ""
            want = True if nilai is None else bool(nilai)
            return ("terpenuhi", "") if v == want else ("tidak", f"{nama}={v}")
        if nama == "opd_portal_in":
            p = k.get("opd_portal")
            if p is None:
                return "tidak_diketahui", ""
            return ("terpenuhi", p) if p in [_norm(x) for x in (nilai or [])] else ("tidak", f"OPD {p} bukan {nilai}")
        if nama == "opd_portal_bukan":
            p = k.get("opd_portal")
            if p is None:
                return "tidak_diketahui", ""
            return ("terpenuhi", p) if p not in [_norm(x) for x in (nilai or [])] else ("tidak", f"OPD {p} termasuk {nilai}")
        if nama == "opd_portal_awalan":
            # instansi kecamatan berslug 'kec-*' (#11183)
            p = k.get("opd_portal")
            if p is None:
                return "tidak_diketahui", ""
            ok = any(str(p).startswith(_norm(x)) for x in (nilai if isinstance(nilai, list) else [nilai]))
            return ("terpenuhi", p) if ok else ("tidak", f"OPD {p} bukan instansi berawalan {nilai}")
        if nama == "wilayah_level":
            v = k.get("wilayah_level")
            if v is None:
                return "tidak_diketahui", ""
            return ("terpenuhi", v) if v == _norm(nilai) else ("tidak", f"level {v} ≠ {nilai}")
        if nama in ("type_in", "jenis_in"):
            key = nama.split("_")[0]
            v = k.get(key)
            if v is None:
                return "tidak_diketahui", ""
            ok = _norm(v) in [_norm(x) for x in (nilai or [])]
            return ("terpenuhi", str(v)) if ok else ("tidak", f"{key} {v} bukan {nilai}")
        if nama in ("jenis_bukan", "status_bukan"):
            key = nama.split("_")[0]
            v = k.get(key)
            if v is None:
                return "tidak_diketahui", ""
            bad = _norm(v) == _norm(nilai)
            return ("tidak", f"{key} = {v}") if bad else ("terpenuhi", str(v))
        if nama == "tahun_aktif":
            a, b = k.get("tahun_aktif"), k.get("tahun_dimaksud")
            if a is None or b is None:
                return "tidak_diketahui", ""
            return ("terpenuhi", str(a)) if str(a) == str(b) else ("tidak", f"tahun aktif {a} ≠ {b}")
        if nama == "pengaturan":
            p = k.get("pengaturan")
            if not isinstance(p, dict):
                return "tidak_diketahui", ""
            kosong = [n for n in (nilai or []) if not p.get(n)]
            return ("terpenuhi", "") if not kosong else ("tidak", f"kosong: {kosong}")
        if nama == "urutan":
            return "informasi", str(nilai or c.get("solusi") or "")
        if nama == "kode_error":
            v = k.get("kode_error")
            return ("tidak", str(v)) if v else ("tidak_diketahui", "")
        return "tidak_diketahui", "cek manual"

    # ------------------------------------------------------------------ task
    def _task(self, id: str | None, kata_kunci: str | None) -> dict | None:
        if id:
            for t in self.tasks:
                if t["id"] == _norm(id):
                    return t
        key = _norm(kata_kunci or id or "")
        if not key:
            return None
        best, best_s = None, 0
        for t in self.tasks:
            hay = _norm(t["judul"] + " " + t["id"] + " " + t.get("menu", "") + " " + " ".join(t.get("persona", [])))
            s = sum(1 for w in key.split() if w in hay)
            if s > best_s:
                best, best_s = t, s
        return best

    def task(self, id: str | None = None, kata_kunci: str | None = None, konteks: dict | None = None, whoami: dict | None = None) -> dict:
        t = self._task(id, kata_kunci)
        if not t:
            return {"ok": False, "error": "TASK_UNKNOWN", "task_tersedia": [{"id": x["id"], "judul": x["judul"]} for x in self.tasks]}
        out = {"ok": True, "task": t}
        if konteks or whoami:
            k = self.normalisasi_konteks(konteks, whoami)
            out["konteks"] = k
            out["evaluasi"] = self.evaluasi_prasyarat(t, k)
        return out

    def evaluasi_prasyarat(self, t: dict, k: dict) -> dict:
        tidak, belum, ok, info = [], [], [], []
        for c in t.get("prasyarat", []):
            hasil, ket = self.cek(c, k)
            row = {"cek": c.get("cek"), "nilai": c.get("nilai"), "keterangan": ket}
            if hasil == "tidak":
                row.update({"gagal": c.get("gagal"), "solusi": c.get("solusi"), "berwenang": c.get("berwenang"), "lunak": c.get("lunak", False)})
                tidak.append(row)
            elif hasil == "tidak_diketahui":
                row["cara_memastikan"] = self.cara_memastikan.get(self._cara_key(c.get("cek")), "tanya pengguna / sdi_whoami")
                belum.append(row)
            elif hasil == "informasi":
                info.append(row)
            else:
                ok.append(row)
        keras = [x for x in tidak if not x.get("lunak")]
        return {"boleh_lanjut": not keras, "tidak_terpenuhi": tidak, "perlu_dipastikan": belum, "terpenuhi": ok, "informasi": info,
                "kesimpulan": ("prasyarat keras belum terpenuhi: " + "; ".join(str(x.get("gagal")) for x in keras)) if keras else ("boleh lanjut" if not belum else "boleh lanjut setelah memastikan: " + ", ".join(x["cek"] for x in belum))}

    @staticmethod
    def _cara_key(cek: str | None) -> str:
        m = {"role_min": "role", "role_in": "role", "halaman_role": "role", "opd_portal_in": "opd_portal", "opd_portal_bukan": "opd_portal", "opd_portal_awalan": "opd_portal", "type_in": "type", "jenis_in": "jenis", "jenis_bukan": "jenis", "status_bukan": "status", "tagging_wilayah_cocok": "tagging_wilayah"}
        return m.get(cek or "", cek or "")

    # ------------------------------------------------------------------ error
    def error(self, kode_atau_pesan: str, batas: int = 5) -> dict:
        s = (kode_atau_pesan or "").strip()
        if not s:
            return {"ok": False, "error": "MISSING_VARS", "message": "kode_atau_pesan wajib"}
        hits = []
        for e, pats in self._err_re:
            if _norm(e["kode"]) == _norm(s):
                hits.insert(0, e)
                continue
            if any(p.search(s) for p in pats):
                hits.append(e)
        if not hits:
            words = [w for w in _norm(s).split() if len(w) > 3]
            for e in self.errors:
                hay = _norm(json.dumps(e, ensure_ascii=False))
                if words and sum(1 for w in words if w in hay) >= max(1, len(words) // 2):
                    hits.append(e)
        return {"ok": bool(hits), "jumlah": len(hits), "error": hits[:batas], "catatan": None if hits else "tidak dikenali; coba sdi_help_cari atau sdi_help_diagnosa dengan gejala"}

    # ------------------------------------------------------------------ persona
    def persona(self, role: str | None = None, tagging_opd: Any = None, opd_portal: str | None = None, tagging_wilayah: Any = None, tagging_data: Any = None, login: Any = None, whoami: dict | None = None) -> dict:
        k = self.normalisasi_konteks({"role": role, "tagging_opd": tagging_opd, "opd_portal": opd_portal, "tagging_wilayah": tagging_wilayah, "tagging_data": tagging_data, "login": login}, whoami)
        cocok, mungkin = [], []
        for p in self.roles["persona"]:
            s = p.get("syarat", {})
            if s.get("login") is False:
                if k.get("login") is False or (not k.get("role") and k.get("login") is None):
                    cocok.append(p)
                continue
            if p.get("role") != k.get("role"):
                continue
            unknown = False
            ok = True
            for key, want in s.items():
                if key == "login":
                    continue
                if key in ("tagging_opd", "tagging_wilayah", "tagging_data"):
                    v = k.get(key)
                    if v is None:
                        unknown = True
                    elif v != want:
                        ok = False
                elif key == "opd_portal_in":
                    v = k.get("opd_portal")
                    if v is None:
                        unknown = True
                    elif v not in [_norm(x) for x in want]:
                        ok = False
                elif key == "opd_portal_bukan":
                    v = k.get("opd_portal")
                    if v is None:
                        unknown = True
                    elif v in [_norm(x) for x in want]:
                        ok = False
                elif key in ("opd_portal_awalan", "opd_portal_bukan_awalan"):
                    # slug instansi kecamatan berawalan 'kec-' (#11183)
                    v = k.get("opd_portal")
                    if v is None:
                        unknown = True
                    else:
                        kena = any(str(v).startswith(_norm(x)) for x in want)
                        if kena != (key == "opd_portal_awalan"):
                            ok = False
            if ok and not unknown:
                cocok.append(p)
            elif ok:
                mungkin.append(p)
        # persona default bila hanya role diketahui
        if not cocok and not mungkin and k.get("role") == "webmaster":
            cocok = [p for p in self.roles["persona"] if p["id"] == "webmaster"]
        belum = [x for x in ("role", "tagging_opd", "opd_portal", "tagging_wilayah", "tagging_data") if k.get(x) is None]
        return {"ok": True, "konteks": k, "persona": cocok, "mungkin": mungkin,
                "perlu_dipastikan": [{"kunci": b, "cara": self.cara_memastikan.get(b, "sdi_whoami")} for b in belum] if mungkin or not cocok else [],
                "matriks_ubah_role": self.roles["matriks_ubah_role"].get(k.get("role") or "", {}),
                "urutan_onboarding": self.roles["urutan_onboarding"]}

    # ------------------------------------------------------------------ field form
    def field(self, form: str = "metadata", type: str | None = None, jenis: str | None = None) -> dict:
        if _norm(form) != "metadata":
            return {"ok": False, "error": "FORM_UNKNOWN", "form_tersedia": ["metadata"], "catatan": "form lain: sdi_fields mvc=<mvc> (json/<mvc>.json portal)"}
        fm = self.data_model["form_metadata"]
        k = self.normalisasi_konteks({"type": type, "jenis": jenis})
        tampil, tersembunyi, tergantung = [], [], []
        for c in fm["kondisional"]:
            cond = c["tampil_jika"]
            key = next(iter(cond))
            want = cond[key]
            v = k.get(key)
            row = {"field": c["field"], "label": c["label"], "tampil_jika": cond, "perlu_tombol_sinkron": c.get("perlu_tombol_sinkron"), "isi": c.get("isi")}
            if v is None:
                tergantung.append(row)
            elif _norm(v) == _norm(want):
                tampil.append({**row, "catatan": "muncul setelah tombol sinkron ditekan"})
            else:
                tersembunyi.append({**row, "alasan": f"{key} saat ini '{v}', field hanya untuk {key} = {want}"})
        return {"ok": True, "form": "metadata", "konteks": k, "wajib": fm["wajib"], "opsional": fm["opsional"], "pesan_wajib": fm["pesan_wajib"],
                "field_tampil": tampil, "field_tersembunyi": tersembunyi, "field_tergantung_konteks": tergantung, "pilihan": fm["pilihan"], "kunci_terkait": fm["kunci_terkait"],
                "type": self.data_model["type"], "jenis": self.data_model["jenis"]}

    # ------------------------------------------------------------------ menu / halaman
    def halaman(self, mvc: str, role: str | None = None, konteks: dict | None = None, whoami: dict | None = None) -> dict:
        m = self.menu["mvc"].get(_norm(mvc))
        if not m:
            key = _norm(mvc)
            cand = [k for k, v in self.menu["mvc"].items() if key in k or key in _norm(v.get("judul", "")) or key in _norm(v.get("tahap", ""))]
            return {"ok": False, "error": "MVC_UNKNOWN", "kandidat": cand[:20]}
        out = {"ok": True, "mvc": _norm(mvc), **m, "level_keterangan": self.menu["level"].get(m["auth"])}
        k = self.normalisasi_konteks({**(konteks or {}), **({"role": role} if role else {})}, whoami)
        if k:
            out["konteks"] = k
            ev = self.evaluasi_prasyarat({"prasyarat": m.get("gerbang_cek", [])}, k)
            out["evaluasi"] = ev
            out["boleh_dibuka"] = ev["boleh_lanjut"] and not ev["perlu_dipastikan"]
            if not ev["boleh_lanjut"]:
                gagal = ev["tidak_terpenuhi"][0]
                out["pesan_portal"] = gagal.get("gagal") or self.roles["pesan_portal"]["role_kurang"]["pola"].replace("<LEVEL>", m["auth"].upper())
        return out

    # ------------------------------------------------------------------ diagnosa
    def diagnosa(self, gejala: str, konteks: dict | None = None, whoami: dict | None = None, batas: int = 3) -> dict:
        text = _norm(gejala)
        if not text:
            return {"ok": False, "error": "MISSING_VARS", "message": "gejala wajib"}
        k = self.normalisasi_konteks(konteks, whoami)
        scored = []
        for r in self.diagnosa_rules:
            groups = r["gejala"]["kata_kunci"]
            hits_per_group = [[w for w in g if _norm(w) in text] for g in groups]
            full = all(hits_per_group)
            skor = sum(len(h) for h in hits_per_group) + (5 if full else 0)
            if any(hits_per_group):
                scored.append((skor, full, r, hits_per_group))
        scored.sort(key=lambda x: (-x[1], -x[0]))
        if not scored:
            cari = self.cari(gejala, batas=5)
            return {"ok": True, "gejala": gejala, "konteks": k, "aturan_cocok": [], "catatan": "tidak ada aturan diagnosa yang cocok; hasil pencarian umum", "pencarian": cari.get("hasil")}
        hasil = []
        for skor, full, r, hits in scored[:batas]:
            temuan, belum, ok, info = [], [], [], []
            for c in r["alur"]:
                h, ket = self.cek(c, k)
                g = c.get("gagal", {})
                row = {"cek": c.get("cek"), "nilai": c.get("nilai"), "field": c.get("field")}
                if h == "tidak":
                    temuan.append({**row, "keterangan": ket, **g})
                elif h == "terpenuhi":
                    ok.append({**row, "keterangan": ket})
                elif h == "informasi":
                    info.append({**row, "keterangan": ket})
                else:
                    belum.append({**row, "cara_memastikan": self.cara_memastikan.get(self._cara_key(c.get("cek")), "tanya pengguna"), "bila_gagal": g})
            hasil.append({"id": r["id"], "judul": r["judul"], "skor": skor, "cocok_penuh": full, "kata_cocok": [w for g in hits for w in g],
                          "task": r.get("task"), "sebab_terdeteksi": temuan, "perlu_dipastikan": belum, "sudah_terpenuhi": ok, "informasi": info, "rujukan": r.get("rujukan", [])})
        top = hasil[0]
        if top["sebab_terdeteksi"]:
            ringkas = "Sebab paling mungkin: " + top["sebab_terdeteksi"][0].get("sebab", "") + " → " + str(top["sebab_terdeteksi"][0].get("solusi", ""))
        elif top["perlu_dipastikan"]:
            ringkas = "Belum bisa dipastikan; cek dulu: " + ", ".join(f"{b['cek']} ({b['cara_memastikan']})" for b in top["perlu_dipastikan"][:4])
        else:
            ringkas = "Semua cek terpenuhi menurut konteks; lihat rujukan atau tambahkan konteks (status, type, tahun)."
        return {"ok": True, "gejala": gejala, "konteks": k, "ringkasan": ringkas, "aturan_cocok": hasil,
                "panduan_umum": ["mulai dengan sdi_whoami, jangan menebak role", "jelaskan sebab + siapa yang berwenang memperbaiki + urutan langkah (sdi_help_task)"]}


_KB: KB | None = None


def get_kb() -> KB:
    global _KB
    if _KB is None:
        _KB = KB()
    return _KB
