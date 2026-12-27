
import traceback

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.agent.orchestrator import TwiggyOrchestrator
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models.user import User
from app.models.chat import ChatSession, ChatMessage


router = APIRouter(prefix="/api", tags=["Chat"])
security = HTTPBearer()

orchestrator = TwiggyOrchestrator()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_id: int | None = None


class ChatResponse(BaseModel):
    success: bool
    reply: str
    session_id: int
    tool_used: str | None = None
    tool_result: dict | None = None
    conversation_context: dict | None = None


def get_current_user(
    credentials: HTTPAuthorizationCredentials,
    db: Session
):
    payload = decode_access_token(credentials.credentials)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Invalid token payload"
        )

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid user ID"
        )

    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


@router.post("/chat", response_model=ChatResponse)
async def chat_with_twiggy(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    try:
        # --------------------------------------------
        # 1. AUTHENTICATE USER
        # --------------------------------------------

        current_user = get_current_user(credentials, db)

        # --------------------------------------------
        # 2. LOAD OR CREATE CHAT SESSION
        # --------------------------------------------

        if request.session_id is not None:

            session = (
                db.query(ChatSession)
                .filter(
                    ChatSession.id == request.session_id,
                    ChatSession.user_id == current_user.id
                )
                .first()
            )

            if not session:
                raise HTTPException(
                    status_code=404,
                    detail="Chat session not found"
                )

        else:

            session = ChatSession(
                user_id=current_user.id,
                title=request.message[:50],
                context={}
            )

            db.add(session)
            db.flush()

        saved_session_id = session.id

        # --------------------------------------------
        # 3. LOAD PREVIOUS CONVERSATION
        # --------------------------------------------

        previous_messages = (
            db.query(ChatMessage)
            .filter(
                ChatMessage.session_id == saved_session_id
            )
            .order_by(ChatMessage.id.asc())
            .all()
        )

        conversation_history = [
            {
                "role": message.role,
                "content": message.content
            }
            for message in previous_messages
        ]

        # --------------------------------------------
        # 4. LOAD SAVED AGENT CONTEXT
        # --------------------------------------------

        conversation_context = dict(
            session.context or {}
        )

        # --------------------------------------------
        # 5. SAVE USER MESSAGE
        # --------------------------------------------

        user_message = ChatMessage(
            session_id=saved_session_id,
            role="user",
            content=request.message
        )

        db.add(user_message)

        # IMPORTANT:
        # Commit before calling the orchestrator.
        # This releases SQLite's write transaction.
        db.commit()

        # --------------------------------------------
        # 6. CALL TWIGGY ORCHESTRATOR
        # --------------------------------------------

        result = await orchestrator.chat(
            user_message=request.message,
            access_token=credentials.credentials,
            conversation_history=conversation_history,
            conversation_context=conversation_context
        )

        reply = result.get("reply", "")

        # --------------------------------------------
        # 7. RELOAD SESSION
        # --------------------------------------------

        session = (
            db.query(ChatSession)
            .filter(
                ChatSession.id == saved_session_id,
                ChatSession.user_id == current_user.id
            )
            .first()
        )

        if not session:
            raise RuntimeError(
                "Chat session no longer exists."
            )

        # --------------------------------------------
        # 8. SAVE ASSISTANT RESPONSE
        # --------------------------------------------

        assistant_message = ChatMessage(
            session_id=saved_session_id,
            role="assistant",
            content=reply
        )

        db.add(assistant_message)

        # --------------------------------------------
        # 9. SAVE UPDATED AGENT CONTEXT
        # --------------------------------------------

        session.context = result.get(
            "conversation_context",
            conversation_context
        ) or {}

        # Commit assistant message and context.
        db.commit()

        db.refresh(session)

        # --------------------------------------------
        # 10. RETURN RESPONSE
        # --------------------------------------------

        return ChatResponse(
            success=result.get("success", True),
            reply=reply,
            session_id=saved_session_id,
            tool_used=result.get("tool_used"),
            tool_result=result.get("tool_result"),
            conversation_context=session.context
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()

        print("TWIGGY CHAT ERROR:")
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail="Twiggy Genie could not process your request."
        )
