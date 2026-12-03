"""get-chat-history 명령"""

import click

from ..core.contacts import get_contact_names
from ..core.messages import (
    MSG_TYPE_FILTERS,
    MSG_TYPE_NAMES,
    collect_chat_history,
    parse_time_range,
    resolve_chat_context,
    validate_pagination,
)
from ..output.formatter import output


@click.command("history")
@click.argument("chat_name")
@click.option("--limit", default=50, help="반환할 메시지 수")
@click.option("--offset", default=0, help="페이지 오프셋")
@click.option("--start-time", default="", help="시작 시각 YYYY-MM-DD [HH:MM[:SS]]")
@click.option("--end-time", default="", help="종료 시각 YYYY-MM-DD [HH:MM[:SS]]")
@click.option("--format", "fmt", default="json", type=click.Choice(["json", "text"]), help="출력 형식")
@click.option("--type", "msg_type", default=None, type=click.Choice(MSG_TYPE_NAMES), help="메시지 유형으로 필터링")
@click.option("--media", is_flag=True, help="미디어 파일 경로 확인 (이미지/파일/동영상/음성)")
@click.pass_context
def history(ctx, chat_name, limit, offset, start_time, end_time, fmt, msg_type, media):
    """지정한 채팅의 메시지 기록 가져오기

    \b
    예시
      wechat-cli history "김민수"                          # 최근 메시지 50개
      wechat-cli history "김민수" --limit 100 --offset 50  # 페이지 단위로 조회
      wechat-cli history "AI 모임" --start-time "2026-04-01" --end-time "2026-04-02"
      wechat-cli history "김민수" --format text             # 일반 텍스트로 출력
    """
    app = ctx.obj

    try:
        validate_pagination(limit, offset, limit_max=None)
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
    type_filter = MSG_TYPE_FILTERS[msg_type] if msg_type else None
    lines, failures = collect_chat_history(
        chat_ctx, names, app.display_name_fn,
        start_ts=start_ts, end_ts=end_ts, limit=limit, offset=offset,
        msg_type_filter=type_filter, resolve_media=media, db_dir=app.db_dir,
    )

    if fmt == 'json':
        output({
            'chat': chat_ctx['display_name'],
            'username': chat_ctx['username'],
            'is_group': chat_ctx['is_group'],
            'count': len(lines),
            'offset': offset,
            'limit': limit,
            'start_time': start_time or None,
            'end_time': end_time or None,
            'type': msg_type or None,
            'messages': lines,
            'failures': failures if failures else None,
        }, 'json')
    else:
        header = f"{chat_ctx['display_name']} 채팅 기록 (메시지 {len(lines)}개, offset={offset}, limit={limit})"
        if chat_ctx['is_group']:
            header += " [그룹 채팅]"
        if start_time or end_time:
            header += f"\n시간 범위: {start_time or '가장 이른 시각'} ~ {end_time or '가장 최근 시각'}"
        if failures:
            header += "\n조회 실패: " + "; ".join(failures)
        if lines:
            output(header + ":\n\n" + "\n".join(lines), 'text')
        else:
            output(f"{chat_ctx['display_name']} 채팅에 메시지 기록이 없습니다", 'text')
