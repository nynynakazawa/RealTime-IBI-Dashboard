# リアルタイムIBIデータ受信・描画システム

Android端末からファイルベース通信で送られてくる平滑化IBI（Inter-Beat Interval）データをリアルタイムで受信し、グラフ表示するPythonシステムです。

## 機能

- **リアルタイムデータ受信**: Android端末からファイルベース通信で平滑化IBIデータを受信
- **データ永続化**: 受信データをCSVファイルに自動保存
- **リアルタイム描画**: matplotlibを使用したリアルタイムグラフ表示
- **自動再接続**: シリアル切断時の自動再接続機能
- **ログ管理**: 詳細なログ出力とエラーハンドリング

## システム要件

- Python 3.7以上
- Android端末（ファイル共有機能対応）
- 必要なPythonパッケージ（requirements.txt参照）

## インストール

1. リポジトリをクローンまたはダウンロード
2. 依存関係をインストール:

```bash
cd realtime_ibi
pip install -r requirements.txt
```

## 設定

`config.py` ファイルで以下の設定を変更できます:

```python
# ファイルベース通信設定
DATA_FILE_PATH = "/storage/emulated/0/Android/data/com.example.realtimehribicontrol/files/Documents/ibi_data.txt"

# データ保存設定
CSV_PATH = Path("data/smoothed_ibi_data.csv")

# 描画設定
PLOT_UPDATE_INTERVAL = 1000  # ミリ秒
PLOT_WINDOW_SIZE = 60  # 表示するデータポイント数
```

### データファイルパスの確認

Android端末の実際のファイルパスは、Androidアプリのログで確認できます。
デフォルトでは以下のパスにデータファイルが作成されます：
```
/storage/emulated/0/Android/data/com.example.realtimehribicontrol/files/Documents/ibi_data.txt
```

## 使用方法

### 基本的な実行

```bash
python main.py
```

### データ形式

Android端末からは以下の形式でデータがファイルに書き込まれます:

```
<timestamp>,<smoothed_ibi>
```

例:
```
1703123456789,850.5
1703123456789,852.3
```

- `timestamp`: システム時間（ミリ秒）
- `smoothed_ibi`: 平滑化されたIBI値（ミリ秒）

### ファイル共有の設定

1. Android端末をPCにUSBケーブルで接続
2. Android端末で「ファイル転送」モードを選択
3. PCからAndroid端末のファイルシステムにアクセス
4. データファイルのパスを確認し、必要に応じて`config.py`で設定を変更

## ディレクトリ構造

```
realtime_ibi/
├── config.py              # 設定ファイル
├── main.py                # メイン実行ファイル
├── requirements.txt       # 依存関係
├── README.md             # このファイル
├── serial/
│   ├── __init__.py
│   ├── reader.py         # シリアル通信モジュール（将来の拡張用）
│   └── file_reader.py    # ファイルベース通信モジュール
├── storage/
│   ├── __init__.py
│   └── manager.py        # データ管理モジュール
├── plotter/
│   ├── __init__.py
│   └── realtime.py       # リアルタイム描画モジュール
├── utils/
│   ├── __init__.py
│   └── logger.py         # ログ管理モジュール
├── data/                 # データ保存ディレクトリ（自動作成）
│   └── smoothed_ibi_data.csv
└── logs/                 # ログ保存ディレクトリ（自動作成）
    └── realtime_ibi.log
```

## モジュール説明

### FileReader (serial/file_reader.py)
- ファイルベース通信でデータを受信
- データパースとコールバック機能
- リアルタイムファイル監視機能

### DataManager (storage/manager.py)
- メモリ内データ管理
- CSVファイルへの永続化
- 統計情報の計算

### Plotter (plotter/realtime.py)
- matplotlibを使用したリアルタイム描画
- 統計情報の表示
- 自動軸調整

### Logger (utils/logger.py)
- 統一されたログ設定
- ファイル・コンソール両方への出力

## トラブルシューティング

### ファイル接続エラー
1. データファイルパスを確認
2. Android端末のファイル共有設定を確認
3. ファイルの読み取り権限を確認

### 描画が表示されない
1. matplotlibのバックエンド設定を確認
2. データが正しく受信されているかログを確認

### パフォーマンス問題
1. `PLOT_WINDOW_SIZE`を調整
2. `PLOT_UPDATE_INTERVAL`を調整

## ライセンス

このプロジェクトはMITライセンスの下で公開されています。

## 貢献

バグ報告や機能要望は、GitHubのIssuesページでお知らせください。 