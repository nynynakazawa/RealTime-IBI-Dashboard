"""
リアルタイムIBIデータ受信・描画システム
メイン実行ファイル
"""

import sys
import signal
import threading
import time
from pathlib import Path
from typing import Optional

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from serial.file_reader import FileReader
from storage.manager import DataManager
from plotter.realtime import Plotter
from utils.logger import init_logger


class RealtimeIBISystem:
    """
    リアルタイムIBIシステムのメインクラス
    """
    
    def __init__(self):
        self.logger = init_logger("RealtimeIBISystem")
        self.file_reader = FileReader()
        self.data_manager = DataManager()
        self.plotter = Plotter()
        
        # スレッド管理
        self.serial_thread: Optional[threading.Thread] = None
        self.is_running = False
        
        # シグナルハンドラー設定
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        """シグナルハンドラー（Ctrl+C等）"""
        self.logger.info(f"シグナル {signum} を受信しました。システムを停止します...")
        self.stop()
        
    def _data_callback(self, timestamp: float, ibi: float):
        """
        データ受信時のコールバック関数
        
        Args:
            timestamp: タイムスタンプ
            ibi: IBI値
        """
        # データマネージャーに保存
        self.data_manager.append(timestamp, ibi)
        
        # プロッターに描画データを送信
        self.plotter.update(timestamp, ibi)
        
    def start(self):
        """システムを開始"""
        if self.is_running:
            self.logger.warning("システムは既に実行中です")
            return
            
        self.logger.info("リアルタイムIBIシステムを開始します")
        
        # コールバック関数を登録
        self.file_reader.add_callback(self._data_callback)
        
        # ファイル読み取りスレッドを開始
        self.serial_thread = threading.Thread(
            target=self.file_reader.start,
            daemon=True
        )
        self.serial_thread.start()
        
        self.is_running = True
        
        # 統計情報表示スレッドを開始
        stats_thread = threading.Thread(
            target=self._stats_monitor,
            daemon=True
        )
        stats_thread.start()
        
        # プロッターを開始（ブロッキング）
        try:
            self.plotter.start()
        except KeyboardInterrupt:
            self.logger.info("ユーザーによる中断を検出しました")
        finally:
            self.stop()
            
    def stop(self):
        """システムを停止"""
        if not self.is_running:
            return
            
        self.logger.info("システムを停止しています...")
        
        # 各コンポーネントを停止
        self.file_reader.stop()
        self.plotter.stop()
        
        self.is_running = False
        self.logger.info("システムを停止しました")
        
    def _stats_monitor(self):
        """統計情報を定期的に表示"""
        while self.is_running:
            try:
                time.sleep(10)  # 10秒間隔
                if self.is_running:
                    stats = self.data_manager.get_statistics()
                    self.logger.info(f"統計情報: {stats}")
            except Exception as e:
                self.logger.error(f"統計情報表示エラー: {e}")
                
    def get_status(self) -> dict:
        """
        システムの状態を取得
        
        Returns:
            状態情報の辞書
        """
        return {
            'is_running': self.is_running,
            'data_count': self.data_manager.get_data_count(),
            'plot_data_count': self.plotter.get_data_count(),
            'statistics': self.data_manager.get_statistics()
        }


def main():
    """メイン関数"""
    print("=" * 50)
    print("リアルタイムIBIデータ受信・描画システム")
    print("=" * 50)
    print("Ctrl+C で終了します")
    print()
    
    # システムを初期化
    system = RealtimeIBISystem()
    
    try:
        # システムを開始
        system.start()
    except Exception as e:
        system.logger.error(f"システム実行エラー: {e}")
        system.stop()
        sys.exit(1)


if __name__ == "__main__":
    main() 