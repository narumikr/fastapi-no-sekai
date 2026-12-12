import logging
import os
from datetime import datetime
from logging.config import dictConfig
from typing import Any

from app.core.config import DISPLAY_TIMEZONE

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()


class DisplayTimezoneFormatter(logging.Formatter):
    """ログの日時を表示用タイムゾーン（APP_TIMEZONE）で出力するフォーマッタ

    Description:
    - 標準の Formatter はプロセスのローカルタイム（TZ 環境変数）に依存するため、
      コンテナ環境などでも設定したタイムゾーンで表示されるように上書きする
    """

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        dt = datetime.fromtimestamp(record.created, tz=DISPLAY_TIMEZONE)
        if datefmt:
            return dt.strftime(datefmt)
        return dt.isoformat(timespec="milliseconds")


LOGGING_CONFIG: dict[str, Any] = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "class": "app.core.logging_config.DisplayTimezoneFormatter",
            "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S %Z",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "stream": "ext://sys.stdout",
        },
    },
    "loggers": {
        "app": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn.error": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
        "uvicorn.access": {
            "handlers": ["console"],
            "level": LOG_LEVEL,
            "propagate": False,
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "WARNING",
    },
}


def setup_logging() -> None:
    """アプリケーション全体のロギング設定を初期化する

    Description:
    - `app.*` 配下のロガーと uvicorn 系ロガーを共通フォーマットに統一する
    - `LOG_LEVEL` 環境変数でレベルを切り替え可能（デフォルト: INFO）
    - ログの日時は `APP_TIMEZONE` のタイムゾーンで表示する
    """
    dictConfig(LOGGING_CONFIG)
