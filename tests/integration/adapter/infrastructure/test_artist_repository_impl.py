from datetime import UTC

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapter.infrastructure.artist_repository_impl import ArtistRepositoryImpl
from app.contexts.artist.artist_models import Artist


class TestExistsByArtistName:
    def test_同名のアーティストが存在するときTrueを返す(self, db_session: Session):
        repo = ArtistRepositoryImpl(db=db_session)
        repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))
        db_session.commit()

        assert repo.exists_by_artist_name("Leo/need") is True

    def test_同名のアーティストが存在しないときFalseを返す(self, db_session: Session):
        repo = ArtistRepositoryImpl(db=db_session)
        repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))
        db_session.commit()

        assert repo.exists_by_artist_name("MORE MORE JUMP!") is False


class TestSaveArtist:
    def test_新規アーティストを永続化するとIDとメタ情報が付与される(
        self, db_session: Session
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        artist = Artist.create_new_artist(artist_name="Leo/need", unit_name="Leo/need")

        saved = repo.save_artist(artist)
        db_session.commit()

        assert saved.id is not None
        assert saved.artist_name == "Leo/need"
        assert saved.unit_name == "Leo/need"
        assert saved.meta_info is not None
        assert saved.meta_info.created_at is not None
        assert saved.meta_info.version == 1

    def test_DBセッションのタイムゾーンに関わらずメタ情報の日時はUTCで返る(
        self, db_session: Session
    ):
        # conftest でテスト DB のセッションタイムゾーンは Asia/Tokyo にしている
        repo = ArtistRepositoryImpl(db=db_session)

        saved = repo.save_artist(Artist.create_new_artist(artist_name="Leo/need"))

        assert saved.meta_info is not None
        assert saved.meta_info.created_at.tzinfo is UTC
        assert saved.meta_info.last_updated_at.tzinfo is UTC

    def test_ユニーク制約違反は最後の安全網としてIntegrityErrorになる(
        self, db_session: Session
    ):
        repo = ArtistRepositoryImpl(db=db_session)
        artist1 = Artist.create_new_artist(artist_name="Leo/need")
        repo.save_artist(artist1)
        db_session.commit()

        artist2 = Artist.create_new_artist(artist_name="Leo/need")
        with pytest.raises(IntegrityError):
            repo.save_artist(artist2)
