from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth_routes import router as auth_router
from app.api.routes import router as api_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.services.graph_engine import graph_engine
from app.services.seed_demo import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    graph_engine.init_neo4j()
    db = SessionLocal()
    try:
        graph_engine.rebuild_from_db(db)
        if settings.seed_demo_on_start:
            seed_demo_data(db)
    finally:
        db.close()
    yield
    graph_engine.close()


app = FastAPI(title="FraudGraph API", version="1.0.0", lifespan=lifespan)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(api_router)
