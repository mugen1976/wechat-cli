"""members 명령 — 그룹 채팅 참여자 목록 조회"""

import click

from ..core.contacts import get_contact_names, resolve_username, get_group_members
from ..output.formatter import output


@click.command("members")
@click.argument("group_name")
@click.option("--format", "fmt", default="json", type=click.Choice(["json", "text"]), help="출력 형식")
@click.pass_context
def members(ctx, group_name, fmt):
    """그룹 채팅 참여자 목록 조회

    \b
    예시
      wechat-cli members "AI 모임"
      wechat-cli members "그룹 이름" --format text
    """
    app = ctx.obj

    username = resolve_username(group_name, app.cache, app.decrypted_dir)
    if not username:
        click.echo(f"찾을 수 없습니다: {group_name}", err=True)
        ctx.exit(1)

    if '@chatroom' not in username:
        click.echo(f"{group_name} 그룹 채팅이 아닙니다", err=True)
        ctx.exit(1)

    names = get_contact_names(app.cache, app.decrypted_dir)
    display_name = names.get(username, username)

    result = get_group_members(username, app.cache, app.decrypted_dir)

    if fmt == 'json':
        output({
            'group': display_name,
            'username': username,
            'member_count': len(result['members']),
            'owner': result['owner'],
            'members': result['members'],
        }, 'json')
    else:
        lines = [f"{m['display_name']}  ({m['username']})"]
        if m['remark']:
            lines[-1] += f"  메모: {m['remark']}"
        header = f"{display_name} 그룹 참여자 (총 {len(result['members'])}명)"
        if result['owner']:
            header += f", 그룹 관리자: {result['owner']}"
        output(header + ":\n\n" + "\n".join(lines), 'text')
