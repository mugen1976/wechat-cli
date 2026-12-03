"""init 명령 — 대화형 초기화로 키 추출 및 설정 생성"""

import json
import os
import sys

import click

from ..core.config import STATE_DIR, CONFIG_FILE, KEYS_FILE, auto_detect_db_dir


@click.command()
@click.option("--db-dir", default=None, help="위챗 데이터 디렉터리 경로 (기본값은 자동 감지)")
@click.option("--force", is_flag=True, help="키 강제 재추출")
def init(db_dir, force):
    """키를 추출하고 설정을 생성하여 wechat-cli 초기화"""
    click.echo("WeChat CLI 초기화")
    click.echo("=" * 40)

    # 1. 초기화 여부 확인
    if os.path.exists(CONFIG_FILE) and os.path.exists(KEYS_FILE) and not force:
        click.echo(f"이미 초기화됨 (설정: {CONFIG_FILE})")
        click.echo("키를 다시 추출하려면 --force를 사용하세요")
        return

    # 2. 상태 디렉터리 생성
    os.makedirs(STATE_DIR, exist_ok=True)

    # 3. db_dir 결정
    if db_dir is None:
        db_dir = auto_detect_db_dir()
        if db_dir is None:
            click.echo("[!] 위챗 데이터 디렉터리를 자동으로 감지할 수 없습니다", err=True)
            click.echo("--db-dir 옵션으로 경로를 지정하세요. 예시:", err=True)
            click.echo("  wechat-cli init --db-dir ~/path/to/db_storage", err=True)
            sys.exit(1)
        click.echo(f"[+] 감지된 위챗 데이터 디렉터리: {db_dir}")
    else:
        db_dir = os.path.abspath(db_dir)
        if not os.path.isdir(db_dir):
            click.echo(f"[!] 디렉터리가 없습니다: {db_dir}", err=True)
            sys.exit(1)
        click.echo(f"[+] 지정한 데이터 디렉터리 사용: {db_dir}")

    # 4. 키 추출
    click.echo("\n키를 추출하는 중...")
    try:
        from ..keys import extract_keys
        key_map = extract_keys(db_dir, KEYS_FILE)
    except RuntimeError as e:
        click.echo(f"\n[!] 키 추출 실패: {e}", err=True)
        if "sudo" not in str(e).lower():
            click.echo("macOS/Linux에서는 sudo 권한이 필요할 수 있습니다", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"\n[!] 키 추출 오류: {e}", err=True)
        sys.exit(1)

    # 5. 설정 저장
    cfg = {
        "db_dir": db_dir,
    }
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

    click.echo(f"\n[+] 초기화 완료")
    click.echo(f"    설정: {CONFIG_FILE}")
    click.echo(f"    키: {KEYS_FILE}")
    click.echo(f"    데이터베이스 키 {len(key_map)}개를 추출했습니다")
    click.echo("\n이제 다음과 같이 사용할 수 있습니다.")
    click.echo("  wechat-cli sessions")
    click.echo("  wechat-cli history \"연락처\"")
