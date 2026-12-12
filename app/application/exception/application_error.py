from enum import Enum


class ApplicationErrorCode(Enum):
    """アプリケーション例外のエラーコードとクライアント向けメッセージ定義

    Description:
    - システム側の要因で処理を継続できない場合のエラーを一元管理する
    - メッセージはクライアントに返るため、内部事情（SQL・スタックトレース等）を含めない
    """

    DATA_INTEGRITY_VIOLATION = (
        "データの整合性制約に違反したため、処理を完了できませんでした。"
    )

    INCONSISTENT_STATE = "データの状態が不整合なため、処理を完了できませんでした。"


class ApplicationError(Exception):
    """アプリケーション例外（システム側の要因による 500 系エラー）の基底クラス

    Description:
    - 業務例外（BusinessError, 4xx）とは異なり、利用者の操作では解消できない
      「想定内のシステム障害」を表す。想定外のバグ（素の Exception）とも区別する
    - GlobalExceptionFilter で 500 に変換され、ERROR レベルで記録される

    Args:
    - error: ApplicationErrorCode - エラーコードとクライアント向けメッセージ
    - detail: str | None - ログにのみ出力する調査用の補足情報（レスポンスには含めない）
    """

    def __init__(self, error: ApplicationErrorCode, detail: str | None = None):
        self.code = error.name
        self.message = error.value
        self.detail = detail
        super().__init__(error.value)
