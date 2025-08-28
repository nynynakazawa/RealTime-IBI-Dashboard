"""
ログ設定モジュール
"""

import logging
import sys
from config import LOG_LEVEL, LOG_FORMAT, LOG_FILE


def init_logger(name: str = "realtime_ibi") -> logging.Logger:
    """
    ログ設定を初期化
    
    Args:
        name: ロガー名
        
    Returns:
        設定済みのロガーインスタンス
    """
    logger = logging.getLogger(name)
    
    # 既存のハンドラーをクリア
    logger.handlers.clear()
    
    # ログレベルを設定
    logger.setLevel(getattr(logging, LOG_LEVEL.upper()))
    
    # フォーマッターを作成
    formatter = logging.Formatter(LOG_FORMAT)
    
    # ファイルハンドラーを作成
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # コンソールハンドラーを作成
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    return logger 