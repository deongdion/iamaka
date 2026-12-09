"""Known transport fingerprint presets, curl_cffi's ``impersonate=`` style.

An ``AkamaiConfig.fingerprint`` value is ``"profile[:platform]"``, where
``profile`` picks the TLS/HTTP2 (JA3/JA4) emulation and ``platform`` only
changes what the claimed OS says (the handshake itself is the browser's,
not the OS's). This module is the authoritative, maintained list so
callers never have to hand-type profile names themselves.

The profile names below mirror the emulation profiles the Rust transport
(``wreq-util``) ships. They change as that dependency is upgraded; this
list is generated from its source each time it is refreshed, the same way
curl_cffi ships its own ``BrowserType`` list rather than asking libcurl at
import time.
"""

from __future__ import annotations

from typing import Tuple

# Every emulation profile this build's transport knows, sorted.
PROFILES: Tuple[str, ...] = (
    "chrome_100", "chrome_101", "chrome_104", "chrome_105", "chrome_106",
    "chrome_107", "chrome_108", "chrome_109", "chrome_110", "chrome_114",
    "chrome_116", "chrome_117", "chrome_118", "chrome_119", "chrome_120",
    "chrome_123", "chrome_124", "chrome_126", "chrome_127", "chrome_128",
    "chrome_129", "chrome_130", "chrome_131", "chrome_132", "chrome_133",
    "chrome_134", "chrome_135", "chrome_136", "chrome_137", "chrome_138",
    "chrome_139", "chrome_140", "chrome_141", "chrome_142", "chrome_143",
    "chrome_144", "chrome_145", "chrome_146", "chrome_147", "chrome_148",
    "chrome_149",
    "edge_101", "edge_122", "edge_127", "edge_131", "edge_134", "edge_135",
    "edge_136", "edge_137", "edge_138", "edge_139", "edge_140", "edge_141",
    "edge_142", "edge_143", "edge_144", "edge_145", "edge_146", "edge_147",
    "edge_148",
    "firefox_109", "firefox_117", "firefox_128", "firefox_133",
    "firefox_135", "firefox_136", "firefox_139", "firefox_142",
    "firefox_143", "firefox_144", "firefox_145", "firefox_146",
    "firefox_147", "firefox_148", "firefox_149", "firefox_150",
    "firefox_151", "firefox_android_135", "firefox_private_135",
    "firefox_private_136",
    "okhttp_5",
    "opera_116", "opera_117", "opera_118", "opera_119", "opera_120",
    "opera_121", "opera_122", "opera_123", "opera_124", "opera_125",
    "opera_126", "opera_127", "opera_128", "opera_129", "opera_130",
    "opera_131",
    "safari_16", "safari_18", "safari_26", "safari_ios_26",
    "safari_ipad_18", "safari_ipad_26",
)

# ``platform`` half of "profile:platform" - only changes the claimed OS,
# the TLS/HTTP2 handshake itself still follows the profile.
PLATFORMS: Tuple[str, ...] = ("windows", "macos", "linux", "android", "ios")

# A small, desktop-browser-only subset good for a quick sweep, e.g. in
# examples or tests - every mainstream desktop engine (Chromium, Gecko,
# WebKit) across a spread of versions and OSes, nothing mobile/niche.
DEFAULT_SWEEP: Tuple[str, ...] = (
    "chrome_140:windows",
    "chrome_140:macos",
    "chrome_131:windows",
    "chrome_119:macos",
    "chrome_110:linux",
    "edge_140:windows",
    "edge_131:windows",
    "firefox_135:windows",
    "firefox_128:macos",
    "firefox_117:linux",
    "safari_18:macos",
)


def fingerprint(profile: str, platform: str = "windows") -> str:
    """Build a ``"profile:platform"`` string, validating both halves
    against the known lists so a typo fails fast instead of silently
    falling back inside the Rust transport."""
    if profile not in PROFILES:
        raise ValueError(f"unknown profile {profile!r}, see iamaka.fingerprints.PROFILES")
    if platform not in PLATFORMS:
        raise ValueError(f"unknown platform {platform!r}, see iamaka.fingerprints.PLATFORMS")
    return f"{profile}:{platform}"


__all__ = ["PROFILES", "PLATFORMS", "DEFAULT_SWEEP", "fingerprint"]
