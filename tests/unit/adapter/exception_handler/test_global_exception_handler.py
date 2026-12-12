import asyncio
import json
import logging
from unittest.mock import Mock

import pytest
from fastapi.exceptions import RequestValidationError

from app.adapter.exception_handler.global_exception_handler import (
    application_error_handler,
    business_error_handler,
    request_validation_exception_handler,
    resolve_business_status,
    unhandled_exception_handler,
)
from app.application.exception.application_error import (
    ApplicationError,
    ApplicationErrorCode,
)
from app.contexts.artist.artist_error import (
    ArtistDuplicateNameError,
    ArtistErrorCode,
    ArtistValidationError,
)
from app.contexts.shared.business_error import (
    BusinessError,
    ConflictError,
    NotFoundError,
    ValidationError,
)


def _make_request(method: str = "POST", path: str = "/artists") -> Mock:
    request = Mock()
    request.method = method
    request.url.path = path
    return request


class TestBusinessErrorLogging:
    def test_業務例外は_WARNING_レベルで記録される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        request = _make_request()
        exc = ArtistValidationError(ArtistErrorCode.NAME_REQUIRED)

        asyncio.run(business_error_handler(request, exc))

        warnings = [r for r in app_caplog.records if r.levelno == logging.WARNING]
        assert len(warnings) == 1

    def test_業務例外のログには_メソッド_パス_ステータス_コード_メッセージが含まれる(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        request = _make_request(method="POST", path="/artists")
        exc = ArtistValidationError(ArtistErrorCode.NAME_REQUIRED)

        asyncio.run(business_error_handler(request, exc))

        msg = next(
            r.getMessage() for r in app_caplog.records if r.levelno == logging.WARNING
        )
        assert "POST" in msg
        assert "/artists" in msg
        assert "400" in msg
        assert "NAME_REQUIRED" in msg
        assert ArtistErrorCode.NAME_REQUIRED.value in msg

    def test_重複エラーはステータス_409_として記録される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        request = _make_request()
        exc = ArtistDuplicateNameError(ArtistErrorCode.DUPLICATE_NAME)

        asyncio.run(business_error_handler(request, exc))

        msg = next(
            r.getMessage() for r in app_caplog.records if r.levelno == logging.WARNING
        )
        assert "409" in msg
        assert "DUPLICATE_NAME" in msg

    def test_マップ未登録の業務例外はステータス_400_として記録される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        class UnknownBusinessError(BusinessError):
            pass

        request = _make_request()
        exc = UnknownBusinessError(code="UNKNOWN", message="unknown error")

        asyncio.run(business_error_handler(request, exc))

        msg = next(
            r.getMessage() for r in app_caplog.records if r.levelno == logging.WARNING
        )
        assert "400" in msg


class TestUnhandledExceptionLogging:
    def test_想定外例外は_ERROR_レベルで記録される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        request = _make_request()
        exc = RuntimeError("boom!")

        asyncio.run(unhandled_exception_handler(request, exc))

        errors = [r for r in app_caplog.records if r.levelno == logging.ERROR]
        assert len(errors) == 1

    def test_想定外例外のログには_メソッド_パスが含まれる(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        request = _make_request(method="GET", path="/artists/42")
        exc = RuntimeError("boom!")

        asyncio.run(unhandled_exception_handler(request, exc))

        msg = next(
            r.getMessage() for r in app_caplog.records if r.levelno == logging.ERROR
        )
        assert "GET" in msg
        assert "/artists/42" in msg

    def test_想定外例外はトレースバック情報を含めて記録される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        request = _make_request()
        exc = RuntimeError("boom!")

        asyncio.run(unhandled_exception_handler(request, exc))

        record = next(r for r in app_caplog.records if r.levelno == logging.ERROR)
        assert record.exc_info is not None
        assert record.exc_info[0] is RuntimeError


class _ResourceValidationError(ValidationError):
    pass


class _ResourceNotFoundError(NotFoundError):
    pass


class _ResourceConflictError(ConflictError):
    pass


class TestResolveBusinessStatus:
    @pytest.mark.parametrize(
        ("exc", "expected"),
        [
            (_ResourceValidationError("X", "x"), 400),
            (_ResourceNotFoundError("X", "x"), 404),
            (_ResourceConflictError("X", "x"), 409),
        ],
    )
    def test_種別クラスを継承した例外は種別のステータスになる(
        self, exc: BusinessError, expected: int
    ):
        assert resolve_business_status(exc) == expected

    def test_リソース固有の例外は個別登録なしで種別から判定される(self):
        assert (
            resolve_business_status(
                ArtistDuplicateNameError(ArtistErrorCode.DUPLICATE_NAME)
            )
            == 409
        )
        assert (
            resolve_business_status(
                ArtistValidationError(ArtistErrorCode.NAME_REQUIRED)
            )
            == 400
        )


class TestApplicationErrorHandler:
    def test_500とエラーコードを返しdetailはレスポンスに含めない(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        exc = ApplicationError(
            ApplicationErrorCode.DATA_INTEGRITY_VIOLATION, detail="internal-detail"
        )

        response = asyncio.run(application_error_handler(_make_request(), exc))

        assert response.status_code == 500
        body = json.loads(bytes(response.body))
        assert body["code"] == "DATA_INTEGRITY_VIOLATION"
        assert "internal-detail" not in json.dumps(body)

    def test_ERRORレベルでdetailを含めて記録される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        exc = ApplicationError(
            ApplicationErrorCode.INCONSISTENT_STATE, detail="internal-detail"
        )

        asyncio.run(application_error_handler(_make_request(), exc))

        record = next(r for r in app_caplog.records if r.levelno == logging.ERROR)
        assert "INCONSISTENT_STATE" in record.getMessage()
        assert "internal-detail" in record.getMessage()
        assert record.exc_info is not None


class TestRequestValidationExceptionHandler:
    def test_422のErrorResponse形式でフィールド名と共に返る(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        exc = RequestValidationError(
            [
                {
                    "loc": ("body", "artist_name"),
                    "msg": "Field required",
                    "type": "missing",
                    "input": {"password": "secret"},
                }
            ]
        )

        response = asyncio.run(
            request_validation_exception_handler(_make_request(), exc)
        )

        assert response.status_code == 422
        body = json.loads(bytes(response.body))
        assert body["code"] == "VALIDATION_ERROR"
        assert body["details"] == [
            {"message": "Field required", "field": "artist_name"}
        ]
        assert "secret" not in json.dumps(body)
        assert all("secret" not in r.getMessage() for r in app_caplog.records)
