"""Server MCP gov3sdi — satu tool per MVC SDI + tool komposit (tools_meta)."""
from __future__ import annotations

import base64
import json
import logging
from typing import Any

import httpx
from mcp.server.fastmcp import Context, FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from . import __version__, catalog
from .becik import CLIENT, STORE, BecikError, UserSession
from .config import SETTINGS
from .identity import Identity, IdentityDenied, bearer_ok, current_headers, fp, headers_from_ctx, resolve

log = logging.getLogger("gov3sdi")
audit = logging.getLogger("gov3sdi.audit")

INSTRUCTIONS = f"""gov3sdi — akses portal SDI ({SETTINGS.becik_url}) SEBAGAI pengguna yang sedang login di kancil.
Identitas diambil per panggilan dari sesi kancil (email Beo) dan ditukar menjadi sesi portal; izin, OPD
penugasan, dan wilayah aktif persis seperti pengguna itu membuka portal di browser.

Mulai dengan sdi_whoami (role + konteks wilayah/instansi), lalu sdi_katalog untuk daftar MVC & cmd.
Tool sdi_<mvc> memanggil satu cmd controller (argumen: cmd, id, scroll, data, fields, query, file).
Tool komposit: sdi_konteks (ganti wilayah/instansi/tahun), sdi_role (ubah role pengguna — webmaster/admin),
sdi_produsen_entri (entri nilai per desa/kelurahan), sdi_cari_data + sdi_data_nilai (kueri dataset),
sdi_walidata_telaah / sdi_pembina_telaah (pemeriksaan), sdi_unggah_berkas (KML/PDF), sdi_excel_baca.
Balasan error portal berbentuk {{class:'is-danger', notification:'Kode: pesan'}}; kode Unauthorized = role tidak cukup."""

mcp = FastMCP(
    "gov3sdi",
    instructions=INSTRUCTIONS,
    stateless_http=True,
    json_response=True,
    host=SETTINGS.host,
    port=SETTINGS.port,
    streamable_http_path="/mcp",
)


# ---------------------------------------------------------------- identitas & sesi

def ident(ctx: Context) -> Identity:
    return resolve(headers_from_ctx(ctx))


async def sess(ctx: Context) -> UserSession:
    return await CLIENT.session(ident(ctx))


def err(e: Exception) -> dict:
    if isinstance(e, (IdentityDenied, BecikError)):
        return e.as_dict()
    log.exception("tool gagal")
    return {"ok": False, "error": e.__class__.__name__, "message": str(e)}


async def fetch_file(file: dict) -> tuple[str, bytes]:
    """file = {name, base64} atau {name?, url}. Kembalikan (nama, isi)."""
    if not isinstance(file, dict):
        raise BecikError("FILE_INVALID", "file harus objek {name, base64} atau {url}")
    name = str(file.get("name") or "").strip()
    if file.get("base64"):
        try:
            return (name or "berkas.bin"), base64.b64decode(file["base64"], validate=False)
        except Exception as e:  # noqa: BLE001
            raise BecikError("FILE_INVALID", f"base64 tidak valid: {e}")
    if file.get("url"):
        url = str(file["url"])
        async with httpx.AsyncClient(timeout=SETTINGS.http_timeout, follow_redirects=True) as c:
            r = await c.get(url)
        if r.status_code != 200:
            raise BecikError("FILE_FETCH_FAILED", f"GET {url} → HTTP {r.status_code}")
        if len(r.content) > SETTINGS.max_download:
            raise BecikError("FILE_TOO_LARGE", f"{len(r.content)} byte > batas {SETTINGS.max_download}")
        return (name or url.rsplit("/", 1)[-1].split("?")[0] or "berkas.bin"), r.content
    raise BecikError("FILE_INVALID", "file butuh base64 atau url")


# ---------------------------------------------------------------- eksekutor generik

async def run_cmd(s: UserSession, mvc: str, cmd: str, *, app: str | None = None, id: Any = None,
                  scroll: Any = None, data: Any = None, fields: dict | None = None, query: dict | None = None,
                  file: dict | None = None, method: str | None = None, validate: bool = True) -> dict:
    app = app or SETTINGS.app
    spec: dict = {}
    if app == SETTINGS.app:
        # spec katalog dipakai untuk method & segmen GET walau validasi dimatikan (sdi_call); hanya validasi yang opsional
        if validate:
            try:
                spec, missing = catalog.validate(mvc, cmd, {"id": id, "scroll": scroll, "data": data, "fields": fields or {}, "query": query or {}, "file": file})
            except KeyError as e:
                known = list(catalog.get(mvc)["cmds"]) if mvc in catalog.mvcs() else []
                return {"ok": False, "error": "CMD_UNKNOWN", "message": f"cmd '{e.args[0]}' tidak ada di katalog {mvc}", "cmd_tersedia": known}
            if missing:
                return {"ok": False, "error": "MISSING_VARS", "message": f"variabel wajib belum diisi untuk {mvc}.{cmd}: {', '.join(missing)}", "wajib": spec["wajib"], "opsional": spec["opsional"]}
        elif mvc in catalog.mvcs():
            spec = catalog.get(mvc)["cmds"].get(cmd) or {}
    m = (method or spec.get("method") or ("POST" if (data is not None or fields or file) else "GET")).upper()
    if m == "GET":
        # Segmen rute phpVB: {cmd}/{id} atau {cmd}/{scroll}/{id}. `scroll` dianggap ada bila tercatat di vars (generator)
        # ATAU di wajib/opsional kurasi (CMD_UMUM table: 20 MVC tak terdeteksi generator) → tabel selalu 3 segmen (default scroll 1, id 0).
        segmen = set(spec.get("vars", [])) | {v for v in (spec.get("wajib", []) + spec.get("opsional", [])) if v in ("id", "scroll")}
        sc = scroll if scroll is not None else (1 if "scroll" in segmen else None)
        idv = id if id is not None else (0 if (sc is not None or "id" in segmen) else None)
        path = CLIENT.get_path(mvc, cmd, id=idv, scroll=sc, app=app)
        return await CLIENT.call(s, "GET", path, params=query or None)
    body: dict = {"cmd": cmd}
    body.update(fields or {})
    if id is not None and "id" not in body:
        body["id"] = id
    if data is not None:
        body["data"] = data
    path = f"{app}/{mvc}"
    if file:
        name, content = await fetch_file(file)
        form = {k: (json.dumps(v) if isinstance(v, (dict, list)) else str(v)) for k, v in body.items()}
        return await CLIENT.call(s, "POST", path, form=form, files={str(file.get("field") or "file"): (name, content)}, params=query or None)
    return await CLIENT.call(s, "POST", path, json_body=body, params=query or None)


# ---------------------------------------------------------------- tool per MVC

def _make_mvc_tool(mvc: str):
    async def tool(
        ctx: Context,
        cmd: str,
        id: int | str | None = None,
        scroll: int | str | None = None,
        data: Any = None,
        fields: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
        file: dict[str, Any] | None = None,
        method: str | None = None,
    ) -> dict:
        try:
            s = await sess(ctx)
            out = await run_cmd(s, mvc, cmd, id=id, scroll=scroll, data=data, fields=fields, query=query, file=file, method=method)
            audit.info(json.dumps({"ev": "cmd", "user": fp(s.identity.email or s.identity.cookie), "session": s.identity.session_id, "mvc": mvc, "cmd": cmd, "ok": out.get("ok"), "http": out.get("http_status")}))
            return out
        except Exception as e:  # noqa: BLE001
            return err(e)

    tool.__name__ = f"sdi_{mvc}"
    return tool


# MVC yang tidak dibuatkan tool generik (dilayani tool komposit; komponen kueri tidak disertakan dalam rilis publik)
MVC_TANPA_TOOL_GENERIK = {"kueri"}
for _mvc in catalog.mvcs():
    if _mvc in MVC_TANPA_TOOL_GENERIK:
        continue
    mcp.tool(name=f"sdi_{_mvc}", description=catalog.tool_description(_mvc))(_make_mvc_tool(_mvc))

from . import tools_meta  # noqa: E402,F401  — mendaftarkan tool komposit ke `mcp`


# ---------------------------------------------------------------- ASGI: bearer + header per request

class GateMiddleware(BaseHTTPMiddleware):
    EXEMPT = {"/health"}

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.EXEMPT:
            return await call_next(request)
        if not bearer_ok(request.headers.get("authorization")):
            audit.info(json.dumps({"ev": "gate", "path": request.url.path, "bearer_fp": fp((request.headers.get("authorization") or "")[7:]), "hasil": "deny:BEARER"}))
            return JSONResponse(status_code=401, content={"error": "unauthorized", "error_description": "Authorization: Bearer <token> wajib dan harus cocok GOV3SDI_BEARER_TOKENS."})
        token = current_headers.set({k: v for k, v in request.headers.items()})
        try:
            return await call_next(request)
        finally:
            current_headers.reset(token)


async def health(request: Request) -> JSONResponse:
    return JSONResponse({
        "status": "ok", "service": "gov3sdi", "version": __version__,
        "becik": SETTINGS.becik_url, "app": SETTINGS.app,
        "tools": len(catalog.mvcs()) - len(MVC_TANPA_TOOL_GENERIK) + len(tools_meta.META_TOOLS),
        "identity": "X-Gov3-Session + X-Gov3-User (venue) | X-Gov2-Session (personal)" + (" | dev_user" if SETTINGS.dev_user else ""),
        "venue_secret": bool(SETTINGS.venue_secret), "agen_secret": bool(SETTINGS.agen_secret),
        "bearer_tokens": len(SETTINGS.bearer_tokens), **STORE.stats(),
    })


def build_app():
    app = mcp.streamable_http_app()
    app.router.routes.insert(0, Route("/health", health, methods=["GET"]))
    app.add_middleware(GateMiddleware)
    return app
