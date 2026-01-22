"""
Mac写真アプリから写真を取得するツール

使い方:
    diet-photos export --days 1      # 過去1日の写真をエクスポート
    diet-photos export --date 2025-01-22  # 特定の日の写真をエクスポート
    diet-photos list --days 7        # 過去7日の写真を一覧表示
"""

import shutil
from datetime import datetime, timedelta
from pathlib import Path

import click


def get_project_root() -> Path:
    """プロジェクトルートを取得"""
    # tools/src/diet_tools/photos.py -> diet-tracker/
    return Path(__file__).parent.parent.parent.parent.parent


def get_photos_dir() -> Path:
    """写真保存ディレクトリを取得"""
    return get_project_root() / "data" / "photos"


@click.group()
def cli():
    """Diet tracker photo tools"""
    pass


@cli.command()
@click.option("--days", default=1, help="過去何日分の写真を取得するか")
@click.option("--date", default=None, help="特定の日付 (YYYY-MM-DD)")
@click.option("--output", default=None, help="出力先ディレクトリ")
def export(days: int, date: str | None, output: str | None):
    """写真アプリから写真をエクスポート"""
    try:
        import osxphotos
    except ImportError:
        click.echo("Error: osxphotos がインストールされていません")
        click.echo("pip install osxphotos を実行してください")
        return

    # 日付範囲を計算
    if date:
        target_date = datetime.strptime(date, "%Y-%m-%d")
        start_date = target_date
        end_date = target_date + timedelta(days=1)
    else:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

    click.echo(f"期間: {start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")

    # 出力先を決定
    if output:
        output_dir = Path(output)
    else:
        output_dir = get_photos_dir() / "inbox"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 写真ライブラリを開く
    click.echo("写真ライブラリを読み込み中...")
    try:
        photosdb = osxphotos.PhotosDB()
    except Exception as e:
        click.echo(f"Error: 写真ライブラリにアクセスできません: {e}")
        click.echo("システム設定 > プライバシーとセキュリティ > フルディスクアクセス でターミナルを許可してください")
        return

    # 日付範囲でフィルタ
    photos = photosdb.photos(
        from_date=start_date,
        to_date=end_date,
    )

    # 画像のみ（動画を除外）
    photos = [p for p in photos if not p.ismovie]

    if not photos:
        click.echo("該当する写真が見つかりませんでした")
        return

    click.echo(f"{len(photos)}枚の写真が見つかりました")

    # エクスポート
    exported_count = 0
    for photo in photos:
        if photo.path and Path(photo.path).exists():
            # ファイル名: 日時_元のファイル名
            photo_date = photo.date or datetime.now()
            date_prefix = photo_date.strftime("%Y-%m-%d_%H%M")
            original_name = Path(photo.original_filename or photo.filename).stem
            ext = Path(photo.path).suffix
            new_name = f"{date_prefix}_{original_name}{ext}"
            dest_path = output_dir / new_name

            if not dest_path.exists():
                shutil.copy2(photo.path, dest_path)
                click.echo(f"  エクスポート: {new_name}")
                exported_count += 1
            else:
                click.echo(f"  スキップ（既存）: {new_name}")

    click.echo(f"\n完了: {exported_count}枚をエクスポートしました")
    click.echo(f"出力先: {output_dir}")


@cli.command("list")
@click.option("--days", default=7, help="過去何日分の写真を一覧表示するか")
def list_photos(days: int):
    """写真アプリの写真を一覧表示"""
    try:
        import osxphotos
    except ImportError:
        click.echo("Error: osxphotos がインストールされていません")
        return

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    click.echo(f"期間: {start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")
    click.echo("写真ライブラリを読み込み中...")

    try:
        photosdb = osxphotos.PhotosDB()
    except Exception as e:
        click.echo(f"Error: 写真ライブラリにアクセスできません: {e}")
        return

    photos = photosdb.photos(
        from_date=start_date,
        to_date=end_date,
    )
    photos = [p for p in photos if not p.ismovie]

    click.echo(f"\n{len(photos)}枚の写真:\n")

    for photo in sorted(photos, key=lambda p: p.date or datetime.min):
        photo_date = photo.date.strftime("%Y-%m-%d %H:%M") if photo.date else "不明"
        click.echo(f"  {photo_date}  {photo.original_filename or photo.filename}")


if __name__ == "__main__":
    cli()
