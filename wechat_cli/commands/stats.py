"""stats 명령 — 채팅 통계 분석"""

import click

from ..core.contacts import get_contact_names
from ..core.messages import (
    collect_chat_stats,
    parse_time_range,
    resolve_chat_context,
)
from ..output.formatter import output


@click.command("stats")
@click.argument("chat_name")
@click.option("--start-time", default="", help="시작 시각 YYYY-MM-DD [HH:MM[:SS]]")
@click.option("--end-time", default="", help="종료 시각 YYYY-MM-DD [HH:MM[:SS]]")
@click.option("--format", "fmt", default="json", type=click.Choice(["json", "text"]), help="출력 형식")
@click.pass_context
def stats(ctx, chat_name, start_time, end_time, fmt):
    """채팅 통계 분석

    \b
    예시
      wechat-cli stats "AI 모임"
      wechat-cli stats "김민수" --start-time "2026-04-01" --end-time "2026-04-03"
      wechat-cli stats "그룹 이름" --format text
    """
    app = ctx.obj

    try:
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
    result = collect_chat_stats(
        chat_ctx, names, app.display_name_fn,
        start_ts=start_ts, end_ts=end_ts,
    )

    if fmt == 'json':
        output({
            'chat': chat_ctx['display_name'],
            'username': chat_ctx['username'],
            'is_group': chat_ctx['is_group'],
            **result,
        }, 'json')
    else:
        lines = [f"{chat_ctx['display_name']} 채팅 통계"]
        if chat_ctx['is_group']:
            lines[0] += " [그룹 채팅]"
        lines.append(f"전체 메시지 수: {result['total']}")
        if start_time or end_time:
            lines.append(f"시간 범위: {start_time or '가장 이른 시각'} ~ {end_time or '가장 최근 시각'}")

        # 유형 분포
        lines.append("\n메시지 유형 분포:")
        for t, cnt in result['type_breakdown'].items():
            pct = cnt / result['total'] * 100 if result['total'] > 0 else 0
            lines.append(f"  {t}: {cnt} ({pct:.1f}%)")

        # 보낸 사람 순위
        if result['top_senders']:
            lines.append("\n메시지가 가장 많은 참여자 10명:")
            for s in result['top_senders']:
                lines.append(f"  {s['name']}: {s['count']}")

        # 24시간 기준 시간대별 분포
        lines.append("\n24시간 기준 시간대별 활동:")
        max_count = max(result['hourly'].values()) if result['hourly'] else 0
        bar_max = 30
        for h in range(24):
            count = result['hourly'].get(h, 0)
            bar_len = int(count / max_count * bar_max) if max_count > 0 else 0
            bar = '█' * bar_len
            lines.append(f"  {h:02d}시 |{bar} {count}")

        output("\n".join(lines), 'text')
