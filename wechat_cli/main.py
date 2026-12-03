"""wechat-cli 진입점"""

import sys

import click

from .core.context import AppContext

_VERSION = "0.2.4"


@click.group()
@click.version_option(version=_VERSION, prog_name="wechat-cli")
@click.option("--config", "config_path", default=None, envvar="WECHAT_CLI_CONFIG",
              help="config.json 경로 (기본값은 자동 탐색)")
@click.pass_context
def cli(ctx, config_path):
    """위챗 메시지, 연락처 등 로컬 데이터를 조회합니다.

    \b
    사용 예시
      wechat-cli init                                # 처음 사용할 때 키 추출
      wechat-cli sessions                            # 최근 대화 목록
      wechat-cli sessions --limit 10                 # 최근 대화 10개
      wechat-cli history "김민수" --limit 20          # 김민수와 주고받은 최근 메시지 20개
      wechat-cli history "AI 모임" --start-time "2026-04-01"  # 시간 범위 지정
      wechat-cli search "Claude" --chat "AI 모임"   # 지정한 그룹 채팅에서 검색어 찾기
      wechat-cli search "안녕하세요" --limit 50           # 전체 메시지에서 검색
      wechat-cli contacts --query "김"              # 연락처 검색
      wechat-cli new-messages                       # 지난 조회 이후 새 메시지 가져오기
    """
    # init과 version 명령은 AppContext 없이 실행
    if ctx.invoked_subcommand in ("init", "version"):
        return

    try:
        ctx.obj = AppContext(config_path)
    except FileNotFoundError as e:
        click.echo(str(e), err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"초기화 실패: {e}", err=True)
        sys.exit(1)


# 하위 명령 등록
from .commands.init import init
from .commands.sessions import sessions
from .commands.history import history
from .commands.search import search
from .commands.contacts import contacts
from .commands.new_messages import new_messages
from .commands.members import members
from .commands.export import export
from .commands.stats import stats
from .commands.unread import unread
from .commands.favorites import favorites

cli.add_command(init)
cli.add_command(sessions)
cli.add_command(history)
cli.add_command(search)
cli.add_command(contacts)
cli.add_command(new_messages)
cli.add_command(members)
cli.add_command(export)
cli.add_command(stats)
cli.add_command(unread)
cli.add_command(favorites)


if __name__ == "__main__":
    cli()
