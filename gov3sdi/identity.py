"""Identitas per-panggilan tool.

Rantai (paritas lebah-mcp-user mode venue, #10842):

  browser (login Beo) -> oauth2-proxy -> gov3code (OPENCODE_SERVER_TRUST_FORWARDED_IDENTITY)
     -> server MCP ber-`identity: true` menerima per request:
        Authorization: Bearer <transport>      (gerbang; env GOV3SDI_BEARER_TOKENS)
        X-Gov3-Venue: <rahasia venue>          (opsional; env GOV3SDI_VENUE_SECRET)
        X-Gov3-Session: ses_...                (sesi akar percakapan — audit)
        X-Gov3-User: <email>                   (pemilik sesi; gov3code >= 1.18.14-5)

Mode:
  venue     -> email dari X-Gov3-User; sesi becik dipertukarkan lewat /sdi/agen (rahasia agen).
  personal  -> header X-Gov2-Session = cookie Gov2Session milik pengguna sendiri (uji/laptop).
  dev       -> env GOV3SDI_DEV_USER (email tetap) — hanya pengembangan lokal.

Semua fail-closed: tanpa identitas -> BLOCKED_NO_IDENTITY, tidak ada identitas cadangan.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
from contextvars import ContextVar
from dataclasses import dataclass

from .config import SETTINGS

log = logging.getLogger("gov3sdi.identity")
audit = logging.getLogger("gov3sdi.audit")

H_SESSION = "x-gov3-session"
H_USER = "x-gov3-user"
H_VENUE = "x-gov3-venue"
H_COOKIE = "x-gov2-session"

# Cadangan bila Context tool tidak membawa request (diisi middleware ASGI per request).
current_headers: ContextVar[dict[str, str] | None] = ContextVar("gov3sdi_headers", default=None)


class IdentityDenied(Exception):
    def __init__(self, code: str, msg: str):
        super().__init__(f"{code}: {msg}")
        self.code = code
        self.msg = msg

    def as_dict(self) -> dict:
        return {"ok": False, "error": self.code, "message": self.msg}


@dataclass(frozen=True)
class Identity:
    mode: str            # venue | personal | dev
    email: str           # kosong pada mode personal
    session_id: str      # X-Gov3-Session (audit)
    cookie: str = ""     # mode personal: nilai Gov2Session

    @property
    def key(self) -> str:
        """Kunci penyimpanan sesi becik: email (venue/dev) atau sidik jari cookie (personal)."""
        if self.mode == "personal":
            return "cookie:" + hashlib.sha256(self.cookie.encode()).hexdigest()[:24]
        return "email:" + self.email

    def fp(self) -> str:
        return hashlib.sha256((self.email or self.cookie).encode()).hexdigest()[:8]


def fp(value: str | None) -> str | None:
    return hashlib.sha256(value.encode()).hexdigest()[:8] if value else None


def bearer_ok(authorization: str | None) -> bool:
    """Gerbang transport: Authorization: Bearer <token> harus cocok salah satu GOV3SDI_BEARER_TOKENS."""
    if not SETTINGS.bearer_tokens:
        return False
    if not authorization or not authorization.lower().startswith("bearer "):
        return False
    given = authorization[7:].strip()
    return any(hmac.compare_digest(given, t) for t in SETTINGS.bearer_tokens)


def venue_ok(venue_header: str | None) -> bool:
    if not SETTINGS.venue_secret:
        return True  # venue tidak diwajibkan pada instalasi ini
    return bool(venue_header) and hmac.compare_digest(venue_header.strip(), SETTINGS.venue_secret)


def _norm_email(value: str | None) -> str:
    v = (value or "").strip().lower()
    if not v or "@" not in v or "," in v or any(c.isspace() for c in v):
        return ""
    return v


def resolve(headers: dict[str, str]) -> Identity:
    """Tentukan identitas dari header request pembawa panggilan tool. Raises IdentityDenied."""
    h = {k.lower(): v for k, v in headers.items()}
    cookie = (h.get(H_COOKIE) or "").strip()
    session_id = (h.get(H_SESSION) or "").strip()
    user = _norm_email(h.get(H_USER))

    if cookie:
        # Mode personal: pengguna membawa cookie Gov2Session miliknya sendiri; venue/email diabaikan.
        return Identity(mode="personal", email="", session_id=session_id or "personal", cookie=cookie)

    if not venue_ok(h.get(H_VENUE)):
        raise IdentityDenied(
            "BLOCKED_UNKNOWN_VENUE",
            "Header X-Gov3-Venue tidak cocok dengan rahasia venue server ini — tidak ada fallback identitas.",
        )
    if user and session_id:
        return Identity(mode="venue", email=user, session_id=session_id)

    if SETTINGS.dev_user:
        return Identity(mode="dev", email=_norm_email(SETTINGS.dev_user), session_id=session_id or "dev")

    raise IdentityDenied(
        "BLOCKED_NO_IDENTITY",
        "Butuh X-Gov3-Session DAN X-Gov3-User (email pemilik sesi) dari gov3code >= 1.18.14-5 "
        "dengan OPENCODE_SERVER_TRUST_FORWARDED_IDENTITY=true + OPENCODE_SERVER_FORWARDED_IDENTITY_HEADER "
        "dan entri MCP bertanda identity:true; atau X-Gov2-Session (cookie Gov2Session Anda) untuk mode personal.",
    )


def headers_from_ctx(ctx) -> dict[str, str]:
    """Header dari request pembawa panggilan (per-call), cadangan ContextVar middleware."""
    try:
        req = ctx.request_context.request  # starlette Request (transport streamable HTTP)
        if req is not None and getattr(req, "headers", None) is not None:
            return {k: v for k, v in req.headers.items()}
    except Exception:  # noqa: BLE001 — di luar transport HTTP / konteks tak tersedia
        pass
    return dict(current_headers.get() or {})
