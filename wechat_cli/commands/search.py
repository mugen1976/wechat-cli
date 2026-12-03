"""search-messages 명령"""

import click

from ..core.contacts import get_contact_names
from ..core.messages import (
    MSG_TYPE_FILTERS,
    MSG_TYPE_NAMES,
    collect_chat_search,
    parse_time_range,
    resolve_chat_context,
    resolve_chat_contexts,
    search_all_messages,
    validate_pagination,
    _candidate_page_size,
    _page_ranked_entries,
)
from ..output.formatter import output


@click.command("search")
@click.argument("keyword")
@click.option("--chat", multiple=True, help="검색할 채팅 제한 (여러 번 지정 가능)")
@click.option("--start-time", default="", help="시작 시각")
@click.option("--end-time", default="", help="종료 시각")
@click.option("--limit", default=20, help="반환할 결과 수 (최대 500개)")
@click.option("--offset", default=0, help="페이지 오프셋")
@click.option("--format", "fmt", default="json", type=click.Choice(["json", "text"]), help="출력 형식")
@click.option("--type", "msg_type", default=None, type=click.Choice(MSG_TYPE_NAMES), help="메시지 유형으로 필터링")
@click.pass_context
def search(ctx, keyword, chat, start_time, end_time, limit, offset, fmt, msg_type):
    """메시지 내용 검색

    \b
    예시
      wechat-cli search "Claude"                         # 전체 메시지에서 검색
      wechat-cli search "Claude" --chat "AI 모임"        # 지정한 그룹 채팅에서 검색
      wechat-cli search "회의" --chat "그룹 A" --chat "그룹 B"  # 여러 그룹 채팅에서 동시 검색
      wechat-cli search "안녕하세요" --start-time "2026-04-01" --limit 50
    """
    app = ctx.obj

    try:
        validate_pagination(limit, offset)
        start_ts, end_ts = parse_time_range(start_time, end_time)
    except ValueError as e:
        click.echo(f"오류: {e}", err=True)
        ctx.exit(2)

    names = get_contact_names(app.cache, app.decrypted_dir)
    candidate_limit = _candidate_page_size(limit, offset)
    chat_names = list(chat)
    type_filter = MSG_TYPE_FILTERS[msg_type] if msg_type else None

    if len(chat_names) == 1:
        # 한 대화에서 검색
        chat_ctx = resolve_chat_context(chat_names[0], app.msg_db_keys, app.cache, app.decrypted_dir)
        if not chat_ctx:
            click.echo(f"채팅을 찾을 수 없습니다: {chat_names[0]}", err=True)
            ctx.exit(1)
        if not chat_ctx['db_path']:
            click.echo(f"{chat_ctx['display_name']} 채팅의 메시지 기록을 찾을 수 없습니다", err=True)
            ctx.exit(1)
        entries, failures = collect_chat_search(
            chat_ctx, names, keyword, app.display_name_fn,
            start_ts=start_ts, end_ts=end_ts, candidate_limit=candidate_limit,
            msg_type_filter=type_filter,
        )
        scope = chat_ctx['display_name']

    elif len(chat_names) > 1:
        # 여러 대화에서 검색
        resolved, unresolved, missing = resolve_chat_contexts(chat_names, app.msg_db_keys, app.cache, app.decrypted_dir)
        if not resolved:
            click.echo("오류: 조회할 수 있는 채팅이 없습니다", err=True)
            ctx.exit(1)
        entries = []
        failures = []
        for rc in resolved:
            e, f = collect_chat_search(
                rc, names, keyword, app.display_name_fn,
                start_ts=start_ts, end_ts=end_ts, candidate_limit=candidate_limit,
                msg_type_filter=type_filter,
            )
            entries.extend(e)
            failures.extend(f)
        if unresolved:
            failures.append("찾을 수 없음: " + ", ".join(unresolved))
        scope = f"{len(resolved)}개 채팅"

    else:
        # 전체 메시지에서 검색
        entries, failures = search_all_messages(
            app.msg_db_keys, app.cache, names, keyword, app.display_name_fn,
            start_ts=start_ts, end_ts=end_ts, candidate_limit=candidate_limit,
            msg_type_filter=type_filter,
        )
        scope = "전체 메시지"

    paged = _page_ranked_entries(entries, limit, offset)

    if fmt == 'json':
        output({
            'scope': scope,
            'keyword': keyword,
            'count': len(paged),
            'offset': offset,
            'limit': limit,
            'start_time': start_time or None,
            'end_time': end_time or None,
            'type': msg_type or None,
            'results': [item[1] for item in paged],
            'failures': failures if failures else None,
        }, 'json')
    else:
        if not paged:
            output(f"{scope}에서 \"{keyword}\" 검색 결과가 없습니다", 'text')
            return
        header = f"{scope}에서 \"{keyword}\" 검색 결과 {len(paged)}개 (offset={offset}, limit={limit})"
        if start_time or end_time:
            header += f"\n시간 범위: {start_time or '가장 이른 시각'} ~ {end_time or '가장 최근 시각'}"
        if failures:
            header += "\n조회 실패: " + "; ".join(failures)
        output(header + ":\n\n" + "\n\n".join(item[1] for item in paged), 'text')
