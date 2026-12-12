"""artist コンテキストの公開窓口

Description:
- 他のコンテキストから参照してよい型のみをエクスポートする
- エクスポートしてよいのは ID の値オブジェクトなどの値に限る。
  エンティティ・service・repository は公開しない
- この制約は contexts 間（domain 層の内部）の参照にのみ適用する。
  application・adapter は内部のモジュールを直接 import してよい
- コンテキスト内部のモジュールは、この公開窓口を経由して import しない
  （循環 import の防止）
"""

from app.contexts.artist.artist_model import ArtistId

__all__ = ["ArtistId"]
