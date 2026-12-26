
from mcp.server.auth.provider import AccessToken

from app.core.security import decode_access_token
from app.database.connection import SessionLocal
from app.models.user import User


class TwiggyTokenVerifier:
    """
    Validates Twiggy Genie JWT tokens for MCP requests.
    Uses the existing authentication system and database.
    """

    async def verify_token(self, token: str) -> AccessToken | None:

        # Validate JWT signature, expiry and token type
        payload = decode_access_token(token)

        if not payload:
            return None

        # Extract authenticated user ID
        try:
            user_id = int(payload.get("sub"))
        except (ValueError, TypeError):
            return None

        # Verify that the user still exists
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
                expires_at=int(payload["exp"]),
                subject=str(user.id),
                claims={
                    "user_id": user.id
                }
            )

        except (KeyError, TypeError, ValueError):
            return None

        finally:
            db.close()
