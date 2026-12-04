from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes.accounts import router as accounts_router
from api.routes.automation import router as automation_router
from api.routes.funnel import router as funnel_router
from api.routes.health import router as health_router
from api.routes.lists import router as lists_router
from api.routes.pipeline import router as pipeline_router
from api.routes.revenue import router as revenue_router

app = FastAPI(title="GTM Intelligence", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(revenue_router)
app.include_router(accounts_router)
app.include_router(funnel_router)
app.include_router(health_router)
app.include_router(pipeline_router)
app.include_router(lists_router)
app.include_router(automation_router)


@app.get("/live")
def live() -> dict:
    return {"status": "ok"}
