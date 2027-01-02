#!/bin/sh
# Receives an argv vector from limactl. Never evaluate caller-provided shell text.
set -eu
cd "$HOME"
export RR_GUEST=1
op="$1"
shift
case "$(uname -s)" in
    Linux)
        export DISPLAY=:88 XAUTHORITY="$XDG_RUNTIME_DIR/rr.auth"
        systemctl --user is-active --quiet rr-x11 || { echo "Run rr-sandbox up first" >&2; exit 1; }
        case "$op" in
            browser)
                # Each new invocation hands its URL to the existing profile, if open.
                exec systemd-run --user --collect --quiet --expand-environment=no --setenv=DISPLAY --setenv=XAUTHORITY \
                    chromium --no-first-run --no-default-browser-check --disable-sync \
                    --user-data-dir="$HOME/.rr-chromium" --start-maximized "$1" ;;
            run) exec timeout --kill-after=5s 275s "$@" ;;
            viewer|preview) exec "$HOME/.rr-guest" "$op" ;;
            headless)
                profile=$(mktemp -d)
                trap 'rm -rf "$profile"' EXIT
                timeout 45s chromium --headless --no-first-run --disable-sync \
                    --user-data-dir="$profile" --window-size=1440,900 \
                    --screenshot="$profile/frame.png" "$1" > /dev/null 2>"$profile/log" || {
                    echo 'Headless Chromium failed or timed out' >&2; exit 1;
                }
                cat "$profile/frame.png"
                exit ;;
        esac ;;
    Darwin)
        case "$op" in
            browser) exec open -a Safari "$1" ;;
            headless) echo "Use the Linux sandbox for headless Chromium" >&2; exit 1 ;;
        esac ;;
    *) exit 1 ;;
esac
case "$op" in
    driver) exec "$HOME/.rr-guest" ;;
    run) exec "$@" ;;
    *) exit 1 ;;
esac
