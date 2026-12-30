#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
BIN=".venv/bin/eduground"
DATASET="data/eduground_bench_v0_1.jsonl"
OUT="results/reference"
WORKERS="${WORKERS:-4}"
RESUME_FLAG=()
if [[ "${RESUME:-0}" == "1" ]]; then
  RESUME_FLAG=(--resume)
fi

echo "==> [1/3] Refreshing deterministic reference profiles..."
"$BIN" run --dataset "$DATASET" --provider oracle \
  --predictions-out "$OUT/oracle_predictions.jsonl" \
  --report-json "$OUT/oracle_report.json" \
  --report-md "$OUT/oracle_report.md" >/dev/null

"$BIN" run --dataset "$DATASET" --provider heuristic-top-k \
  --predictions-out "$OUT/heuristic-top-k_predictions.jsonl" \
  --report-json "$OUT/heuristic-top-k_report.json" \
  --report-md "$OUT/heuristic-top-k_report.md" >/dev/null

"$BIN" run --dataset "$DATASET" --provider heuristic-ungrounded \
  --predictions-out "$OUT/heuristic-ungrounded_predictions.jsonl" \
  --report-json "$OUT/heuristic-ungrounded_report.json" \
  --report-md "$OUT/heuristic-ungrounded_report.md" >/dev/null

if [[ -n "${GEMINI_API_KEY:-}" || -f ".env" ]]; then
  echo "==> [2/3] Running Google gemini-2.5-flash (zero_shot & grounded_checklist, workers=$WORKERS)..."
  "$BIN" run \
    --dataset "$DATASET" \
    --provider openai-compatible \
    --base-url https://generativelanguage.googleapis.com/v1beta/openai \
    --model gemini-2.5-flash \
    --api-key-env GEMINI_API_KEY \
    --style zero_shot \
    --reasoning-effort none \
    --workers "$WORKERS" \
    "${RESUME_FLAG[@]}" \
    --predictions-out "$OUT/gemini-2.5-flash_predictions.jsonl" \
    --report-json "$OUT/gemini-2.5-flash_report.json" \
    --report-md "$OUT/gemini-2.5-flash_report.md"

  "$BIN" run \
    --dataset "$DATASET" \
    --provider openai-compatible \
    --base-url https://generativelanguage.googleapis.com/v1beta/openai \
    --model gemini-2.5-flash \
    --api-key-env GEMINI_API_KEY \
    --style grounded_checklist \
    --reasoning-effort none \
    --workers "$WORKERS" \
    "${RESUME_FLAG[@]}" \
    --predictions-out "$OUT/gemini-2.5-flash_checklist_predictions.jsonl" \
    --report-json "$OUT/gemini-2.5-flash_checklist_report.json" \
    --report-md "$OUT/gemini-2.5-flash_checklist_report.md"
else
  echo "WARN: GEMINI_API_KEY not set; skipping live Gemini runs."
fi

if [[ -n "${OPENROUTER_API_KEY:-}" ]]; then
  echo "==> [2b/3] Running NVIDIA nemotron-3.5-lightning (zero_shot & grounded_checklist, workers=$WORKERS)..."
  "$BIN" run \
    --dataset "$DATASET" \
    --provider openai-compatible \
    --base-url https://openrouter.ai/api/v1 \
    --model nvidia/nemotron-3.5-lightning:free \
    --display-name nvidia/nemotron-3.5-lightning \
    --api-key-env OPENROUTER_API_KEY \
    --style zero_shot \
    --reasoning-effort none \
    --workers "$WORKERS" \
    "${RESUME_FLAG[@]}" \
    --predictions-out "$OUT/nemotron-3.5-lightning_predictions.jsonl" \
    --report-json "$OUT/nemotron-3.5-lightning_report.json" \
    --report-md "$OUT/nemotron-3.5-lightning_report.md"
else
  echo "INFO: OPENROUTER_API_KEY not set in this shell; keeping existing Nemotron report (re-labeling without :free)."
  if [[ -f "$OUT/nemotron-3.5-lightning_predictions.jsonl" ]]; then
    "$BIN" eval \
      --dataset "$DATASET" \
      --predictions "$OUT/nemotron-3.5-lightning_predictions.jsonl" \
      --model nvidia/nemotron-3.5-lightning \
      --style zero_shot \
      --report-json "$OUT/nemotron-3.5-lightning_report.json" \
      --report-md "$OUT/nemotron-3.5-lightning_report.md" >/dev/null
  fi
fi

echo "==> [3/3] Rebuilding Leaderboard & Offline Static Website..."
"$BIN" leaderboard \
  --results-dir "$OUT" \
  --output-md "$OUT/LEADERBOARD.md" \
  --output-json "$OUT/leaderboard_summary.json"

"$BIN" export-site \
  --results-dir "$OUT" \
  --dataset "$DATASET" \
  --out-dir docs

echo "==> Done!"
