"""Konfigurasi dari environment (lihat berkas contoh env (tidak disertakan))."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _list(name: str) -> list[str]:
    return [x.strip() for x in _env(name).split(",") if x.strip()]


@dataclass
class Settings:
    # Portal target (phpVB). Tanpa trailing slash.
    becik_url: str = field(default_factory=lambda: _env("GOV3SDI_BECIK_URL", "https://portal-sdi-instansi-contoh.go.id"))
    app: str = field(default_factory=lambda: _env("GOV3SDI_APP", "sdi"))
    # Rahasia bersama dengan endpoint pertukaran sesi di app SDI (apps/sdi/agen.php: X-Sdi-Agen-Secret).
    agen_secret: str = field(default_factory=lambda: _env("GOV3SDI_AGEN_SECRET"))
    # Bearer transport MCP (Authorization: Bearer ...) — boleh beberapa, dipisah koma. Kosong = TOLAK semua.
    bearer_tokens: list[str] = field(default_factory=lambda: _list("GOV3SDI_BEARER_TOKENS"))
    # Rahasia venue kedua (header X-Gov3-Venue) — opsional; bila diisi, mode venue wajib membawanya.
    venue_secret: str = field(default_factory=lambda: _env("GOV3SDI_VENUE_SECRET"))
    # Umur sesi becik per pengguna di memori (detik) sebelum dipertukarkan ulang.
    session_ttl: int = field(default_factory=lambda: int(_env("GOV3SDI_SESSION_TTL", "28800")))
    # Batas unduhan yang dikembalikan sebagai base64 (byte).
    max_download: int = field(default_factory=lambda: int(_env("GOV3SDI_MAX_DOWNLOAD", str(5 * 1024 * 1024))))
    http_timeout: float = field(default_factory=lambda: float(_env("GOV3SDI_HTTP_TIMEOUT", "90")))
    host: str = field(default_factory=lambda: _env("GOV3SDI_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(_env("GOV3SDI_PORT", "8230")))
    # Identitas tetap untuk pengembangan lokal (email). JANGAN diset di produksi.
    dev_user: str = field(default_factory=lambda: _env("GOV3SDI_DEV_USER"))
    user_agent: str = field(default_factory=lambda: _env("GOV3SDI_USER_AGENT", "gov3sdi/0.1 (+mcp; kancil)"))
    verify_tls: bool = field(default_factory=lambda: _env("GOV3SDI_VERIFY_TLS", "1") not in ("0", "false", "no"))

    @property
    def app_base(self) -> str:
        return f"{self.becik_url}/{self.app}"


SETTINGS = Settings()
