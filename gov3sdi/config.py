"""Konfigurasi dari environment (lihat berkas contoh env (tidak disertakan))."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env(name: str, default: str = "") -> str:
    return (os.environ.get(name) or default).strip()


def _list(name: str) -> list[str]:
    return [x.strip() for x in _env(name).split(",") if x.strip()]


def _json(name: str) -> dict:
    raw = _env(name)
    if not raw:
        return {}
    try:
        import json
        v = json.loads(raw)
        return v if isinstance(v, dict) else {}
    except ValueError:
        return {}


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
    # Slug kabupaten (nama folder kambing / pola proyek lebah)
    kabupaten: str = field(default_factory=lambda: _env("GOV3SDI_KABUPATEN", "kukar"))

    # --- kueri kustom (tool sdi_kueri; komponen kueri (tidak disertakan dalam rilis publik), uji #11008 E)
    # Ambang "hasil besar": lebih dari N baris ATAU lebih dari M kolom → pratinjau + hasil_id (bukan tabel penuh di percakapan)
    kueri_ambang_baris: int = field(default_factory=lambda: int(_env("GOV3SDI_KUERI_AMBANG_BARIS", "50")))
    kueri_ambang_kolom: int = field(default_factory=lambda: int(_env("GOV3SDI_KUERI_AMBANG_KOLOM", "12")))
    kueri_pratinjau: int = field(default_factory=lambda: int(_env("GOV3SDI_KUERI_PRATINJAU", "10")))
    # Umur hasil kueri di memori (detik) untuk sdi_kueri_kirim
    kueri_simpan_detik: int = field(default_factory=lambda: int(_env("GOV3SDI_KUERI_SIMPAN_DETIK", "1800")))

    # --- kambing (Nextcloud): tujuan berkas hasil besar. Satu akun per instansi, nama akun = slug instansi:
    # kabupaten = GOV3SDI_KAMBING_USER (mis. instansi-contoh); OPD = JSON {"<portal_opd>": {"user": "<slug>", "pass": "..."}}; OPD tanpa akun → akun kabupaten.
    kambing_url: str = field(default_factory=lambda: _env("GOV3SDI_KAMBING_URL").rstrip("/"))
    kambing_user: str = field(default_factory=lambda: _env("GOV3SDI_KAMBING_USER", "instansi-contoh"))
    kambing_pass: str = field(default_factory=lambda: _env("GOV3SDI_KAMBING_PASS"))
    kambing_akun: dict = field(default_factory=lambda: _json("GOV3SDI_KAMBING_AKUN"))
    # Peta email pengguna kancil → login Nextcloud (share berkas non-Terbuka ke penanya). JSON {"email": "login"}.
    kambing_pengguna: dict = field(default_factory=lambda: _json("GOV3SDI_KAMBING_PENGGUNA"))
    kambing_folder: str = field(default_factory=lambda: _env("GOV3SDI_KAMBING_FOLDER", "SDI").strip("/"))

    # --- lebah (Redmine): komentar tiket / berkas proyek / tiket baru / tiket spek MVC.
    # TIDAK ada akun layanan: setiap tulisan SELALU atas nama pengguna kancil (X-Redmine-Switch-User, pola mcp_lebah_hitl #10734),
    # jadi butuh key ADMIN Redmine; pengguna harus sudah terdaftar di lebah dan anggota proyek home instansinya (403 → LEBAH_BUKAN_ANGGOTA).
    lebah_url: str = field(default_factory=lambda: _env("GOV3SDI_LEBAH_URL").rstrip("/"))
    lebah_admin_key: str = field(default_factory=lambda: _env("GOV3SDI_LEBAH_ADMIN_KEY"))
    # Home project instansi di lebah = SLUG instansi (satu konvensi dengan akun kambing): kabupaten `instansi-contoh` (lebah.gov3.id/projects/instansi-contoh),
    # OPD = slug OPD lewat pola {portal}; proyek OPD tak ada → lebah_proyek (kabupaten).
    lebah_proyek: str = field(default_factory=lambda: _env("GOV3SDI_LEBAH_PROYEK", "instansi-contoh"))
    lebah_proyek_pola: str = field(default_factory=lambda: _env("GOV3SDI_LEBAH_PROYEK_POLA", "{portal}"))
    # Proyek tiket development (tujuan=mvc) — proyek SDI, bukan home instansi; kosong = jatuh ke proyek instansi/default
    lebah_proyek_dev: str = field(default_factory=lambda: _env("GOV3SDI_LEBAH_PROYEK_DEV", "sdi-instansi-contoh"))
    lebah_tracker_dev: str = field(default_factory=lambda: _env("GOV3SDI_LEBAH_TRACKER_DEV", "Task"))  # proyek sdi/sdi-instansi-contoh hanya punya Task & Support (#11017)

    @property
    def app_base(self) -> str:
        return f"{self.becik_url}/{self.app}"


SETTINGS = Settings()
