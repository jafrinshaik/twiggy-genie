# Twiggy Genie — Architecture

## 1. System overview

Twiggy Genie is organized into four main parts:

1. **Frontend:** React application that provides the user interface and sends requests to the backend.
2. **Backend API:** FastAPI application that handles authentication, application workflows, chat requests, and AI-agent orchestration.
3. **AI agent and MCP client:** The backend agent interprets the user's message and invokes MCP tools when a food-ordering operation is required.
4. **MCP server and database:** A separate MCP service exposes restaurant and ordering tools. The tools access application data in PostgreSQL.

## 2. Deployment architecture

```mermaid
flowchart TD
    U[User / Browser]
    FE[React + Vite Frontend<br/>Vercel]
    API[FastAPI Backend<br/>Render]
    AGENT[AI Agent / Orchestrator]
    GEMINI[Gemini API]
    CLIENT[MCP Client]
    MCP[MCP Server<br/>Render]
    AUTH[JWT Token Verification]
    DB[(PostgreSQL Database)]

    U --> FE
    FE -->|HTTPS + JWT| API
    API --> AGENT
    AGENT -->|LLM request when needed| GEMINI
    AGENT --> CLIENT
    CLIENT -->|Streamable HTTP /mcp<br/>Bearer JWT| MCP
    MCP --> AUTH
    AUTH --> DB
    MCP -->|Tool operations| DB
    MCP --> CLIENT
    CLIENT --> AGENT
    AGENT --> API
    API --> FE
    FE --> U
```

## 3. Component responsibilities

### Frontend — React and Vite

- Presents the chat and food-ordering interface.
- Collects user input and displays assistant responses.
- Calls backend API endpoints using the configured API base URL.
- Stores and attaches the user's JWT according to the frontend authentication implementation.
- Displays restaurant, menu, cart, and order information returned by the backend.

**Deployment:** Vercel.

### Backend — FastAPI

- Exposes REST API endpoints to the frontend.
- Handles user authentication and JWT creation/validation.
- Receives chat messages and coordinates the agent workflow.
- Creates an MCP client session using the user's access token.
- Returns tool and assistant results to the frontend.
- Uses SQLAlchemy for database access where applicable.

**Deployment:** Render.

### AI agent / orchestrator

- Processes the user's natural-language request.
- Uses the configured Gemini model for language understanding and response generation.
- Decides when an available food-ordering tool is needed.
- Passes tool results into the response workflow.
- Returns a user-friendly response through the backend API.

### MCP client

- Runs as part of the backend application.
- Connects to the MCP server using Streamable HTTP.
- Sends the user's JWT as a Bearer token.
- Initializes an MCP session and invokes the tools exposed by the MCP server.

The configured `MCP_SERVER_URL` should use the complete MCP endpoint, including `/mcp`.

### MCP server

- Runs as a separate service.
- Exposes food-ordering capabilities as MCP tools.
- Verifies incoming access tokens through the configured token verifier.
- Uses the authenticated user identity when performing user-specific operations.
- Reads and writes application data through the database layer.

Tools implemented in the project include:

- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `clear_cart`
- `view_cart`
- `preview_order`
- `place_order`
- `track_order`
- `cancel_order`

**Deployment:** Render.

### Database — PostgreSQL

The database stores application information such as users, restaurants, dishes, carts, cart items, orders, order items, and chat-related records, according to the models enabled in the project.

The backend and MCP service must use the intended shared database configuration so that authentication and tool operations work against consistent application data.

## 4. Typical chat request sequence

```mermaid
sequenceDiagram
    actor User
    participant Frontend
    participant Backend as FastAPI Backend
    participant Agent as AI Agent
    participant Gemini
    participant MCPClient as MCP Client
    participant MCPServer as MCP Server
    participant DB as PostgreSQL

    User->>Frontend: Send a food-ordering message
    Frontend->>Backend: Chat request + JWT
    Backend->>Agent: Process message and user context
    Agent->>Gemini: Interpret request / generate response
    Gemini-->>Agent: Model response or tool decision
    Agent->>MCPClient: Invoke required food tool
    MCPClient->>MCPServer: MCP request + Bearer JWT
    MCPServer->>MCPServer: Verify JWT and identify user
    MCPServer->>DB: Read or update relevant records
    DB-->>MCPServer: Query result
    MCPServer-->>MCPClient: Tool result
    MCPClient-->>Agent: Tool result
    Agent-->>Backend: Final assistant response
    Backend-->>Frontend: API response
    Frontend-->>User: Display result
```

The exact number and order of Gemini calls can vary by agent implementation and request type. Simple API operations may follow a different path.

## 5. Authentication and trust boundaries

- The user authenticates through the backend and receives a JWT.
- The frontend sends the token with protected API requests.
- The backend MCP client forwards the token to the MCP server as a Bearer token.
- The MCP token verifier validates the token using the backend's token-decoding logic and checks that the user exists.
- MCP tools use the verified user identity for user-specific operations such as cart and order management.

### Important production configuration

Configure secrets in the Render environment settings, not in source code:

- `JWT_SECRET`: the same signing secret in the backend and MCP service when both validate the same tokens.
- `DATABASE_URL`: the intended PostgreSQL connection string for both services.
- `MCP_SERVER_URL`: backend-to-MCP URL, including `/mcp`.
- `MCP_RESOURCE_URL`: the MCP resource URL expected by the MCP server configuration.
- `AUTH_ISSUER_URL`: the backend issuer/base URL expected by the MCP server configuration.
- `GEMINI_API_KEY`: the key used by the backend AI client.

Use the exact environment variable names expected by the code. Never commit real values to GitHub.

## 6. Hosting and network flow

| Component | Hosting | Purpose |
|---|---|---|
| React frontend | Vercel | User-facing web application |
| FastAPI backend | Render | REST API, authentication, agent orchestration |
| MCP server | Render | MCP tool endpoint |
| PostgreSQL | Managed PostgreSQL service | Persistent application data |
| Gemini | Google AI API | Language-model capability |

Production frontend-to-backend and backend-to-MCP communication should use the deployed HTTPS URLs.

## 7. Error investigation checklist

If chat or a tool call fails, check the following in order:

1. Confirm the frontend's API base URL points to the deployed FastAPI backend.
2. Confirm the backend service is live and its Swagger page loads.
3. Confirm the backend's `MCP_SERVER_URL` points to the MCP service and ends in `/mcp`.
4. Confirm the MCP service is live.
5. Confirm the backend and MCP service use the intended same JWT secret and PostgreSQL database.
6. Confirm `AUTH_ISSUER_URL` and `MCP_RESOURCE_URL` match the values expected by the MCP server configuration.
7. Inspect the backend and MCP service logs for the actual exception.
8. Confirm the Gemini API key and model configuration are valid if the failure occurs during AI processing.

A normal browser GET request to the MCP endpoint is not necessarily a complete MCP health test; the endpoint is designed for MCP protocol communication.

## 8. Future improvements

Potential future improvements include:

- Automated backend and frontend tests in the deployment pipeline.
- Structured logging and request correlation across backend and MCP services.
- Health-check endpoints and uptime monitoring.
- Rate limiting and stronger production security controls.
- Improved retry handling and user-friendly error messages.
- More detailed architecture and database-relationship diagrams.
