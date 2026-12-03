"""macOS 키 추출 — C 실행 파일로 위챗 프로세스 메모리 스캔"""

import os
import platform
import plistlib
import subprocess
import sys
import tempfile

from .common import collect_db_files, cross_verify_keys, save_results, scan_memory_for_keys


def _find_binary():
    """아키텍처에 맞는 C 실행 파일을 찾습니다."""
    machine = platform.machine()
    if machine == "arm64":
        name = "find_all_keys_macos.arm64"
    elif machine == "x86_64":
        name = "find_all_keys_macos.x86_64"
    else:
        raise RuntimeError(f"지원하지 않는 macOS 아키텍처: {machine}")

    # PyInstaller 실행 시 압축이 풀린 임시 디렉터리에서 검색
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    bin_path = os.path.join(base, "wechat_cli", "bin", name)
    if os.path.isfile(bin_path):
        return bin_path

    # fallback: bin/ 아래에서 직접 검색
    bin_path = os.path.join(base, "bin", name)
    if os.path.isfile(bin_path):
        return bin_path

    raise RuntimeError(
        f"키 추출용 실행 파일을 찾을 수 없습니다: {bin_path}\n"
        "설치 패키지에 누락된 파일이 있는지 확인하세요"
    )


def _get_original_entitlements(app_path):
    """앱의 현재 코드 서명 권한을 읽어 dict 또는 None을 반환합니다."""
    try:
        result = subprocess.run(
            ["codesign", "-d", "--entitlements", ":-", app_path],
            capture_output=True,
            timeout=15,
        )
        if result.returncode == 0 and result.stdout:
            return plistlib.loads(result.stdout)
    except Exception:
        pass
    return None


def _build_entitlements_xml(app_path):
    """기존 권한에 get-task-allow를 추가하여 코드 서명 권한을 구성합니다."""
    entitlements = _get_original_entitlements(app_path)
    if entitlements is None:
        entitlements = {}

    entitlements["com.apple.security.get-task-allow"] = True

    return plistlib.dumps(entitlements, fmt=plistlib.FMT_XML)


def _resign_wechat():
    """기존 코드 서명 권한에 get-task-allow를 추가해 위챗에 다시 서명합니다."""
    wechat_paths = [
        "/Applications/WeChat.app",
        os.path.expanduser("~/Applications/WeChat.app"),
    ]
    wechat_app = None
    for p in wechat_paths:
        if os.path.isdir(p):
            wechat_app = p
            break

    if wechat_app is None:
        return False, "WeChat.app을 찾을 수 없습니다 (/Applications와 ~/Applications에서 검색함)"

    print(f"\n[*] task_for_pid 권한이 부족하여 위챗에 다시 서명하는 중...")
    print(f"    대상: {wechat_app}")

    # 코드 서명 권한을 읽고 병합
    try:
        ent_data = _build_entitlements_xml(wechat_app)
    except Exception as e:
        return False, f"위챗의 기존 권한을 읽지 못했습니다: {e}"

    ent_fd, ent_path = tempfile.mkstemp(suffix=".plist")
    try:
        with os.fdopen(ent_fd, "wb") as f:
            f.write(ent_data)

        result = subprocess.run(
            ["codesign", "--force", "--sign", "-", "--entitlements", ent_path, wechat_app],
            capture_output=True,
            text=True,
            timeout=60,
        )
    finally:
        os.unlink(ent_path)

    if result.returncode != 0:
        return False, f"codesign 실패: {result.stderr.strip()}"

    print("[+] 서명을 완료했습니다. 위챗의 기존 권한을 유지하고 디버그 접근 권한을 추가했습니다.")
    print("[+] 위챗을 다시 시작한 뒤 init을 실행하세요.")
    print("[!] 위챗이 자동으로 업데이트되면 다시 서명해야 할 수 있습니다.")
    return True, None


def extract_keys(db_dir, output_path, pid=None):
    """C 실행 파일로 macOS 위챗 데이터베이스 키를 추출합니다.

    C 실행 파일을 위챗 데이터 디렉터리의 상위 디렉터리에서 실행해야 합니다.
    실행 파일은 db_storage 하위 디렉터리를 자동으로 감지합니다.
    all_keys.json을 현재 작업 디렉터리에 저장합니다.

    Args:
        db_dir: 위챗 db_storage 디렉터리
        output_path: all_keys.json 출력 경로
        pid: 사용하지 않음 (C 실행 파일에서 프로세스 자동 감지)

    Returns:
        dict: salt_hex -> enc_key_hex 매핑
    """
    import json

    binary = _find_binary()

    # C 실행 파일의 작업 디렉터리는 db_storage의 상위 디렉터리여야 함
    work_dir = os.path.dirname(db_dir)
    if not os.path.isdir(work_dir):
        raise RuntimeError(f"위챗 데이터 디렉터리가 없습니다: {work_dir}")

    print(f"[+] C 실행 파일로 키 추출: {binary}")
    print(f"[+] 작업 디렉터리: {work_dir}")

    try:
        result = subprocess.run(
            [binary],
            cwd=work_dir,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("키 추출 제한 시간 초과 (120초)")
    except PermissionError:
        raise RuntimeError(
            f"실행할 수 없습니다: {binary}\n"
            "파일에 실행 권한을 부여하세요: chmod +x " + binary
        )

    # C 실행 파일의 결과 표시
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)

    # task_for_pid 실패 시 코드 재서명 시도
    combined_output = (result.stdout or "") + (result.stderr or "")
    if "task_for_pid" in combined_output:
        print("\n[!] macOS 보안 정책이 프로세스 메모리 접근을 차단해 task_for_pid에 실패했습니다.")
        print("[!] 디버그 접근을 허용하려면 위챗에 다시 서명해야 합니다.")

        ok, err = _resign_wechat()
        if ok:
            raise RuntimeError(
                "위챗의 기존 권한을 유지한 채 다시 서명했습니다. 다음 단계에 따라 다시 시도하세요.\n"
                "  1. 위챗 완전히 종료\n"
                "  2. 위챗을 다시 열고 로그인\n"
                "  3. 다시 실행: sudo wechat-cli init"
            )
        else:
            # 수동으로 서명할 때도 기존 권한 유지
            raise RuntimeError(
                f"자동 서명 실패: {err}\n"
                "다음 명령을 직접 실행한 뒤 다시 시도하세요.\n"
                "  # 1. 위챗의 기존 권한 추출\n"
                "  codesign -d --entitlements wechat_ent.plist /Applications/WeChat.app\n"
                "  # 2. PlistBuddy로 get-task-allow 추가\n"
                '  /usr/libexec/PlistBuddy -c "Add :com.apple.security.get-task-allow bool true" wechat_ent.plist\n'
                "  # 3. 다시 서명\n"
                "  codesign --force --sign - --entitlements wechat_ent.plist /Applications/WeChat.app\n"
                "  # 4. 정리\n"
                "  rm wechat_ent.plist\n"
                "위챗을 다시 시작한 뒤 실행: sudo wechat-cli init"
            )

    # C 실행 파일은 all_keys.json을 work_dir에 저장
    c_output = os.path.join(work_dir, "all_keys.json")
    if not os.path.exists(c_output):
        raise RuntimeError(
            "C 실행 파일에서 키 파일을 생성하지 못했습니다.\n"
            f"stdout: {result.stdout}\nstderr: {result.stderr}"
        )

    # 결과를 읽어 output_path에 저장
    with open(c_output, encoding="utf-8") as f:
        keys_data = json.load(f)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(keys_data, f, indent=2, ensure_ascii=False)

    # C 실행 파일의 임시 출력 정리
    if os.path.abspath(c_output) != os.path.abspath(output_path):
        os.remove(c_output)

    # 솔트에서 키로의 매핑 구성
    key_map = {}
    for rel, info in keys_data.items():
        if isinstance(info, dict) and "enc_key" in info and "salt" in info:
            key_map[info["salt"]] = info["enc_key"]

    print(f"\n[+] 키 {len(key_map)}개를 저장했습니다: {output_path}")
    return key_map
