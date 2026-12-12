from enum import Enum

from app.contexts.shared.business_error import (
    BusinessError,
    ConflictError,
    ErrorDetails,
    ValidationError,
)


class ArtistErrorCode(Enum):
    """アーティストドメインのエラーコードとメッセージ定義

    エラーはこのクラスで一元管理する
    """

    NAME_REQUIRED = "アーティスト名は必須です。"

    NAME_TOO_LONG = "アーティスト名は50文字以内で入力してください。"

    DUPLICATE_NAME = "同じアーティスト名が既に存在しています。"

    INVALID_ID = "アーティストIDが不正です。"


class ArtistError(BusinessError):
    """アーティストドメイン例外の基底クラス"""

    def __init__(
        self, error: ArtistErrorCode, details: list[ErrorDetails] | None = None
    ):
        super().__init__(code=error.name, message=error.value, details=details)


class ArtistValidationError(ArtistError, ValidationError):
    """アーティストのバリデーションエラー"""


class ArtistDuplicateNameError(ArtistError, ConflictError):
    """アーティスト名の重複エラー"""
