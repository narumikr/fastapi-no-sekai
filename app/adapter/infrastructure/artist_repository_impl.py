from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.adapter.infrastructure.db.artist_entity import ArtistEntity
from app.adapter.mappers.meta_mapper import MetaMapper
from app.contexts.artist.artist_models import Artist
from app.contexts.artist.artist_repository import ArtistRepository


class ArtistRepositoryImpl(ArtistRepository):
    """アーティストリポジトリの実装クラス

    Description:
    - アーティストの永続化や取得に関する具体的な実装を提供するクラス
    - 特定の DB ドライバ（psycopg2 等）の例外や関数には依存しない
    """

    def __init__(self, db: Session):
        self.db = db

    def exists_by_artist_name(self, artist_name: str) -> bool:
        """アーティスト名の存在判定の具体的な実装

        Description:
        - ユニーク制約と整合させるため、論理削除済みのレコードも判定対象に含める
        """
        stmt = select(exists().where(ArtistEntity.artist_name == artist_name))
        return bool(self.db.scalar(stmt))

    def save_artist(self, artist: Artist) -> Artist:
        """アーティストを永続化するための具体的な実装

        Description:
        - 重複チェックはユースケースで事前に行う。
          同時登録などで DB のユニーク制約に違反した場合は IntegrityError がそのまま
          送出され、GlobalExceptionFilter で 500 として扱われる（最後の安全網）。

        Args:
        - artist: Artist - 永続化するアーティストのドメインモデル

        Returns:
        - Artist: 永続化されたアーティストのドメインモデル
        """
        artist_entity = ArtistEntity(
            artist_name=artist.artist_name,
            unit_name=artist.unit_name,
        )
        self.db.add(artist_entity)
        self.db.flush()
        self.db.refresh(artist_entity)
        meta_info = MetaMapper.to_meta_model(artist_entity)

        return Artist(
            id=artist_entity.id,
            artist_name=artist_entity.artist_name,
            unit_name=artist_entity.unit_name,
            meta_info=meta_info,
        )
