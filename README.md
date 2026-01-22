# Diet Tracker

Claude Codeでダイエットを管理するためのリポジトリです。

## 概要

- 食事と体重の記録をMarkdown/YAML形式で保存
- Claude Codeが記録を分析し、アドバイスを提供
- iPhoneの写真からClaude Codeが自動で食事/体重を判別・記録

## ディレクトリ構成

```
diet-tracker/
├── data/
│   ├── profile.yaml      # 基本情報（身長・目標体重など）
│   ├── meals/            # 食事記録（日別Markdown）
│   ├── weights/          # 体重記録（YAML）
│   └── photos/           # 写真
├── reports/              # Claude生成のレポート
└── tools/                # 写真取得ツール（Python）
```

## セットアップ

### 1. 基本情報の設定

`data/profile.yaml` を編集して自分の情報を入力:

```yaml
name: "あなたの名前"
height_cm: 170
start_date: "2025-01-01"
start_weight_kg: 75.0
target_weight_kg: 65.0
```

### 2. 写真ツールのインストール（オプション）

```bash
cd tools
pip install -e .
```

## 使い方

### Claude Codeに話しかける

```
「今日の朝食を記録して。トーストとコーヒーだった」
「体重を記録して。72.5kgだった」
「今週の記録を見せて」
「体重の推移を教えて」
「アドバイスをください」
「週次レポートを作成して」
```

### 写真からの自動記録

```
「今日の写真をスキャンして」
```

Claude Codeが写真アプリから写真を取得し、食事/体重計を判別して記録します。

## 参考

- [CLAUDE.md](CLAUDE.md) - Claude向けの詳細ガイド
