from dataclasses import dataclass


@dataclass
class ErrorDetails:
    """エラーの詳細情報を表すクラス

    エラーの詳細情報はフィールド名とメッセージを含むことができる
    """

    message: str  # エラーの説明
    field: str | None = None  # エラーが発生したフィールド名


class BusinessError(Exception):
    """業務例外（BusinessError）の基底クラス

    Description:
    - 業務ルール違反などクライアント起因のエラーを表し、400 系のステータスを返す
    - ガイドラインでは application の exception に定義するとされているが、
      ドメインモデルの不変条件チェックから送出する必要があり、domain → application の
      参照は禁止されているため、domain（contexts/shared）に配置する
    - ドメイン層の例外はすべてこのクラスを継承して定義する
    - 各リソースの例外は、下記の種別クラス（ValidationError など）のいずれかも
      継承すること。GlobalExceptionFilter は種別クラスから HTTP ステータスを決定する
    - 種別クラスを継承しない場合は 400 として扱われる
    """

    def __init__(
        self, code: str, message: str, details: list[ErrorDetails] | None = None
    ):
        self.code = code  # エラーの識別子
        self.message = message  # エラーの説明
        self.details = details if details is not None else []  # エラーの詳細情報
        super().__init__(message)


class ValidationError(BusinessError):
    """入力値が業務ルール上不正であることを表す種別（HTTP 400 相当）"""


class NotFoundError(BusinessError):
    """対象のリソースが存在しないことを表す種別（HTTP 404 相当）"""


class ConflictError(BusinessError):
    """既存のリソースと競合することを表す種別（HTTP 409 相当）

    例: 一意であるべき値の重複、楽観ロックのバージョン不一致
    """
