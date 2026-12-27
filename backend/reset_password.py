
from app.database.connection import SessionLocal
from app.models.user import User
from app.core.security import hash_password, verify_password

db = SessionLocal()

try:
    user = db.query(User).filter(
        User.id == 8,
        User.email == "twiggytest@example.com"
    ).first()

    if not user:
        print("Account not found!")
    else:
        password = input("Enter your new password: ")
        confirm = input("Confirm your new password: ")

        if not password or password != confirm:
            print("Passwords do not match!")
        else:
            user.password_hash = hash_password(password)
            db.commit()
            db.refresh(user)

            print(
                "SUCCESS!"
                if verify_password(password, user.password_hash)
                else "Verification failed!"
            )

finally:
    db.close()
