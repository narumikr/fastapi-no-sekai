from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.infrastructure.db.artist_entity import ArtistEntity
from app.adapter.infrastructure.db.meta_mapper import MetaMapper
from app.application.exception.application_error import (
    ApplicationError,
    ApplicationErrorCode,
)
from app.contexts.artist.artist_error import ArtistDuplicateNameError, ArtistErrorCode
from app.contexts.artist.artist_model import Artist, ArtistName
from app.contexts.artist.artist_repository import ArtistRepository


class ArtistRepositoryImpl(ArtistRepository):
    """アーティストリポジトリの実装クラス

    Description:
    - アーティストの永続化や取得に関する具体的な実装を提供するクラス
    - 特定の DB ドライバ（psycopg2 等）の例外や関数には依存しない
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def exists_by_artist_name(self, artist_name: ArtistName) -> bool:
        """アーティスト名の存在判定の具体的な実装

        Description:
        - ユニーク制約と整合させるため、論理削除済みのレコードも判定対象に含める
        """
        stmt = select(exists().where(ArtistEntity.artist_name == artist_name.value))
        return bool(await self.db.scalar(stmt))

    async def save_artist(self, artist: Artist) -> Artist:
        """アーティストを永続化するための具体的な実装

        Description:
        - 重複チェックはユースケースで事前に行う
        - 事前チェック後に他のリクエストが同名を登録した場合（同時登録の競合）は、
          DB のユニーク制約違反になる。DB ドライバ固有の例外を見ずに原因を判別するため、
          flush を SAVEPOINT 内で行い、違反時は SAVEPOINT までロールバックしてから
          同名の存在を再確認する
          - 同名が存在する: ArtistDuplicateNameError（業務例外, 409）
          - それ以外の制約違反: ApplicationError（DATA_INTEGRITY_VIOLATION, 500）
        - 再確認で競合相手の登録が見えることは、分離レベルが READ COMMITTED
          （PostgreSQL の既定）であることを前提とする

        Args:
        - artist: Artist - 永続化するアーティストのドメインモデル

        Returns:
        - Artist: 永続化されたアーティストのドメインモデル

        Raises:
        - ArtistDuplicateNameError: 同時登録によりアーティスト名が重複した場合
        - ApplicationError: その他の DB 整合性制約に違反した場合
        """
        artist_entity = ArtistEntity(
            artist_name=artist.artist_name.value,
            unit_name=artist.unit_name,
        )
        try:
            async with self.db.begin_nested():
                self.db.add(artist_entity)
                await self.db.flush()
        except IntegrityError as e:
            if await self.exists_by_artist_name(artist.artist_name):
                raise ArtistDuplicateNameError(ArtistErrorCode.DUPLICATE_NAME) from e
            raise ApplicationError(
                ApplicationErrorCode.DATA_INTEGRITY_VIOLATION,
                detail="artists への登録で DB の整合性制約に違反しました",
            ) from e
        await self.db.refresh(artist_entity)
        meta_info = MetaMapper.to_meta_model(artist_entity)

        return Artist.reconstruct(
            id=artist_entity.id,
            artist_name=artist_entity.artist_name,
            unit_name=artist_entity.unit_name,
            meta_info=meta_info,
        )
