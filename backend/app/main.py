
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database.connection import create_tables

from app.api import (
    auth,
    restaurants,
    menus,
    cart,
    orders,
    chat,
    chat_sessions
)


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering assistant",
    version="1.0.0"
)


# CORS configuration for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API routers
app.include_router(auth.router)
app.include_router(restaurants.router)
app.include_router(menus.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(chat.router)
app.include_router(chat_sessions.router)


@app.on_event("startup")
def startup_event():
    create_tables()
    print("Twiggy Genie backend started successfully!")


@app.get("/")
def home():
    return {
        "success": True,
        "message": "Welcome to Twiggy Genie API"
    }


@app.get("/health")
def health_check():
    return {
        "success": True,
        "status": "healthy"
    }
