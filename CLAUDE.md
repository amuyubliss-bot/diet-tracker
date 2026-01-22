# Diet Tracker - Claude向けガイド

このリポジトリはダイエット管理用のデータを保存しています。
Claude Codeがデータを読み取り、分析、アドバイスを行います。

## データの場所

| データ | ファイル |
|--------|----------|
| 基本情報（身長・目標等） | `data/profile.yaml` |
| 食事記録 | `data/meals/YYYY-MM-DD.md` |
| 体重記録 | `data/weights/weights.yaml` |
| 写真 | `data/photos/meals/`, `data/photos/weights/` |
| レポート・グラフ | `reports/` |

## 日常タスク

### 体重グラフの表示・保存
「グラフを見せて」「体重の推移をグラフで」と言われたら:
```bash
cd /Users/ishiharaayumi/repos/diet-tracker/tools && python3 -m diet_tools.graph save --year 2025
```
→ 保存後に `reports/weight_graph_YYYY-MM-DD.png` を読み込んで表示

特定日以降のデータを表示:
```bash
cd /Users/ishiharaayumi/repos/diet-tracker/tools && python3 -m diet_tools.graph save --from 2025-01-01
```

サマリー表示:
```bash
cd /Users/ishiharaayumi/repos/diet-tracker/tools && python3 -m diet_tools.graph summary
```

**グラフの内容:**
- 青い点: 実測値
- 緑線: 3日移動平均
- オレンジ線: 7日移動平均
- 赤線: 15日移動平均
- 紫線: 30日移動平均
- 灰色破線: 目標体重

## よく聞かれること

### 記録の確認
- 「今日の記録を見せて」→ 今日の食事と体重を表示
- 「今週の食事を見せて」→ `data/meals/` の直近7日分を読む
- 「体重の推移は？」→ `data/weights/weights.yaml` を分析

### 写真のスキャン
- 「今日の写真をスキャンして」→ Pythonツールで写真を取得し、各写真を見て判別・記録

### データ追加（手動）
- 「朝食を記録して。〇〇を食べた」→ `data/meals/YYYY-MM-DD.md` に追記
- 「体重を記録して。XX.Xkgだった」→ `data/weights/weights.yaml` に追記

### 分析・アドバイス
- 「アドバイスをください」→ 記録を分析して提案
- 「週次レポートを作成して」→ `reports/weekly/` にMarkdownで保存

## 写真スキャン手順

1. `python -m diet_tools.photos export --days N` で写真アプリから写真を取得
2. `data/photos/` 配下の新しい写真を確認
3. 各写真を見て判別:
   - 食事写真 → 撮影時刻から朝食/昼食/夕食を判定し、内容を分析して記録
   - 体重計写真 → 数値を読み取って体重記録に追加
   - その他 → スキップ

## 食事タイプの判定基準

| 時間帯 | 食事タイプ |
|--------|-----------|
| 6:00-10:00 | 朝食 |
| 11:00-14:00 | 昼食 |
| 17:00-21:00 | 夕食 |
| その他 | 間食 |

## レポート形式

週次レポートは以下の形式で作成:
```markdown
# 週次レポート (YYYY年 第W週)

## 体重推移
- 週初: XX.Xkg → 週末: XX.Xkg (±X.Xkg)
- 目標(XXkg)まで残り X.Xkg

## 食事傾向
- 朝食: X日中X日記録
- 昼食: X日中X日記録
- 夕食: X日中X日記録

## 気づき・アドバイス
- ...
```
