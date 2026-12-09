#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
package="iamaka"

targets=(
)

rm -rf "$here/dist"

for row in "${targets[@]}"; do
  triple="${row%%:*}"
  tag="${row##*:}"
  source="$here/binaries/$triple"

  if [ ! -d "$source" ]; then
    echo "skipping $triple, no binary in $source"
    continue
  fi

  rm -rf "$here/$package/bin" "$here/build" "$here"/*.egg-info
  mkdir -p "$here/$package/bin/$triple"
  cp "$source/"* "$here/$package/bin/$triple/"
  chmod +x "$here/$package/bin/$triple/"*

  echo "building wheel for $triple as $tag"
  IAMAKA_WHEEL_PLATFORM="$tag" python3 -m build --wheel --outdir "$here/dist" "$here"
done

rm -rf "$here/$package/bin" "$here/build" "$here"/*.egg-info

limit=104857600
oversize=0
for wheel in "$here/dist/"*.whl; do
  bytes="$(wc -c < "$wheel")"
  printf '%8s MB  %s\n' "$((bytes / 1048576))" "$(basename "$wheel")"
  if [ "$bytes" -gt "$limit" ]; then
    echo "  over PyPI's 100 MB per file limit, it will be rejected" >&2
    oversize=1
  fi
done

if [ "$oversize" -ne 0 ]; then
  echo "refusing to hand oversized wheels to twine" >&2
  exit 1
fi

echo "wheels are in $here/dist"
