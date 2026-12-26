
from fastapi import FastAPI
from app.api import auth
from app.api import cart
from app.database.connection import create_tables
from app.api import restaurants, menus
from app.api import orders

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0"
)


@app.on_event("startup")
def startup():
    create_tables()


app.include_router(restaurants.router)
app.include_router(menus.router)
app.include_router(auth.router)
app.include_router(cart.router)
app.include_router(orders.router)
@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
