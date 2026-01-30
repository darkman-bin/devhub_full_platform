import markdown as md
import bleach
from django import template
from django.utils.safestring import mark_safe

register = template.Library()

ALLOWED_TAGS = [
    "a","p","br","ul","ol","li","strong","em","code","pre","blockquote",
    "h1","h2","h3","h4","h5","h6","hr",
    "table","thead","tbody","tr","th","td",
]
ALLOWED_ATTRS = {
    "a": ["href", "title", "rel", "target"],
    "code": ["class"],
    "pre": ["class"],
    "th": ["colspan", "rowspan"],
    "td": ["colspan", "rowspan"],
}

@register.filter
def render_markdown(text: str):
    if not text:
        return ""
    html = md.markdown(
        text,
        extensions=["fenced_code", "tables", "sane_lists", "nl2br"],
        output_format="html5",
    )
    cleaned = bleach.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS, strip=True)
    cleaned = bleach.linkify(cleaned)
    return mark_safe(cleaned)
