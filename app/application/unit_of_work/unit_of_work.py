from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from app.contexts.artist.artist_repository import ArtistRepository


class UnitOfWork(ABC):
    """Unit of Work インターフェース

    Description:
    - トランザクションの境界を管理するための抽象クラス
    - ユースケースは `async with unit_of_work:` でトランザクションを開始し、
      commit/rollback を直接呼ばない
      - ブロックを正常に抜けた場合は commit する
      - ブロック内で例外が発生した場合は rollback し、例外はそのまま再送出する
    """

    artists: ArtistRepository

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is None:
            await self.commit()
            return
        await self.rollback()

    @abstractmethod
    async def commit(self) -> None:
        """変更をコミットする"""

    @abstractmethod
    async def rollback(self) -> None:
        """変更をロールバックする"""
