"""contacts 명령 — 연락처 검색 또는 상세 정보 조회"""

import click

from ..core.contacts import get_contact_full, get_contact_names, resolve_username, get_contact_detail
from ..output.formatter import output


@click.command("contacts")
@click.option("--query", default="", help="닉네임, 메모, wxid에서 찾을 검색어")
@click.option("--detail", default=None, help="닉네임, 메모 또는 wxid로 연락처 상세 정보 조회")
@click.option("--limit", default=50, help="반환할 결과 수")
@click.option("--format", "fmt", default="json", type=click.Choice(["json", "text"]), help="출력 형식")
@click.pass_context
def contacts(ctx, query, detail, limit, fmt):
    """연락처 검색 및 목록 조회

    \b
    예시
      wechat-cli contacts --query "김"              # 연락처 검색
      wechat-cli contacts --detail "김민수"          # 연락처 상세 정보 보기
      wechat-cli contacts --detail "wxid_xxx"       # wxid로 조회
    """
    app = ctx.obj

    if detail:
        _show_detail(app, detail, fmt)
        return

    names = get_contact_names(app.cache, app.decrypted_dir)
    full = get_contact_full(app.cache, app.decrypted_dir)

    if query:
        q_lower = query.lower()
        matched = [c for c in full if q_lower in c.get('nick_name', '').lower()
                   or q_lower in c.get('remark', '').lower()
                   or q_lower in c.get('username', '').lower()]
    else:
        matched = full

    matched = matched[:limit]

    if fmt == 'json':
        output(matched, 'json')
    else:
        header = f"찾은 연락처 {len(matched)}개"
        lines = []
        for c in matched:
            display = c['remark'] or c['nick_name'] or c['username']
            line = f"{display}  ({c['username']})"
            if c['remark']:
                line += f"  메모: {c['remark']}"
            lines.append(line)
        output(header + "\n\n" + "\n".join(lines), 'text')


def _show_detail(app, name_or_id, fmt):
    """연락처 상세 정보를 표시합니다."""
    names = get_contact_names(app.cache, app.decrypted_dir)

    # username으로 해석 시도
    username = resolve_username(name_or_id, app.cache, app.decrypted_dir)
    if not username:
        # 원래 입력값으로 다시 시도
        username = name_or_id

    info = get_contact_detail(username, app.cache, app.decrypted_dir)
    if not info:
        click.echo(f"연락처를 찾을 수 없습니다: {name_or_id}", err=True)
        return

    if fmt == 'json':
        output(info, 'json')
    else:
        lines = [f"연락처 상세 정보: {info['nick_name']}"]
        if info['remark']:
            lines.append(f"메모: {info['remark']}")
        if info['alias']:
            lines.append(f"위챗 ID: {info['alias']}")
        lines.append(f"wxid: {info['username']}")
        if info['description']:
            lines.append(f"상태 메시지: {info['description']}")
        if info['is_group']:
            lines.append("유형: 그룹 채팅")
        elif info['is_subscription']:
            lines.append("유형: 공식 계정")
        elif info['verify_flag'] and info['verify_flag'] >= 8:
            lines.append("유형: 기업 인증 계정")
        if info['avatar']:
            lines.append(f"프로필 사진: {info['avatar']}")
        output("\n".join(lines), 'text')
