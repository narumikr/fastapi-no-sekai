import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.adapter.controller.artist_controller import router as artist_router
from app.adapter.exception_handler.global_exception_handler import (
    application_error_handler,
    business_error_handler,
    http_exception_handler,
    request_validation_exception_handler,
    unhandled_exception_handler,
)
from app.adapter.infrastructure.db.base_entity import Base
from app.application.exception.application_error import ApplicationError
from app.contexts.shared.business_error import BusinessError
from app.core.database import engine
from app.core.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("アプリケーションを起動します")
    if os.getenv("DATABASE_SYNC", "false").lower() == "true":
        import app.adapter.infrastructure.db  # noqa: F401

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("データベーススキーマを同期しました")
    yield
    await engine.dispose()
    logger.info("アプリケーションを終了します")


app = FastAPI(lifespan=lifespan)

# 例外ハンドラの登録
# `add_exception_handler` はハンドラの型を (Request, Exception) に固定するため、
# 具体的な例外型を受けるハンドラの登録には `typing.cast` が必要になる。
# cast で型チェックを握りつぶさないよう `exception_handler` デコレータで登録する
app.exception_handler(BusinessError)(business_error_handler)
app.exception_handler(ApplicationError)(application_error_handler)
app.exception_handler(RequestValidationError)(request_validation_exception_handler)
app.exception_handler(StarletteHTTPException)(http_exception_handler)
app.exception_handler(Exception)(unhandled_exception_handler)

# ルーターの登録
app.include_router(artist_router, prefix="/artists", tags=["artists"])
