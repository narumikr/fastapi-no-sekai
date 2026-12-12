import os
from collections.abc import AsyncGenerator

from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

load_dotenv()

DATABASE_URL = (
    f"postgresql+asyncpg://{os.getenv('DATABASE_USER')}:{os.getenv('DATABASE_PASSWORD')}"
    f"@{os.getenv('DATABASE_HOST')}:{os.getenv('DATABASE_PORT')}/{os.getenv('DATABASE_NAME')}"
)

# DB 固有の接続オプション（セッションタイムゾーン等）は指定しない。
# DB から読み出した日時の UTC 正規化は infrastructure のマッパーで行う。
engine = create_async_engine(DATABASE_URL)

# 非同期セッションでは commit 後の遅延ロード（暗黙 I/O）を避けるため expire しない
AsyncSessionLocal = async_sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False
)


async def get_db() -> AsyncGenerator[AsyncSession]:
    """FastAPI の Depends で使う非同期 DB セッションの生成と後処理

    Description:
    - 1 リクエストにつき 1 セッションを払い出す
    - トランザクション管理（commit/rollback）は UnitOfWork が担う。
      セッション close 時の暗黙 rollback は予期しない例外に対するセーフティネット
    """
    async with AsyncSessionLocal() as db:
        yield db
