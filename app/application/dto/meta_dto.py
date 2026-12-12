from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AuditDto:
    """監査情報DTOクラス

    Attributes:
    - created_at: 作成日時
    - created_by: 作成者
    - last_updated_at: 最終更新日時
    - last_updated_by: 最終更新者
    """

    created_at: datetime
    created_by: str
    last_updated_at: datetime
    last_updated_by: str


@dataclass(frozen=True)
class MetaDto(AuditDto):
    """メタ情報DTOクラス（監査情報に論理削除・楽観ロックの情報を加えたもの）

    Attributes:
    - deleted_at: 削除日時
    - deleted_by: 削除者
    - version: 楽観ロックのバージョン番号
    """

    deleted_at: datetime | None
    deleted_by: str | None
    version: int
