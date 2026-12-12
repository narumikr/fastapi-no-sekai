from dataclasses import dataclass


@dataclass(frozen=True)
class RegisterArtistCommand:
    """新規アーティスト登録ユースケースの入力

    Attributes:
    - artist_name: アーティスト名
    - unit_name: ユニット名（任意）
    """

    artist_name: str
    unit_name: str | None = None
