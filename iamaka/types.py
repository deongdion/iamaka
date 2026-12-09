from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class AbckState(str, Enum):
    NONE = "none"
    VALIDATED = "validated"
    UNVALIDATED = "unvalidated"
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value: object) -> "AbckState":
        return cls.UNKNOWN


@dataclass
class Abck:
    token: str = ""
    status: str = ""
    fields: List[str] = field(default_factory=list)
    validated: bool = False
    rejected: bool = False
    challenges: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Abck":
        return cls(
            token=data.get("token", ""),
            status=data.get("status", ""),
            fields=data.get("fields") or [],
            validated=data.get("validated", False),
            rejected=data.get("rejected", False),
            challenges=data.get("challenges") or [],
        )


@dataclass
class BmSz:
    token: str = ""
    blob: str = ""
    fields: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BmSz":
        return cls(
            token=data.get("token", ""),
            blob=data.get("blob", ""),
            fields=data.get("fields") or [],
        )


@dataclass
class CookiesSummary:
    present: List[str] = field(default_factory=list)
    abck: Optional[Abck] = None
    bm_sz: Optional[BmSz] = None
    sec_cpt: Optional[Any] = None
    state: AbckState = AbckState.NONE
    challenged: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CookiesSummary":
        abck_data = data.get("abck")
        bm_sz_data = data.get("bm_sz")
        return cls(
            present=data.get("present") or [],
            abck=Abck.from_dict(abck_data) if abck_data is not None else None,
            bm_sz=BmSz.from_dict(bm_sz_data) if bm_sz_data is not None else None,
            sec_cpt=data.get("sec_cpt"),
            state=AbckState(data.get("state", "none")),
            challenged=data.get("challenged", False),
        )


@dataclass
class ScriptRef:
    kind: str = ""
    url: str = ""
    name: str = ""
    generation: int = 0

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScriptRef":
        return cls(
            kind=data.get("kind", ""),
            url=data.get("url", ""),
            name=data.get("name", ""),
            generation=data.get("generation", 0),
        )


@dataclass
class SurfaceFlags:
    force_secure: bool = False
    bot_manager: bool = False
    proof_of_work: bool = False
    ip_reputation: bool = False
    akid: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SurfaceFlags":
        return cls(
            force_secure=data.get("force_secure", False),
            bot_manager=data.get("bot_manager", False),
            proof_of_work=data.get("proof_of_work", False),
            ip_reputation=data.get("ip_reputation", False),
            akid=data.get("akid", False),
        )


@dataclass
class SurfaceConfig:
    segment: str = ""
    from_host: bool = False
    bits: str = ""
    flags: SurfaceFlags = field(default_factory=SurfaceFlags)
    note: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SurfaceConfig":
        flags_data = data.get("flags")
        return cls(
            segment=data.get("segment", ""),
            from_host=data.get("from_host", False),
            bits=data.get("bits", ""),
            flags=SurfaceFlags.from_dict(flags_data) if flags_data is not None else SurfaceFlags(),
            note=data.get("note"),
        )


@dataclass
class Surface:
    sensor: Optional[ScriptRef] = None
    pixel_client: Optional[ScriptRef] = None
    pixel_post: Optional[Any] = None
    baza: Optional[Any] = None
    config: Optional[SurfaceConfig] = None
    scripts: List[ScriptRef] = field(default_factory=list)
    challenge_page: bool = False

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Surface":
        sensor_data = data.get("sensor")
        pixel_client_data = data.get("pixel_client")
        config_data = data.get("config")
        return cls(
            sensor=ScriptRef.from_dict(sensor_data) if sensor_data is not None else None,
            pixel_client=ScriptRef.from_dict(pixel_client_data) if pixel_client_data is not None else None,
            pixel_post=data.get("pixel_post"),
            baza=data.get("baza"),
            config=SurfaceConfig.from_dict(config_data) if config_data is not None else None,
            scripts=[ScriptRef.from_dict(entry) for entry in (data.get("scripts") or [])],
            challenge_page=data.get("challenge_page", False),
        )


@dataclass
class AkamaiConfig:
    page_url: Optional[str] = None
    profile: Optional[str] = None
    random_profile: Optional[bool] = True
    random_machine: Optional[bool] = None
    proxy: Optional[str] = None
    fingerprint: Optional[str] = None
    user_agent: Optional[str] = None
    wait_ms: Optional[int] = None
    init_cost_ms: Optional[int] = None
    friction_ms: Optional[float] = None
    script_rate: Optional[float] = None
    behaviour: Optional[bool] = None
    pixel: Optional[bool] = None
    keep_payloads: Optional[bool] = None
    prelude: Optional[str] = None
    load_posts_ms: Optional[float] = None
    warp: Optional[float] = None
    typed: Optional[str] = None
    live_xhr: Optional[bool] = None
    wire_pace: Optional[bool] = None
    rounds: Optional[int] = None
    timeout_ms: Optional[int] = None
    seed: Optional[int] = None
    workers: Optional[int] = None
    max_attempts: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class InfoInput:
    def to_dict(self) -> Dict[str, Any]:
        return {}


@dataclass
class Info:
    target: str
    version: str
    profile: str
    profiles: List[str]
    user_agent: str
    fingerprint: str
    open: bool

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Info":
        return cls(
            target=data.get("target", ""),
            version=data.get("version", ""),
            profile=data.get("profile", ""),
            profiles=data.get("profiles") or [],
            user_agent=data.get("user_agent", ""),
            fingerprint=data.get("fingerprint", ""),
            open=data.get("open", False),
        )


@dataclass
class DiscoverInput:
    url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Discovered:
    url: str
    status: int
    protected: bool
    surface: Optional[Surface]
    cookies: CookiesSummary
    set_cookie: List[str]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Discovered":
        surface_data = data.get("surface")
        return cls(
            url=data.get("url", ""),
            status=data.get("status", 0),
            protected=data.get("protected", False),
            surface=Surface.from_dict(surface_data) if surface_data is not None else None,
            cookies=CookiesSummary.from_dict(data.get("cookies") or {}),
            set_cookie=data.get("set_cookie") or [],
        )


@dataclass
class SolveInput:
    url: Optional[str] = None
    rounds: Optional[int] = None
    wait_ms: Optional[int] = None
    post: Optional[bool] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Solved:
    url: str
    posts: Any
    cookies: CookiesSummary
    challenge: Any
    run: Any
    telemetry: Optional[str] = None
    payload: Optional[str] = None
    endpoint: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Solved":
        return cls(
            url=data.get("url", ""),
            posts=data.get("posts"),
            cookies=CookiesSummary.from_dict(data.get("cookies") or {}),
            challenge=data.get("challenge"),
            run=data.get("run"),
            telemetry=data.get("telemetry"),
            payload=data.get("payload"),
            endpoint=data.get("endpoint"),
        )


@dataclass
class PayloadInput:
    nudge_ms: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Payload:
    telemetry: Optional[str] = None
    payload: Optional[str] = None
    endpoint: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Payload":
        return cls(
            telemetry=data.get("telemetry"),
            payload=data.get("payload"),
            endpoint=data.get("endpoint"),
        )


@dataclass
class PostInput:
    payload: Optional[str] = None
    endpoint: Optional[str] = None
    rounds: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Posted:
    posts: Any
    cookies: CookiesSummary

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Posted":
        return cls(
            posts=data.get("posts"),
            cookies=CookiesSummary.from_dict(data.get("cookies") or {}),
        )


@dataclass
class RequestInput:
    url: str
    method: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    body: Optional[str] = None
    telemetry: Optional[bool] = None
    form: Optional[Dict[str, str]] = None
    json: Optional[Any] = None
    kind: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Answered:
    status: int
    url: str
    headers: Any
    body: str
    cookies: CookiesSummary
    refused: bool

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Answered":
        return cls(
            status=data.get("status", 0),
            url=data.get("url", ""),
            headers=data.get("headers"),
            body=data.get("body", ""),
            cookies=CookiesSummary.from_dict(data.get("cookies") or {}),
            refused=data.get("refused", False),
        )


@dataclass
class RelayInput:
    url: str
    method: Optional[str] = None
    headers: Optional[Any] = None
    body_b64: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Relayed:
    status: int
    url: str
    headers: Any
    body_b64: str
    cookies: CookiesSummary

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Relayed":
        return cls(
            status=data.get("status", 0),
            url=data.get("url", ""),
            headers=data.get("headers"),
            body_b64=data.get("body_b64", ""),
            cookies=CookiesSummary.from_dict(data.get("cookies") or {}),
        )


@dataclass
class PageInput:
    def to_dict(self) -> Dict[str, Any]:
        return {}


@dataclass
class PageState:
    url: str
    html: str
    fields: Dict[str, str]
    bytes: int

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PageState":
        return cls(
            url=data.get("url", ""),
            html=data.get("html", ""),
            fields=data.get("fields") or {},
            bytes=data.get("bytes", 0),
        )


@dataclass
class CookiesInput:
    set: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Cookies:
    header: str
    summary: CookiesSummary
    names: List[str]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Cookies":
        return cls(
            header=data.get("header", ""),
            summary=CookiesSummary.from_dict(data.get("summary") or {}),
            names=data.get("names") or [],
        )


@dataclass
class PowInput:
    abck: Optional[str] = None
    challenge: Optional[str] = None
    start_ts: Optional[int] = None
    rounds: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class PowAnswer:
    challenge: Any
    prefix: str
    nonces: List[str]
    attempts: List[int]
    elapsed_ms: List[int]
    answer: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PowAnswer":
        return cls(
            challenge=data.get("challenge"),
            prefix=data.get("prefix", ""),
            nonces=data.get("nonces") or [],
            attempts=data.get("attempts") or [],
            elapsed_ms=data.get("elapsed_ms") or [],
            answer=data.get("answer", ""),
        )


@dataclass
class PixelInput:
    def to_dict(self) -> Dict[str, Any]:
        return {}


@dataclass
class Pixel:
    pixel: Any

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Pixel":
        return cls(pixel=data.get("pixel"))


@dataclass
class ScriptInput:
    def to_dict(self) -> Dict[str, Any]:
        return {}


@dataclass
class Script:
    url: str
    bytes: int
    source: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Script":
        return cls(
            url=data.get("url", ""),
            bytes=data.get("bytes", 0),
            source=data.get("source", ""),
        )


@dataclass
class EvalInput:
    expression: str
    nudge_ms: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Evaluated:
    value: Any
    error: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Evaluated":
        return cls(
            value=data.get("value"),
            error=data.get("error"),
        )


@dataclass
class ResetInput:
    cookies: Optional[bool] = None

    def to_dict(self) -> Dict[str, Any]:
        return _input_to_dict(self)


@dataclass
class Reset:
    open: bool

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Reset":
        return cls(open=data.get("open", False))


def _input_to_dict(instance: Any) -> Dict[str, Any]:
    """Convert an Input dataclass into a dict, dropping ``None`` fields and
    unwrapping Enum values, so the server falls back to its own defaults for
    anything the caller did not set."""
    raw = asdict(instance)
    result: Dict[str, Any] = {}
    for key, value in raw.items():
        if value is None:
            continue
        if isinstance(value, Enum):
            value = value.value
        result[key] = value
    return result


__all__ = [
    "AkamaiConfig",
    "InfoInput",
    "Info",
    "DiscoverInput",
    "Discovered",
    "SolveInput",
    "Solved",
    "PayloadInput",
    "Payload",
    "PostInput",
    "Posted",
    "RequestInput",
    "Answered",
    "RelayInput",
    "Relayed",
    "PageInput",
    "PageState",
    "CookiesInput",
    "Cookies",
    "PowInput",
    "PowAnswer",
    "PixelInput",
    "Pixel",
    "ScriptInput",
    "Script",
    "EvalInput",
    "Evaluated",
    "ResetInput",
    "Reset",
    "AbckState",
    "Abck",
    "BmSz",
    "CookiesSummary",
    "ScriptRef",
    "SurfaceFlags",
    "SurfaceConfig",
    "Surface",
]
