"""
設定ファイル
シリアル通信、データ保存、ログ出力の設定を一元管理
"""

import os
from pathlib import Path

# ファイルベース通信設定
DATA_FILE_PATH = "/storage/emulated/0/Android/data/com.example.realtimehribicontrol/files/Documents/ibi_data.txt"

# シリアル通信設定（将来の拡張用）
SERIAL_PORT = "/dev/ttyUSB0"  # Linux/Macの場合
# SERIAL_PORT = "COM3"  # Windowsの場合
BAUDRATE = 9600
TIMEOUT = 1.0

# データ保存設定
CSV_PATH = Path("data/smoothed_ibi_data.csv")
CSV_HEADER = ["timestamp", "smoothed_ibi"]

# ログ設定
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = Path("logs/realtime_ibi.log")

# 描画設定
PLOT_UPDATE_INTERVAL = 1000  # ミリ秒
PLOT_WINDOW_SIZE = 300  # 5分間のデータポイント数（約1秒間隔で300ポイント）
PLOT_TIME_WINDOW = 300  # 表示する時間窓（秒）

# データディレクトリとログディレクトリの作成
def ensure_directories():
    """必要なディレクトリを作成"""
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# 初期化時にディレクトリを作成
ensure_directories() 