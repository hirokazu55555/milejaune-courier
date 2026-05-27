from __future__ import annotations

from dataclasses import dataclass

import httpx

from .config import Settings


class WordPressError(RuntimeError):
    """WordPress REST API から想定外のレスポンスが返ったとき。"""


@dataclass
class CreatedPost:
    id: int
    edit_link: str
    view_link: str
    status: str


class WordPressClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.AsyncClient(
            base_url=settings.wp_api_root,
            auth=(settings.wp_username, settings.wp_app_password),
            timeout=httpx.Timeout(30.0, connect=10.0),
            headers={"Accept": "application/json"},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def list_categories(self) -> list[dict]:
        items: list[dict] = []
        page = 1
        while True:
            res = await self._client.get(
                "/categories",
                params={"per_page": 100, "page": page, "orderby": "name", "order": "asc"},
            )
            if res.status_code == 400 and page > 1:
                # rest_post_invalid_page_number: 末尾ページの次に来たら終了
                break
            self._raise_for_status(res, "カテゴリ一覧の取得に失敗しました")
            batch = res.json()
            items.extend(batch)
            total_pages = int(res.headers.get("X-WP-TotalPages", "1"))
            if page >= total_pages:
                break
            page += 1
        return items

    async def resolve_tags(self, names: list[str]) -> list[int]:
        ids: list[int] = []
        for name in names:
            name = name.strip()
            if not name:
                continue
            res = await self._client.get("/tags", params={"search": name, "per_page": 100})
            self._raise_for_status(res, f"タグ '{name}' の検索に失敗しました")
            found_id: int | None = None
            for tag in res.json():
                if tag.get("name", "").lower() == name.lower():
                    found_id = int(tag["id"])
                    break
            if found_id is None:
                created = await self._client.post("/tags", json={"name": name})
                self._raise_for_status(created, f"タグ '{name}' の作成に失敗しました")
                found_id = int(created.json()["id"])
            ids.append(found_id)
        return ids

    async def create_post(
        self,
        *,
        title: str,
        html: str,
        status: str,
        category_ids: list[int],
        tag_ids: list[int],
    ) -> CreatedPost:
        payload: dict = {
            "title": title,
            "content": html,
            "status": status,
        }
        if category_ids:
            payload["categories"] = category_ids
        if tag_ids:
            payload["tags"] = tag_ids

        res = await self._client.post("/posts", json=payload)
        self._raise_for_status(res, "記事の作成に失敗しました")
        data = res.json()
        post_id = int(data["id"])
        base = self._settings.wp_base_url.rstrip("/")
        return CreatedPost(
            id=post_id,
            edit_link=f"{base}/wp-admin/post.php?post={post_id}&action=edit",
            view_link=data.get("link") or f"{base}/?p={post_id}",
            status=data.get("status", status),
        )

    @staticmethod
    def _raise_for_status(res: httpx.Response, context: str) -> None:
        if res.is_success:
            return
        try:
            body = res.json()
            message = body.get("message") or body
        except Exception:
            message = res.text
        raise WordPressError(f"{context} (HTTP {res.status_code}): {message}")
