from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.infrastructure.sqlalchemy_unit_of_work import SqlAlchemyUnitOfWork
from app.application.usecase.register_artist_usecase import RegisterArtistUsecase
from app.core.database import get_db


def get_register_artist_usecase(
    db: AsyncSession = Depends(get_db),
) -> RegisterArtistUsecase:
    """RegisterArtistUsecase の DI ファクトリ関数

    Description:
    - DB セッションから Unit of Work を生成し、RegisterArtistUsecase を返す
    - Controller はこの関数を通じてユースケースを受け取り、
      DB やリポジトリの詳細を知る必要がない
    """
    return RegisterArtistUsecase(unit_of_work=SqlAlchemyUnitOfWork(db=db))
