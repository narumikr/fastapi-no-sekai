from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.infrastructure.artist_repository_impl import ArtistRepositoryImpl
from app.application.unit_of_work.unit_of_work import UnitOfWork


class SqlAlchemyUnitOfWork(UnitOfWork):
    """SQLAlchemy を用いた Unit of Work の実装クラス

    Description:
    - SQLAlchemy の AsyncSession を通じてトランザクションを管理する
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.artists = ArtistRepositoryImpl(db)

    async def commit(self) -> None:
        """セッションの変更をコミットする"""
        await self.db.commit()

    async def rollback(self) -> None:
        """セッションの変更をロールバックする"""
        await self.db.rollback()
