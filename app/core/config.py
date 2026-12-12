import os
from zoneinfo import ZoneInfo

# ユーザーが直接目にする日時（コンソールログ、ファイル名など）の表示用タイムゾーン。
# アプリ内部の処理や DB への保存には使わず、内部では常に UTC を用いること。
TIMEZONE_NAME = os.getenv("APP_TIMEZONE", "UTC")
DISPLAY_TIMEZONE = ZoneInfo(TIMEZONE_NAME)
