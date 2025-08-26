"""
リアルタイム描画モジュール
"""

import threading
import os
from typing import List, Tuple, Optional
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.ticker as mticker
from matplotlib.figure import Figure
from matplotlib.axes import Axes
import numpy as np
import matplotlib.font_manager as fm

from config import PLOT_UPDATE_INTERVAL, PLOT_WINDOW_SIZE, PLOT_TIME_WINDOW
from utils.logger import init_logger


class Plotter:
    """
    リアルタイムIBIデータ描画クラス
    """
    
    def __init__(self):
        self.data: List[Tuple[float, float]] = []
        self.lock = threading.Lock()
        self.logger = init_logger("Plotter")
        
        # matplotlib設定（日本語フォント対応）
        plt.rcParams['figure.figsize'] = (12, 6)
        plt.rcParams['font.size'] = 10
        
        # 日本語フォントの設定
        self._setup_japanese_font()
        
        # 図と軸の初期化
        self.fig: Optional[Figure] = None
        self.ax: Optional[Axes] = None
        self.line: Optional[plt.Line2D] = None
        self.ani: Optional[animation.FuncAnimation] = None
        
        # 統計情報表示用テキスト
        self.stats_text: Optional[plt.Text] = None
        
        self._setup_plot()
        
    def _setup_japanese_font(self) -> None:
        """フォントの設定"""
        try:
            # システムのデフォルトフォントを使用
            plt.rcParams['font.family'] = 'sans-serif'
            self.logger.info("システムデフォルトフォントを使用します")
        except Exception as e:
            self.logger.warning(f"フォント設定エラー: {e}")
            # エラーが発生してもmatplotlibのデフォルトを使用
        
    def _setup_plot(self) -> None:
        """プロットの初期設定"""
        self.fig, self.ax = plt.subplots()
        self.ax.set_xlabel('Time (seconds)')
        self.ax.set_ylabel('Smoothed IBI (ms)')
        self.ax.set_title('Real-time Smoothed IBI Data (5-minute window)')
        self.ax.grid(True, alpha=0.3)
        
        # 初期データでラインを作成
        self.line, = self.ax.plot([], [], 'b-', linewidth=2, label='Smoothed IBI')
        
        # 自動調整を有効にする（Y軸のみ）
        self.ax.set_autoscale_on(True)
        self.ax.set_autoscaley_on(True)
        
        # Y軸の設定を改善
        self.ax.margins(y=0.1)  # 10%のマージンを追加
        self.ax.yaxis.set_major_locator(mticker.MaxNLocator(nbins=5))  # 目盛り数を制御
        self.ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%d ms'))  # 単位表示
        
        # Y軸の自動調整を確実に有効化
        self.ax.autoscale_view()
        
        # 初期Y軸範囲は設定しない（データに応じて自動調整）
        
        # X軸の初期範囲を設定
        self.ax.set_xlim(0, PLOT_TIME_WINDOW)  # 0-300秒
        
        # 統計情報表示エリア
        self.stats_text = self.ax.text(
            0.02, 0.98, '', 
            transform=self.ax.transAxes, 
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8)
        )
        
        self.ax.legend()
        self.fig.tight_layout()
        
    def update(self, timestamp: float, smoothed_ibi: float) -> None:
        """
        データを追加して描画バッファを更新
        
        Args:
            timestamp: タイムスタンプ（秒）
            smoothed_ibi: 平滑化されたIBI値（ミリ秒）
        """
        with self.lock:
            self.data.append((timestamp, smoothed_ibi))
            
            # 5分間（300秒）を超えた古いデータを削除
            current_time = timestamp
            self.data = [(ts, ibi) for ts, ibi in self.data 
                        if current_time - ts <= PLOT_TIME_WINDOW]
                
        self.logger.debug(f"描画データを更新: timestamp={timestamp}s, smoothed_ibi={smoothed_ibi}ms")
        if len(self.data) % 5 == 0:  # 5データごとにログ出力
            self.logger.info(f"データ蓄積状況: {len(self.data)}件, 最新IBI: {smoothed_ibi}ms")
            if len(self.data) > 0:
                all_ibis = [ibi for _, ibi in self.data]
                all_timestamps = [ts for ts, _ in self.data]
                first_ts = all_timestamps[0]
                relative_times = [ts - first_ts for ts in all_timestamps]
                self.logger.info(f"IBI範囲: {min(all_ibis):.1f}-{max(all_ibis):.1f}ms, 相対時間範囲: {min(relative_times):.1f}-{max(relative_times):.1f}s")
        
    def _update_plot(self, frame) -> Tuple[plt.Line2D, plt.Text]:
        """
        アニメーション用の更新関数
        
        Args:
            frame: アニメーションフレーム（使用しない）
            
        Returns:
            更新するオブジェクトのタプル
        """
        with self.lock:
            if not self.data:
                return self.line, self.stats_text
                
            # データを分離
            if len(self.data) > 0:
                # 最初のデータを基準として相対時間を計算
                first_timestamp = self.data[0][0]
                timestamps = [ts - first_timestamp for ts, _ in self.data]
                ibis = [ibi for _, ibi in self.data]
                
                # デバッグ用：時間軸の計算を確認
                if len(timestamps) > 0:
                    self.logger.debug(f"時間軸計算: 最初のタイムスタンプ={first_timestamp:.1f}s, 相対時間範囲={min(timestamps):.1f}-{max(timestamps):.1f}s")
            else:
                timestamps = []
                ibis = []
            
            # デバッグ用ログ
            if len(timestamps) > 0:
                self.logger.debug(f"描画データ: {len(timestamps)}件, 相対時間範囲: {min(timestamps):.1f}-{max(timestamps):.1f}s, IBI範囲: {min(ibis):.1f}-{max(ibis):.1f}ms")
            
            # ラインを更新
            self.line.set_data(timestamps, ibis)
            
            # 軸の範囲を調整
            if len(timestamps) > 0:
                # 横軸を時間軸に設定（0-300秒の固定範囲）
                self.ax.set_xlim(0, PLOT_TIME_WINDOW)  # 0-300秒の固定範囲
                
                # Y軸の自動調整を有効にして、データに応じて範囲を調整
                if len(ibis) > 0:
                    # 重要：データ更新 → relim → autoscale の順序
                    self.ax.relim()
                    self.ax.autoscale_view(scaley=True, scalex=False)
                    
                    # 現在のY軸範囲を取得してログに出力
                    y_min, y_max = self.ax.get_ylim()
                    ibi_min, ibi_max = min(ibis), max(ibis)
                    self.logger.debug(f"IBI範囲: {ibi_min:.1f}-{ibi_max:.1f}ms, Y軸範囲: {y_min:.1f}-{y_max:.1f}ms")
                    
            # 統計情報を更新
            if len(ibis) > 0:
                current_time = max(timestamps) if timestamps else 0
                stats_str = f"Data Count: {len(ibis)}\n"
                stats_str += f"Time Window: 0-{PLOT_TIME_WINDOW}s\n"
                stats_str += f"Latest IBI: {ibis[-1]:.1f} ms\n"
                stats_str += f"Average IBI: {np.mean(ibis):.1f} ms\n"
                stats_str += f"Min IBI: {min(ibis):.1f} ms\n"
                stats_str += f"Max IBI: {max(ibis):.1f} ms\n"
                stats_str += f"X-axis: {self.ax.get_xlim()[0]:.0f}-{self.ax.get_xlim()[1]:.0f} s\n"
                stats_str += f"Y-axis: {self.ax.get_ylim()[0]:.0f}-{self.ax.get_ylim()[1]:.0f} ms\n"
                stats_str += f"Data range: {min(ibis):.1f}-{max(ibis):.1f} ms"
                
                self.stats_text.set_text(stats_str)
                
        return self.line, self.stats_text
        
    def start(self) -> None:
        """リアルタイム描画を開始"""
        if self.ani is not None:
            self.logger.warning("既に描画が実行中です")
            return
            
        self.logger.info("リアルタイム描画を開始します")
        
        # アニメーションを開始（blit=FalseでY軸メモリの更新を確実に）
        self.ani = animation.FuncAnimation(
            self.fig, 
            self._update_plot, 
            interval=PLOT_UPDATE_INTERVAL,
            blit=False,  # Y軸メモリの更新を確実にするためFalseに変更
            cache_frame_data=False
        )
        
        # プロットを表示
        plt.show()
        
    def stop(self) -> None:
        """リアルタイム描画を停止"""
        if self.ani is not None:
            self.ani.event_source.stop()
            self.ani = None
            self.logger.info("リアルタイム描画を停止しました")
            
    def save_plot(self, filename: str) -> None:
        """
        現在のプロットを画像として保存
        
        Args:
            filename: 保存するファイル名
        """
        try:
            self.fig.savefig(filename, dpi=300, bbox_inches='tight')
            self.logger.info(f"プロットを保存しました: {filename}")
        except Exception as e:
            self.logger.error(f"プロット保存エラー: {e}")
            
    def clear_data(self) -> None:
        """描画データをクリア"""
        with self.lock:
            self.data.clear()
            self.logger.info("描画データをクリアしました")
            
    def get_data_count(self) -> int:
        """
        描画データ数を取得
        
        Returns:
            データ数
        """
        with self.lock:
            return len(self.data) 