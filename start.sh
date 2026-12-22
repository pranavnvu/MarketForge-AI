#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting MarketForge AI..."

# Always let backend/.env be the source of truth (clear stale shell exports)
unset DATABASE_URL APP_NAME LLM_PROVIDER LLM_FALLBACK_PROVIDERS \
      OPENAI_API_KEY OPENAI_MODEL GEMINI_API_KEY GEMINI_MODEL \
      OLLAMA_BASE_URL OLLAMA_MODEL 2>/dev/null || true

# Free port 8000 if a stale backend process is still listening
if lsof -ti :8000 >/dev/null 2>&1; then
  echo "Clearing stale process on port 8000..."
  lsof -ti :8000 | xargs kill -9 2>/dev/null || true
  sleep 0.5
fi

# Start FastAPI backend using Python 3.11 virtualenv
(
  cd "$ROOT_DIR/backend"
  source venv/bin/activate
  uvicorn app.main:app --host 0.0.0.0 --port 8000
) &
BACKEND_PID=$!

# Start Vite React frontend
(
  cd "$ROOT_DIR/frontend"
  npm run dev
) &
FRONTEND_PID=$!

cleanup() {
  echo ""
  echo "Stopping MarketForge AI..."
  kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
  wait "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}
trap cleanup INT TERM EXIT

echo "Backend API : http://localhost:8000 (Docs: http://localhost:8000/docs)"
echo "Frontend UI : http://localhost:5173"
wait
