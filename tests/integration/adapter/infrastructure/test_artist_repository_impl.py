from datetime import UTC

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.adapter.infrastructure.artist_repository_impl import ArtistRepositoryImpl
from app.application.exceptions.application_error import ApplicationError
from app.contexts.artist.artist_error import ArtistDuplicateNameError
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

    async def test_同名が登録済みのとき保存すると重複の業務例外になる(
        self, db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))
        await db_session.commit()

        with pytest.raises(ArtistDuplicateNameError) as exc_info:
            await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))

        assert exc_info.value.code == "DUPLICATE_NAME"

    async def test_同時登録で事前チェックをすり抜けた場合も重複の業務例外になる(
        self, db_session: AsyncSession, other_db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        other_repo = ArtistRepositoryImpl(db=other_db_session)
        name = ArtistName("Leo/need")

        # リクエストA: 事前チェックの時点では同名は存在しない
        assert await repo.exists_by_artist_name(name) is False
        # リクエストB: その間に同名を登録してコミットする
        await other_repo.save_artist(Artist.create_new_artist(artist_name=name.value))
        await other_db_session.commit()

        # リクエストA: 保存時にユニーク制約違反となり、409 相当の業務例外になる
        with pytest.raises(ArtistDuplicateNameError):
            await repo.save_artist(Artist.create_new_artist(artist_name=name.value))

    async def test_制約違反の後もトランザクションを継続して使える(
        self, db_session: AsyncSession
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))

        with pytest.raises(ArtistDuplicateNameError):
            await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))

        # SAVEPOINT までのロールバックなので、先に保存した分と後続の保存は有効
        await repo.save_artist(Artist.create_new_artist(artist_name="MORE MORE JUMP!"))
        await db_session.commit()

        assert await repo.exists_by_artist_name(ArtistName("Leo/need")) is True
        assert await repo.exists_by_artist_name(ArtistName("MORE MORE JUMP!")) is True

    async def test_名前の重複以外の制約違反はアプリケーション例外になる(
        self, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))
        await db_session.commit()

        # 再確認で同名が見つからない状況（名前以外の制約違反）を再現する
        async def _not_exists(_: ArtistName) -> bool:
            return False

        monkeypatch.setattr(repo, "exists_by_artist_name", _not_exists)

        with pytest.raises(ApplicationError) as exc_info:
            await repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))

        assert exc_info.value.code == "DATA_INTEGRITY_VIOLATION"
