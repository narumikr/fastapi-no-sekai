import logging
from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.adapter.schema.error_schema import ErrorDetail, ErrorResponse
from app.application.exception.application_error import ApplicationError
from app.contexts.shared.business_error import (
    BusinessError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger(__name__)

# 業務例外の種別 → HTTP ステータス。
# 個別リソースの例外は登録せず、種別クラスを継承させることでステータスを決める。
BUSINESS_ERROR_STATUS_MAP: dict[type[BusinessError], int] = {
    ValidationError: 400,
    NotFoundError: 404,
    ConflictError: 409,
}
DEFAULT_BUSINESS_ERROR_STATUS = 400

# リクエスト入力検証の loc 先頭に付く入力元の識別子（フィールド名からは除外する）
_REQUEST_LOCATIONS = {"body", "query", "path", "header", "cookie"}


def resolve_business_status(exc: BusinessError) -> int:
    """業務例外の継承関係から HTTP ステータスを決定する

    Description:
    - MRO を先頭から辿り、最初に見つかった種別クラスのステータスを採用する
    - どの種別クラスも継承していない場合は 400 とする
    """
    for cls in type(exc).__mro__:
        if cls in BUSINESS_ERROR_STATUS_MAP:
            return BUSINESS_ERROR_STATUS_MAP[cls]
    return DEFAULT_BUSINESS_ERROR_STATUS


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[ErrorDetail] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(code=code, message=message, details=details or [])
    return JSONResponse(
        status_code=status_code, content=body.model_dump(), headers=headers
    )


async def business_error_handler(request: Request, exc: BusinessError) -> JSONResponse:
    """業務例外（4xx）を ErrorResponse に変換する"""
    status_code = resolve_business_status(exc)
    logger.warning(
        "業務例外を捕捉しました: %s %s status=%d code=%s message=%s",
        request.method,
        request.url.path,
        status_code,
        exc.code,
        exc.message,
    )
    return _error_response(
        status_code,
        exc.code,
        exc.message,
        [ErrorDetail(message=d.message, field=d.field) for d in exc.details],
    )


async def application_error_handler(
    request: Request, exc: ApplicationError
) -> JSONResponse:
    """アプリケーション例外（想定内のシステム障害）を 500 の ErrorResponse に変換する

    Description:
    - 調査用の detail はログにのみ出力し、レスポンスには含めない
    """
    logger.error(
        "アプリケーション例外を捕捉しました: %s %s code=%s detail=%s",
        request.method,
        request.url.path,
        exc.code,
        exc.detail,
        exc_info=exc,
    )
    return _error_response(500, exc.code, exc.message)


async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """リクエストのスキーマ検証エラーを 422 の ErrorResponse に変換する

    Description:
    - 入力値そのものはログ・レスポンスに含めない（機密情報の混入防止）
    """
    details = []
    for error in exc.errors():
        loc = [str(part) for part in error.get("loc", ())]
        if loc and loc[0] in _REQUEST_LOCATIONS:
            loc = loc[1:]
        details.append(
            ErrorDetail(message=error.get("msg", ""), field=".".join(loc) or None)
        )
    logger.warning(
        "リクエストの検証エラーを捕捉しました: %s %s fields=%s",
        request.method,
        request.url.path,
        [d.field for d in details],
    )
    return _error_response(
        422, "VALIDATION_ERROR", "リクエストの内容が不正です。", details
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """フレームワークの HTTPException（404, 405 など）を ErrorResponse に変換する"""
    try:
        code = HTTPStatus(exc.status_code).name
    except ValueError:
        code = "HTTP_ERROR"
    log = logger.error if exc.status_code >= 500 else logger.warning
    log(
        "HTTP 例外を捕捉しました: %s %s status=%d",
        request.method,
        request.url.path,
        exc.status_code,
    )
    return _error_response(exc.status_code, code, str(exc.detail), headers=exc.headers)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """想定外の例外（バグ等）を 500 の ErrorResponse に変換する"""
    logger.error(
        "予期しない例外が発生しました: %s %s",
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return _error_response(
        500, "INTERNAL_SERVER_ERROR", "予期しないエラーが発生しました。"
    )
