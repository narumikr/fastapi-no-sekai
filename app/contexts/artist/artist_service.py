from app.contexts.artist.artist_exception import (
    ArtistDuplicateNameException,
    ArtistError,
)


class ArtistService:
    """アーティストに関するドメインサービス

    Description:
    - モデル単体では判定できない業務ルールを定義する
    - DB アクセスは行わず、判定に必要な事実はユースケースから受け取る
    - 内部状態を持たないステートレスなクラスとする
    """

    @staticmethod
    def ensure_artist_name_is_unique(*, is_name_taken: bool) -> None:
        """アーティスト名が一意であることを保証する

        Args:
        - is_name_taken: bool - 同名のアーティストが既に存在するか

        Raises:
        - ArtistDuplicateNameException: 同名のアーティストが既に存在する場合
        """
        if is_name_taken:
            raise ArtistDuplicateNameException(ArtistError.DUPLICATE_NAME)
