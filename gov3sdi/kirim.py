"""Klien tujuan pengiriman hasil kueri: kambing (Nextcloud WebDAV + OCS share) dan lebah (Redmine REST).

Dipakai tools kueri.sdi_kueri_kirim. Tidak ada identitas per pengguna di sini: kambing memakai akun
instansi/default dari env, lebah memakai API key layanan (+ X-Redmine-Switch-User bila diaktifkan).
Semua kegagalan dibungkus KirimError(kode, pesan) supaya agen bisa menawarkan jalur lain (E.10).
"""
from __future__ import annotations

import base64
import json
import re
from typing import Any
from urllib.parse import quote

import httpx

from .config import SETTINGS


class KirimError(Exception):
    def __init__(self, code: str, msg: str, body: Any = None):
        super().__init__(f"{code}: {msg}")
        self.code, self.msg, self.body = code, msg, body

    def as_dict(self) -> dict:
        d = {"ok": False, "error": self.code, "message": self.msg}
        if self.body is not None:
            d["body"] = self.body
        return d


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=SETTINGS.http_timeout, verify=SETTINGS.verify_tls, follow_redirects=False)


# ---------------------------------------------------------------- kambing (Nextcloud)

class Kambing:
    def __init__(self, user: str, password: str, url: str | None = None):
        self.url = (url or SETTINGS.kambing_url).rstrip("/")
        self.user = user
        self.auth = (user, password)
        if not self.url or not user:
            raise KirimError("KAMBING_TIDAK_DIKONFIGURASI", "GOV3SDI_KAMBING_URL / GOV3SDI_KAMBING_USER kosong — pengiriman ke kambing dimatikan; tawarkan tiket lebah")

    @classmethod
    def untuk(cls, portal: str | None) -> tuple["Kambing", str, bool]:
        """Akun kambing = satu per instansi, nama akun = slug instansi (kabupaten: GOV3SDI_KAMBING_USER, mis. `instansi-contoh`;
        OPD: peta GOV3SDI_KAMBING_AKUN {portal: {user, pass}}). OPD tanpa akun → akun kabupaten (fallback).
        Kembalikan (klien, keterangan_akun, akun_milik_instansi)."""
        akun = SETTINGS.kambing_akun.get(portal or "") if portal else None
        if isinstance(akun, dict) and akun.get("user"):
            return cls(str(akun["user"]), str(akun.get("pass") or ""), akun.get("url")), f"akun instansi {akun['user']}", True
        return cls(SETTINGS.kambing_user, SETTINGS.kambing_pass), f"akun kabupaten {SETTINGS.kambing_user}" + (f" (OPD {portal} belum punya akun)" if portal else ""), portal is None

    def _dav(self, path: str) -> str:
        return f"{self.url}/remote.php/dav/files/{quote(self.user)}/" + "/".join(quote(p) for p in path.strip("/").split("/"))

    async def _mkcol(self, c: httpx.AsyncClient, folder: str) -> None:
        bagian = [p for p in folder.strip("/").split("/") if p]
        for i in range(1, len(bagian) + 1):
            r = await c.request("MKCOL", self._dav("/".join(bagian[:i])), auth=self.auth)
            if r.status_code not in (201, 405):  # 405 = sudah ada
                raise KirimError("KAMBING_GAGAL", f"MKCOL {'/'.join(bagian[:i])} → HTTP {r.status_code}", r.text[:300])

    async def unggah(self, path: str, content: bytes, content_type: str = "application/octet-stream") -> dict:
        """PUT berkas (folder induk dibuat bila perlu). Kembalikan {path, bytes, url_webdav}."""
        folder, _, _ = path.rpartition("/")
        try:
            async with _client() as c:
                if folder:
                    await self._mkcol(c, folder)
                r = await c.put(self._dav(path), content=content, auth=self.auth, headers={"Content-Type": content_type})
                if r.status_code not in (200, 201, 204):
                    raise KirimError("KAMBING_GAGAL", f"PUT {path} → HTTP {r.status_code}", r.text[:300])
        except httpx.HTTPError as e:
            raise KirimError("KAMBING_TIDAK_TERJANGKAU", f"gagal menghubungi kambing {self.url}: {e.__class__.__name__}: {e}")
        return {"path": path, "bytes": len(content), "url_webdav": self._dav(path), "akun": self.user}

    async def _share(self, data: dict) -> dict:
        url = f"{self.url}/ocs/v2.php/apps/files_sharing/api/v1/shares?format=json"
        try:
            async with _client() as c:
                r = await c.post(url, data=data, auth=self.auth, headers={"OCS-APIRequest": "true", "Accept": "application/json"})
        except httpx.HTTPError as e:
            raise KirimError("KAMBING_TIDAK_TERJANGKAU", f"gagal menghubungi kambing {self.url}: {e.__class__.__name__}: {e}")
        try:
            body = r.json()
        except ValueError:
            body = {"text": r.text[:300]}
        d = ((body.get("ocs") or {}).get("data")) if isinstance(body, dict) else None
        if r.status_code != 200 or not isinstance(d, dict):
            raise KirimError("KAMBING_SHARE_GAGAL", f"share {data.get('shareType')} {data.get('path')} → HTTP {r.status_code}", body)
        return d

    async def bagikan_publik(self, path: str, expire_date: str = "") -> dict:
        data = {"path": "/" + path.strip("/"), "shareType": 3, "permissions": 1}
        if expire_date:
            data["expireDate"] = expire_date
        d = await self._share(data)
        return {"url": d.get("url"), "share_id": d.get("id"), "token": d.get("token")}

    async def bagikan_ke(self, path: str, login: str) -> dict:
        d = await self._share({"path": "/" + path.strip("/"), "shareType": 0, "shareWith": login, "permissions": 1})
        return {"share_id": d.get("id"), "dibagikan_ke": login}


# ---------------------------------------------------------------- lebah (Redmine)

class Lebah:
    """Klien Redmine yang SELALU bertindak atas nama pengguna kancil (X-Redmine-Switch-User + key admin).
    Tidak ada mode akun layanan: tanpa login pengguna → tidak bisa menulis."""

    def __init__(self, switch_user: str):
        self.url = SETTINGS.lebah_url
        self.key = SETTINGS.lebah_admin_key
        if not self.url or not self.key:
            raise KirimError("LEBAH_TIDAK_DIKONFIGURASI", "GOV3SDI_LEBAH_URL / GOV3SDI_LEBAH_ADMIN_KEY kosong — pengiriman ke lebah dimatikan")
        if not (switch_user or "").strip():
            raise KirimError("LEBAH_PENGGUNA_TIDAK_ADA", "login lebah pengguna tidak diketahui — tidak ada akun layanan untuk menulis atas nama orang lain")
        self.switch_user = switch_user.strip()
        self.headers = {"X-Redmine-API-Key": self.key, "Accept": "application/json", "X-Redmine-Switch-User": self.switch_user}

    @classmethod
    async def untuk(cls, email: str) -> "Lebah":
        """Cari login Redmine dari email pengguna kancil (key admin), lalu klien yang berimpersonasi login itu."""
        if not SETTINGS.lebah_url or not SETTINGS.lebah_admin_key:
            raise KirimError("LEBAH_TIDAK_DIKONFIGURASI", "GOV3SDI_LEBAH_URL / GOV3SDI_LEBAH_ADMIN_KEY kosong — pengiriman ke lebah dimatikan")
        email = (email or "").strip().lower()
        if not email:
            raise KirimError("LEBAH_PENGGUNA_TIDAK_ADA", "email pengguna kancil tidak ada di sesi")
        try:
            async with _client() as c:
                r = await c.get(f"{SETTINGS.lebah_url}/users.json", params={"name": email, "limit": 10, "status": 1},
                                headers={"X-Redmine-API-Key": SETTINGS.lebah_admin_key, "Accept": "application/json"})
        except httpx.HTTPError as e:
            raise KirimError("LEBAH_TIDAK_TERJANGKAU", f"gagal menghubungi lebah {SETTINGS.lebah_url}: {e.__class__.__name__}: {e}")
        if r.status_code != 200:
            raise KirimError("LEBAH_GAGAL", f"GET /users.json → HTTP {r.status_code} (key admin tidak sah?)", r.text[:300])
        try:
            users = (r.json() or {}).get("users") or []
        except ValueError:
            users = []
        login = next((str(u.get("login")) for u in users if str(u.get("mail", "")).lower() == email or str(u.get("login", "")).lower() == email), None)
        if not login:
            raise KirimError("LEBAH_PENGGUNA_TIDAK_ADA", f"{email} belum terdaftar/aktif di lebah — minta admin lebah membuat akun & menjadikannya anggota proyek home instansi (lihat #11017)")
        return cls(login)

    async def _req(self, method: str, path: str, *, json_body: Any = None, content: bytes | None = None, params: dict | None = None, ok=(200, 201, 204)) -> Any:
        h = dict(self.headers)
        if content is not None:
            h["Content-Type"] = "application/octet-stream"
        try:
            async with _client() as c:
                r = await c.request(method, f"{self.url}{path}", headers=h, json=json_body, content=content, params=params)
        except httpx.HTTPError as e:
            raise KirimError("LEBAH_TIDAK_TERJANGKAU", f"gagal menghubungi lebah {self.url}: {e.__class__.__name__}: {e}")
        if r.status_code == 404:
            return None
        if r.status_code in (403, 412):
            # 412 = login switch-user tidak dikenal/nonaktif; 403 = bukan anggota proyek / role tidak boleh
            raise KirimError("LEBAH_BUKAN_ANGGOTA", f"{self.switch_user} tidak boleh {method} {path} di lebah (HTTP {r.status_code}): belum anggota proyek home instansi atau role tidak mengizinkan — minta admin proyek menambahkan", r.text[:300])
        if r.status_code not in ok:
            try:
                body = r.json()
            except ValueError:
                body = r.text[:300]
            raise KirimError("LEBAH_GAGAL", f"{method} {path} → HTTP {r.status_code}", body)
        if r.status_code == 204 or not r.content:
            return {}
        try:
            return r.json()
        except ValueError:
            return {"text": r.text[:300]}

    async def proyek(self, identifier: str) -> dict | None:
        out = await self._req("GET", f"/projects/{quote(identifier)}.json")
        return (out or {}).get("project") if isinstance(out, dict) else None

    async def pilih_proyek(self, portal: str | None, default: str | None = None) -> tuple[dict, str]:
        """Proyek instansi (pola) bila ada, selain itu default. Kembalikan (proyek, sumber)."""
        if portal and "{portal}" in SETTINGS.lebah_proyek_pola:
            ident = SETTINGS.lebah_proyek_pola.format(portal=portal)
            p = await self.proyek(ident)
            if p:
                return p, f"proyek instansi {ident}"
        ident = default or SETTINGS.lebah_proyek
        p = await self.proyek(ident)
        if not p:
            raise KirimError("LEBAH_PROYEK_TIDAK_ADA", f"proyek lebah '{ident}' tidak ditemukan / tidak bisa diakses API key")
        return p, f"proyek default {ident}"

    async def tracker_id(self, nama: str) -> int | None:
        out = await self._req("GET", "/trackers.json")
        for t in (out or {}).get("trackers", []) if isinstance(out, dict) else []:
            if str(t.get("name", "")).lower() == nama.lower():
                return int(t["id"])
        return None

    async def unggah(self, filename: str, content: bytes) -> dict:
        out = await self._req("POST", "/uploads.json", content=content, params={"filename": filename}, ok=(201,))
        tok = (out or {}).get("upload", {}).get("token") if isinstance(out, dict) else None
        if not tok:
            raise KirimError("LEBAH_GAGAL", "uploads.json tidak mengembalikan token", out)
        return {"token": tok, "filename": filename}

    async def komentar(self, issue_id: int, notes: str, uploads: list[dict] | None = None) -> dict:
        body = {"issue": {"notes": notes}}
        if uploads:
            body["issue"]["uploads"] = uploads
        await self._req("PUT", f"/issues/{int(issue_id)}.json", json_body=body, ok=(200, 204))
        out = await self._req("GET", f"/issues/{int(issue_id)}.json", params={"include": "journals"})
        j = ((out or {}).get("issue") or {}).get("journals") or [] if isinstance(out, dict) else []
        jid = j[-1].get("id") if j else None
        return {"issue_id": int(issue_id), "journal_id": jid, "url": f"{self.url}/issues/{int(issue_id)}" + (f"#note-{len(j)}" if j else "")}

    async def tiket_baru(self, project_id: int | str, subject: str, description: str, tracker_id: int | None = None, uploads: list[dict] | None = None, extra: dict | None = None) -> dict:
        issue: dict = {"project_id": project_id, "subject": subject[:255], "description": description}
        if tracker_id:
            issue["tracker_id"] = tracker_id
        if uploads:
            issue["uploads"] = uploads
        issue.update(extra or {})
        out = await self._req("POST", "/issues.json", json_body={"issue": issue}, ok=(201,))
        i = (out or {}).get("issue") or {} if isinstance(out, dict) else {}
        if not i.get("id"):
            raise KirimError("LEBAH_GAGAL", "issues.json tidak mengembalikan id", out)
        return {"issue_id": int(i["id"]), "url": f"{self.url}/issues/{int(i['id'])}", "subject": i.get("subject")}

    async def berkas_proyek(self, project_id: int | str, token: str, filename: str, description: str = "") -> dict:
        await self._req("POST", f"/projects/{quote(str(project_id))}/files.json", json_body={"file": {"token": token, "filename": filename, "description": description[:255]}}, ok=(201, 204))
        return {"url": f"{self.url}/projects/{project_id}/files", "filename": filename}


# ---------------------------------------------------------------- textile

def textile_tabel(kolom: list[str], baris: list[list], maks: int = 50) -> str:
    def sel(v: Any) -> str:
        s = "" if v is None else str(v)
        return s.replace("|", "¦").replace("\n", " ")
    out = ["|_. " + " |_. ".join(sel(k) for k in kolom) + " |"]
    for r in baris[:maks]:
        out.append("| " + " | ".join(sel(v) for v in r) + " |")
    if len(baris) > maks:
        out.append(f"\n_(ditampilkan {maks} dari {len(baris)} baris; selengkapnya di lampiran)_")
    return "\n".join(out)


def slug(s: str, maks: int = 60) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", (s or "").strip()).strip("_").lower()
    return (s or "hasil")[:maks]


def b64(content: bytes) -> str:
    return base64.b64encode(content).decode()


def dumps(v: Any) -> str:
    return json.dumps(v, ensure_ascii=False, default=str)
