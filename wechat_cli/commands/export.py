"""export 명령 — 채팅 기록을 Markdown 또는 TXT로 내보내기"""

import click
from datetime import datetime

from ..core.contacts import get_contact_names
from ..core.messages import (
    collect_chat_history,
    parse_time_range,
    resolve_chat_context,
    validate_pagination,
)
from ..output.formatter import output


@click.command("export")
@click.argument("chat_name")
@click.option("--format", "fmt", default="markdown", type=click.Choice(["markdown", "txt"]), help="내보내기 형식")
@click.option("--output", "output_path", default=None, help="출력 파일 경로 (기본값은 표준 출력)")
@click.option("--start-time", default="", help="시작 시각 YYYY-MM-DD [HH:MM[:SS]]")
@click.option("--end-time", default="", help="종료 시각 YYYY-MM-DD [HH:MM[:SS]]")
@click.option("--limit", default=500, help="내보낼 메시지 수")
@click.pass_context
def export(ctx, chat_name, fmt, output_path, start_time, end_time, limit):
    """채팅 기록을 Markdown 또는 일반 텍스트로 내보내기

    \b
    예시
      wechat-cli export "김민수" --format markdown
      wechat-cli export "AI 모임" --format txt --output chat.txt
      wechat-cli export "김민수" --start-time "2026-04-01" --limit 1000
    """
    app = ctx.obj

    try:
        validate_pagination(limit, 0, limit_max=None)
        start_ts, end_ts = parse_time_range(start_time, end_time)
    except ValueError as e:
        click.echo(f"오류: {e}", err=True)
        ctx.exit(2)

    chat_ctx = resolve_chat_context(chat_name, app.msg_db_keys, app.cache, app.decrypted_dir)
    if not chat_ctx:
        click.echo(f"채팅을 찾을 수 없습니다: {chat_name}", err=True)
        ctx.exit(1)
    if not chat_ctx['db_path']:
        click.echo(f"{chat_ctx['display_name']} 채팅의 메시지 기록을 찾을 수 없습니다", err=True)
        ctx.exit(1)

    names = get_contact_names(app.cache, app.decrypted_dir)
    lines, failures = collect_chat_history(
        chat_ctx, names, app.display_name_fn,
        start_ts=start_ts, end_ts=end_ts, limit=limit, offset=0,
    )

    if not lines:
        click.echo(f"{chat_ctx['display_name']} 채팅에 메시지 기록이 없습니다", err=True)
        ctx.exit(0)

    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    chat_type = "그룹 채팅" if chat_ctx['is_group'] else "개인 채팅"
    time_range = f"{start_time or '가장 이른 시각'} ~ {end_time or '가장 최근 시각'}"

    if fmt == 'markdown':
        content = _format_markdown(chat_ctx['display_name'], chat_type, time_range, now, lines)
    else:
        content = _format_txt(chat_ctx['display_name'], chat_type, time_range, now, lines)

    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
            if not content.endswith('\n'):
                f.write('\n')
        click.echo(f"메시지 {len(lines)}개를 내보냈습니다: {output_path}", err=True)
    else:
        output(content, 'text')


def _format_markdown(display_name, chat_type, time_range, export_time, lines):
    header = (
        f"# 채팅 기록: {display_name}\n\n"
        f"**시간 범위:** {time_range}\n\n"
        f"**내보낸 시각:** {export_time}\n\n"
        f"**메시지 수:** {len(lines)}\n\n"
        f"**유형:** {chat_type}\n\n---\n"
    )
    body = "\n".join(f"- {line}" for line in lines)
    return header + body


def _format_txt(display_name, chat_type, time_range, export_time, lines):
    header = (
        f"채팅 기록: {display_name}\n"
        f"유형: {chat_type}\n"
        f"시간 범위: {time_range}\n"
        f"내보낸 시각: {export_time}\n"
        f"메시지 수: {len(lines)}\n"
        f"{'=' * 60}"
    )
    body = "\n".join(lines)
    return header + "\n" + body
