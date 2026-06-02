#!/usr/bin/env bash
# Post-reset recovery: update .env with current Supabase keys and restart Kong.
# Run after "supabase db reset" before starting the backend.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT_DIR/backend/.env"

echo "=== Post-Reset Fix ==="

# 1. Fetch current keys from Supabase
echo "Fetching current keys..."
SUPABASE_ENV=$(supabase status -o env 2>/dev/null)
ANON_KEY=$(echo "$SUPABASE_ENV" | grep '^ANON_KEY=' | cut -d= -f2- | tr -d '"')
SERVICE_ROLE_KEY=$(echo "$SUPABASE_ENV" | grep '^SERVICE_ROLE_KEY=' | cut -d= -f2- | tr -d '"')

if [ -z "$ANON_KEY" ] || [ -z "$SERVICE_ROLE_KEY" ]; then
    echo "ERROR: Could not fetch keys from supabase status. Is Supabase running?"
    exit 1
fi

# 2. Update .env
echo "Updating $ENV_FILE..."
if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/^SUPABASE_ANON_KEY=.*/SUPABASE_ANON_KEY=$ANON_KEY/" "$ENV_FILE"
    sed -i '' "s/^SUPABASE_SERVICE_ROLE_KEY=.*/SUPABASE_SERVICE_ROLE_KEY=$SERVICE_ROLE_KEY/" "$ENV_FILE"
else
    sed -i "s/^SUPABASE_ANON_KEY=.*/SUPABASE_ANON_KEY=$ANON_KEY/" "$ENV_FILE"
    sed -i "s/^SUPABASE_SERVICE_ROLE_KEY=.*/SUPABASE_SERVICE_ROLE_KEY=$SERVICE_ROLE_KEY/" "$ENV_FILE"
fi

# 3. Restart Kong to refresh DNS cache
echo "Restarting Kong..."
docker restart supabase_kong_psicosecretary 2>/dev/null || echo "  Warning: Could not restart Kong (may not exist)"

echo "=== Done ==="
echo "Keys updated. Now run: pnpm dev:setup"
