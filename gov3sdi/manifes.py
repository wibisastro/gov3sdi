"""Tool sdi_manifes — kontrak API satu MVC dari artefak portal (`GET /{app}/{mvc}/artefak/manifes`).

phpVB v5.1.9 menerbitkan manifest tiap MVC (berkas `view/{mvc}/manifest.md`, blok ```json manifest```: per cmd `method`,
`uri`, `wajib[]`, `body` contoh, `balasan`, dan — untuk cmd tulis massal — `baris` {kolom[], wajib[], kelompok, tahun|sumber, ubah_bila}).
Tool ini mengembalikan bagian cmd yang diminta apa adanya: agen meneruskannya sebagai argumen `manifest` ke pengemas
`gov3bulk kemas` (rencana/sdi-impor-opendata.md §2.3) sehingga field wajib/opsional dan bentuk baris payload dibaca dari
kontrak portal, bukan dikodekan di MCP. Cmd `artefak` bukan cmd katalog, karena itu tool generik `sdi_<mvc>` menolaknya
(CMD_UNKNOWN) dan dibutuhkan tool ini. Akses mengikuti authenticate() konstruktor MVC yang bersangkutan.
"""
from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import Context

from .becik import CLIENT
from .config import SETTINGS
from .server import err, mcp, sess
from .tools_meta import META_TOOLS, _reg

APP = SETTINGS.app
KUNCI_RINGKAS = ("method", "uri", "wajib", "ringkas")


def _cmd_spec(spec: Any) -> dict:
    """Bagian cmd apa adanya + normalisasi: wajib/opsional selalu list, method huruf besar."""
    d = dict(spec) if isinstance(spec, dict) else {}
    d["method"] = str(d.get("method") or "GET").upper()
    d["wajib"] = [str(x) for x in (d.get("wajib") or [])]
    d["opsional"] = [str(x) for x in (d.get("opsional") or [])]
    if isinstance(d.get("baris"), dict):
        b = dict(d["baris"])
        b["kolom"] = [str(x) for x in (b.get("kolom") or [])]
        b["wajib"] = [str(x) for x in (b.get("wajib") or [])]
        d["baris"] = b
    return d


def urai_manifes(hasil: dict, mvc: str, cmd: str | None) -> dict:
    """Bentuk balasan tool dari balasan JSON endpoint artefak/manifes (Gov2lib\\Manifest\\Endpoint::sajikan)."""
    data = hasil.get("data") if isinstance(hasil.get("data"), dict) else {}
    cmds = data.get("cmd") if isinstance(data.get("cmd"), dict) else {}
    out: dict[str, Any] = {
        "ok": True, "app": hasil.get("app") or APP, "mvc": hasil.get("mvc") or mvc, "judul": data.get("judul") or hasil.get("judul"),
        "versi": hasil.get("versi"), "skema": hasil.get("skema"), "diubah": hasil.get("diubah"),
        "auth": data.get("auth"), "konteks": data.get("konteks"), "galat": list(hasil.get("galat") or []),
        "url": (hasil.get("url") or {}).get("manifest"),
    }
    if not cmds:
        out["galat"].append("manifest tanpa blok cmd — lengkapi view/{mvc}/manifest.md di portal (phpvb_manifest)")
    if cmd:
        if cmd not in cmds:
            return {"ok": False, "error": "CMD_TIDAK_DI_MANIFES", "mvc": out["mvc"], "cmd": cmd,
                    "message": f"cmd '{cmd}' tidak ada di manifest {out['mvc']} — periksa nama atau lengkapi manifest di portal",
                    "cmd_tersedia": list(cmds), "url": out["url"]}
        out["cmd"] = {cmd: _cmd_spec(cmds[cmd])}
        return out
    out["cmd"] = {k: {kk: vv for kk, vv in _cmd_spec(v).items() if kk in KUNCI_RINGKAS} for k, v in cmds.items()}
    out["pola"] = data.get("pola")
    out["alur"] = list((data.get("alur") or {}).keys()) if isinstance(data.get("alur"), dict) else []
    return out


@_reg("sdi_manifes",
      "Kontrak API satu MVC dari artefak portal (GET /sdi/{mvc}/artefak/manifes; berkas view/{mvc}/manifest.md phpVB v5.1.9). "
      "Tanpa cmd = ringkasan semua cmd (method, uri, wajib, ringkas) + auth/pola/alur; dengan cmd = bagian cmd itu apa adanya: "
      "method, uri, wajib[], opsional[], body (contoh payload), balasan, dan `baris` {kolom[], wajib[], kelompok, tahun|sumber, ubah_bila} untuk cmd tulis "
      "massal (saveWebgrid, saveWebgridKabupaten, produsendata save). Hasil `cmd` diteruskan sebagai argumen `manifest` ke pengemas "
      "gov3bulk kemas (entri massal dari berkas; skill sdi_impor_petakan) — semua field yang diminta endpoint wajib. "
      "Berbeda dari sdi_katalog (hasil pembacaan kode oleh generator): manifest adalah kontrak yang diterbitkan portal itu sendiri.")
async def sdi_manifes(ctx: Context, mvc: str, cmd: str | None = None, app: str | None = None) -> dict:
    try:
        s = await sess(ctx)
        app = (app or APP).strip("/")
        mvc = mvc.strip().strip("/")
        out = await CLIENT.call(s, "GET", f"{app}/{mvc}/artefak/manifes")
        r = out.get("result")
        if not isinstance(r, dict) or not r.get("ok"):
            notif = r.get("notification") if isinstance(r, dict) else None
            kode = "MANIFES_TIDAK_ADA" if (isinstance(r, dict) and r.get("error") == "ManifestNotFound") else "MANIFES_GAGAL"
            return {"ok": False, "error": kode, "mvc": mvc, "http_status": out.get("http_status"),
                    "message": (r.get("message") if isinstance(r, dict) and r.get("message") else notif) or f"portal tidak membalas manifest {app}/{mvc} (versi phpVB < 5.1.9 atau MVC tidak ada)",
                    "balasan": r if not isinstance(r, dict) or len(str(r)) < 2000 else {k: r.get(k) for k in ("error", "message", "notification", "url")}}
        return urai_manifes(r, mvc, cmd)
    except Exception as e:  # noqa: BLE001
        return err(e)


__all__ = ["META_TOOLS", "mcp", "urai_manifes"]
