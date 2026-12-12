from datetime import UTC, datetime

from app.adapter.infrastructure.db.base_entity import BaseEntity
from app.contexts.shared.meta_model import MetaModel


def _to_utc(value: datetime) -> datetime:
    """DB から読み出した日時を UTC の aware datetime に正規化する

    Description:
    - DB セッションのタイムゾーン設定に関わらず、アプリ内部では UTC で扱うため
    - naive な値は UTC で保存されたものとみなす
    """
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class MetaMapper:
    """ORMエンティティのメタ情報をドメインモデルへ変換するクラス

    Description:
    - ORM モデルをドメインモデルに詰め替える処理のため、infrastructure に閉じ込める
      （adapter の mapper コンポーネントはスキーマと DTO の変換を担う）
    """

    @staticmethod
    def to_meta_model(entity: BaseEntity) -> MetaModel:
        """ORMエンティティからMetaModelを生成する

        Description:
        - 日時はすべて UTC に正規化して返す
        """
        return MetaModel(
            created_at=_to_utc(entity.created_at),
            created_by=entity.created_by,
            last_updated_at=_to_utc(entity.last_updated_at),
            last_updated_by=entity.last_updated_by,
            deleted_at=_to_utc(entity.deleted_at) if entity.deleted_at else None,
            deleted_by=entity.deleted_by,
            version=entity.version,
        )
