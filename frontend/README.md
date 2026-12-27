# Twiggy Genie Frontend

Premium animated React + Vite frontend for the Twiggy Genie FastAPI backend.

## Requirements
- Node.js 18.18+ (Node 20 LTS recommended)
- Backend running at `http://127.0.0.1:8000`

## Setup (PowerShell)
```powershell
cd C:\Users\jafre\Music\twiggy-genie\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open http://localhost:5173

## Backend connection
The API base URL is configured in `.env`:
`VITE_API_BASE_URL=http://127.0.0.1:8000`

The frontend uses:
- `POST /api/auth/login`
- `POST /api/auth/register`
- `POST /api/chat`
- `GET /api/chat-sessions/`
- `GET /api/chat-sessions/{id}`
- `DELETE /api/chat-sessions/{id}`

Restaurant, menu, cart and order routes are centralized in `src/services/api.js`. If your Swagger route names or request fields differ, adjust them there without changing the UI.

## Notes
- Never put Gemini keys, database credentials, or server secrets in the frontend `.env`.
- Only the public backend URL belongs in `VITE_` variables.
- For browser access, FastAPI CORS must allow `http://localhost:5173`.
