# Twiggy Genie

Twiggy Genie is an AI-powered food ordering assistant that helps users discover restaurants, explore menus, manage their cart, place orders, and track orders through a conversational interface.

The application combines a React frontend, a FastAPI backend, Gemini-powered AI orchestration, and a separate Model Context Protocol (MCP) server that exposes food-ordering tools.

## Live application

- **Frontend:** https://twiggy-genie-sand-phi.vercel.app
- **Backend API / Swagger:** https://twiggy-genie-backend-1e5a.onrender.com/docs
- **MCP service:** https://twiggy-genie-mcp-e4pu.onrender.com

## Key features

- User authentication with JWT.
- Conversational food-ordering experience.
- Restaurant search and menu browsing.
- Add items to the cart and view or clear the cart.
- Preview and place orders.
- Track and cancel orders.
- AI agent that interprets user requests and coordinates backend/MCP tools.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend API | Python, FastAPI |
| AI | Gemini API |
| Agent/tool orchestration | Python agent layer and MCP client |
| Tool server | Model Context Protocol (MCP), Streamable HTTP |
| Database | PostgreSQL |
| ORM / data access | SQLAlchemy |
| Authentication | JWT |
| Frontend hosting | Vercel |
| Backend and MCP hosting | Render |

> Adjust this table if your repository uses additional libraries or different versions.

## High-level request flow

1. A user interacts with Twiggy Genie through the React frontend.
2. The frontend sends authenticated API requests to the FastAPI backend.
3. The backend agent interprets the request and uses Gemini when AI reasoning is needed.
4. For food-ordering actions, the backend MCP client connects to the deployed MCP server and passes the user's JWT.
5. The MCP server verifies the token and executes the appropriate tool using the shared PostgreSQL database.
6. The result is returned through the backend to the frontend.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the component overview and request flow.

## Local development

### Prerequisites

- Python installed
- Node.js and npm installed
- Git
- Access to a Gemini API key
- A PostgreSQL database, or the local database configuration supported by the project

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd <YOUR_REPOSITORY_FOLDER>
```

### 2. Configure the backend

Open the backend directory:

```bash
cd backend
```

Create and activate a virtual environment (Windows PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create a `.env` file in the backend directory. Use the variable names required by your code:

```env
DATABASE_URL=your_database_connection_string
JWT_SECRET=replace_with_a_long_random_secret
GEMINI_API_KEY=your_gemini_api_key
MCP_SERVER_URL=http://127.0.0.1:8001/mcp
```

For local development, set the remaining MCP authentication/resource variables to the local URLs expected by your MCP server configuration. Do not copy production secrets into Git.

Start the FastAPI API using the entry point configured in your repository. For example, if your application exposes `app.main:app`:

```bash
uvicorn app.main:app --reload --port 8000
```

Start the MCP server in a separate terminal using the project's MCP server entry point:

```bash
python -m app.mcp_server.server
```

### 3. Configure the frontend

Open a second terminal and go to the frontend directory:

```bash
cd frontend
```

Install packages:

```bash
npm install
```

Create the frontend environment file (commonly `.env`):

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the development server:

```bash
npm run dev
```

If your repository uses different folder names or application entry points, follow the actual project structure and scripts.

## Deployment overview

- **Vercel:** hosts the React frontend.
- **Render:** hosts the FastAPI backend and the MCP server as separate services.
- **PostgreSQL:** stores application data and is configured through environment variables.

Set production environment variables in the hosting dashboards. The backend's `MCP_SERVER_URL` must point to the MCP service's `/mcp` endpoint. Keep the backend and MCP service configured with the same JWT secret and the same database where required by the token-verification and tool implementation.

## Security notes

- Never commit `.env` files, API keys, JWT secrets, database credentials, or local database files.
- Keep production secrets in Vercel/Render environment settings.
- Use a strong, unique JWT secret in production.
- Do not expose administrative keys in frontend code.
- Review `.gitignore` before pushing changes.

## API documentation

When the backend is running, open:

- Local Swagger UI: `http://127.0.0.1:8000/docs`
- Deployed Swagger UI: https://twiggy-genie-backend-1e5a.onrender.com/docs

## Repository documentation

- [Architecture](ARCHITECTURE.md)
