#!/usr/bin/env bash
# prefetch_loop.sh — persistent edge-tts cache warmer for ONE language.
# Added 2026-12-21 (Step 7 fold-in from learn_pattern_matching Lab 04): the Bing
# speech endpoint rejects requests in NoAudioReceived bursts; voice_build.py's own
# backoff is too short. This loop runs scripts/prefetch_voice.py repeatedly until
# every sentence of the slide range is cached (prefetch_voice.py skips cached
# sentences and prints GAVE UP for failures), riding through outage bursts.
# Run one loop PER LANGUAGE in parallel (cache keys include the voice, so loops
# never collide): that multiplied throughput ~10x during the Lab 04 outage.
#
# Usage (from the site repo root, after the part's storyboard exists):
#   bash <skill>/scripts/prefetch_loop.sh <lang> <voice> <transcript.md> [teacher-clone-dir]
#   bash <skill>/scripts/prefetch_loop.sh en en-US-AndrewMultilingualNeural \
#        <clone>/courses/<course>/<module>/transcript.md <clone>
#   bash <skill>/scripts/prefetch_loop.sh zh zh-CN-YunxiNeural i18n/zh/<module>/transcript.md
#
# SLIDES is the slide range to warm (e.g. "6-30"); edit below or export SLIDES.
# Exit 0 when the range is fully cached (ALL_CACHED printed). Logs to stdout.
set -u
LANG=${1:?lang required}; VOICE=${2:?voice required}; TRANS=${3:?transcript required}; REPO=${4:-}
SLIDES=${SLIDES:-6-30}
SKILL="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
P=${P:-python3}
unset LD_LIBRARY_PATH; export PYTHONDONTWRITEBYTECODE=1
round=0
while true; do
  round=$((round+1))
  OUT=$(mktemp)
  if [ -n "$REPO" ]; then
    "$P" "$SKILL/prefetch_voice.py" --transcript "$TRANS" --slides "$SLIDES" --lang "$LANG" \
      --voice "$VOICE" --rate=-4% --repo "$REPO" --workdir .cache/voice --tries 6 --gap 2 >"$OUT" 2>&1
  else
    "$P" "$SKILL/prefetch_voice.py" --transcript "$TRANS" --slides "$SLIDES" --lang "$LANG" \
      --voice "$VOICE" --rate=-4% --workdir .cache/voice --tries 6 --gap 2 >"$OUT" 2>&1
  fi
  GAVE=$(grep -c 'GAVE UP' "$OUT" || true)
  OK=$(grep -c '] OK' "$OUT" || true)
  echo "[$LANG round $round $(date +%H:%M:%S)] ok=$OK gave_up=$GAVE"
  grep 'GAVE UP' "$OUT" | head -2
  rm -f "$OUT"
  if [ "$GAVE" -eq 0 ]; then echo "[$LANG] ALL_CACHED $(date +%H:%M:%S)"; exit 0; fi
  sleep 45
done
