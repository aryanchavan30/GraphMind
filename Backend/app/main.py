from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.init_db import init_db


def _check_optional_deps():
    """Check optional dependencies at startup and warn about missing ones."""
    optional = {
        "langchain_community": "langchain-community",
        "langchain_huggingface": "langchain-huggingface",
        "langchain_text_splitters": "langchain-text-splitters",
        "faiss": "faiss-cpu",
        "chromadb": "chromadb",
        "pdfplumber": "pdfplumber",
    }
    missing = []
    for module, pip_name in optional.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(pip_name)
    if missing:
        print(f"\n⚠️  Missing optional packages (RAG features will fail at runtime):")
        print(f"   pip install {' '.join(missing)}\n")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _check_optional_deps()
    await init_db()
    yield


app = FastAPI(title="LangGraph Workflow Builder", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def health():
    return {"status": "ok"}


# Router imports
from app.auth.routes import router as auth_router  # noqa: E402
from app.api.workflows import router as workflows_router  # noqa: E402
from app.api.nodes import router as nodes_router  # noqa: E402
from app.api.execute import router as execute_router  # noqa: E402
from app.api.export import router as export_router  # noqa: E402
from app.api.templates import router as templates_router  # noqa: E402
from app.api.upload import router as upload_router  # noqa: E402
from app.api.settings import router as settings_router  # noqa: E402

app.include_router(auth_router, prefix="/api")
app.include_router(workflows_router, prefix="/api")
app.include_router(nodes_router, prefix="/api")
app.include_router(execute_router)
app.include_router(export_router)
app.include_router(templates_router)
app.include_router(upload_router)
app.include_router(settings_router, prefix="/api")
