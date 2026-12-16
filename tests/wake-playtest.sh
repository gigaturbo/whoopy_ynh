#!/bin/bash
# The check `wake` (once T-P-4, T-W-1 and T-W-2), against the installed app.
# Disruptive: it wakes the AI machine and waits for it to sleep again.
#
#   tests/wake-playtest.sh [<ssh alias of the Ollama server> <chat model>]
#
# With no argument both come from ~/.config/whoopy/wake-playtest.env:
#   WAKE_DESK=<ssh alias>
#   WAKE_MODEL=<chat model>
# The model as /v1/models names it, on the AI machine: `llamacpp/<name>`,
# `ollama/<name>`. Not read from there: asleep, that list is short of it.
#
# Run on the server as an account with passwordless sudo. Awake and asleep
# follow the daemon's check address. The AI machine must suspend itself once
# idle; shorten that idle time first, or each wait lasts as long. The script
# unloads Ollama's models itself, when an Ollama address is set; a model
# server it cannot reach to unload (llama.cpp behind a proxy) must drop its
# models soon, so shorten its keep-alive too. Its resumes are read from its
# kernel log over ssh, so the ssh account must be allowed to read the journal.
# T-W-2 swaps the MAC for a made-up one and puts it back on any exit. The
# page's calls are made on the daemon's loopback port, as nginx would.
set -u

inputs=~/.config/whoopy/wake-playtest.env
if [ $# -eq 0 ]; then
    [ -r "$inputs" ] || { echo "FAIL wake: no $inputs (WAKE_DESK, WAKE_MODEL)"; exit 1; }
    # Read, never sourced.
    set -- "$(sed -n 's/^WAKE_DESK=//p' "$inputs")" "$(sed -n 's/^WAKE_MODEL=//p' "$inputs")"
    [ -n "$1" ] || { echo "FAIL wake: no WAKE_DESK in $inputs"; exit 1; }
    [ -n "$2" ] || { echo "FAIL wake: no WAKE_MODEL in $inputs"; exit 1; }
fi
desk=${1:?usage: $0 <ssh alias of the Ollama server> <chat model>}
model=${2:?usage: $0 <ssh alias of the Ollama server> <chat model>}
app=whoopy
domain=$(sudo -n yunohost app setting $app domain)
install_dir=$(sudo -n yunohost app setting $app install_dir)
ollama=$(sudo -n yunohost app setting $app ollama_url)
llamacpp=$(sudo -n yunohost app setting $app llamacpp_url)
# The key of a proxy in front of Ollama or llama.cpp; empty for none.
ollama_key=$(sudo -n yunohost app setting $app ollama_key)
key=$(sudo -n sed -n 's/^LITELLM_MASTER_KEY=//p' "$install_dir/whoopy.env")
web=http://127.0.0.1:$(sudo -n yunohost app setting $app port_web)
fails=0
total=0
check_url=$(curl -s -m 5 "$web/whoopy/status" | jq -r '.check // empty')
[ -n "$check_url" ] || { echo "FAIL wake: no check address: save one on the status page"; exit 1; }
origin() { grep -oE '^[a-z]+://[^/]+' <<< "$1"; }
# The key goes to the check address only on the Ollama or llama.cpp address's
# scheme, host and port, as the daemon sends it.
check_key=
for u in "$ollama" "$llamacpp"; do
    [ -n "$u" ] && [ "$(origin "$check_url")" = "$(origin "$u")" ] && check_key=$ollama_key
done

check() { # check <test> <condition result 0/1> <what>
    total=$((total + 1))
    if [ "$2" = 0 ]; then echo "PASS $1: $3"; else echo "FAIL $1: $3"; fails=$((fails + 1)); fi
}
ai() { # ai <key> <curl args>: a call to the AI machine, the key read from a pipe, never argv
    local k=$1; shift
    if [ -n "$k" ]; then
        curl -s -H @<(printf 'Authorization: Bearer %s\n' "$k") "$@"
    else
        curl -s "$@"
    fi
}
awake() { # any answer below 500, as the daemon reads a saved check address
    local code
    code=$(ai "$check_key" -m 3 -o /dev/null -w '%{http_code}' "$check_url")
    [ "$code" -gt 0 ] && [ "$code" -lt 500 ]
}
status_line() {
    sudo -n "$install_dir/bin/whoopy" --socket "/run/$app/wake.sock" status | head -2 | paste -sd ' '
}
set_settings() { # set_settings <JSON>; the page's Save
    curl -s -m 10 -o /dev/null -w '%{http_code}' -X POST "$web/whoopy/settings" \
        -H 'X-Whoopy: 1' -H 'Content-Type: application/json' -d "$1" | grep -q 200
}
wait_asleep() { # wait_asleep <max s>; prints the seconds waited
    local t0=$SECONDS
    while awake; do
        [ $((SECONDS - t0)) -ge "$1" ] && { echo "still awake after $1 s"; return 1; }
        sleep 10
    done
    echo "asleep after $((SECONDS - t0)) s"
}
unload() {
    [ -n "$ollama" ] || return 0
    # api/chat, not api/generate: a proxy in front of Ollama may open only the former.
    ai "$ollama_key" -m 5 "$ollama/api/ps" | jq -r '.models[].name' | while read -r m; do
        ai "$ollama_key" -m 30 -o /dev/null "$ollama/api/chat" -d "{\"model\":\"$m\",\"messages\":[],\"keep_alive\":0}"
    done
}
chat() { # chat <model>; prints "<http code> <seconds> <body>"
    local t0=$SECONDS body code
    body=$(curl -s -m 600 -w '\n%{http_code}' "https://$domain/v1/chat/completions" \
        -H "Authorization: Bearer $key" -H 'Content-Type: application/json' \
        -d "{\"model\":\"$1\",\"max_tokens\":5,\"messages\":[{\"role\":\"user\",\"content\":\"Say hi.\"}]}")
    code=${body##*$'\n'}
    echo "$code $((SECONDS - t0)) ${body%$'\n'*}"
}
resumes_since() { # resumes_since <epoch s>: the Ollama server's resumes since then
    ssh -o BatchMode=yes "$desk" journalctl -k -q -o cat --since "@$1" -g "'PM: suspend exit'" | wc -l
}

echo "model $model, check address $check_url"

echo "-- asleep first"
unload
wait_asleep 600 || exit 1

echo "-- T-P-4: the status line and the page's Wake button"
s=$(status_line); [[ $s == *asleep* ]]; check T-P-4 $? "status asleep: $s"
t0=$SECONDS
out=$(curl -s -m 600 -X POST "$web/whoopy/wake" -H 'X-Whoopy: 1')
[ "$(jq -r .ok <<< "$out")" = true ]
check T-P-4 $? "button in $((SECONDS - t0)) s: $out"
s=$(status_line); [[ $s == *awake*"Last wake: answered after"* ]]; check T-P-4 $? "status awake: $s"
unload
w=$(wait_asleep 600); check T-P-4 $? "$w"

echo "-- T-W-1: a request wakes it, and it suspends again"
mark=$(($(date +%s) - 5))
read -r code secs body < <(chat "$model")
[ "$code" = 200 ]; check T-W-1 $? "chat $code in $secs s"
n=$(resumes_since "$mark"); [ "$n" = 1 ]; check T-W-1 $? "$n resume(s) on the Ollama server"
ka=$(curl -s -m 5 "$web/whoopy/settings" | jq -r .keep_alive)
# The page's keep_alive reaches the ollama/ routes only.
if [ -n "$ka" ] && [ -n "$ollama" ]; then
    case ${ka: -1} in s) unit=1 ;; m) unit=60 ;; h) unit=3600 ;; esac
    want=$((${ka%?} * unit))
    left=$(( $(date -d "$(ai "$ollama_key" -m 5 "$ollama/api/ps" | jq -r '.models[0].expires_at')" +%s) - $(date +%s) ))
    [ $((want - left)) -ge 0 ] && [ $((want - left)) -lt 120 ]
    check T-W-1 $? "keep_alive $ka: the model unloads in $left s"
fi
s=$(status_line); check T-W-1 0 "status: $s"
unload
w=$(wait_asleep 600); check T-W-1 $? "$w"

echo "-- T-W-2: a wake with no answer fails with a 503 after the timeout"
saved=$(curl -s -m 5 "$web/whoopy/settings")
restore() { set_settings "$saved" && echo "restored the wake settings: $saved"; }
trap restore EXIT
set_settings "$(jq -c '.wol_mac = "02:00:00:00:00:01" | .wake_timeout_s = 20' <<< "$saved")" \
    || { check T-W-2 1 "the page refused the made-up MAC"; exit 1; }
read -r code secs body < <(chat "$model")
[ "$code" = 503 ] && [[ $body == *"did not answer within 20 s"* ]]
check T-W-2 $? "first: $code in $secs s: $(jq -r '.error.message // .' <<< "$body" 2>/dev/null | head -c 200)"
read -r code secs body < <(chat "$model")
[ "$code" = 503 ] && [ "$secs" -lt 3 ]
check T-W-2 $? "second: $code in $secs s: $(jq -r '.error.message // .' <<< "$body" 2>/dev/null | head -c 200)"

restore
trap - EXIT
echo "$((total - fails)) of $total"
[ "$fails" = 0 ]
