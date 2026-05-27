from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .config import get_settings
from .markdown_renderer import render as render_markdown
from .wordpress import WordPressClient, WordPressError

logger = logging.getLogger("wp_uploader")
logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    client = WordPressClient(settings)
    app.state.wp = client
    logger.info("WordPress クライアントを初期化しました: %s", settings.wp_base_url)
    try:
        yield
    finally:
        await client.aclose()


app = FastAPI(title="WordPress Markdown Uploader", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


def _get_client(request: Request) -> WordPressClient:
    return request.app.state.wp


@app.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    wp = _get_client(request)
    categories: List[dict] = []
    load_error: Optional[str] = None
    try:
        categories = await wp.list_categories()
    except WordPressError as e:
        load_error = str(e)
    except Exception as e:  # 認証情報未設定や DNS 失敗など
        load_error = f"WordPress への接続に失敗しました: {e}"

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "categories": categories,
            "load_error": load_error,
        },
    )


@app.post("/publish", response_class=HTMLResponse)
async def publish(
    request: Request,
    title: str = Form(...),
    status: str = Form("draft"),
    category_ids: List[str] = Form(default=[]),
    tags: str = Form(""),
    markdown_text: str = Form(""),
    markdown_file: Optional[UploadFile] = File(default=None),
) -> HTMLResponse:
    wp = _get_client(request)

    # 入力検証
    title = title.strip()
    if not title:
        return _render_result(request, error="タイトルを入力してください。")
    if status not in {"draft", "publish"}:
        return _render_result(request, error="不正な公開ステータスです。")

    # 本文: ファイルが優先
    body = ""
    if markdown_file is not None and markdown_file.filename:
        raw = await markdown_file.read()
        try:
            body = raw.decode("utf-8")
        except UnicodeDecodeError:
            return _render_result(request, error="Markdown ファイルは UTF-8 で保存してください。")
    if not body.strip():
        body = markdown_text
    if not body.strip():
        return _render_result(request, error="Markdown 本文を入力するかファイルを添付してください。")

    html = render_markdown(body)

    try:
        category_ints = [int(c) for c in category_ids if c]
    except ValueError:
        return _render_result(request, error="カテゴリ ID が不正です。")

    tag_names = [t.strip() for t in tags.split(",") if t.strip()]

    try:
        tag_ints = await wp.resolve_tags(tag_names)
        post = await wp.create_post(
            title=title,
            html=html,
            status=status,
            category_ids=category_ints,
            tag_ids=tag_ints,
        )
    except WordPressError as e:
        return _render_result(request, error=str(e))
    except Exception as e:
        return _render_result(request, error=f"想定外のエラー: {e}")

    return _render_result(request, post=post)


def _render_result(request: Request, *, post=None, error: Optional[str] = None) -> HTMLResponse:
    return templates.TemplateResponse(
        "result.html",
        {"request": request, "post": post, "error": error},
    )
