from dataclasses import dataclass

from app.contexts.artist.artist_error import ArtistErrorCode, ArtistValidationError
from app.contexts.shared.meta_models import MetaModel

ARTIST_NAME_MAX_LENGTH = 50


@dataclass(frozen=True)
class ArtistId:
    """アーティストIDの値オブジェクト

    Description:
    - 永続化時に採番される正の整数とする
    """

    value: int

    def __post_init__(self) -> None:
        if self.value <= 0:
            raise ArtistValidationError(ArtistErrorCode.INVALID_ID)


@dataclass(frozen=True)
class ArtistName:
    """アーティスト名の値オブジェクト

    Description:
    - 空文字・スペースのみは不可
    - 最大 ARTIST_NAME_MAX_LENGTH 文字
    """

    value: str

    def __post_init__(self) -> None:
        if not self.value or self.value.strip() == "":
            raise ArtistValidationError(ArtistErrorCode.NAME_REQUIRED)
        if len(self.value) > ARTIST_NAME_MAX_LENGTH:
            raise ArtistValidationError(ArtistErrorCode.NAME_TOO_LONG)


class Artist:
    """アーティストドメインモデル（エンティティ）

    Description:
    - アーティストのマスタデータを表すドメインモデル
    - 状態は読み取り専用プロパティでのみ公開し、変更は必ずドメインメソッドを経由する
    - 不変条件のチェックは値オブジェクト（ArtistId, ArtistName）が担う
    - インスタンスはコンストラクタではなくファクトリメソッドで生成すること
      - 新規作成: `create_new_artist`
      - 永続化済みデータからの復元: `reconstruct`（Repository 実装から利用する）
    """

    def __init__(
        self,
        *,
        id: ArtistId | None,
        artist_name: ArtistName,
        unit_name: str | None,
        meta_info: MetaModel | None,
    ):
        self._id = id
        self._artist_name = artist_name
        self._unit_name = unit_name
        self._meta_info = meta_info

    @classmethod
    def create_new_artist(
        cls, artist_name: str, unit_name: str | None = None
    ) -> Artist:
        """新規アーティストを生成する

        Description:
        - ID とメタ情報は永続化時に採番・付与されるため未設定とする

        Args:
        - artist_name: アーティスト名
        - unit_name: ユニット名（任意）

        Raises:
        - ArtistValidationError: アーティスト名が不正な場合
        """
        return cls(
            id=None,
            artist_name=ArtistName(artist_name),
            unit_name=unit_name,
            meta_info=None,
        )

    @classmethod
    def reconstruct(
        cls,
        *,
        id: int,
        artist_name: str,
        unit_name: str | None,
        meta_info: MetaModel,
    ) -> Artist:
        """永続化済みのデータからアーティストを復元する

        Description:
        - Repository 実装が DB から読み出した値をドメインモデルに詰め替える際に使う
        - 業務上の新規作成・更新には使わないこと

        Args:
        - id: アーティストID
        - artist_name: アーティスト名
        - unit_name: ユニット名（任意）
        - meta_info: メタ情報
        """
        return cls(
            id=ArtistId(id),
            artist_name=ArtistName(artist_name),
            unit_name=unit_name,
            meta_info=meta_info,
        )

    @property
    def id(self) -> ArtistId | None:
        """アーティストID（未永続化の場合は None）"""
        return self._id

    @property
    def artist_name(self) -> ArtistName:
        """アーティスト名"""
        return self._artist_name

    @property
    def unit_name(self) -> str | None:
        """ユニット名"""
        return self._unit_name

    @property
    def meta_info(self) -> MetaModel | None:
        """メタ情報（未永続化の場合は None）"""
        return self._meta_info

    def change_artist_name(self, artist_name: str) -> None:
        """アーティスト名を変更する

        Raises:
        - ArtistValidationError: アーティスト名が不正な場合（状態は変更しない）
        """
        self._artist_name = ArtistName(artist_name)

    def change_unit_name(self, unit_name: str | None) -> None:
        """ユニット名を変更する

        Description:
        - None を渡すとユニット名を未設定に戻す
        """
        self._unit_name = unit_name
