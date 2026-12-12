from datetime import UTC

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.infrastructure.artist_repository_impl import ArtistRepositoryImpl
from app.application.exceptions.application_error import ApplicationError
from app.contexts.artist.artist_models import Artist, ArtistName

pytestmark = pytest.mark.anyio


class TestExistsByArtistName:
    async def test_同名のアーティストが存在するときTrueを返す(
        self, db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))
        await db_session.commit()

        assert await repo.exists_by_artist_name(ArtistName("Leo/need")) is True

    async def test_同名のアーティストが存在しないときFalseを返す(
        self, db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))
        await db_session.commit()

        assert await repo.exists_by_artist_name(ArtistName("MORE MORE JUMP!")) is False


class TestSaveArtist:
    async def test_新規アーティストを永続化するとIDとメタ情報が付与される(
        self, db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        artist = Artist.create_new_artist(artist_name="Leo/need", unit_name="Leo/need")

        saved = await repo.save_artist(artist)
        await db_session.commit()

        assert saved.id is not None
        assert saved.artist_name.value == "Leo/need"
        assert saved.unit_name == "Leo/need"
        assert saved.meta_info is not None
        assert saved.meta_info.created_at is not None
        assert saved.meta_info.version == 1

    async def test_DBセッションのタイムゾーンに関わらずメタ情報の日時はUTCで返る(
        self, db_session: AsyncSession
    ):
        # conftest でテスト DB のセッションタイムゾーンは Asia/Tokyo にしている
        repo = ArtistRepositoryImpl(db=db_session)

        saved = await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))

        assert saved.meta_info is not None
        assert saved.meta_info.created_at.tzinfo is UTC
        assert saved.meta_info.last_updated_at.tzinfo is UTC

    async def test_ユニーク制約違反は最後の安全網としてアプリケーション例外になる(
        self, db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        artist1 = Artist.create_new_artist(artist_name="Leo/need")
        await repo.save_artist(artist1)
        await db_session.commit()

        artist2 = Artist.create_new_artist(artist_name="Leo/need")
        with pytest.raises(ApplicationError) as exc_info:
            await repo.save_artist(artist2)

        assert exc_info.value.code == "DATA_INTEGRITY_VIOLATION"
