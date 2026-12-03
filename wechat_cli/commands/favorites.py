"""favorites 명령 — 위챗 즐겨찾기 보기"""

import os
import sqlite3
import xml.etree.ElementTree as ET
from contextlib import closing
from datetime import datetime

import click

from ..core.contacts import get_contact_names
from ..output.formatter import output

_FAV_TYPE_MAP = {
    1: '텍스트', 2: '이미지', 5: '글', 19: '연락처 카드', 20: '위챗 채널',
}

_FAV_TYPE_FILTERS = {
    'text': 1, 'image': 2, 'article': 5, 'card': 19, 'video': 20,
}


def _parse_fav_content(content, fav_type):
    """XML content에서 요약 정보를 추출합니다."""
    if not content:
        return ''
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        return ''
    item = root if root.tag == 'favitem' else root.find('.//favitem')
    if item is None:
        return ''

    if fav_type == 1:
        return (item.findtext('desc') or '').strip()
    if fav_type == 2:
        return '[즐겨찾기에 저장한 이미지]'
    if fav_type == 5:
        title = (item.findtext('.//pagetitle') or '').strip()
        desc = (item.findtext('.//pagedesc') or '').strip()
        return f"{title} - {desc}" if desc else title
    if fav_type == 19:
        return (item.findtext('desc') or '').strip()
    if fav_type == 20:
        nickname = (item.findtext('.//nickname') or '').strip()
        desc = (item.findtext('.//desc') or '').strip()
        parts = [p for p in [nickname, desc] if p]
        return ' '.join(parts) if parts else '[위챗 채널]'
    desc = (item.findtext('desc') or '').strip()
    return desc if desc else '[즐겨찾기]'


@click.command("favorites")
@click.option("--limit", default=20, help="반환할 결과 수")
@click.option("--type", "fav_type", default=None,
              type=click.Choice(list(_FAV_TYPE_FILTERS.keys())),
              help="유형으로 필터링: text/image/article/card/video")
@click.option("--query", default=None, help="검색어로 찾기")
@click.option("--format", "fmt", default="json", type=click.Choice(["json", "text"]), help="출력 형식")
@click.pass_context
def favorites(ctx, limit, fav_type, query, fmt):
    """위챗 즐겨찾기 보기

    \b
    예시
      wechat-cli favorites                        # 최근 즐겨찾기
      wechat-cli favorites --type article         # 글만 보기
      wechat-cli favorites --query "컴퓨터 네트워크"    # 즐겨찾기 검색
      wechat-cli favorites --limit 5 --format text
    """
    app = ctx.obj

    # favorite.db 찾기
    fav_path = None
    pre_decrypted = os.path.join(app.decrypted_dir, "favorite", "favorite.db")
    if os.path.exists(pre_decrypted):
        fav_path = pre_decrypted
    else:
        fav_path = app.cache.get(os.path.join("favorite", "favorite.db"))
    if not fav_path:
        click.echo("오류: favorite.db에 접근할 수 없습니다", err=True)
        ctx.exit(3)

    names = get_contact_names(app.cache, app.decrypted_dir)

    with closing(sqlite3.connect(fav_path)) as conn:
        where_parts = []
        params = []

        if fav_type:
            where_parts.append('type = ?')
            params.append(_FAV_TYPE_FILTERS[fav_type])

        if query:
            where_parts.append('content LIKE ?')
            params.append(f'%{query}%')

        where_sql = f"WHERE {' AND '.join(where_parts)}" if where_parts else ''

        rows = conn.execute(f"""
            SELECT local_id, type, update_time, content, fromusr, realchatname
            FROM fav_db_item
            {where_sql}
            ORDER BY update_time DESC
            LIMIT ?
        """, (*params, limit)).fetchall()

    results = []
    for local_id, typ, ts, content, fromusr, realchat in rows:
        from_display = names.get(fromusr, fromusr) if fromusr else ''
        chat_display = names.get(realchat, realchat) if realchat else ''

        summary = _parse_fav_content(content, typ)

        results.append({
            'id': local_id,
            'type': _FAV_TYPE_MAP.get(typ, f'type={typ}'),
            'time': datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M'),
            'summary': summary,
            'from': from_display,
            'source_chat': chat_display,
        })

    if fmt == 'json':
        output({
            'count': len(results),
            'favorites': results,
        }, 'json')
    else:
        if not results:
            output("즐겨찾기 항목이 없습니다", 'text')
            return
        lines = []
        for r in results:
            entry = f"[{r['time']}] [{r['type']}] {r['summary']}"
            if r['from']:
                entry += f"\n  보낸 사람: {r['from']}"
            if r['source_chat']:
                entry += f"  채팅: {r['source_chat']}"
            lines.append(entry)
        output(f"즐겨찾기 {len(results)}개\n\n" + "\n\n".join(lines), 'text')
