\#YST (YouTube Subscription Tracker) - AI 참고하여 제작(user:AI - 7:3)

YST는 youtube 구독 채널과 구독 변화를 기록하고 관리하는 windows 데스크탑 애플리케이션입니다.



\# 주요 기능

\- youtube 계정 연동

\- 구독 채널 동기화

\- 현재 구독 현황 관리

\- 누적 구독 및 구독 취소 기록

\- 구독 기록 조회

\- 통계 분석

\- 채널 보관 및 복원

\- 데이터 백업 및 복구

\- 구독 데이터 초기화



\#기술 스택

\- Python 3

\- PySide6

\- SQLite

\- YouTube Data API v3

\- YouTube Data API OAuth 2.0

\- PyInstaller



\#실행 환경

\- Windows 10 / 11

\- Python 3



\#개발 환경에서 실행하기

`powershell

git clone 저장소\_URL

cd YST



python -m venv .venv

.\\.venv\\Scripts\\Activate.ps1



pip install -r requirements.txt

python main.py

`



\#실행 파일

PyInstaller로 빌드된 Windows 실행 파일은 `dist/YST/YST.exe`입니다.



\#데이터 저장 위치

사용자 데이터는 Windows의 `%APPDATA%\\YST` 폴더에 저장됩니다.

\- `youtube.db`: 구독 데이터베이스

\- `youtube\_token.json`: YouTube 인증 정보



\#보안 및 인증

YouTube API 사용을 위해 별도의 API 키와 OAuth 클라이언트 설정이 필요합니다.

`.env`, `client\_secret.json`, `youtube\_token.json` 등 인증 관련 파일은 Git 저장소에 포함하지 않습니다.



\#버전

1.0.0v





추후 라이선스를 지정할 예정입니다.

감사합니다!

