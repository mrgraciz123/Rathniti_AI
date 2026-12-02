# Rathniti AI — Deployment Environment Variables

## Backend (`rathniti-api`)
| Variable | Required Value | Purpose |
|---|---|---|
| `RATHNITI_ENV` | `demo` | Activates isolated read-only reviewer demo mode (`production` remains default & fail-closed if unset) |
| `CORS_ORIGINS` | `https://<your-frontend>.onrender.com` | Exact allowed frontend origin(s), comma-separated; `*` is explicitly rejected |
| `PYTHON_VERSION` | `3.12.10` | Matches local verified Python version for `.joblib` compatibility |
| `RATHNITI_DB_CONNECTION_URI` | *(optional)* | Defaults to `sqlite:///backend/rathniti-demo.db` in `demo` mode |

## Frontend (`rathniti-web`)
| Variable | Required Value | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `https://<your-backend>.onrender.com` | Embedded by Vite at build time (`frontend/src/apiConfig.ts`) |

## Security Rules
- **Never** copy local `.env` into Render.
- **Never** set `RATHNITI_ENV=development` on a public deployment.
- **Never** commit credentials, admin keys, or `.db` files to GitHub.
