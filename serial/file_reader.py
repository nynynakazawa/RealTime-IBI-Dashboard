"""
ファイルベース通信データ受信モジュール
"""

import time
import threading
import os
import subprocess
from typing import Callable, List, Tuple, Optional
from pathlib import Path

from utils.logger import init_logger
from config import DATA_FILE_PATH


class FileReader:
    """
    ファイルベース通信でIBIデータを受信するクラス
    """
    
    def __init__(self, data_file_path: str = None):
        self.remote_data_file_path = data_file_path or DATA_FILE_PATH
        self.local_data_file_path = "./android_ibi_data.txt"
        self.callbacks: List[Callable[[float, float], None]] = []
        self.is_running = False
        self.logger = init_logger("FileReader")
        self.last_position = 0
        self.check_interval = 0.5  # 500ms間隔でファイルをチェック
        
    def _copy_android_file(self) -> bool:
        """Android端末のファイルをローカルにコピー"""
        try:
            result = subprocess.run([
                'adb', 'pull', 
                self.remote_data_file_path, 
                self.local_data_file_path
            ], capture_output=True, text=True, timeout=5)
            
            if result.returncode == 0:
                return True
            else:
                self.logger.warning(f"adb pull failed: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            self.logger.warning("adb pull timeout")
            return False
        except Exception as e:
            self.logger.error(f"adb pull error: {e}")
            return False
        
    def add_callback(self, callback: Callable[[float, float], None]) -> None:
        """
        データ受信時のコールバック関数を登録
        
        Args:
            callback: (timestamp, smoothed_ibi) を受け取る関数
        """
        self.callbacks.append(callback)
        self.logger.info(f"コールバック関数を登録しました: {callback.__name__}")
        
    def _parse_line(self, line: str) -> Optional[Tuple[float, float]]:
        """
        受信データをパース（Androidアプリからのtimestamp,smoothedIbi形式）
        
        Args:
            line: 受信した行データ
            
        Returns:
            パース成功時 (timestamp, smoothed_ibi)、失敗時None
        """
        try:
            line = line.strip()
            if not line:
                return None
                
            parts = line.split(',')
            if len(parts) != 2:
                self.logger.warning(f"不正なデータ形式: {line}")
                return None
                
            # Androidアプリからはミリ秒単位のtimestampとsmoothedIbiが送信される
            timestamp = float(parts[0]) / 1000.0  # ミリ秒を秒に変換
            smoothed_ibi = float(parts[1])  # 平滑化されたIBI値（ミリ秒）
            
            return timestamp, smoothed_ibi
            
        except ValueError as e:
            self.logger.error(f"データパースエラー: {line}, エラー: {e}")
            return None
            
    def _notify_callbacks(self, timestamp: float, smoothed_ibi: float) -> None:
        """
        登録されたコールバック関数を呼び出し
        
        Args:
            timestamp: タイムスタンプ（秒）
            smoothed_ibi: 平滑化されたIBI値（ミリ秒）
        """
        for callback in self.callbacks:
            try:
                callback(timestamp, smoothed_ibi)
            except Exception as e:
                self.logger.error(f"コールバック実行エラー: {callback.__name__}, エラー: {e}")
                
    def _read_file_loop(self) -> None:
        """ファイル読み取りループ"""
        while self.is_running:
            try:
                # Android端末のファイルをローカルにコピー
                if not self._copy_android_file():
                    self.logger.warning("Android端末のファイルをコピーできませんでした")
                    time.sleep(1.0)
                    continue
                
                if not os.path.exists(self.local_data_file_path):
                    self.logger.warning(f"ローカルデータファイルが見つかりません: {self.local_data_file_path}")
                    time.sleep(1.0)
                    continue
                    
                # ファイルサイズを取得
                current_size = os.path.getsize(self.local_data_file_path)
                
                # 新しいデータがある場合のみ読み取り
                if current_size > self.last_position:
                    with open(self.local_data_file_path, 'r', encoding='utf-8') as f:
                        # 前回の位置までスキップ
                        f.seek(self.last_position)
                        
                        # 新しい行を読み取り
                        for line in f:
                            parsed_data = self._parse_line(line)
                            if parsed_data:
                                timestamp, smoothed_ibi = parsed_data
                                self.logger.debug(f"データ受信: timestamp={timestamp}s, smoothed_ibi={smoothed_ibi}ms")
                                self._notify_callbacks(timestamp, smoothed_ibi)
                                
                        # 現在の位置を記録
                        self.last_position = f.tell()
                        
            except Exception as e:
                self.logger.error(f"ファイル読み取りエラー: {e}")
                time.sleep(1.0)
                
            # 指定間隔で待機
            time.sleep(self.check_interval)
                
    def start(self) -> None:
        """データ受信を開始"""
        if self.is_running:
            self.logger.warning("既に実行中です")
            return
            
        self.is_running = True
        self.logger.info(f"ファイルベースデータ受信を開始します: {self.remote_data_file_path}")
        
        # 初回ファイルコピー
        if self._copy_android_file() and os.path.exists(self.local_data_file_path):
            self.last_position = os.path.getsize(self.local_data_file_path)
            self.logger.info(f"既存ファイルを検出、位置: {self.last_position}")
        
        # 読み取りループを開始
        self._read_file_loop()
        
    def stop(self) -> None:
        """データ受信を停止"""
        self.is_running = False
        self.logger.info("ファイルベースデータ受信を停止しました")
        
    def set_data_file_path(self, path: str) -> None:
        """
        データファイルパスを設定
        
        Args:
            path: データファイルのパス
        """
        self.remote_data_file_path = path
        self.logger.info(f"データファイルパスを設定: {path}")
        
    def get_data_file_path(self) -> str:
        """
        現在のデータファイルパスを取得
        
        Returns:
            データファイルパス
        """
        return self.remote_data_file_path
