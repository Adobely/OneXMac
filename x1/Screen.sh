#!/bin/bash
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[ "$(uname -s)" = Darwin ] && [ "$(uname -m)" = x86_64 ] || exit 1
cd -P "$(dirname "$0")"
case "${1:-list}" in 1440|1080|list) ;; *) echo 'bash Screen.sh list / 1440 / 1080'; exit 2 ;; esac
tmp=$(mktemp -d /tmp/X1Screen.XXXXXXXX)
trap 'rm -f "$tmp/X1Capture"; rmdir "$tmp"' EXIT
cp ./X1Capture "$tmp/X1Capture"
chmod 700 "$tmp/X1Capture"
"$tmp/X1Capture" "${1:-list}"
