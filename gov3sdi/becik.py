"""Klien portal phpVB (becik) yang meniru browser per pengguna.

Konvensi transport framework phpVB v5.1.x (core/init/route.php, core/init/index.php,
public/index.php) yang dipakai di sini:

* Respons JSON hanya bila header `Accept` DIAWALI `application/json`; selain itu HTML.
* GET  {base}/{mvc}/{cmd}[/{id}] atau {base}/{mvc}/{cmd}/{scroll}/{id}  -> controller::$cmd($vars)
  Segmen kedua setelah cmd = `id`, jadi `table/{scroll}` tanpa id akan menaruh scroll di id:
  selalu kirim 3 segmen `/{cmd}/{scroll}/{id}` (id 0 = tanpa induk).
* POST {base}/{mvc} body JSON {"cmd": "...", ...} -> controller::$cmd($_POST) (payload utuh).
  Multipart (form-data) juga diterima: field `cmd` + berkas ($_FILES).
* Sesi = cookie `Gov2Session` (JWT HS256 kunci publickey server). Server MENERBITKAN ULANG
  cookie pada banyak panggilan (sesSave: setRememberId, filter, konteks) — jadi Set-Cookie
  balasan wajib disimpan (jar per pengguna). `PHPSESSID` (session_start di public/index.php)
  menyimpan filter pencarian ($_SESSION) — ikut disimpan.
* Belum login / cookie kedaluwarsa -> 401 JSON {class:'is-danger', notification:'NotLogin: ...'}
  -> klien menukar sesi baru lewat /sdi/agen (mode venue) lalu mengulang sekali.
* Halaman `index` merender HTML — bukan tool; `autoFillTagging()`/`syncRole()` berjalan di
  konstruktor controller sehingga setiap panggilan JSON sudah memperbarui konteks OPD/role.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
import threading
import time
from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from typing import Any

import httpx
import jwt

from .config import SETTINGS
from .identity import Identity, IdentityDenied

log = logging.getLogger("gov3sdi.becik")
audit = logging.getLogger("gov3sdi.audit")

JSON_ACCEPT = "application/json, text/plain, */*"


class BecikError(Exception):
    def __init__(self, code: str, msg: str, status: int = 0, body: Any = None):
        super().__init__(f"{code}: {msg}")
        self.code, self.msg, self.status, self.body = code, msg, status, body

    def as_dict(self) -> dict:
        d = {"ok": False, "error": self.code, "message": self.msg}
        if self.status:
            d["http_status"] = self.status
        if self.body is not None:
            d["body"] = self.body
        return d


@dataclass
class UserSession:
    """Satu 'browser' untuk satu pengguna: cookie jar + info member."""
    key: str
    identity: Identity
    cookies: dict[str, str] = field(default_factory=dict)
    member: dict = field(default_factory=dict)
    csrf: str = ""
    created: float = field(default_factory=time.time)
    last_used: float = field(default_factory=time.time)
    exchanges: int = 0

    def cookie_header(self) -> str:
        return "; ".join(f"{k}={v}" for k, v in self.cookies.items() if v)

    def absorb(self, response: httpx.Response) -> None:
        """Simpan Set-Cookie balasan (Gov2Session diterbitkan ulang, PHPSESSID, penghapusan)."""
        for raw in response.headers.get_list("set-cookie"):
            name, sep, rest = raw.partition("=")
            if not sep:
                continue
            value, _, attrs = rest.partition(";")
            name, value = name.strip(), value.strip()
            expired = False
            for a in attrs.split(";"):
                k, _, v = a.strip().partition("=")
                if k.lower() == "expires":
                    try:
                        expired = parsedate_to_datetime(v.strip()).timestamp() < time.time()
                    except Exception:  # noqa: BLE001
                        pass
                if k.lower() == "max-age":
                    try:
                        expired = expired or int(v) <= 0
                    except ValueError:
                        pass
            if expired or value == "" or value.lower() == "deleted":
                self.cookies.pop(name, None)
            else:
                self.cookies[name] = value

    def claims(self) -> dict:
        """Klaim JWT Gov2Session TANPA verifikasi tanda tangan (hanya untuk ditampilkan)."""
        tok = self.cookies.get("Gov2Session")
        if not tok:
            return {}
        try:
            return jwt.decode(tok, options={"verify_signature": False, "verify_exp": False})
        except Exception:  # noqa: BLE001
            return {}


class SessionStore:
    def __init__(self, ttl: int):
        self.ttl = ttl
        self._lock = threading.Lock()
        self._items: dict[str, UserSession] = {}

    def get(self, key: str) -> UserSession | None:
        with self._lock:
            s = self._items.get(key)
            if s and time.time() - s.created > self.ttl:
                self._items.pop(key, None)
                return None
            if s:
                s.last_used = time.time()
            return s

    def put(self, s: UserSession) -> UserSession:
        with self._lock:
            self._items[s.key] = s
            # bersihkan yang sudah basi
            now = time.time()
            for k in [k for k, v in self._items.items() if now - v.created > self.ttl]:
                self._items.pop(k, None)
        return s

    def drop(self, key: str) -> None:
        with self._lock:
            self._items.pop(key, None)

    def stats(self) -> dict:
        with self._lock:
            return {"sessions": len(self._items)}


STORE = SessionStore(SETTINGS.session_ttl)


def _looks_not_login(status: int, body: Any) -> bool:
    """phpVB membalas 401 lewat $doc->responseAuth() untuk SEMUA error konstruktor (NotLogin, Unauthorized role,
    AccessDenied gerbang MVC) — hanya notifikasi "NotLogin: ..." yang berarti sesi ditolak dan layak tukar ulang."""
    if isinstance(body, dict) and body.get("notification"):
        return str(body["notification"]).startswith("NotLogin")
    return status == 401


def _parse_body(response: httpx.Response) -> Any:
    ct = (response.headers.get("content-type") or "").lower()
    text = None
    if "json" in ct:
        try:
            return response.json()
        except ValueError:
            text = response.text
    else:
        text = response.text
    # phpVB kadang membalas JSON tanpa content-type json (mis. echo string)
    t = (text or "").strip()
    if t[:1] in "[{":
        try:
            return json.loads(t)
        except ValueError:
            pass
    # Stage dev: display_errors=1 → notice/deprecated PHP ("<br /><b>Deprecated</b>: ...") mendahului JSON.
    # Ambil JSON pertama yang valid setelah notice, tetapi jangan pada halaman HTML utuh.
    if "<html" not in t[:400].lower():
        for i, ch in enumerate(t):
            if ch in "[{":
                try:
                    obj = json.loads(t[i:])
                except ValueError:
                    break
                if isinstance(obj, (dict, list)):
                    notice = re.sub(r"<[^>]+>", "", t[:i]).strip()
                    if isinstance(obj, dict):
                        obj["_php_notice"] = notice[:300]
                    return obj
                break
    return text


class BecikClient:
    def __init__(self):
        self._client = httpx.AsyncClient(
            timeout=SETTINGS.http_timeout, follow_redirects=False, verify=SETTINGS.verify_tls,
            headers={"User-Agent": SETTINGS.user_agent},
        )
        self._exchange_lock = asyncio.Lock()

    async def aclose(self) -> None:
        await self._client.aclose()

    # ------------------------------------------------------------------ sesi
    async def exchange(self, identity: Identity) -> UserSession:
        """Tukar identitas kancil -> sesi becik lewat POST {app}/agen cmd=sesi (rahasia agen)."""
        if identity.mode == "personal":
            s = UserSession(key=identity.key, identity=identity, cookies={"Gov2Session": identity.cookie})
            s.member = {k: s.claims().get(k) for k in ("id", "account_id", "fullname", "email", "userRole")}
            return STORE.put(s)
        if not SETTINGS.agen_secret:
            raise IdentityDenied("BLOCKED_NO_AGEN_SECRET", "GOV3SDI_AGEN_SECRET kosong — pertukaran sesi becik dimatikan.")
        url = f"{SETTINGS.app_base}/agen"
        payload = {"cmd": "sesi", "email": identity.email, "session": identity.session_id, "klien": "gov3sdi"}
        headers = {"Accept": JSON_ACCEPT, "Content-Type": "application/json", "X-Sdi-Agen-Secret": SETTINGS.agen_secret}
        try:
            r = await self._client.post(url, json=payload, headers=headers)
        except httpx.HTTPError as e:
            raise BecikError("BECIK_UNREACHABLE", f"gagal menghubungi {url}: {e.__class__.__name__}: {e}")
        body = _parse_body(r)
        if r.status_code != 200 or not isinstance(body, dict) or not body.get("token"):
            code = (body or {}).get("error") if isinstance(body, dict) else None
            code = code or f"AGEN_HTTP_{r.status_code}"
            msg = (body or {}).get("message") if isinstance(body, dict) else (body or "")
            audit.info(json.dumps({"ev": "exchange", "user": identity.email, "session": identity.session_id, "hasil": f"deny:{code}"}))
            raise IdentityDenied(f"BLOCKED_{code}".upper().replace("BLOCKED_BLOCKED_", "BLOCKED_"),
                                 f"pertukaran sesi becik untuk {identity.email} ditolak: {msg}")
        s = UserSession(key=identity.key, identity=identity, cookies={"Gov2Session": body["token"]},
                        member=body.get("member") or {}, csrf=body.get("csrf") or "")
        s.exchanges = 1
        audit.info(json.dumps({"ev": "exchange", "user": identity.email, "session": identity.session_id,
                               "uid": s.member.get("id"), "role": s.member.get("role"), "hasil": "allow"}))
        return STORE.put(s)

    async def session(self, identity: Identity, fresh: bool = False) -> UserSession:
        s = None if fresh else STORE.get(identity.key)
        if s is not None:
            return s
        async with self._exchange_lock:
            s = None if fresh else STORE.get(identity.key)
            if s is None:
                s = await self.exchange(identity)
                # pemanasan: konteks menyinkronkan role (syncRole) + tagging OPD ke cookie
                if s.identity.mode != "personal":
                    try:
                        await self.call(s, "GET", f"{SETTINGS.app}/index/konteks", retry_login=False)
                    except BecikError as e:
                        log.warning("pemanasan konteks gagal untuk %s: %s", s.identity.fp(), e)
        return s

    # ------------------------------------------------------------------ panggilan
    async def call(self, s: UserSession, method: str, path: str, *, json_body: Any = None,
                   params: dict | None = None, files: dict | None = None, form: dict | None = None,
                   retry_login: bool = True, raw: bool = False) -> dict:
        """Satu panggilan ke portal. path relatif root portal, mis. 'sdi/daftardata/table/1/0'.

        Balasan: {"ok", "http_status", "url", "method", "result"} — result = JSON terurai, teks,
        atau {"download": {...base64}} bila balasan berkas.
        """
        url = f"{SETTINGS.becik_url}/{path.lstrip('/')}"
        headers = {"Accept": JSON_ACCEPT, "X-Requested-With": "XMLHttpRequest"}
        if s.csrf:
            headers["X-Gov2-Csrf"] = s.csrf
        ck = s.cookie_header()
        if ck:
            headers["Cookie"] = ck
        try:
            if method == "GET":
                r = await self._client.get(url, params=params, headers=headers)
            elif files or form is not None:
                r = await self._client.post(url, data=form or {}, files=files, params=params, headers=headers)
            else:
                headers["Content-Type"] = "application/json"
                r = await self._client.post(url, content=json.dumps(json_body or {}), params=params, headers=headers)
        except httpx.HTTPError as e:
            raise BecikError("BECIK_UNREACHABLE", f"{method} {url}: {e.__class__.__name__}: {e}")
        s.absorb(r)
        s.last_used = time.time()

        ct = (r.headers.get("content-type") or "").lower()
        disp = r.headers.get("content-disposition") or ""
        is_file = ("attachment" in disp) or (not raw and ct and not any(x in ct for x in ("json", "text/html", "text/plain", "xml")) and r.status_code == 200)
        if is_file:
            content = r.content
            m = re.search(r'filename="?([^";]+)"?', disp)
            name = m.group(1) if m else path.rsplit("/", 1)[-1]
            if len(content) > SETTINGS.max_download:
                raise BecikError("DOWNLOAD_TOO_LARGE", f"berkas {name} {len(content)} byte melebihi batas {SETTINGS.max_download}; gunakan varian per halaman (csvPerPage/xlsPerPage) atau filter", r.status_code)
            return {"ok": True, "http_status": r.status_code, "url": url, "method": method,
                    "result": {"download": {"filename": name, "content_type": ct, "size": len(content),
                                            "base64": base64.b64encode(content).decode()}}}

        body = _parse_body(r)
        if _looks_not_login(r.status_code, body):
            if retry_login and s.identity.mode != "personal" and s.exchanges < 3:
                log.info("sesi becik %s ditolak (NotLogin) → tukar ulang", s.identity.fp())
                STORE.drop(s.key)
                s2 = await self.session(s.identity, fresh=True)
                s.cookies, s.member, s.csrf, s.exchanges = s2.cookies, s2.member, s2.csrf, s2.exchanges + 1
                return await self.call(s, method, path, json_body=json_body, params=params, files=files, form=form, retry_login=False, raw=raw)
            raise BecikError("NOT_LOGIN", "Portal menjawab belum login (cookie ditolak/kedaluwarsa). Mode personal: kirim cookie Gov2Session baru.", r.status_code, body)
        if r.status_code in (301, 302, 303) and "location" in r.headers:
            return {"ok": True, "http_status": r.status_code, "url": url, "method": method,
                    "result": {"redirect": r.headers["location"], "note": "redirect = operasi diterima (pola header Location phpVB)"}}
        if isinstance(body, str) and "<html" in body.lower()[:400]:
            title = re.search(r"<title>(.*?)</title>", body, re.I | re.S)
            snippet = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))[:600]
            return {"ok": r.status_code < 400, "http_status": r.status_code, "url": url, "method": method,
                    "result": {"html": True, "title": (title.group(1).strip() if title else ""), "snippet": snippet,
                               "note": "balasan HTML — cmd ini merender halaman, bukan JSON"}}
        ok = r.status_code < 400
        if isinstance(body, dict) and body.get("class") in ("is-danger", "danger"):
            ok = False
        return {"ok": ok, "http_status": r.status_code, "url": url, "method": method, "result": body}

    # ------------------------------------------------------------------ pembantu
    @staticmethod
    def get_path(mvc: str, cmd: str, id: Any = None, scroll: Any = None, app: str | None = None) -> str:
        """Bangun path GET sesuai rute phpVB `{cmd}[/{id}]` dan `{cmd}/{scroll}/[{id}]`."""
        app = app or SETTINGS.app
        p = f"{app}/{mvc}/{cmd}"
        if scroll is not None:
            # segmen {scroll} biasanya nomor halaman, tetapi beberapa MVC memakainya sebagai kunci (pantau: rinci/{grup}/{slug})
            sc = str(scroll).strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", sc):
                raise BecikError("SCROLL_INVALID", f"segmen scroll tidak valid: {sc[:40]!r} (angka halaman atau kunci [A-Za-z0-9_-])")
            p += f"/{int(sc) if sc.isdigit() else sc}/{id if id not in (None, '') else 0}"
        elif id not in (None, ""):
            p += f"/{id}"
        return p


CLIENT = BecikClient()
