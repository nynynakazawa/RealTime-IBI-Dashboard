"""
データ管理モジュール
"""

import csv
import threading
from typing import List, Tuple
from pathlib import Path

from config import CSV_PATH, CSV_HEADER
from utils.logger import init_logger


class DataManager:
    """
    データの管理と永続化を行うクラス
    """
    
    def __init__(self):
        self.data: List[Tuple[float, float]] = []
        self.lock = threading.Lock()
        self.logger = init_logger("DataManager")
        self._ensure_csv_exists()
        
    def _ensure_csv_exists(self) -> None:
        """CSVファイルが存在しない場合はヘッダー付きで作成"""
        if not CSV_PATH.exists():
            try:
                CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
                with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(CSV_HEADER)
                self.logger.info(f"CSVファイルを作成しました: {CSV_PATH}")
            except Exception as e:
                self.logger.error(f"CSVファイル作成エラー: {e}")
                
    def append(self, timestamp: float, smoothed_ibi: float) -> None:
        """
        データを追加（メモリとCSV両方）
        
        Args:
            timestamp: タイムスタンプ（秒）
            smoothed_ibi: 平滑化されたIBI値（ミリ秒）
        """
        with self.lock:
            # メモリに追加
            self.data.append((timestamp, smoothed_ibi))
            
            # CSVに追記
            try:
                with open(CSV_PATH, 'a', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow([timestamp, smoothed_ibi])
                    
                self.logger.debug(f"データを保存しました: timestamp={timestamp}s, smoothed_ibi={smoothed_ibi}ms")
                
            except Exception as e:
                self.logger.error(f"CSV書き込みエラー: {e}")
                
    def get_latest_data(self, count: int = None) -> List[Tuple[float, float]]:
        """
        最新のデータを取得
        
        Args:
            count: 取得するデータ数（Noneの場合は全データ）
            
        Returns:
            データのリスト
        """
        with self.lock:
            if count is None:
                return self.data.copy()
            else:
                return self.data[-count:].copy()
                
    def get_data_count(self) -> int:
        """
        保存されているデータ数を取得
        
        Returns:
            データ数
        """
        with self.lock:
            return len(self.data)
            
    def clear_data(self) -> None:
        """メモリ内のデータをクリア"""
        with self.lock:
            self.data.clear()
            self.logger.info("メモリ内データをクリアしました")
            
    def load_from_csv(self) -> None:
        """CSVファイルからデータを読み込み"""
        if not CSV_PATH.exists():
            self.logger.warning("CSVファイルが存在しません")
            return
            
        try:
            with open(CSV_PATH, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                with self.lock:
                    self.data.clear()
                    for row in reader:
                        timestamp = float(row['timestamp'])
                        smoothed_ibi = float(row['ibi'])
                        self.data.append((timestamp, smoothed_ibi))
                        
            self.logger.info(f"CSVファイルから{len(self.data)}件のデータを読み込みました")
            
        except Exception as e:
            self.logger.error(f"CSV読み込みエラー: {e}")
            
    def get_statistics(self) -> dict:
        """
        データの統計情報を取得
        
        Returns:
            統計情報の辞書
        """
        with self.lock:
            if not self.data:
                            return {
                'count': 0,
                'min_smoothed_ibi': None,
                'max_smoothed_ibi': None,
                'avg_smoothed_ibi': None,
                'min_timestamp': None,
                'max_timestamp': None
            }
                
            timestamps = [ts for ts, _ in self.data]
            ibis = [ibi for _, ibi in self.data]
            
            return {
                'count': len(self.data),
                'min_smoothed_ibi': min(ibis),
                'max_smoothed_ibi': max(ibis),
                'avg_smoothed_ibi': sum(ibis) / len(ibis),
                'min_timestamp': min(timestamps),
                'max_timestamp': max(timestamps)
            } 