# milejaune-courier

MarkdownファイルをWordPressに投稿するWebアプリです。FastAPIで動作し、ブラウザからMarkdownを貼り付けるかファイルをアップロードするだけで、WordPress記事として公開・下書き保存できます。

## 機能

- Markdownテキストの直接入力またはファイルアップロード
- カテゴリ・タグの指定
- 公開 / 下書きの選択
- WordPress REST API (Application Password) を使った認証

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

`.env.example` をコピーして `.env` を作成し、各値を入力してください。

```bash
cp .env.example .env
```

```env
WP_BASE_URL=https://your-site.com
WP_USERNAME=your_username
WP_APP_PASSWORD=xxxx xxxx xxxx xxxx xxxx xxxx
```

> **アプリケーションパスワードの発行方法**  
> WordPress管理画面 → ユーザー → プロフィール → 「アプリケーションパスワード」セクション

### 3. 起動

```bash
uvicorn app.main:app --reload
```

ブラウザで `http://localhost:8000` を開いてください。

## 技術スタック

- [FastAPI](https://fastapi.tiangolo.com/)
- [Jinja2](https://jinja.palletsprojects.com/)
- [markdown-it-py](https://markdown-it-py.readthedocs.io/)
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
