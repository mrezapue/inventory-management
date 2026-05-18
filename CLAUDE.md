# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Factory Inventory Management System — full-stack demo with Vue 3 frontend, Python FastAPI backend, and in-memory mock data (no database).

## Critical Tool Usage Rules

### Subagents
- **vue-expert**: **MANDATORY** for any `.vue` file creation or significant modification
- **code-reviewer**: After writing significant code
- **Explore**: For codebase exploration and pattern searches
- **general-purpose**: For complex multi-step tasks

### Skills
- **backend-api-test**: When writing or modifying tests in `tests/backend/`
- **start** / **stop**: To start or stop the dev servers
- **test**: To run frontend and backend tests

### MCP Tools
- **ALWAYS use GitHub MCP tools** (`mcp__github__*`) for all GitHub operations
  - Exception: local branches — use `git checkout -b` directly
- **ALWAYS use Playwright MCP tools** (`mcp__playwright__*`) for browser testing
  - Frontend: `http://localhost:3000` | API: `http://localhost:8001`

## Stack
- **Frontend**: Vue 3 + Composition API + Vite (port 3000)
- **Backend**: Python FastAPI + Uvicorn (port 8001)
- **Data**: JSON files in `server/data/` loaded into memory at startup via `server/mock_data.py`

## Commands

```bash
# One-command startup (macOS/Linux)
./scripts/start.sh
./scripts/stop.sh

# Manual backend (requires uv — if unavailable, use: python3 main.py)
cd server && uv run python main.py

# Manual frontend
cd client && npm install && npm run dev

# Backend tests (51 tests, run from tests/ directory)
cd tests && python3 -m pytest -v
cd tests && python3 -m pytest backend/test_inventory.py -v                        # single file
cd tests && python3 -m pytest backend/test_inventory.py::TestInventoryEndpoints::test_get_all_inventory -v  # single test
```

## Architecture

**Filter System**: 4 global filters (Time Period, Warehouse, Category, Order Status) drive all views. Filter state lives as **module-level refs** in `client/src/composables/useFilters.js` — they are singletons shared across all components that import the composable. `getCurrentFilters()` maps UI state to API query params (e.g., `selectedLocation` → `warehouse`).

**Data Flow**: `FilterBar.vue` → `useFilters.js` → `client/src/api.js` (axios) → FastAPI query params → `apply_filters()` / `filter_by_month()` in `server/main.py` → Pydantic validation → Vue computed properties.

**Reactivity Pattern**: Raw API responses stored in `ref()` (e.g., `allOrders`, `inventoryItems`); derived/display data in `computed()`. Never put filtered results directly in refs.

**Backend Filtering**: `apply_filters()` handles warehouse/category/status; `filter_by_month()` handles both direct month strings (`2025-01`) and quarters (`Q1-2025`) via `QUARTER_MAP`. Inventory has no time dimension — don't add `month` filter there.

**i18n**: `client/src/composables/useI18n.js` + `client/src/locales/en.js` and `ja.js`. Use the composable for any user-facing strings.

**Auth**: `client/src/composables/useAuth.js` — handles the profile/auth state used by `ProfileMenu.vue`.

## API Endpoints
- `GET /api/inventory` — filters: `warehouse`, `category`
- `GET /api/orders` — filters: `warehouse`, `category`, `status`, `month`
- `GET /api/dashboard/summary` — all filters
- `GET /api/demand`, `/api/backlog` — no filters
- `GET /api/spending/summary|monthly|categories|transactions`

## Key Constraints
- Revenue goals: $800K/month (single month), $9.6M YTD (all months)
- Use unique keys in `v-for` — use `sku`, `month`, etc., never array index
- Validate dates before calling `.getMonth()` — data may have null/invalid dates
- Update Pydantic models in `server/main.py` whenever JSON data structure changes
- Inventory filters don't support `month` (no time dimension in inventory data)

## File Locations
- Views: `client/src/views/*.vue`
- Reusable components: `client/src/components/*.vue`
- Composables: `client/src/composables/` (`useFilters.js`, `useAuth.js`, `useI18n.js`)
- API client: `client/src/api.js`
- Currency util: `client/src/utils/currency.js`
- Backend: `server/main.py` (endpoints + filtering), `server/mock_data.py` (data loader)
- Data: `server/data/*.json`
- Global styles: `client/src/App.vue`
- Tests: `tests/backend/` (pytest + FastAPI TestClient, no database needed)

## Design System
- Colors: Slate/gray (`#0f172a`, `#64748b`, `#e2e8f0`)
- Status colors: green / blue / yellow / red
- Charts: Custom SVG elements, CSS Grid for layouts
- No emojis in UI
