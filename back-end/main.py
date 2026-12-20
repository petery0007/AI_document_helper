from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
import os
from app.config import settings
from app.db.sqlite_db import init_db
from app.api.document_api import router as document_router
from app.api.conversation_api import router as conversation_router
from app.api.chat_api import router as chat_router

app = FastAPI(title="DocSmart RAG API")

# 跨域配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(document_router)
app.include_router(conversation_router)
app.include_router(chat_router)

@app.on_event("startup")
def startup_event():
    init_db()
    os.makedirs("data/uploads", exist_ok=True)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.SERVER_HOST, port=settings.SERVER_PORT)