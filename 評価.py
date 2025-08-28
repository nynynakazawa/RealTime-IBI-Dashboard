import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from statsmodels.nonparametric.smoothers_lowess import lowess
from scipy.stats import theilslopes, norm

# --- Mann-Kendall 検定関数 ---
def mann_kendall(x):
    n = len(x)
    s = sum(np.sign(x[k+1:] - x[k]).sum() for k in range(n-1))
    var_s = (n * (n-1) * (2*n+5)) / 18
    z = (s - np.sign(s)) / np.sqrt(var_s) if s != 0 else 0.0
    p = 2 * (1 - norm.cdf(abs(z)))
    return z, p, s

# --- Change-point 検出ライブラリ（あれば） ---
try:
    import ruptures as rpt
    HAS_RUPTURES = True
except ImportError:
    HAS_RUPTURES = False
    print("Warning: ruptures が見つからないため変化点検出をスキップします。")

# 色の基本セット（必要に応じて拡張される）
base_colors = ['tab:blue', 'tab:orange', 'tab:green', 'tab:red', 'tab:purple', 'tab:brown', 'tab:pink', 'tab:gray', 'tab:olive', 'tab:cyan']

# ファイルパスの入力を受け付ける
import os
file_path = input("解析するExcelファイルのパスを入力してください: ")
file_path = file_path.strip('"\'')  # 引用符を削除（ドラッグ&ドロップ対応）

# 出力ファイル名の入力を受け付ける
output_name = input("出力ファイル名を入力してください（拡張子なし）: ")

# 入力ファイルのディレクトリパスを取得
output_dir = os.path.dirname(file_path)
if output_dir == "":
    output_dir = "."  # カレントディレクトリの場合

# 出力ファイルのパスを作成
csv_output_path = os.path.join(output_dir, f"{output_name}.csv")
svg_output_path = os.path.join(output_dir, f"{output_name}.svg")

# データ読み込み
df = pd.read_excel(file_path)

# 列名（1行目の値）をラベルとして使用
labels = []
for col_name in df.columns:
    # \nまたは¥nが含まれる場合は実際の改行に置換
    label = str(col_name).replace('\\n', '\n').replace('¥n', '\n')
    labels.append(label)

# 実際の列数を表示
print(f"\n読み込んだファイルの列数: {len(df.columns)}")
print(f"列名: {', '.join(str(col) for col in df.columns)}")

# データを数値に変換
df = df.apply(pd.to_numeric, errors='coerce').dropna(how='all')

# 読み込んだファイルの列数に合わせて色を調整
num_columns = len(df.columns)
colors = base_colors.copy()

# 色が足りない場合は自動生成
if num_columns > len(colors):
    import matplotlib.cm as cm
    cmap = cm.get_cmap('tab20')
    colors = [cmap(i/num_columns) for i in range(num_columns)]

results = []

# グラフ用データ格納
ibi_list = []
loess_list = []
cps_list = []

# 実際の列数を確認
actual_columns = len(df.columns)
print(f"処理する列数: {actual_columns}")

# 基本ラベルのリストを実際の列数に制限
labels = labels[:actual_columns]

for i, col in enumerate(df.columns):  # すべての列を処理
    ibi = df[col].dropna().values
    t = np.arange(len(ibi))
    loess_sm = lowess(ibi, t, frac=0.1, return_sorted=False)
    slope, intercept, lower, upper = theilslopes(ibi, t, 0.95)
    z, p, s = mann_kendall(ibi)
    results.append({
        "Series": col,
        "Slope(ms/beat)": slope,
        "CI lower": lower,
        "CI upper": upper,
        "MK z": z,
        "MK p": p
    })
    # 変化点検出
    cps = []
    if HAS_RUPTURES and len(ibi) > 10:
        algo = rpt.Pelt(model="rbf").fit(ibi)
        cps = [cp for cp in algo.predict(pen=5) if cp < len(ibi)]
    # グラフ用データ保存
    ibi_list.append((t, ibi, i))
    loess_list.append((t, loess_sm, i))
    cps_list.append((cps, i))

# --- まとめてプロット ---
plt.figure(figsize=(8,3))
# 実際のデータ列数だけ処理
for idx, ((t, ibi, i), (t2, loess_sm, i2)) in enumerate(zip(ibi_list, loess_list)):
    if idx < len(df.columns):  # 実際の列数のみ処理
        plt.plot(t, ibi, label=labels[idx], color=colors[idx % len(colors)], alpha=0.4)
        plt.plot(t, loess_sm, color=colors[idx % len(colors)])
# 変化点も実際の列数のみ処理
for idx, (cps, i) in enumerate(cps_list):
    if idx < len(df.columns):  # 実際の列数のみ処理
        for cp in cps:
            plt.axvline(cp, color=colors[idx % len(colors)], linestyle=':', alpha=0.5)
# plt.title("IBI - Beat characteristics")  # タイトル削除
plt.xlabel("Beat (times)", fontname="Times New Roman", fontsize=18)
plt.ylabel("IBI (ms)", fontname="Times New Roman", fontsize=18)
plt.xlim(0, 370)
plt.legend(loc='upper right', fontsize=15, frameon=True, facecolor='none',edgecolor='none', prop={'family': 'Times New Roman', 'size': 15})
plt.xticks(fontname="Times New Roman", fontsize=15)
plt.yticks(fontname="Times New Roman", fontsize=15)
plt.tight_layout()

# SVGとして保存
plt.savefig(svg_output_path, format='svg')
print(f"\n→ {svg_output_path} にIBIプロットを保存しました。")

# 画面表示
plt.show()

# --- Poincaréプロット ---
plt.figure(figsize=(4,4))
for idx, (t, ibi, i) in enumerate(ibi_list):
    if idx < len(df.columns):  # 実際の列数のみ処理
        plt.scatter(ibi[:-1], ibi[1:], s=10, 
                    color=colors[idx % len(colors)], 
                    label=labels[idx], 
                    alpha=0.7)
# plt.title("Heartbeat interval scatter plot")  # タイトル削除
plt.xlabel("IBI_n (ms)", fontname="Times New Roman", fontsize=18)
plt.ylabel("IBI_{n+1} (ms)", fontname="Times New Roman", fontsize=18)
plt.legend(loc='upper right', fontsize=15, frameon=True, facecolor='white',edgecolor='none', prop={'family': 'Times New Roman', 'size': 18})
plt.xticks(fontname="Times New Roman", fontsize=15)
plt.yticks(fontname="Times New Roman", fontsize=15)
plt.tight_layout()
plt.show()

# 結果を DataFrame にまとめて表示
summary_df = pd.DataFrame(results)
print("\n===== IBI Trend Summary =====")
print(summary_df.to_string(index=False))

# CSV保存
summary_df.to_csv(csv_output_path, index=False)
print(f"\n→ {csv_output_path} に解析結果を保存しました。")