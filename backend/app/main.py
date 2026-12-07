import os
import logging

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.routers.search import router as search_router
from app.usage_limits import search_rate_limiter


load_dotenv()
logging.basicConfig(level=logging.INFO)

# Comma-separated list, e.g. "https://smart-search.vercel.app,http://localhost:5173".
FRONTEND_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")
    if origin.strip()
]

app = FastAPI(
    title="Smart Search API",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)



@app.middleware("http")
async def limit_search_rate(request: Request, call_next):
    if request.method == "POST" and request.url.path.endswith("/smart-search"):
        # On Vercel, x-real-ip is set by the platform to the visitor's address.
        client = (
            request.headers.get("x-real-ip") if os.getenv("VERCEL") else None
        ) or (request.client.host if request.client else "unknown")
        if not search_rate_limiter.allow(client):
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many searches. Please wait a minute and try again."},
                headers={"Retry-After": "60"},
            )
    return await call_next(request)


app.include_router(search_router)
# On Vercel the frontend calls /api/... on the same domain and the prefix is
# kept when the request reaches this app, so serve the routes there as well.
app.include_router(search_router, prefix="/api", include_in_schema=False)


@app.get("/")
@app.get("/api/", include_in_schema=False)
def home():
    return {
        "message": "Smart Search API is running"
    }
