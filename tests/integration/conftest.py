"""IT テスト共通の fixture 定義

テスト DB は Testcontainers で起動した PostgreSQL を使用し、
ローカル常設 DB には依存しない。

- セッション開始時に PostgreSQL コンテナを起動し、接続情報を環境変数にセット
- `app.core.database` はモジュール import 時に環境変数からエンジンを構築するため、
  接続情報のセットは `app` を import するより前に行う必要がある
- テストごとに TRUNCATE して状態をリセットし、実行順序への依存を排除する
- AsyncEngine は NullPool で生成する。TestClient やテストごとにイベントループが
  異なるため、ループをまたいで接続を使い回さないようにする
"""

import asyncio
import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

import pytest
from sqlalchemy import MetaData, text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool
from testcontainers.postgres import PostgresContainer

# アプリが DB セッションのタイムゾーン設定に依存せず、内部で UTC に正規化することを
# 保証するため、テスト DB のセッションタイムゾーンはあえて UTC 以外にする。
_TEST_DB_SESSION_TIMEZONE = "Asia/Tokyo"


def _configure_docker_host_for_colima() -> None:
    """colima 利用時に DOCKER_HOST を補完する

    testcontainers (docker-py) は Docker context を見ず、
    DOCKER_HOST もしくは /var/run/docker.sock を参照するため、
    colima の socket を明示する必要がある。
    Ryuk コンテナ側からは /var/run/docker.sock が見えるので
    TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE も合わせて指定する。
    """
    if os.environ.get("DOCKER_HOST"):
        return
    colima_socket = Path.home() / ".colima" / "default" / "docker.sock"
    if colima_socket.exists():
        os.environ["DOCKER_HOST"] = f"unix://{colima_socket}"
        os.environ.setdefault(
            "TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE", "/var/run/docker.sock"
        )


@pytest.fixture(scope="session", autouse=True)
def _postgres_container() -> Generator[PostgresContainer]:
    """テスト用 PostgreSQL コンテナをセッション全体で起動する"""
    _configure_docker_host_for_colima()
    with PostgresContainer("postgres:16") as container:
        os.environ["DATABASE_HOST"] = container.get_container_host_ip()
        os.environ["DATABASE_PORT"] = str(container.get_exposed_port(5432))
        os.environ["DATABASE_USER"] = container.username
        os.environ["DATABASE_PASSWORD"] = container.password
        os.environ["DATABASE_NAME"] = container.dbname
        yield container


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _new_engine() -> AsyncEngine:
    """テスト DB に接続する AsyncEngine を生成する"""
    url = (
        f"postgresql+asyncpg://{os.environ['DATABASE_USER']}"
        f":{os.environ['DATABASE_PASSWORD']}"
        f"@{os.environ['DATABASE_HOST']}:{os.environ['DATABASE_PORT']}"
        f"/{os.environ['DATABASE_NAME']}"
    )
    return create_async_engine(
        url,
        poolclass=NullPool,
        connect_args={"server_settings": {"timezone": _TEST_DB_SESSION_TIMEZONE}},
    )


def _new_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        bind=_new_engine(), autoflush=False, expire_on_commit=False
    )


@pytest.fixture(scope="session")
def _metadata() -> MetaData:
    """ORM エンティティを登録した `Base.metadata` を返す"""
    import app.adapter.infrastructure.db  # noqa: F401
    from app.adapter.infrastructure.db.base_entity import Base

    return Base.metadata


@pytest.fixture(scope="session", autouse=True)
def _create_tables(_postgres_container: PostgresContainer, _metadata: MetaData) -> None:
    """テスト開始時にテーブルを作成する"""

    async def _run() -> None:
        engine = _new_engine()
        async with engine.begin() as conn:
            await conn.run_sync(_metadata.create_all)
        await engine.dispose()

    asyncio.run(_run())


@pytest.fixture(autouse=True)
def _truncate_tables(_metadata: MetaData) -> Generator[None]:
    """テストごとにテーブルを TRUNCATE して独立性を担保する

    `Base.metadata` から対象テーブルを取得することで、テーブル追加時に
    本 fixture をメンテし忘れてもテスト間の状態漏れが発生しないようにする。
    """
    yield
    table_names = [table.name for table in _metadata.sorted_tables]
    if not table_names:
        return
    quoted = ", ".join(f'"{name}"' for name in table_names)

    async def _run() -> None:
        engine = _new_engine()
        async with engine.begin() as conn:
            await conn.execute(
                text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE")
            )
        await engine.dispose()

    asyncio.run(_run())


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession]:
    """リポジトリの結合テスト用の非同期セッション"""
    async with _new_session_factory()() as session:
        yield session


@pytest.fixture
async def other_db_session() -> AsyncGenerator[AsyncSession]:
    """同時実行（別リクエスト）を再現するための、db_session とは別の非同期セッション"""
    async with _new_session_factory()() as session:
        yield session


@pytest.fixture
def client() -> Generator:
    from fastapi.testclient import TestClient

    from app.core.database import get_db
    from app.main import app

    session_factory = _new_session_factory()

    async def _override_get_db() -> AsyncGenerator[AsyncSession]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
