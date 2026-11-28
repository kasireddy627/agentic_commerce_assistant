from contextlib import asynccontextmanager
from fastapi import FastAPI

from backend.api import agent, auth, orders, payments, products, users
from backend.core.config import settings
from backend.core.database import init_db
from backend.services.product_catalog import seed_inventory


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    seed_inventory()
    yield


app = FastAPI(title=settings.APP_NAME, version="2.0.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(agent.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}