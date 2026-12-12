import logging

from app.application.converter.artist_converter import ArtistConverter
from app.application.dto.artist_dto import ArtistDto
from app.application.dto.register_artist_command import RegisterArtistCommand
from app.application.unit_of_work.unit_of_work import UnitOfWork
from app.contexts.artist.artist_model import Artist
from app.contexts.artist.artist_service import ArtistService

logger = logging.getLogger(__name__)


class RegisterArtistUsecase:
    """新規アーティストの登録ユースケース

    Description:
    - 1 業務目的 = 1 クラスとし、処理は `execute` に実装する
    - Repository へは Unit of Work 経由でアクセスする
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def execute(self, command: RegisterArtistCommand) -> ArtistDto:
        """新規アーティストを登録する

        Args:
        - command: RegisterArtistCommand - 登録するアーティストのコマンド

        Returns:
        - ArtistDto: 登録されたアーティストのDTO

        Description:
        - トランザクションは UnitOfWork のコンテキストで管理し、commit/rollback は
          直接呼ばない（ブロックを正常に抜けると commit される）
        """
        logger.info(
            "アーティスト登録を開始します: artist_name=%s unit_name=%s",
            command.artist_name,
            command.unit_name,
        )
        new_artist = Artist.create_new_artist(
            artist_name=command.artist_name,
            unit_name=command.unit_name,
        )
        async with self.unit_of_work as uow:
            is_name_taken = await uow.artists.exists_by_artist_name(
                new_artist.artist_name
            )
            ArtistService.ensure_artist_name_is_unique(is_name_taken=is_name_taken)
            saved_artist = await uow.artists.save_artist(new_artist)
        logger.info(
            "アーティスト登録が完了しました: id=%s",
            saved_artist.id.value if saved_artist.id else None,
        )
        return ArtistConverter.to_artist_dto(saved_artist)
