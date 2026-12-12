from app.application.dtos.artist_dtos import ArtistDto
from app.application.dtos.base_dtos import MetaDto
from app.application.exceptions.application_error import (
    ApplicationError,
    ApplicationErrorCode,
)
from app.contexts.artist.artist_models import Artist


class ArtistConverter:
    """アーティストのドメインモデルとアプリケーションDTOの相互変換を行うクラス"""

    @staticmethod
    def to_artist_dto(artist: Artist) -> ArtistDto:
        """永続化済みのドメインモデルをアーティストの内部DTOに変換

        Raises:
        - ApplicationError: 未永続化（ID・メタ情報なし）のモデルが渡された場合。
          呼び出し側の実装誤りを表すため、assert ではなく例外として検出する
        """
        if artist.id is None or artist.meta_info is None:
            raise ApplicationError(
                ApplicationErrorCode.INCONSISTENT_STATE,
                detail="未永続化の Artist は ArtistDto に変換できません",
            )

        return ArtistDto(
            id=artist.id.value,
            artist_name=artist.artist_name.value,
            unit_name=artist.unit_name,
            meta_info=MetaDto(
                created_at=artist.meta_info.created_at,
                created_by=artist.meta_info.created_by,
                last_updated_at=artist.meta_info.last_updated_at,
                last_updated_by=artist.meta_info.last_updated_by,
                deleted_at=artist.meta_info.deleted_at,
                deleted_by=artist.meta_info.deleted_by,
                version=artist.meta_info.version,
            ),
        )
