"""MCP server gov3sdi-help — membaca basis pengetahuan knowledge/ (tanpa menyentuh portal). Tool: sdi_help_*."""
from __future__ import annotations

import hmac
import json
import logging
import os
from typing import Any

from mcp.server.fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from .. import __version__
from .kb import get_kb

log = logging.getLogger("gov3sdi.help")

HOST = (os.environ.get("GOV3SDI_HELP_HOST") or os.environ.get("GOV3SDI_HOST") or "127.0.0.1").strip()
PORT = int((os.environ.get("GOV3SDI_HELP_PORT") or "8231").strip())


def _tokens() -> list[str]:
    raw = os.environ.get("GOV3SDI_HELP_BEARER_TOKENS") or os.environ.get("GOV3SDI_BEARER_TOKENS") or ""
    return [t.strip() for t in raw.split(",") if t.strip()]


INSTRUCTIONS = """gov3sdi-help — basis pengetahuan proses bisnis portal SDI (role/persona, penugasan, perencanaan metadata,
pengumpulan, pemeriksaan berjenjang, penyebarluasan) untuk menjawab "bagaimana cara…", "kenapa saya tidak bisa…",
"field X tidak ada", "urutan langkahnya apa", "data apa yang harus disiapkan". Tidak menyentuh portal: konteks pengguna
(role, OPD, wilayah, tahun) diambil dari sdi_whoami (server gov3sdi) lalu diberikan ke tool ini lewat argumen
`whoami` (balasan mentah) atau `konteks` {role, tagging_opd, opd_portal, wilayah_level, type, jenis, status, tahun_aktif, tahun_dimaksud}.
Mulai: sdi_help_diagnosa(gejala, whoami) untuk keluhan; sdi_help_task(id|kata_kunci, whoami) untuk prosedur + prasyarat;
sdi_help_error(kode) untuk pesan error; sdi_help_persona / sdi_help_field / sdi_help_halaman untuk aturan; sdi_help_cari / sdi_help_baca untuk narasi."""

mcp = FastMCP("gov3sdi-help", instructions=INSTRUCTIONS, stateless_http=True, json_response=True, host=HOST, port=PORT, streamable_http_path="/mcp")


def _safe(fn, *a, **kw) -> dict:
    try:
        return fn(*a, **kw)
    except Exception as e:  # noqa: BLE001
        log.exception("tool help gagal")
        return {"ok": False, "error": e.__class__.__name__, "message": str(e)}


@mcp.tool(name="sdi_help_daftar", description="Daftar isi basis pengetahuan sdi_help: topik narasi (+bagian), task, persona, aturan diagnosa. Panggil bila belum tahu id yang tepat.")
def sdi_help_daftar() -> dict:
    return _safe(lambda: {"ok": True, **get_kb().daftar()})


@mcp.tool(name="sdi_help_baca", description="Baca satu topik narasi panduan (id dari sdi_help_daftar, mis. '03-pengumpulan' atau 'pengumpulan'); bagian = id/judul sub-bab (opsional) agar tidak membaca seluruh berkas.")
def sdi_help_baca(topik: str, bagian: str | None = None) -> dict:
    return _safe(get_kb().baca, topik, bagian)


@mcp.tool(name="sdi_help_cari", description="Cari lintas basis pengetahuan (narasi, task, error, diagnosa, persona, menu) dengan kata kunci bebas. jenis = panduan|task|error|diagnosa|persona|menu untuk menyaring. Hasil: id + cuplikan; lanjutkan dengan sdi_help_baca/sdi_help_task/sdi_help_error.")
def sdi_help_cari(kata_kunci: str, batas: int = 10, jenis: str | None = None) -> dict:
    return _safe(get_kb().cari, kata_kunci, batas, jenis)


@mcp.tool(name="sdi_help_task", description="Prosedur satu tugas SDI: persona yang boleh, prasyarat (terukur), input/data yang harus disiapkan, urutan langkah + tool gov3sdi, tanda sukses, kegagalan umum. id (mis. entri_nilai_desa, ubah_role, penugasan_opd, buat_metadata, telaah_sektoral, telaah_metadata, telaah_spasial, unggah_kml, rekap_snapshot, kueri_data, push_ewalidata) atau kata_kunci. Beri whoami (balasan sdi_whoami) dan/atau konteks (type, jenis, status, wilayah_level, tahun_aktif, tahun_dimaksud) → prasyarat dievaluasi: mana yang tidak terpenuhi, siapa yang berwenang, apa yang masih perlu dipastikan.")
def sdi_help_task(id: str | None = None, kata_kunci: str | None = None, konteks: dict[str, Any] | None = None, whoami: dict[str, Any] | None = None) -> dict:
    return _safe(get_kb().task, id, kata_kunci, konteks, whoami)


@mcp.tool(name="sdi_help_error", description="Arti, sebab, solusi, dan siapa yang berwenang untuk kode/pesan error portal SDI, framework phpVB, atau gov3sdi (mis. 'Unauthorized: …', 'AccessDenied: Akses Halaman ditolak.', 'GRID_EMPTY', 'ROLE_FORBIDDEN', 'sudah ada ditugaskan di OPD'). Terima kode atau teks notification apa adanya.")
def sdi_help_error(kode_atau_pesan: str, batas: int = 5) -> dict:
    return _safe(get_kb().error, kode_atau_pesan, batas)


@mcp.tool(name="sdi_help_diagnosa", description="Diagnosa keluhan pengguna ('kenapa saya tidak bisa edit', 'field formula tidak ada', 'tombol approve tidak muncul', 'status masih pending', 'grid kosong', 'tagging gagal', 'dataset tidak muncul'): mencocokkan gejala ke pohon diagnosa lalu mengevaluasi cek terhadap konteks. Wajib sertakan whoami (balasan sdi_whoami) dan konteks tambahan yang diketahui (type, jenis, status, wilayah_level, tahun_aktif, tahun_dimaksud, mvc, tombol_sinkron). Hasil: sebab terdeteksi (dengan solusi, berwenang, task), cek yang masih perlu dipastikan + cara memastikannya, rujukan.")
def sdi_help_diagnosa(gejala: str, konteks: dict[str, Any] | None = None, whoami: dict[str, Any] | None = None, batas: int = 3) -> dict:
    return _safe(get_kb().diagnosa, gejala, konteks, whoami, batas)


@mcp.tool(name="sdi_help_persona", description="Persona SDI (Produsen Data OPD/Wilayah/UPTD/Tematik, Walidata Pendukung/Daerah, Pembina Data, Pembina Spasial, Webmaster, Pengguna Data, Guest, Publik) dari role + penugasan: apa yang bisa/tidak bisa dilakukan, matriks ubah role, urutan onboarding, dan apa yang masih perlu dipastikan. Beri whoami atau role/tagging_opd/opd_portal/tagging_wilayah/tagging_data.")
def sdi_help_persona(role: str | None = None, tagging_opd: bool | None = None, opd_portal: str | None = None, tagging_wilayah: bool | None = None, tagging_data: bool | None = None, whoami: dict[str, Any] | None = None) -> dict:
    return _safe(get_kb().persona, role, tagging_opd, opd_portal, tagging_wilayah, tagging_data, None, whoami)


@mcp.tool(name="sdi_help_field", description="Aturan field form metadata daftar data: field wajib, field kondisional yang tampil/tersembunyi untuk type (angka|formula|pertumbuhan) dan jenis (Statistik|Spasial|Keuangan) beserta alasannya (mis. 'field Formula tidak ada karena type angka'), pilihan nilai, makna type/jenis/sifat/rekap.")
def sdi_help_field(form: str = "metadata", type: str | None = None, jenis: str | None = None) -> dict:
    return _safe(get_kb().field, form, type, jenis)


@mcp.tool(name="sdi_help_halaman", description="Syarat membuka satu halaman/MVC portal (tahap/menu, level authenticate, gerbang tambahan seperti wajib OPD, izin tulis, cmd, tool) dan apakah role/konteks tertentu boleh membukanya (gerbang_cek dievaluasi seperti prasyarat task; beri whoami/konteks). mvc = nama controller (produsendata, walidata, metadata, tertutup, …) atau kata dari judul menu.")
def sdi_help_halaman(mvc: str, role: str | None = None, konteks: dict[str, Any] | None = None, whoami: dict[str, Any] | None = None) -> dict:
    return _safe(get_kb().halaman, mvc, role, konteks, whoami)


@mcp.tool(name="sdi_help_aturan", description="Data deterministik mentah: bagian = roles | data_model | menu | tasks | errors | diagnosa (seluruh JSON) — untuk agen yang ingin membaca aturan lengkap, mis. rumus status telaah, satuan rekap, sifat data, matriks ubah role.")
def sdi_help_aturan(bagian: str) -> dict:
    def go():
        kb = get_kb()
        m = {"roles": kb.roles, "data_model": kb.data_model, "menu": kb.menu, "tasks": {"tasks": kb.tasks}, "errors": {"errors": kb.errors}, "diagnosa": {"aturan": kb.diagnosa_rules, "cara_memastikan": kb.cara_memastikan}}
        b = (bagian or "").strip().lower()
        if b not in m:
            return {"ok": False, "error": "BAGIAN_UNKNOWN", "bagian_tersedia": list(m)}
        return {"ok": True, "bagian": b, "data": m[b]}
    return _safe(go)


class GateMiddleware(BaseHTTPMiddleware):
    EXEMPT = {"/health"}

    async def dispatch(self, request: Request, call_next):
        toks = _tokens()
        if request.url.path in self.EXEMPT or not toks:
            return await call_next(request)
        auth = request.headers.get("authorization") or ""
        given = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        if not given or not any(hmac.compare_digest(given, t) for t in toks):
            return JSONResponse(status_code=401, content={"error": "unauthorized", "error_description": "Authorization: Bearer <token> wajib (GOV3SDI_HELP_BEARER_TOKENS / GOV3SDI_BEARER_TOKENS)."})
        return await call_next(request)


async def health(request: Request) -> JSONResponse:
    kb = get_kb()
    return JSONResponse({"status": "ok", "service": "gov3sdi-help", "version": __version__, "knowledge_dir": str(kb.dir),
                         "topik": len(kb.topik), "task": len(kb.tasks), "error": len(kb.errors), "diagnosa": len(kb.diagnosa_rules), "bearer": bool(_tokens())})


def build_app():
    get_kb()  # gagal cepat bila folder knowledge tidak ada
    app = mcp.streamable_http_app()
    app.router.routes.insert(0, Route("/health", health, methods=["GET"]))
    app.add_middleware(GateMiddleware)
    return app
