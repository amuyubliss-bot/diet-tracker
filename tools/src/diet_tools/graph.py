"""
体重推移グラフを生成するツール

使い方:
    diet-graph show                    # グラフを表示
    diet-graph save                    # グラフを保存
    diet-graph show --from 2025-01-01  # 特定日以降のデータを表示
    diet-graph show --year 2025        # 特定年のデータを表示
"""

from datetime import datetime, timedelta
from pathlib import Path

import click
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import yaml

# 日本語フォント設定（macOS）
plt.rcParams['font.family'] = ['Hiragino Sans', 'Arial Unicode MS', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False


def get_project_root() -> Path:
    """プロジェクトルートを取得"""
    # tools/src/diet_tools/graph.py -> diet-tracker/
    return Path(__file__).parent.parent.parent.parent


def load_weights() -> pd.DataFrame:
    """体重データを読み込んでDataFrameに変換"""
    weights_file = get_project_root() / "data" / "weights" / "weights.yaml"

    with open(weights_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    records = data.get("records", [])
    if not records:
        return pd.DataFrame()

    # DataFrameに変換
    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(df["date"])
    df["weight_kg"] = df["weight_kg"].astype(float)

    # 日付でソート
    df = df.sort_values("date")

    return df


def load_profile() -> dict:
    """プロフィールデータを読み込み"""
    profile_file = get_project_root() / "data" / "profile.yaml"

    with open(profile_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def calculate_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    """移動平均を計算"""
    # 1日1レコードに集約（同じ日に複数ある場合は最後の値を使用）
    daily = df.groupby(df["date"].dt.date).agg({
        "weight_kg": "last"
    }).reset_index()
    daily.columns = ["date", "weight_kg"]
    daily["date"] = pd.to_datetime(daily["date"])

    # 日付インデックスを設定して欠損日を埋める
    daily = daily.set_index("date")
    date_range = pd.date_range(start=daily.index.min(), end=daily.index.max(), freq="D")
    daily = daily.reindex(date_range)
    daily["weight_kg"] = daily["weight_kg"].interpolate(method="linear")
    daily = daily.reset_index()
    daily.columns = ["date", "weight_kg"]

    # 移動平均を計算
    daily["ma_3"] = daily["weight_kg"].rolling(window=3, min_periods=1).mean()
    daily["ma_7"] = daily["weight_kg"].rolling(window=7, min_periods=1).mean()
    daily["ma_15"] = daily["weight_kg"].rolling(window=15, min_periods=1).mean()
    daily["ma_30"] = daily["weight_kg"].rolling(window=30, min_periods=1).mean()

    return daily


def create_weight_graph(df: pd.DataFrame, profile: dict, from_date: str | None = None, year: int | None = None, output_path: Path | None = None):
    """体重グラフを作成"""
    if df.empty:
        click.echo("体重データがありません")
        return

    # 日付でフィルタ
    if from_date:
        cutoff_date = pd.to_datetime(from_date)
        df = df[df["date"] >= cutoff_date]
    elif year:
        df = df[df["date"].dt.year == year]

    if df.empty:
        click.echo("指定期間のデータがありません")
        return

    # 移動平均を計算（フィルタ後のデータで）
    daily = calculate_moving_averages(df)

    # グラフ作成
    fig, ax = plt.subplots(figsize=(14, 8))

    # 実測値（散布図）
    ax.scatter(df["date"], df["weight_kg"], color="blue", alpha=0.6, s=50, label="実測値", zorder=5)

    # 移動平均線
    ax.plot(daily["date"], daily["ma_3"], color="green", linewidth=1.5, alpha=0.7, label="3日移動平均")
    ax.plot(daily["date"], daily["ma_7"], color="orange", linewidth=2, alpha=0.8, label="7日移動平均")
    ax.plot(daily["date"], daily["ma_15"], color="red", linewidth=2, alpha=0.8, label="15日移動平均")
    ax.plot(daily["date"], daily["ma_30"], color="purple", linewidth=2.5, alpha=0.9, label="30日移動平均")

    # 目標体重ライン
    target_weight = profile.get("target_weight_kg")
    if target_weight:
        ax.axhline(y=target_weight, color="gray", linestyle="--", linewidth=2, label=f"目標 {target_weight}kg")

    # 開始体重ライン
    start_weight = profile.get("start_weight_kg")
    if start_weight:
        ax.axhline(y=start_weight, color="lightgray", linestyle=":", linewidth=1.5, label=f"開始時 {start_weight}kg")

    # グラフ装飾
    ax.set_xlabel("日付", fontsize=12)
    ax.set_ylabel("体重 (kg)", fontsize=12)

    # タイトル
    name = profile.get("name", "")
    latest_weight = df["weight_kg"].iloc[-1]
    title = f"{name}さんの体重推移"
    if target_weight:
        remaining = latest_weight - target_weight
        title += f"  (現在: {latest_weight}kg → 目標まで {remaining:.1f}kg)"
    ax.set_title(title, fontsize=14, fontweight="bold")

    # X軸の日付フォーマット
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d"))
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, len(daily) // 15)))
    plt.xticks(rotation=45)

    # Y軸の範囲を設定（実データ中心、1kg刻みで見やすく）
    data_min = daily["weight_kg"].min()
    data_max = daily["weight_kg"].max()
    y_min = int(data_min) - 2
    y_max = int(data_max) + 2
    ax.set_ylim(y_min, y_max)

    # Y軸を1kg刻みに設定
    ax.yaxis.set_major_locator(plt.MultipleLocator(1))
    ax.yaxis.set_minor_locator(plt.MultipleLocator(0.5))

    # グリッド（主グリッドは1kg刻み、副グリッドは0.5kg刻み）
    ax.grid(True, which='major', alpha=0.5, linewidth=0.8)
    ax.grid(True, which='minor', alpha=0.2, linewidth=0.5)

    # 凡例
    ax.legend(loc="upper right", fontsize=10)

    plt.tight_layout()

    # 保存または表示
    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches="tight")
        click.echo(f"グラフを保存しました: {output_path}")
    else:
        plt.show()

    plt.close()


@click.group()
def cli():
    """体重グラフツール"""
    pass


@cli.command()
@click.option("--from", "from_date", default=None, help="開始日 (YYYY-MM-DD)")
@click.option("--year", default=None, type=int, help="表示する年（例: 2025）")
def show(from_date: str | None, year: int | None):
    """グラフを表示"""
    df = load_weights()
    profile = load_profile()
    create_weight_graph(df, profile, from_date=from_date, year=year)


@cli.command()
@click.option("--from", "from_date", default=None, help="開始日 (YYYY-MM-DD)")
@click.option("--year", default=None, type=int, help="表示する年（例: 2025）")
@click.option("--output", default=None, help="出力ファイルパス")
def save(from_date: str | None, year: int | None, output: str | None):
    """グラフを画像として保存"""
    df = load_weights()
    profile = load_profile()

    if output:
        output_path = Path(output)
    else:
        # デフォルトの保存先
        reports_dir = get_project_root() / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        output_path = reports_dir / f"weight_graph_{today}.png"

    create_weight_graph(df, profile, from_date=from_date, year=year, output_path=output_path)


@cli.command()
def summary():
    """体重サマリーを表示"""
    df = load_weights()
    profile = load_profile()

    if df.empty:
        click.echo("体重データがありません")
        return

    daily = calculate_moving_averages(df)

    latest = df.iloc[-1]
    latest_date = latest["date"].strftime("%Y-%m-%d")
    latest_weight = latest["weight_kg"]

    target_weight = profile.get("target_weight_kg", 0)
    start_weight = profile.get("start_weight_kg", 0)

    click.echo(f"\n{'='*40}")
    click.echo(f"  {profile.get('name', '')}さんの体重サマリー")
    click.echo(f"{'='*40}")
    click.echo(f"  最新記録: {latest_date}")
    click.echo(f"  現在体重: {latest_weight} kg")
    click.echo(f"  目標体重: {target_weight} kg")
    click.echo(f"  目標まで: {latest_weight - target_weight:.1f} kg")
    click.echo(f"  開始から: {start_weight - latest_weight:.1f} kg 減")
    click.echo(f"\n  移動平均:")
    click.echo(f"    3日: {daily['ma_3'].iloc[-1]:.1f} kg")
    click.echo(f"    7日: {daily['ma_7'].iloc[-1]:.1f} kg")
    click.echo(f"   15日: {daily['ma_15'].iloc[-1]:.1f} kg")
    click.echo(f"   30日: {daily['ma_30'].iloc[-1]:.1f} kg")
    click.echo(f"{'='*40}\n")


if __name__ == "__main__":
    cli()
