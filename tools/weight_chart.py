#!/usr/bin/env python3
"""体重推移グラフを作成するスクリプト"""

import yaml
import matplotlib
matplotlib.use('Agg')  # GUIなしバックエンド
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
import os

# 日本語フォント設定（macOS）
import matplotlib.font_manager as fm
# システムフォントを探す
for font in fm.findSystemFonts():
    if 'Hiragino' in font:
        font_prop = fm.FontProperties(fname=font)
        plt.rcParams['font.family'] = font_prop.get_name()
        break
else:
    plt.rcParams['font.family'] = 'sans-serif'

# データ読み込み
data_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'weights', 'weights.yaml')
with open(data_path, 'r', encoding='utf-8') as f:
    data = yaml.safe_load(f)

# 日付と体重を抽出（同じ日に複数ある場合は最後の記録を使用）
weight_by_date = {}
for record in data['records']:
    date = datetime.strptime(record['date'], '%Y-%m-%d')
    weight_by_date[date] = record['weight_kg']

dates = sorted(weight_by_date.keys())
weights = [weight_by_date[d] for d in dates]

# グラフ作成
fig, ax = plt.subplots(figsize=(12, 6))

# 折れ線グラフ
ax.plot(dates, weights, marker='o', linewidth=2, markersize=6, color='#2196F3')

# データポイントに値を表示
for i, (date, weight) in enumerate(zip(dates, weights)):
    ax.annotate(f'{weight}', (date, weight), textcoords="offset points",
                xytext=(0, 10), ha='center', fontsize=8)

# 軸設定
ax.set_xlabel('日付', fontsize=12)
ax.set_ylabel('体重 (kg)', fontsize=12)
ax.set_title('体重推移グラフ', fontsize=16, fontweight='bold')

# X軸の日付フォーマット
ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=1))
plt.xticks(rotation=45)

# Y軸の範囲を調整
y_min = min(weights) - 2
y_max = max(weights) + 2
ax.set_ylim(y_min, y_max)

# グリッド
ax.grid(True, linestyle='--', alpha=0.7)

# 開始と現在の差を表示
start_weight = weights[0]
end_weight = weights[-1]
diff = end_weight - start_weight
color = 'green' if diff < 0 else 'red'
ax.text(0.02, 0.98, f'開始: {start_weight}kg → 現在: {end_weight}kg ({diff:+.1f}kg)',
        transform=ax.transAxes, fontsize=11, verticalalignment='top',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

plt.tight_layout()

# 保存
output_path = os.path.join(os.path.dirname(__file__), '..', 'reports', 'weight_chart.png')
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f'グラフを保存しました: {output_path}')
