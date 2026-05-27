from markdown_it import MarkdownIt

_md = (
    MarkdownIt("gfm-like", {"html": False, "linkify": False, "typographer": False})
    .enable("table")
    .enable("strikethrough")
)


def render(markdown_text: str) -> str:
    return _md.render(markdown_text)
