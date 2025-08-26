"""
シリアル通信データ受信モジュール
"""

import time
import threading
from typing import Callable, List, Tuple, Optional
import serial
from serial.serialutil import SerialException

from config import SERIAL_PORT, BAUDRATE, TIMEOUT
from utils.logger import init_logger


class SerialReader:
    """
    シリアル通信でIBIデータを受信するクラス
    """
    
    def __init__(self):
        self.serial_conn: Optional[serial.Serial] = None
        self.callbacks: List[Callable[[float, float], None]] = []
        self.is_running = False
        self.logger = init_logger("SerialReader")
        self.reconnect_delay = 5.0  # 再接続間隔（秒）
        
    def add_callback(self, callback: Callable[[float, float], None]) -> None:
        """
        データ受信時のコールバック関数を登録
        
        Args:
            callback: (timestamp, ibi) を受け取る関数
        """
        self.callbacks.append(callback)
        self.logger.info(f"コールバック関数を登録しました: {callback.__name__}")
        
    def _connect(self) -> bool:
        """
        シリアル接続を確立
        
        Returns:
            接続成功時True
        """
        try:
            self.serial_conn = serial.Serial(
                port=SERIAL_PORT,
                baudrate=BAUDRATE,
                timeout=TIMEOUT
            )
            self.logger.info(f"シリアル接続を確立しました: {SERIAL_PORT}")
            return True
        except SerialException as e:
            self.logger.error(f"シリアル接続に失敗しました: {e}")
            return False
            
    def _disconnect(self) -> None:
        """シリアル接続を切断"""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            self.logger.info("シリアル接続を切断しました")
            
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
                
    def _read_loop(self) -> None:
        """データ受信ループ"""
        while self.is_running:
            try:
                if not self.serial_conn or not self.serial_conn.is_open:
                    self.logger.warning("シリアル接続が切断されています。再接続を試行します...")
                    if not self._connect():
                        time.sleep(self.reconnect_delay)
                        continue
                        
                # データを読み取り
                line = self.serial_conn.readline()
                if line:
                    line_str = line.decode('utf-8').strip()
                    parsed_data = self._parse_line(line_str)
                    
                    if parsed_data:
                        timestamp, smoothed_ibi = parsed_data
                        self.logger.debug(f"データ受信: timestamp={timestamp}s, smoothed_ibi={smoothed_ibi}ms")
                        self._notify_callbacks(timestamp, smoothed_ibi)
                        
            except SerialException as e:
                self.logger.error(f"シリアル通信エラー: {e}")
                self._disconnect()
                time.sleep(self.reconnect_delay)
                
            except Exception as e:
                self.logger.error(f"予期しないエラー: {e}")
                time.sleep(1.0)
                
    def start(self) -> None:
        """データ受信を開始"""
        if self.is_running:
            self.logger.warning("既に実行中です")
            return
            
        self.is_running = True
        self.logger.info("シリアルデータ受信を開始します")
        
        # 初回接続
        if not self._connect():
            self.logger.error("初回接続に失敗しました")
            return
            
        # 受信ループを開始
        self._read_loop()
        
    def stop(self) -> None:
        """データ受信を停止"""
        self.is_running = False
        self._disconnect()
        self.logger.info("シリアルデータ受信を停止しました") 