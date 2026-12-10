from __future__ import annotations

import os
from typing import Any, Callable, Dict, Mapping, Optional, Sequence, Union

import shutil

from ._runtime import Session, Sidecar, Unsupported, IamakaError, connect, current_triple, resolve_binary
from ._runtime.binary import cache_root, cached_binary, download_binary, binary_name

from ._meta import BINARY_VERSION, BUNDLE, CLIENT_VERSION, RELEASE_REPO, RELEASE_TAG, SCHEMA_HASH, SHA256, TARGET
from .types import *
from . import types as _types


def _params(value: Any) -> Dict[str, Any]:
    """Accept either a plain dict or one of the dataclasses in ``types.py``
    (anything with a ``to_dict()``) and return a plain dict for the wire.
    ``None`` becomes ``{}``."""
    if value is None:
        return {}
    to_dict = getattr(value, "to_dict", None)
    if callable(to_dict):
        return to_dict()
    return dict(value)

def binary_path() -> str:
    """client 바이너리 경로. 해석 순서:
    1) IAMAKA_BINARY 환경변수(직접 지정)
    2) 패키지에 번들된 bin/<triple>/client (보통 없음 — 저장소에 커밋 안 함)
    3) 캐시에 이미 받아 둔 것
    4) GitHub 릴리스에서 자기 플랫폼용을 내려받아 캐시(첫 실행 1회, 네트워크 필요)
    """
    if os.environ.get("IAMAKA_BINARY"):
        return resolve_binary()

    triple = current_triple()

    # 2) 패키지 번들(혹시 함께 배포했다면)
    bundled = os.path.join(os.path.dirname(__file__), "bin", triple, binary_name(triple))
    if os.path.isfile(bundled):
        digest = SHA256.get(triple)
        if digest is not None:
            from ._runtime.binary import verify_sha256
            verify_sha256(bundled, digest)
        return bundled

    # 3) 이미 받아 둔 캐시
    cached = cached_binary(triple)
    if os.path.isfile(cached):
        return cached

    # 4) 릴리스에서 다운로드(첫 실행 1회)
    return download_binary(triple, RELEASE_REPO, RELEASE_TAG)


# A profile library ships inside the package (iamaka/_workspace/profiles/,
# captured with `wre sandbox capture`) so AkamaiConfig(profile=...) /
# random_profile=True work out of the box instead of silently falling back
# to the single built-in device. The client binary also writes diagnostics
# under whatever root it's given, so that root must not be the read-only
# package install - it's copied once into the user's cache dir instead,
# and only applied when the caller hasn't already set IAMAKA_ROOT themselves
# (env var, or an explicit env= to open()).
_BUNDLED_PROFILES = os.path.join(os.path.dirname(__file__), "_workspace", "profiles")


def _default_root() -> str:
    root = os.path.join(cache_root(), "workspace")
    dest = os.path.join(root, "profiles")
    try:
        os.makedirs(dest, exist_ok=True)
        for name in os.listdir(_BUNDLED_PROFILES):
            target = os.path.join(dest, name)
            if not os.path.exists(target):
                shutil.copyfile(os.path.join(_BUNDLED_PROFILES, name), target)
    except OSError:
        pass  # best effort - falls back to the single built-in device
    return root


def _merge_env(user_env: Optional[Mapping[str, str]]) -> Dict[str, str]:
    merged = dict(os.environ)
    merged.setdefault("IAMAKA_ROOT", _default_root())
    if user_env:
        merged.update(user_env)
    return merged


class AkamaiClient:
    def __init__(self, sidecar: Sidecar, session: Session, owned: bool = False) -> None:
        self.sidecar = sidecar
        self.session = session
        self.owned = owned
        self._closed = False

    @classmethod
    def open(cls, config: Union["AkamaiConfig", Dict[str, Any], None] = None, binary: Optional[str] = None, args: Sequence[str] = (), env: Optional[Mapping[str, str]] = None, cwd: Optional[str] = None, stderr: str = "ignore", on_event: Optional[Callable[[int, str, dict], None]] = None, check_schema: bool = True, startup_timeout: float = 30.0) -> "AkamaiClient":
        sidecar = connect(
            binary=binary or binary_path(),
            args=args,
            env=_merge_env(env),
            cwd=cwd,
            stderr=stderr,
            on_event=on_event,
            expect_schema_hash=SCHEMA_HASH if check_schema else None,
            startup_timeout=startup_timeout,
        )

        try:
            session = sidecar.open(TARGET, _params(config))
        except BaseException:
            sidecar.close()
            raise

        return cls(sidecar, session, owned=True)

    @classmethod
    def attach(cls, sidecar: Sidecar, config: Union["AkamaiConfig", Dict[str, Any], None] = None) -> "AkamaiClient":
        session = sidecar.open(TARGET, _params(config))
        return cls(sidecar, session, owned=False)

    def info(self, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Info":
        return Info.from_dict(self.session.call("info", {}, deadline=deadline, on_event=on_event))

    def discover(self, params: Union["DiscoverInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Discovered":
        return Discovered.from_dict(self.session.call("discover", _params(params), deadline=deadline, on_event=on_event))

    def solve(self, params: Union["SolveInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Solved":
        return Solved.from_dict(self.session.call("solve", _params(params), deadline=deadline, on_event=on_event))

    def payload(self, params: Union["PayloadInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Payload":
        return Payload.from_dict(self.session.call("payload", _params(params), deadline=deadline, on_event=on_event))

    def post(self, params: Union["PostInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Posted":
        return Posted.from_dict(self.session.call("post", _params(params), deadline=deadline, on_event=on_event))

    def request(self, params: Union["RequestInput", Dict[str, Any]], deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Answered":
        return Answered.from_dict(self.session.call("request", _params(params), deadline=deadline, on_event=on_event))

    def relay(self, params: Union["RelayInput", Dict[str, Any]], deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Relayed":
        return Relayed.from_dict(self.session.call("relay", _params(params), deadline=deadline, on_event=on_event))

    def page(self, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "PageState":
        return PageState.from_dict(self.session.call("page", {}, deadline=deadline, on_event=on_event))

    def cookies(self, params: Union["CookiesInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Cookies":
        return Cookies.from_dict(self.session.call("cookies", _params(params), deadline=deadline, on_event=on_event))

    def pow(self, params: Union["PowInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "PowAnswer":
        return PowAnswer.from_dict(self.session.call("pow", _params(params), deadline=deadline, on_event=on_event))

    def pixel(self, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Pixel":
        return Pixel.from_dict(self.session.call("pixel", {}, deadline=deadline, on_event=on_event))

    def script(self, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Script":
        return Script.from_dict(self.session.call("script", {}, deadline=deadline, on_event=on_event))

    def eval(self, params: Union["EvalInput", Dict[str, Any]], deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Evaluated":
        return Evaluated.from_dict(self.session.call("eval", _params(params), deadline=deadline, on_event=on_event))

    def reset(self, params: Union["ResetInput", Dict[str, Any], None] = None, deadline: Optional[float] = None, on_event: Optional[Callable[[int, str, dict], None]] = None) -> "Reset":
        return Reset.from_dict(self.session.call("reset", _params(params), deadline=deadline, on_event=on_event))

    def warmup(self) -> Any:
        return self.session.warmup()

    def health(self) -> Any:
        return self.session.health()

    def metrics(self) -> Any:
        return self.sidecar.metrics()

    def diagnose(self, write: bool = True) -> Any:
        return self.session.call("diag", {"write": write, "events": True})

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self.session.close()
        finally:
            if self.owned:
                self.sidecar.close()

    def __enter__(self) -> "AkamaiClient":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()


def open_client(config: Optional["AkamaiConfig"] = None, **kwargs: Any) -> AkamaiClient:
    return AkamaiClient.open(config, **kwargs)


__all__ = ["AkamaiClient", "open_client", "binary_path", "IamakaError", "TARGET", "BUNDLE", "CLIENT_VERSION", "BINARY_VERSION", "SCHEMA_HASH"] + list(_types.__all__)
