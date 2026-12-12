import logging
from datetime import datetime

import pytest

from app.application.dto.register_artist_command import RegisterArtistCommand
from app.application.unit_of_work.unit_of_work import UnitOfWork
from app.application.usecase.register_artist_usecase import RegisterArtistUsecase
from app.contexts.artist.artist_model import Artist, ArtistName
from app.contexts.artist.artist_repository import ArtistRepository
from app.contexts.shared.meta_model import MetaModel

_SAVED_ID = 42

pytestmark = pytest.mark.anyio


class _FakeArtistRepository(ArtistRepository):
    def __init__(self, existing_names: set[str] | None = None):
        self.existing_names = existing_names or set()
        self.save_called = False

    async def exists_by_artist_name(self, artist_name: ArtistName) -> bool:
        return artist_name.value in self.existing_names

    async def save_artist(self, artist: Artist) -> Artist:
        self.save_called = True
        return Artist.reconstruct(
            id=_SAVED_ID,
            artist_name=artist.artist_name.value,
            unit_name=artist.unit_name,
            meta_info=MetaModel(
                created_at=datetime(2026, 7, 10),
                created_by="system",
                last_updated_at=datetime(2026, 7, 10),
                last_updated_by="system",
                deleted_at=None,
                deleted_by=None,
                version=1,
            ),
        )


class _FakeUnitOfWork(UnitOfWork):
    def __init__(self, existing_names: set[str] | None = None):
        self.artists: _FakeArtistRepository = _FakeArtistRepository(existing_names)
        self.commit_called = False
        self.rollback_called = False

    async def commit(self) -> None:
        self.commit_called = True

    async def rollback(self) -> None:
        self.rollback_called = True


class TestRegisterArtistUsecaseLogging:
    async def test_登録開始時に_INFO_ログが出力される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        usecase = RegisterArtistUsecase(_FakeUnitOfWork())
        command = RegisterArtistCommand(artist_name="Leo/need", unit_name="Leo/need")

        await usecase.execute(command)

        start_logs = [
            r
            for r in app_caplog.records
            if r.levelno == logging.INFO
            and "開始" in r.getMessage()
            and "Leo/need" in r.getMessage()
        ]
        assert len(start_logs) == 1

    async def test_登録完了時に_保存された_ID_を含む_INFO_ログが出力される(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        usecase = RegisterArtistUsecase(_FakeUnitOfWork())
        command = RegisterArtistCommand(artist_name="Leo/need")

        await usecase.execute(command)

        complete_logs = [
            r
            for r in app_caplog.records
            if r.levelno == logging.INFO
            and "完了" in r.getMessage()
            and str(_SAVED_ID) in r.getMessage()
        ]
        assert len(complete_logs) == 1

    async def test_開始ログにユニット名も含まれる(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        usecase = RegisterArtistUsecase(_FakeUnitOfWork())
        command = RegisterArtistCommand(artist_name="星乃一歌", unit_name="Leo/need")

        await usecase.execute(command)

        start_msg = next(
            r.getMessage()
            for r in app_caplog.records
            if r.levelno == logging.INFO and "開始" in r.getMessage()
        )
        assert "星乃一歌" in start_msg
        assert "Leo/need" in start_msg

    async def test_ドメイン例外送出時は完了ログが出力されない(
        self, app_caplog: pytest.LogCaptureFixture
    ):
        from app.contexts.artist.artist_error import ArtistValidationError

        usecase = RegisterArtistUsecase(_FakeUnitOfWork())
        command = RegisterArtistCommand(artist_name="")

        with pytest.raises(ArtistValidationError):
            await usecase.execute(command)

        complete_logs = [
            r
            for r in app_caplog.records
            if r.levelno == logging.INFO and "完了" in r.getMessage()
        ]
        assert complete_logs == []


class TestRegisterArtistUsecaseDuplicateName:
    async def test_同名のアーティストが存在するとき重複例外が発生し保存されない(self):
        from app.contexts.artist.artist_error import ArtistDuplicateNameError

        uow = _FakeUnitOfWork(existing_names={"Leo/need"})
        usecase = RegisterArtistUsecase(uow)

        with pytest.raises(ArtistDuplicateNameError):
            await usecase.execute(RegisterArtistCommand(artist_name="Leo/need"))

        assert uow.artists.save_called is False
        assert uow.commit_called is False
        assert uow.rollback_called is True

    async def test_同名のアーティストが存在しないとき保存してコミットされる(self):
        uow = _FakeUnitOfWork(existing_names={"MORE MORE JUMP!"})
        usecase = RegisterArtistUsecase(uow)

        await usecase.execute(RegisterArtistCommand(artist_name="Leo/need"))

        assert uow.artists.save_called is True
        assert uow.commit_called is True
