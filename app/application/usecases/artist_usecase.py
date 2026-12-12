import logging

from app.application.commands.artist_command import CreateArtistCommand
from app.application.converters.artist_converter import ArtistConverter
from app.application.dtos.artist_dtos import ArtistDto
from app.application.unit_of_work import UnitOfWork
from app.contexts.artist.artist_models import Artist
from app.contexts.artist.artist_service import ArtistService

logger = logging.getLogger(__name__)


class ArtistUseCase:
    """アーティストに関するユースケースを定義するクラス

    Description:
    - create_artist_usecase: 新規アーティストの登録
    """

    def __init__(self, unit_of_work: UnitOfWork):
        self.unit_of_work = unit_of_work

    async def create_artist_usecase(self, artist: CreateArtistCommand) -> ArtistDto:
        """新規アーティストの登録ユースケース

        Args:
        - artist: CreateArtistCommand - 登録するアーティストのコマンド

        Returns:
        - ArtistDto: 登録されたアーティストのDTO

        Description:
        - トランザクションは UnitOfWork のコンテキストで管理し、commit/rollback は
          直接呼ばない（ブロックを正常に抜けると commit される）
        """
        logger.info(
            "アーティスト登録を開始します: artist_name=%s unit_name=%s",
            artist.artist_name,
            artist.unit_name,
        )
        new_artist = Artist.create_new_artist(
            artist_name=artist.artist_name,
            unit_name=artist.unit_name,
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
