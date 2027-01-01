#!/bin/sh
# Executed inside the dedicated Debian guest, never sourced on the host.
set -eu
systemd-detect-virt --vm --quiet
test "$(id -u)" != 0
set -- xvfb xauth x11-utils openbox chromium chromium-sandbox fonts-liberation
if [ "$(dpkg-query -W -f='${Status}\n' "$@" 2>/dev/null | grep -c 'install ok installed')" -ne "$#" ]; then
    sudo -n apt-get update
    sudo -n env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$@"
fi
sudo -n loginctl enable-linger "$USER"
export DISPLAY=:88 XAUTHORITY="$XDG_RUNTIME_DIR/rr.auth"
if ! systemctl --user is-active --quiet rr-x11; then
    install -m 600 /dev/null "$XAUTHORITY"
    systemd-run --user --quiet --collect --unit=rr-x11 \
        xvfb-run -n 88 -f "$XAUTHORITY" -s '-screen 0 1440x900x24 -nolisten tcp' openbox
fi
for n in $(seq 1 80); do
    if xprop -root _NET_SUPPORTING_WM_CHECK 2>/dev/null | grep -q 'window id'; then
        exit 0
    fi
    sleep .1
done
echo 'Private display did not start. Check journalctl --user -u rr-x11 inside the guest.' >&2
exit 1
