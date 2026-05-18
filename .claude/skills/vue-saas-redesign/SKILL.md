---
name: vue-saas-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface — replaces top nav with a vertical left sidebar, applies a consistent spacing system, and polishes the overall look.
---

# Vue SaaS UI Redesign

Transform the app from a top-navigation layout into a professional SaaS interface with a fixed vertical left sidebar.

## What this skill changes

| Before | After |
|---|---|
| Horizontal top nav bar | Fixed 240px left sidebar |
| Nav links in a row | Stacked nav links with icons |
| FilterBar below the nav | Inline sub-header inside main content |
| Flat global card styles | Polished cards with refined shadows |
| Ad-hoc spacing | Consistent 8px-grid spacing via CSS vars |

---

## Step 1 — Read the current layout

Before writing any code, read these files to understand the current structure:
- `client/src/App.vue` — top nav, global styles, layout structure
- `client/src/components/FilterBar.vue` — filter bar component
- `client/src/main.js` — routes (to know all nav destinations)

---

## Step 2 — Plan (confirm with user if unsure)

The redesign touches exactly three files:

1. **`client/src/App.vue`** — the biggest change; replaces `.top-nav` with a sidebar, restructures the layout, updates global styles
2. **`client/src/components/FilterBar.vue`** — minor: remove any top-nav positioning assumptions if present
3. No view files need changes (views are already self-contained)

**Mandatory rule:** Delegate ALL `.vue` file edits to the `vue-expert` subagent in a single agent call. Do not edit `.vue` files yourself.

---

## Step 3 — Design spec to implement

### Layout structure

```
┌──────────────────────────────────────────────────────┐
│  [sidebar 240px]  │  [main content — flex: 1]        │
│                   │  ┌────────────────────────────┐  │
│  Logo + brand     │  │ FilterBar (sub-header)     │  │
│                   │  └────────────────────────────┘  │
│  Nav links        │  <router-view />                 │
│  (with icons)     │                                  │
│                   │                                  │
│  ─────────────    │                                  │
│  Profile + Lang   │                                  │
└──────────────────────────────────────────────────────┘
```

The `.app` root becomes `display: flex; flex-direction: row; min-height: 100vh`.

### Sidebar spec

```css
.sidebar {
  width: 240px;
  min-height: 100vh;
  background: #0f172a;       /* dark slate — professional SaaS look */
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 0; left: 0;
  z-index: 100;
}
```

**Sidebar sections (top to bottom):**
1. `.sidebar-brand` — logo text + subtitle, ~72px tall, border-bottom `1px solid rgba(255,255,255,0.08)`
2. `.sidebar-nav` — `flex: 1; padding: 12px 8px; overflow-y: auto`
3. `.sidebar-footer` — LanguageSwitcher + ProfileMenu, `padding: 12px; border-top: 1px solid rgba(255,255,255,0.08)`

**Nav link style (inactive):**
```css
.sidebar-nav a {
  display: flex; align-items: center; gap: 10px;
  padding: 9px 12px;
  border-radius: 7px;
  color: #94a3b8;
  font-size: 0.875rem; font-weight: 500;
  text-decoration: none;
  transition: all 0.15s ease;
  margin-bottom: 2px;
}
.sidebar-nav a:hover { background: rgba(255,255,255,0.06); color: #e2e8f0; }
.sidebar-nav a.active { background: #1e40af; color: #ffffff; }
```

**Nav icons:** Use inline SVG `<svg>` elements (24×24, `fill="none"`, `stroke="currentColor"`, `stroke-width="1.75"`, `stroke-linecap="round"`, `stroke-linejoin="round"`). One icon per route:

| Route | Label | Icon path |
|---|---|---|
| `/` | Overview | `M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6` |
| `/inventory` | Inventory | `M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4` |
| `/orders` | Orders | `M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01` |
| `/spending` | Finance | `M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z` |
| `/demand` | Demand | `M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z` |
| `/reports` | Reports | `M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z` |
| `/restocking` | Restocking | `M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15` |

### Main content area

```css
.main-wrapper {
  margin-left: 240px;     /* matches sidebar width */
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  background: #f8fafc;
}
```

The `<FilterBar />` sits at the top of `.main-wrapper` (above `<router-view />`), inside a `.filter-bar-container` with:
```css
.filter-bar-container {
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  padding: 0 2rem;
  position: sticky; top: 0; z-index: 50;
}
```

The `<router-view />` is wrapped in:
```css
.page-content {
  flex: 1;
  max-width: 1400px;
  width: 100%;
  margin: 0 auto;
  padding: 1.75rem 2rem;
}
```

### Updated global card styles

Replace existing `.card` styles with these more polished versions:

```css
.card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  border: 1px solid #e2e8f0;
  margin-bottom: 1.5rem;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03);
}
.card:hover {
  box-shadow: 0 4px 12px rgba(0,0,0,0.07);
  border-color: #cbd5e1;
}
.card-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 1.25rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid #f1f5f9;
}
.card-title {
  font-size: 1rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.015em;
}
```

### Updated stat-card styles

```css
.stat-card {
  background: white;
  padding: 1.25rem 1.5rem;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px rgba(0,0,0,0.04);
  transition: all 0.2s ease;
}
.stat-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: #64748b;
  margin-bottom: 0.625rem;
}
.stat-value {
  font-size: 2rem;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: #0f172a;
}
```

### CSS variables to add at `:root`

```css
:root {
  --sidebar-width: 240px;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03);
  --shadow-md: 0 4px 12px rgba(0,0,0,0.07);
}
```

---

## Step 4 — Delegate to vue-expert

Call the `vue-expert` subagent with:
- The full current content of `client/src/App.vue` (read it first)
- The full current content of `client/src/components/FilterBar.vue` (read it first)  
- The complete design spec from Step 3 above
- The instruction to implement all changes in both files

Key instructions for vue-expert:
- Keep ALL existing `<script>` logic in App.vue exactly as-is (tasks, auth, i18n, modal state) — only change the template structure and styles
- The `ProfileMenu` and `LanguageSwitcher` components move to `.sidebar-footer` inside the sidebar
- The `@show-profile-details` and `@show-tasks` event handlers stay on `ProfileMenu`
- The modals (`ProfileDetailsModal`, `TasksModal`) stay at the bottom of the template, unchanged
- Use `router-link` with `:class="{ active: $route.path === route }"` for active state — same pattern as before
- Do not add emojis to any nav labels

---

## Step 5 — Verify in browser

After vue-expert finishes:
1. Use Playwright MCP to screenshot `http://localhost:3000`
2. Confirm the sidebar is visible on the left, routes are accessible, and the filter bar appears below the sidebar brand
3. Navigate to at least two views (e.g., `/orders`, `/restocking`) and confirm layout is correct
4. If any layout issues: diagnose and fix by delegating targeted corrections back to vue-expert

---

## Common issues to watch for

- **Sidebar overlap**: If content goes under the sidebar, check `margin-left: 240px` on `.main-wrapper`
- **Filter bar scrolling**: Ensure `position: sticky; top: 0` is on the filter bar container so it stays visible when scrolling views
- **Active link not highlighting**: Check that `:class="{ active: $route.path === '/path' }"` uses exact path matching; for `/` use `$route.path === '/'`
- **ProfileMenu z-index**: The profile dropdown must have a higher z-index than the sidebar (use `z-index: 200` on the dropdown)
- **Mobile**: This redesign targets desktop only; do not add mobile breakpoints unless explicitly requested
