# contexts（domain 層）

業務ルールとデータ構造を定義する domain 層です。境界づけられたコンテキスト（業務のまとまり）ごとに `contexts/{context}/` で分割します。
application 層・adapter 層はアプリケーション全体で 1 つのため、ここには置きません。

## ファイル構成

```
contexts/
├── shared/                  # どのコンテキストにも属さない型（BusinessError など）
└── {context}/
    ├── __init__.py          # 公開窓口（他のコンテキストに公開する型のみエクスポート）
    ├── {name}_model.py      # エンティティ・値オブジェクト
    ├── {name}_repository.py # リポジトリのインターフェース（実装は adapter/infrastructure）
    ├── {name}_service.py    # モデル単体で表現できない業務ルール（ステートレス）
    └── {name}_error.py      # ドメイン例外（BusinessError を継承）
```

- コンテキスト配下はファイル名のサフィックスでコンポーネントを識別します
- 規模が大きくなった場合は、`model/`・`service/` などコンポーネントごとのサブディレクトリを作成して構いません
- `fastapi`・`sqlalchemy`・`pydantic` などのフレームワークは import しません

## 参照ルール

- `shared/` から `{context}/` は参照しません
- コンテキスト間の参照は、参照先の公開窓口（`__init__.py`）からの import に限ります
  - 公開窓口でエクスポートするのは ID の値オブジェクトなどの値のみとし、エンティティ・service・repository は公開しません
  - 依存は一方向とし、循環させません
- コンテキスト内部のモジュールは、自コンテキストの公開窓口を経由して import しません（循環 import 防止）
- application・adapter からは、内部のモジュールを直接 import して構いません
