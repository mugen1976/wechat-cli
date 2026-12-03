"""키 추출 모듈 — 플랫폼에 맞는 스캐너 호출"""

import platform


def extract_keys(db_dir, output_path, pid=None):
    """위챗 데이터베이스 키를 추출해 output_path에 저장합니다.

    Args:
        db_dir: 위챗 데이터베이스 디렉터리(db_storage)
        output_path: all_keys.json 출력 경로
        pid: 선택 사항. 위챗 프로세스 PID (기본값은 자동 감지)

    Returns:
        dict: salt_hex -> enc_key_hex 매핑

    Raises:
        RuntimeError: 추출 실패
    """
    system = platform.system().lower()
    if system == "darwin":
        from .scanner_macos import extract_keys as _extract
        return _extract(db_dir, output_path, pid=pid)
    elif system == "windows":
        from .scanner_windows import extract_keys as _extract
        return _extract(db_dir, output_path, pid=pid)
    elif system == "linux":
        from .scanner_linux import extract_keys as _extract
        return _extract(db_dir, output_path, pid=pid)
    else:
        raise RuntimeError(f"지원하지 않는 플랫폼: {platform.system()}")
