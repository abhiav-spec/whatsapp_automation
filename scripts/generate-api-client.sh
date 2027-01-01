#!/usr/bin/env bash
# Write the types of every API, so that the portals and the backend fit together.
# Run it from the main folder after an API changed, with apps/api/.venv active.
set -euo pipefail
cd "$(dirname "$0")/.."
target=packages/api-client/src/generated/schema.d.ts
openapi=$(mktemp)
trap 'rm -f "$openapi"' EXIT
(cd apps/api/src && python -c '
import json
from fastapi import FastAPI
from core.router import add_routers
app = FastAPI(title="WhatsApp marketing automation API")
add_routers(app)
print(json.dumps(app.openapi()))
') > "$openapi"
# The tool does not work with TypeScript 7 yet, so it gets its own older one.
npx --yes -p openapi-typescript@7.13.0 -p typescript@5 openapi-typescript "$openapi" --output "$target" --default-non-nullable false
echo "Updated $target"
