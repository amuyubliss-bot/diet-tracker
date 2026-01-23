"""
ダイエット進捗予測グラフを生成するツール

カロリー赤字別の体重減少予測を視覚化
"""

from datetime import datetime, timedelta
from pathlib import Path
import random

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
import yaml

# 日本語フォント設定
plt.rcParams['font.family'] = ['Hiragino Sans', 'DejaVu Sans', 'Arial Unicode MS', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False


def get_project_root() -> Path:
    """プロジェクトルートを取得"""
    return Path(__file__).parent.parent.parent.parent


def load_weights() -> pd.DataFrame:
    """体重データを読み込んでDataFrameに変換"""
    weights_file = get_project_root() / "data" / "weights" / "weights.yaml"

    with open(weights_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    records = data.get("records", [])
    if not records:
        return pd.DataFrame()

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df["weight_kg"] = df["weight_kg"].astype(float)
    df = df.sort_values("date")

    return df


def load_profile() -> dict:
    """プロフィールデータを読み込み"""
    profile_file = get_project_root() / "data" / "profile.yaml"

    with open(profile_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def generate_realistic_projection(start_weight: float, target_weight: float,
                                   daily_deficit_kcal: int, start_date: datetime,
                                   seed: int = None) -> pd.DataFrame:
    """
    リアルな体重減少予測を生成

    - 脂肪1kgあたり7200kcal
    - 日々の変動（水分、食事内容など）を加味
    - 週末の停滞期を時々挿入
    """
    if seed is not None:
        np.random.seed(seed)

    # 基本の減量ペース（kg/日）
    base_rate = daily_deficit_kcal / 7200.0

    dates = []
    weights = []

    current_weight = start_weight
    current_date = start_date

    # 目標到達まで、または365日まで
    for day in range(365):
        dates.append(current_date)

        # 日々の変動を加える（±0.3kg程度の変動）
        daily_fluctuation = np.random.normal(0, 0.15)

        # 週末は少し増えやすい（金土日）
        if current_date.weekday() >= 4:
            daily_fluctuation += np.random.uniform(0, 0.1)

        # 停滞期をランダムに挿入（10%の確率で2-5日停滞）
        if np.random.random() < 0.02:
            daily_fluctuation += base_rate * 0.8  # 減量をほぼ相殺

        # 表示用の体重（変動込み）
        display_weight = current_weight + daily_fluctuation
        weights.append(display_weight)

        # 実際の体重減少
        current_weight -= base_rate
        current_date += timedelta(days=1)

        # 目標達成したら終了
        if current_weight <= target_weight:
            # 目標到達後も少し続ける
            for _ in range(14):
                dates.append(current_date)
                weights.append(target_weight + np.random.normal(0, 0.2))
                current_date += timedelta(days=1)
            break

    return pd.DataFrame({"date": dates, "weight_kg": weights})


def create_projection_graph(output_path: Path = None):
    """予測グラフを作成"""
    df = load_weights()
    profile = load_profile()

    target_weight = profile.get("target_weight_kg", 73.0)
    target_date_str = profile.get("target_date", "2025-07-22")
    target_date = datetime.strptime(target_date_str, "%Y-%m-%d")

    # 2025年以降のデータに絞る（ダイエット期間）
    df_diet = df[df["date"] >= "2025-01-01"].copy()

    # 最新データ
    latest_record = df_diet.iloc[-1]
    latest_date = latest_record["date"].to_pydatetime()
    latest_weight = latest_record["weight_kg"]

    # 1日1レコードに集約
    df_daily = df_diet.groupby(df_diet["date"].dt.date).agg({
        "weight_kg": "last"
    }).reset_index()
    df_daily.columns = ["date", "weight_kg"]
    df_daily["date"] = pd.to_datetime(df_daily["date"])

    # グラフ作成
    fig, ax = plt.subplots(figsize=(16, 10))

    # 背景色を設定
    ax.set_facecolor('#fafafa')
    fig.patch.set_facecolor('white')

    # 実測値（過去のデータ）
    ax.scatter(df_diet["date"], df_diet["weight_kg"],
               color="#2563eb", alpha=0.8, s=60, label="実測値", zorder=10,
               edgecolors='white', linewidths=0.5)

    # 実測値を線で繋ぐ
    ax.plot(df_daily["date"], df_daily["weight_kg"],
            color="#2563eb", alpha=0.4, linewidth=1.5, zorder=5)

    # 予測線を生成
    projections = [
        {"deficit": 500, "color": "#22c55e", "label": "-500 kcal/日 (週0.5kg減)"},
        {"deficit": 750, "color": "#f59e0b", "label": "-750 kcal/日 (週0.7kg減)"},
        {"deficit": 1000, "color": "#ef4444", "label": "-1000 kcal/日 (週1.0kg減)"},
    ]

    for i, proj in enumerate(projections):
        proj_df = generate_realistic_projection(
            start_weight=latest_weight,
            target_weight=target_weight,
            daily_deficit_kcal=proj["deficit"],
            start_date=latest_date,
            seed=42 + i  # 再現性のため
        )

        # 7日移動平均で滑らかに
        proj_df["weight_smooth"] = proj_df["weight_kg"].rolling(window=7, min_periods=1).mean()

        # 予測線（帯）- 変動範囲を示す
        ax.fill_between(proj_df["date"],
                        proj_df["weight_kg"] - 0.3,
                        proj_df["weight_kg"] + 0.3,
                        color=proj["color"], alpha=0.1)

        # 予測線（中心線）
        ax.plot(proj_df["date"], proj_df["weight_smooth"],
                color=proj["color"], linewidth=2.5, alpha=0.9,
                label=proj["label"], linestyle='-')

        # 目標到達ポイントをマーク
        goal_reached = proj_df[proj_df["weight_smooth"] <= target_weight]
        if not goal_reached.empty:
            goal_date = goal_reached.iloc[0]["date"]
            ax.axvline(x=goal_date, color=proj["color"], linestyle=':', alpha=0.5, linewidth=1)
            ax.annotate(f'{goal_date.strftime("%m/%d")}',
                       xy=(goal_date, target_weight + 1),
                       fontsize=9, color=proj["color"],
                       ha='center', fontweight='bold')

    # 目標体重ライン
    ax.axhline(y=target_weight, color="#6b7280", linestyle="--",
               linewidth=2, label=f"目標体重 {target_weight}kg", zorder=3)

    # 目標日ライン
    ax.axvline(x=target_date, color="#9ca3af", linestyle=":",
               linewidth=1.5, alpha=0.7)
    ax.annotate(f'目標日\n{target_date.strftime("%m/%d")}',
               xy=(target_date, latest_weight - 2),
               fontsize=9, color="#6b7280", ha='center')

    # 現在位置マーカー
    ax.scatter([latest_date], [latest_weight],
               color="#2563eb", s=150, zorder=15,
               edgecolors='white', linewidths=2, marker='o')
    ax.annotate(f'現在\n{latest_weight}kg',
               xy=(latest_date, latest_weight),
               xytext=(latest_date + timedelta(days=3), latest_weight + 1.5),
               fontsize=10, fontweight='bold', color="#2563eb",
               arrowprops=dict(arrowstyle='->', color='#2563eb', alpha=0.5))

    # グラフ装飾
    ax.set_xlabel("日付", fontsize=12)
    ax.set_ylabel("体重 (kg)", fontsize=12)

    name = profile.get("name", "")
    remaining = latest_weight - target_weight
    ax.set_title(f"{name}さんのダイエット予測  |  目標まで残り {remaining:.1f}kg",
                 fontsize=16, fontweight="bold", pad=20)

    # X軸設定
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=0))  # 月曜日
    plt.xticks(rotation=45)

    # X軸の範囲（過去のデータ開始から予測終了まで）
    x_start = df_daily["date"].min() - timedelta(days=3)
    x_end = target_date + timedelta(days=30)
    ax.set_xlim(x_start, x_end)

    # Y軸設定
    y_min = target_weight - 3
    y_max = df_diet["weight_kg"].max() + 2
    ax.set_ylim(y_min, y_max)
    ax.yaxis.set_major_locator(plt.MultipleLocator(2))
    ax.yaxis.set_minor_locator(plt.MultipleLocator(1))

    # グリッド
    ax.grid(True, which='major', alpha=0.3, linewidth=0.8, color='#d1d5db')
    ax.grid(True, which='minor', alpha=0.15, linewidth=0.5, color='#e5e7eb')

    # 凡例
    ax.legend(loc="upper right", fontsize=11, framealpha=0.95)

    # 予測到達日のサマリーをグラフ内に追加
    summary_text = "予測到達日:\n"
    for proj in projections:
        proj_df = generate_realistic_projection(
            start_weight=latest_weight,
            target_weight=target_weight,
            daily_deficit_kcal=proj["deficit"],
            start_date=latest_date,
            seed=42 + projections.index(proj)
        )
        proj_df["weight_smooth"] = proj_df["weight_kg"].rolling(window=7, min_periods=1).mean()
        goal_reached = proj_df[proj_df["weight_smooth"] <= target_weight]
        if not goal_reached.empty:
            goal_date = goal_reached.iloc[0]["date"]
            summary_text += f"  {proj['deficit']}kcal赤字: {goal_date.strftime('%Y年%m月%d日')}\n"

    ax.text(0.02, 0.02, summary_text.strip(), transform=ax.transAxes,
            fontsize=10, verticalalignment='bottom',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='#d1d5db'))

    plt.tight_layout()

    # 保存
    if output_path is None:
        reports_dir = get_project_root() / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        output_path = reports_dir / f"diet_projection_{today}.png"

    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor='white')
    print(f"グラフを保存しました: {output_path}")

    plt.close()

    return output_path


if __name__ == "__main__":
    create_projection_graph()
