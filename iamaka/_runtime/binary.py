from __future__ import annotations

import hashlib
import os
import platform
import stat
import sys
import tempfile
import threading
import urllib.request
from typing import Dict, List, Optional, Tuple

from .errors import ResourceError, Unsupported

_DOWNLOAD_LOCK = threading.Lock()   # 한 프로세스에서 여러 세션이 동시에 첫 실행해도 다운로드는 한 번만

_TRIPLES: Dict[Tuple[str, str], str] = {
    ("darwin", "arm64"): "aarch64-apple-darwin",
    ("darwin", "x86_64"): "x86_64-apple-darwin",
    ("linux", "x86_64"): "x86_64-unknown-linux-gnu",
    ("linux", "arm64"): "aarch64-unknown-linux-gnu",
    ("win32", "x86_64"): "x86_64-pc-windows-msvc",
}


def current_triple() -> str:
    plat = sys.platform
    machine = platform.machine()
    normalized = machine
    if machine in ("arm64", "aarch64"):
        normalized = "arm64"
    elif machine in ("x86_64", "AMD64"):
        normalized = "x86_64"
    triple = _TRIPLES.get((plat, normalized))
    if triple is None:
        raise Unsupported(f"no client binary for platform {plat!r} machine {machine!r}")
    return triple


def verify_sha256(path: str, expected: str) -> None:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual.lower() != expected.lower():
        raise ResourceError(
            f"sha256 mismatch for {path}: expected {expected}, got {actual}",
            retryable=True,
        )


def binary_name(triple: Optional[str] = None) -> str:
    t = triple or ""
    return "client.exe" if t.endswith("windows-msvc") or (not t and sys.platform == "win32") else "client"


def asset_name(triple: str) -> str:
    """릴리스에 올라가는 자산 이름: client-<triple>[.exe]."""
    return f"client-{triple}.exe" if triple.endswith("windows-msvc") else f"client-{triple}"


def cached_binary(triple: str) -> str:
    """다운로드한 바이너리를 두는 캐시 경로(cache_root/bin/<triple>/client[.exe])."""
    return os.path.join(cache_root(), "bin", triple, binary_name(triple))


def _http_get(url: str, timeout: float = 120.0) -> bytes:
    req = urllib.request.Request(url, headers={"user-agent": "iamaka-binary-fetch"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (https release URL)
        return resp.read()


def _parse_sha256sums(text: str, want_asset: str) -> Optional[str]:
    """``<sha256>  <asset>`` 줄들에서 해당 자산의 sha 를 찾는다(경로 접두사는 무시)."""
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        sha, name = parts[0], parts[-1].lstrip("*")   # 바이너리 모드('*파일') 접두사 제거
        if os.path.basename(name) == want_asset:
            return sha.lower()
    return None


def download_binary(triple: str, repo: str, tag: str, timeout: float = 300.0) -> str:
    """릴리스에서 ``triple`` 용 client 바이너리를 받아 캐시에 두고 경로를 돌려준다.

    - ``https://github.com/<repo>/releases/download/<tag>/`` 아래의 ``SHA256SUMS`` 로 무결성 검증.
    - 이미 받아 둔 게 sha 와 맞으면 다시 받지 않는다.
    - 한 프로세스 내 동시 호출은 락으로 직렬화(풀이 세션 수백 개를 한꺼번에 열어도 1회만 내려받음).
    """
    dest = cached_binary(triple)
    base = f"https://github.com/{repo}/releases/download/{tag}"
    asset = asset_name(triple)
    with _DOWNLOAD_LOCK:
        try:
            sums = _http_get(f"{base}/SHA256SUMS", timeout=timeout).decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if os.path.isfile(dest):
                return dest   # 네트워크가 끊겨도 캐시가 있으면 그걸 쓴다
            raise ResourceError(f"could not fetch SHA256SUMS from {base}: {e}", retryable=True) from e
        expected = _parse_sha256sums(sums, asset)
        if expected is None:
            raise ResourceError(
                f"release {tag} has no {asset} in SHA256SUMS — 이 플랫폼({triple}) 바이너리가 아직 릴리스에 없음. "
                "IAMAKA_BINARY 로 직접 지정하거나 릴리스 빌드를 기다리세요.", retryable=True)
        if os.path.isfile(dest):
            try:
                verify_sha256(dest, expected)
                return dest
            except ResourceError:
                pass   # 손상/구버전 → 다시 받음
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        data = _http_get(f"{base}/{asset}", timeout=timeout)
        actual = hashlib.sha256(data).hexdigest()
        if actual.lower() != expected:
            raise ResourceError(f"sha256 mismatch for downloaded {asset}: expected {expected}, got {actual}",
                                retryable=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(dest), prefix=".client-", suffix=".part")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            if not triple.endswith("windows-msvc"):
                os.chmod(tmp, os.stat(tmp).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            os.replace(tmp, dest)   # 원자적 교체 — 동시 프로세스 안전
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        return dest


def resolve_binary(package_dir: Optional[str] = None, sha256: Optional[str] = None) -> str:
    tried: List[str] = []
    env_path = os.environ.get("IAMAKA_BINARY")
    if env_path:
        tried.append(env_path)
        if os.path.isabs(env_path) and os.path.isfile(env_path):
            return env_path
    if package_dir is not None:
        triple = current_triple()
        binary_name = "client.exe" if sys.platform == "win32" else "client"
        candidate = os.path.join(package_dir, "bin", triple, binary_name)
        tried.append(candidate)
        if os.path.isfile(candidate):
            if sha256 is not None:
                verify_sha256(candidate, sha256)
            return candidate
    listed = ", ".join(tried) if tried else "(none)"
    raise ResourceError(f"could not resolve a client binary, tried: {listed}", retryable=True)


def cache_root() -> str:
    override = os.environ.get("IAMAKA_CACHE_DIR")
    if override:
        return override
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return os.path.join(xdg, "iamaka")
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return os.path.join(local_app_data, "iamaka")
        return os.path.join(os.path.expanduser("~"), "AppData", "Local", "iamaka")
    return os.path.join(os.path.expanduser("~"), ".cache", "iamaka")
