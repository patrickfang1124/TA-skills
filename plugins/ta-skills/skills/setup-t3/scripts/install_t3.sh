#!/bin/bash
# Install the tested Mac release only if T3 Code is absent.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[[ "$(uname -s)" == Darwin ]] || { echo "This installer requires macOS." >&2; exit 1; }

verify_app() {
    codesign --verify --deep --strict -R='identifier "com.t3tools.t3code" and anchor apple generic and certificate leaf[subject.OU] = "ARK85ZXQ4Z"' "$1"
    spctl --assess --type execute "$1"
}

for app in /Applications/"T3 Code"*.app "$HOME"/Applications/"T3 Code"*.app; do
    [[ -e "$app" ]] || continue
    verify_app "$app"
    echo "Found a signed T3 Code installation. Left it unchanged."
    exit 0
done

case "$(uname -m)" in
    arm64) arch=arm64; digest=ab7615f1f3d0dc91b83438c9a81797f4f4d1cacd76dbdf8db94045530cdcb5db ;;
    x86_64) arch=x64; digest=95f8a134e7f7f5971459999e335d200242c80c4f90490a1318f5c0ef1874c2f5 ;;
    *) echo "Unsupported Mac architecture." >&2; exit 1 ;;
esac
echo "T3 Code 0.1.17 ($arch) would install in ~/Applications."
[[ "${1:-}" == --apply ]] || exit 0

work=$(mktemp -d)
stage=
attached=
image="$work/t3.dmg"
mount="$work/volume"
mkdir "$mount"
cleanup() {
    if [[ -n "${stage:-}" ]]; then rm -rf -- "$stage"; fi
    if [[ -n "${attached:-}" ]]; then hdiutil detach "$mount" -quiet || return 1; fi
    if [[ -f "$image" ]]; then unlink "$image"; fi
    rmdir "$mount" "$work" 2>/dev/null || true
}
trap cleanup EXIT
curl -q --fail --silent --show-error --location --proto '=https' --proto-redir '=https' \
    "https://github.com/pingdotgg/t3code/releases/download/v0.1.17/T3-Code-0.1.17-$arch.dmg" -o "$image"
printf '%s  %s\n' "$digest" "$image" | shasum -a 256 -c - --status
hdiutil attach "$image" -nobrowse -readonly -mountpoint "$mount" -quiet
attached=1
apps=("$mount"/"T3 Code"*.app)
[[ ${#apps[@]} == 1 && -d "${apps[0]}" && ! -L "${apps[0]}" ]]
verify_app "${apps[0]}"
mkdir -p "$HOME/Applications"
stage=$(mktemp -d "$HOME/Applications/.ta-t3.XXXXXXXX")
name=${apps[0]##*/}
ditto "${apps[0]}" "$stage/$name"
verify_app "$stage/$name"
# macOS RENAME_EXCL publishes only a complete bundle and never replaces an existing app.
python3 - "$stage/$name" "$HOME/Applications/$name" <<'PY'
import ctypes, os, sys
if ctypes.CDLL(None).renamex_np(os.fsencode(sys.argv[1]), os.fsencode(sys.argv[2]), 4):
    sys.exit("Could not install T3 Code without a conflict. Check ~/Applications.")
PY
echo "Installed and verified T3 Code in ~/Applications."
