from __future__ import annotations

from typing import Dict

TARGET = "akamai"
BUNDLE = "default"
CLIENT_VERSION = "0.1.0"
BINARY_VERSION = "0.1.0"
SCHEMA_HASH = "26bd761bdc493953"

# 플랫폼별 client 바이너리는 저장소에 커밋하지 않고 GitHub 릴리스에 올린다. 첫 실행 때
# 자기 플랫폼용(triple)을 내려받아 캐시(cache_root/bin/<triple>/)에 두고 재사용한다.
# 릴리스 자산: client-<triple>[.exe] + 무결성 검증용 SHA256SUMS. 빌드는 .github/workflows 참고.
RELEASE_REPO = "deongdion/iamaka"
RELEASE_TAG = "binaries-v0.1.0"

SHA256: Dict[str, str] = {
    "x86_64-pc-windows-msvc": "fb6c65e82791e10980c58da559dce7fff59f83c25529a720f05a7a241f78ffab",
}
