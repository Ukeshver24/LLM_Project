# ASTROMIND – LLM frontend

React 19 + Vite 8 + Tailwind CSS 4. Routing with React Router, icons from lucide-react.

## Run (development)

```powershell
npm install      # first time only
npm run dev      # http://localhost:5173
```

The backend must also be running on port 8000. Vite forwards every `/api/...`
request to it (see `vite.config.js`), so the frontend never contains backend
URLs or API keys.

## Other commands

| Command | What it does |
|---|---|
| `npm run lint` | Check the code for mistakes (oxlint) |
| `npm run build` | Build the production version into `dist/` |
| `npm run preview` | Serve the built `dist/` folder locally |

## Folder layout

```
src/
  api/client.js           fetch helper for /api calls (timeouts, friendly errors)
  config/steps.js         the 7 workflow steps (labels, routes, icons)
  hooks/useBackendHealth  polls /api/health every 15 s
  components/             Layout, Sidebar, Panel, PageHeader, BackendStatus
  pages/                  HomePage, StepPlaceholderPage, NotFoundPage
  index.css               Tailwind import + AstroMind dark colour theme
```

Optional: create `frontend/.env.local` with `VITE_USER_NAME=Your Name` to show
your name in the sidebar (this file is git-ignored).
