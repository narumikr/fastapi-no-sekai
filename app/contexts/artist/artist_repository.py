from abc import ABC, abstractmethod

from app.contexts.artist.artist_models import Artist


class ArtistRepository(ABC):
    """アーティストに関するリポジトリインターフェース"""

    @abstractmethod
    def exists_by_artist_name(self, artist_name: str) -> bool:
        """指定したアーティスト名のアーティストが存在するか判定する

        Args:
        - artist_name: str - 判定するアーティスト名

        Returns:
        - bool: 存在する場合は True
        """
        pass

    @abstractmethod
    def save_artist(self, artist: Artist) -> Artist:
        """アーティストを永続化する

        Args:
        - artist: Artist - 作成するアーティストの情報

        Returns:
        - Artist: 永続化されたアーティストの情報
        """
        pass
