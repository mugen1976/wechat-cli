<div align="center">

# WeChat CLI

**명령줄에서 로컬 위챗 데이터를 조회하고 AI 도구와 연동할 수 있습니다.**

[![npm version](https://img.shields.io/npm/v/@canghe_ai/wechat-cli.svg)](https://www.npmjs.com/package/@canghe_ai/wechat-cli)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Windows%20%7C%20Linux-lightgrey.svg)](https://github.com/freestylefly/wechat-cli)

채팅 기록 · 연락처 · 최근 대화 · 즐겨찾기 · 통계 · 내보내기

[English](README.md)

</div>

---

## ✨ 주요 기능

- **🚀 간편한 설치** — Python 없이 `npm install -g` 명령으로 설치
- **📦 명령 11개** — sessions, history, search, contacts, members, stats, export, favorites, unread, new-messages, init
- **🤖 AI 도구 연동** — 에이전트가 읽기 쉬운 JSON을 기본 출력으로 제공
- **🔒 로컬 처리** — SQLCipher 데이터베이스를 기기에서 바로 복호화
- **📊 채팅 통계** — 참여자별 메시지 수, 메시지 유형 분포, 시간대별 활동
- **📝 내보내기** — 시간 범위를 지정해 Markdown 또는 일반 텍스트로 내보내기

---

## 📥 직접 설치

### npm (권장)

```bash
npm install -g @canghe_ai/wechat-cli
```

> 현재 **macOS arm64** 바이너리를 제공합니다. 다른 플랫폼에서는 아래의 pip 설치 방법을 사용하세요. 다른 플랫폼의 바이너리를 추가하는 PR도 환영합니다.

최신 버전으로 업데이트하려면 다음 명령을 실행합니다.

```bash
npm update -g @canghe_ai/wechat-cli
```

### pip

Python 3.10 이상이 필요합니다.

```bash
pip install wechat-cli
```

### 소스에서 설치

```bash
git clone https://github.com/freestylefly/wechat-cli.git
cd wechat-cli
pip install -e .
```

---

## 📥 AI 에이전트로 설치

Node.js가 설치되어 있는지 먼저 확인하세요. Claude Code나 OpenClaw에 아래 프롬프트를 입력하면 설치를 요청할 수 있습니다.

```text
npm install -g @canghe_ai/wechat-cli 명령으로 WeChat CLI를 설치하고 설정해 줘.
```

설치 후 `wechat-cli --help`로 실행 가능한 명령을 확인할 수 있습니다.

---

## 🚀 빠른 시작

### 1. 초기화

위챗을 실행한 상태에서 다음 명령을 실행합니다.

```bash
# macOS/Linux에서는 sudo 권한이 필요할 수 있습니다.
sudo wechat-cli init

# Windows에서는 필요한 권한이 있는 터미널에서 실행합니다.
wechat-cli init
```

CLI가 위챗 데이터 디렉터리를 자동으로 찾고 암호화 키를 추출한 뒤 설정과 키를 `~/.wechat-cli/`에 저장합니다.

macOS에서 `sudo`를 사용하면 터미널에 암호 입력 프롬프트가 나타날 수 있습니다.

여러 위챗 계정의 데이터가 있으면 현재 사용하는 계정에 해당하는 번호를 선택합니다. 비대화형 환경에서는 첫 번째 디렉터리를 사용합니다.

```text
[!] 위챗 데이터 디렉터리가 여러 개 있습니다:
    1. .../xwechat_files/wxid_example1/db_storage
    2. .../xwechat_files/wxid_example2/db_storage
    0. 건너뛰기
선택하세요 [0-2]: 1
```

어느 디렉터리가 현재 계정에 해당하는지 모르겠다면 Finder에서 `xwechat_files`를 열고 **수정일** 기준으로 정렬하여 최근에 사용한 계정 폴더를 찾습니다.

#### macOS에서 터미널에 전체 디스크 접근 권한 부여

`init`을 실행하기 전에 터미널 앱에 **전체 디스크 접근 권한**을 부여합니다.

1. **시스템 설정 → 개인정보 보호 및 보안 → 전체 디스크 접근 권한**을 엽니다.
2. 터미널, iTerm2 또는 IDE 내장 터미널 등 사용하는 앱을 추가합니다.
3. 권한을 켠 뒤 터미널 앱을 다시 시작합니다.

이 권한이 없으면 위챗 데이터 디렉터리에 접근할 수 없어 키 추출이 실패합니다.

#### macOS에서 `task_for_pid failed` 오류가 발생하는 경우

일부 macOS 환경에서는 프로세스 메모리 접근 제한으로 인해 `sudo`를 사용해도 `init`이 `task_for_pid failed` 오류를 반환할 수 있습니다. WeChat CLI는 기존 코드 서명 권한을 유지한 채 필요한 디버그 권한을 추가해 다시 서명합니다.

1. WeChat CLI가 위챗 재서명을 시도합니다.
2. 위챗을 완전히 종료합니다.
3. 위챗을 다시 열고 로그인합니다.
4. `sudo wechat-cli init`을 다시 실행합니다.

자동 서명이 실패하면 위챗을 종료한 뒤 수동으로 서명할 수 있습니다.

```bash
sudo codesign --force --sign - --entitlements /dev/stdin /Applications/WeChat.app <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>com.apple.security.get-task-allow</key>
    <true/>
</dict>
</plist>
EOF
```

> 재서명은 위챗의 일부 기능이나 자동 업데이트에 영향을 줄 수 있습니다. 문제가 발생하거나 최신 버전으로 업데이트하려면 공식 사이트에서 위챗을 다시 설치하세요. 기존 설정과 키를 계속 사용할 수 있습니다. [위챗 공식 사이트](https://mac.weixin.qq.com/)

### 2. 데이터 조회

```bash
wechat-cli sessions                              # 최근 대화
wechat-cli history "김민수" --limit 20            # 채팅 기록
wechat-cli search "마감일" --chat "프로젝트 팀"   # 메시지 검색
```

---

## 🤖 AI 도구 연동

모든 조회 명령은 기본적으로 구조화된 JSON을 출력합니다.

### Claude Code

프로젝트의 `CLAUDE.md`에 다음 내용을 추가합니다.

```markdown
## WeChat CLI

`wechat-cli`로 내 로컬 위챗 데이터를 조회할 수 있습니다.

- `wechat-cli sessions --limit 10` — 최근 대화 목록
- `wechat-cli history "이름" --limit 20 --format text` — 채팅 기록 조회
- `wechat-cli search "검색어" --chat "채팅 이름"` — 메시지 검색
- `wechat-cli contacts --query "이름"` — 연락처 검색
- `wechat-cli unread` — 읽지 않은 대화 표시
- `wechat-cli new-messages` — 지난 조회 이후의 새 메시지 가져오기
- `wechat-cli members "그룹 이름"` — 그룹 채팅 참여자 목록
- `wechat-cli stats "채팅 이름" --format text` — 채팅 통계
```

Claude에 다음과 같이 요청할 수 있습니다.

- “위챗에 읽지 않은 메시지가 있는지 확인해 줘.”
- “프로젝트 팀 채팅에서 마감일 관련 메시지를 찾아 줘.”
- “이번 주 AI 모임 채팅에서 메시지를 가장 많이 보낸 사람이 누구야?”

### OpenClaw 및 MCP 연동

셸 명령을 실행할 수 있는 AI 도구에서 WeChat CLI를 사용할 수 있습니다.

```bash
# 최근 대화 목록
wechat-cli sessions --limit 5

# 지정한 채팅의 기록 조회
wechat-cli history "김민수" --limit 30 --format text

# 유형 필터로 검색
wechat-cli search "보고서" --type file --limit 10

# 정기 작업에서 새 메시지 확인
wechat-cli new-messages --format text
```

---

## 📖 명령 목록

### `sessions` — 최근 대화

```bash
wechat-cli sessions                 # 최근 대화 20개
wechat-cli sessions --limit 10      # 최근 대화 10개
wechat-cli sessions --format text   # 일반 텍스트 출력
```

### `history` — 채팅 기록

```bash
wechat-cli history "김민수"        # 최근 메시지 50개
wechat-cli history "김민수" --limit 100 --offset 50
wechat-cli history "AI 모임" --start-time "2026-04-01" --end-time "2026-04-03"
wechat-cli history "김민수" --type link   # 링크가 있는 메시지만 조회
wechat-cli history "김민수" --format text
```

옵션은 `--limit`, `--offset`, `--start-time`, `--end-time`, `--type`, `--format`입니다.

### `search` — 메시지 검색

```bash
wechat-cli search "Claude"                          # 전체 검색
wechat-cli search "Claude" --chat "AI 모임"          # 지정한 채팅에서 검색
wechat-cli search "회의" --chat "그룹 A" --chat "그룹 B"
wechat-cli search "보고서" --type file               # 파일만 검색
```

옵션은 `--chat`, `--start-time`, `--end-time`, `--limit`, `--offset`, `--type`, `--format`입니다. `--chat`은 여러 번 지정할 수 있습니다.

### `contacts` — 연락처 검색과 상세 정보

```bash
wechat-cli contacts --query "김"
wechat-cli contacts --detail "김민수"
wechat-cli contacts --detail "wxid_xxx"   # wxid로 조회
```

상세 정보에는 닉네임, 메모, 위챗 ID, 상태 메시지, 프로필 사진 URL, 계정 유형이 포함됩니다.

### `members` — 그룹 채팅 참여자

```bash
wechat-cli members "AI 모임"
wechat-cli members "AI 모임" --format text
```

### `stats` — 채팅 통계

```bash
wechat-cli stats "AI 모임"
wechat-cli stats "김민수" --start-time "2026-04-01" --end-time "2026-04-03"
wechat-cli stats "AI 모임" --format text
```

전체 메시지 수, 메시지 유형 분포, 메시지를 가장 많이 보낸 참여자 10명, 24시간 기준 시간대별 활동을 집계합니다.

### `export` — 채팅 기록 내보내기

```bash
wechat-cli export "김민수" --format markdown               # 표준 출력
wechat-cli export "김민수" --format txt --output chat.txt  # 파일로 저장
wechat-cli export "AI 모임" --start-time "2026-04-01" --limit 1000
```

옵션은 `--format markdown|txt`, `--output`, `--start-time`, `--end-time`, `--limit`입니다.

### `favorites` — 위챗 즐겨찾기

```bash
wechat-cli favorites                              # 최근 즐겨찾기
wechat-cli favorites --type article               # 글만 보기
wechat-cli favorites --query "컴퓨터 네트워크"     # 즐겨찾기 검색
```

유형은 `text`, `image`, `article`, `card`, `video`입니다.

### `unread` — 읽지 않은 대화

```bash
wechat-cli unread   # 읽지 않은 모든 대화
```

### `new-messages` — 새 메시지

```bash
wechat-cli new-messages   # 첫 실행 시 읽지 않은 메시지를 반환하고 상태 저장
wechat-cli new-messages   # 이후에는 지난 실행 이후의 새 메시지만 반환
```

상태는 `~/.wechat-cli/last_check.json`에 저장됩니다. 이 파일을 삭제하면 상태가 초기화됩니다.

---

## 🔍 메시지 유형 필터

`history`와 `search`의 `--type` 옵션에서 다음 값을 사용할 수 있습니다.

| 값 | 설명 |
|---|---|
| `text` | 텍스트 메시지 |
| `image` | 이미지 |
| `voice` | 음성 메시지 |
| `video` | 동영상 |
| `sticker` | 스티커 |
| `location` | 위치 공유 |
| `link` | 링크 및 앱 메시지 |
| `file` | 첨부 파일 |
| `call` | 음성 및 영상 통화 |
| `system` | 시스템 메시지 |

---

## 💻 시스템 요구 사항

- **macOS** 26.3.1 이상
- **Mac용 위챗** 4.1.8.100 이하

> 이전 macOS 버전이나 더 최신 위챗 버전은 호환되지 않을 수 있습니다.

---

## 🖥️ 지원 플랫폼

| 플랫폼 | 상태 | 설명 |
|---|---|---|
| macOS (Apple Silicon) | ✅ 지원 | arm64 바이너리 포함 |
| macOS (Intel) | ✅ 지원 | x86_64 바이너리 필요 |
| Windows | ✅ 지원 | Weixin.exe 프로세스 메모리 읽기 |
| Linux | ✅ 지원 | `/proc/pid/mem` 읽기, root 권한 필요 |

---

## 🔧 작동 방식

위챗은 채팅 데이터를 SQLCipher로 암호화한 로컬 SQLite 데이터베이스에 저장합니다. WeChat CLI는 다음과 같이 작동합니다.

1. **키 추출** — `init`에서 위챗 프로세스 메모리를 스캔해 암호화 키를 찾습니다.
2. **즉시 복호화** — AES-256-CBC로 데이터베이스를 페이지 단위로 복호화하고 결과를 캐시합니다.
3. **로컬 조회** — 데이터를 기기 내부에서 조회하므로 네트워크 연결이 필요하지 않습니다.

---

## 📄 라이선스

[Apache License 2.0](LICENSE)

---

## ⚖️ 면책 조항

- 이 도구는 개인 학습과 연구를 위한 로컬 조회 도구입니다. 사용자는 현지 법률과 규정을 준수할 책임이 있습니다.
- 기기에 저장된 위챗 데이터를 읽기 전용으로 조회합니다.
- 데이터는 기기 내부에서 처리합니다.
- 위챗에서 메시지 전송이나 기타 동작을 자동화하는 기능은 없습니다.

---

## 🙏 감사의 말

이 프로젝트의 위챗 데이터베이스 복호화와 데이터 파싱 기능은 wechat-decrypt를 바탕으로 개발되었습니다. [wechat-decrypt](https://github.com/ylytdeng/wechat-decrypt)

---

## ⭐ GitHub 스타 추이

[![GitHub 스타 추이](https://api.star-history.com/svg?repos=freestylefly/wechat-cli&type=Date)](https://star-history.com/#freestylefly/wechat-cli&Date)
