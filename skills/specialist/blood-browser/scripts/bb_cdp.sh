#!/usr/bin/env bash
# Start, find and stop a private DevTools server for Playwright or Puppeteer.
#
#   bb_cdp.sh start [flags of `blood-browser serve --cdp`]   prints the endpoint: http://127.0.0.1:40121
#   bb_cdp.sh url | status | stop
#
# The server listens on 127.0.0.1 on a free port, so it never collides with a real Chrome on 9222.
# `start` is safe to repeat: it returns the endpoint of the server that already runs.
# BB_NAME=shop bb_cdp.sh start     a second server with its own state
# BLOOD_BROWSER_TOKEN=... in the environment turns on token mode, which also blocks private addresses.
#   It fails if the server already runs without a token.
# Linux, WSL and macOS. The Windows build has no servers.
set -euo pipefail

usage() { sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//' >&2; exit 2; }
die() { echo "bb_cdp: $*" >&2; exit 1; }

action=${1:-}; [ $# -eq 0 ] || shift
name=${BB_NAME:-default}
case $name in *[!A-Za-z0-9_-]*|'') die 'BB_NAME may hold letters, digits, - and _ only' ;; esac
umask 077
base=${XDG_RUNTIME_DIR:-}
{ [ -n "$base" ] && [ -w "$base" ]; } || base=${TMPDIR:-/tmp}
root=$base/blood-browser-cdp-$(id -u)
dir=$root/$name
mkdir -p "$dir"
[ -O "$root" ] || die "$root belongs to someone else"

# The PID alone could belong to another program by now.
alive() {
    [ -s "$dir/pid" ] || return 1
    pid=$(cat "$dir/pid")
    kill -0 "$pid" 2>/dev/null || return 1
    if [ -r "/proc/$pid/cmdline" ]; then args=$(tr '\0' ' ' <"/proc/$pid/cmdline"); else args=$(ps -o args= -p "$pid" 2>/dev/null || :); fi
    case $args in *'serve --cdp'*) return 0 ;; *) return 1 ;; esac
}

case $action in
start)
    if alive; then
        # Without a token the server opens private addresses and local files. Never hand that out as the strict one.
        if [ -n "${BLOOD_BROWSER_TOKEN:-}" ] && [ ! -e "$dir/token-mode" ]; then
            die "$name already runs without a token. Stop it first, or start another one with BB_NAME"
        fi
        [ $# -eq 0 ] || echo 'Already running, so the flags have no effect. Stop it first to change them.' >&2
        cat "$dir/url"; exit 0
    fi
    command -v blood-browser >/dev/null || die "blood-browser isn't on PATH: see references/install.md"
    rm -f "$dir/url" "$dir/token-mode"
    [ -z "${BLOOD_BROWSER_TOKEN:-}" ] || : >"$dir/token-mode"
    # In a session of its own, so that it outlives the shell call that started it.
    if command -v setsid >/dev/null; then detach='setsid nohup'; else detach=nohup; fi
    $detach blood-browser serve --cdp --port 0 "$@" >"$dir/log" 2>&1 </dev/null &
    echo $! >"$dir/pid"
    for _ in $(seq 100); do
        port=$(sed -n 's#.*DevTools listening on ws://[^/]*:\([0-9]*\)/.*#\1#p' "$dir/log" | head -1)
        if [ -n "$port" ]; then
            echo "http://127.0.0.1:$port" | tee "$dir/url"
            if [ -n "${BLOOD_BROWSER_TOKEN:-}" ]; then
                echo 'Token mode. Connect with the header "Authorization: Bearer $BLOOD_BROWSER_TOKEN".' >&2
            fi
            exit 0
        fi
        kill -0 "$(cat "$dir/pid")" 2>/dev/null || break
        sleep 0.1
    done
    cat "$dir/log" >&2
    rm -rf "$dir"
    die 'the server did not start' ;;
url)
    alive || die "not running: $name"
    cat "$dir/url" ;;
status)
    if alive; then echo "running $(cat "$dir/url") pid $(cat "$dir/pid")"; else echo "stopped"; exit 3; fi ;;
stop)
    if alive; then
        kill -TERM "$pid"
        for _ in $(seq 50); do kill -0 "$pid" 2>/dev/null || break; sleep 0.1; done
        if kill -0 "$pid" 2>/dev/null; then kill -KILL "$pid"; fi
        echo "stopped pid $pid"
    else
        echo 'nothing to stop'
    fi
    rm -rf "$dir" ;;
*) usage ;;
esac
