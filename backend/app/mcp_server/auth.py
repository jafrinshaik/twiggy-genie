
from mcp.server.auth.provider import AccessToken

from app.core.security import decode_access_token
from app.database.connection import SessionLocal

# Import all models so SQLAlchemy can register relationships.
from app.models.user import User
from app.models.cart import Cart
from app.models.order import Order
from app.models.chat import ChatSession
from app.models.dish import Dish
from app.models.restaurant import Restaurant


class TwiggyTokenVerifier:
    """
    Validates Twiggy Genie JWT tokens for MCP requests.
    Uses the existing authentication system and database.
    """

    async def verify_token(self, token: str) -> AccessToken | None:

        # Validate JWT signature and expiry.
        payload = decode_access_token(token)

        if not payload:
            return None

        # Extract authenticated user ID.
        try:
            user_id = int(payload.get("sub"))
            expires_at = int(payload["exp"])
        except (ValueError, TypeError, KeyError):
            return None

        db = SessionLocal()

        try:
            user = db.query(User).filter(
                User.id == user_id
            ).first()

            if not user:
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-genie",
                scopes=[],
                expires_at=expires_at,
                subject=str(user.id),
                claims={
                    "user_id": user.id
                }
            )

        except Exception as error:
            print("MCP token verification error:", repr(error))
            return None

        finally:
            db.close()
