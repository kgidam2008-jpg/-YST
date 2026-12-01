\#YST (YouTube Subscription Tracker) - 해당 프로그램은 AI를 참고하여 제작 되었습니다. / 제작 비율은(user:AI - 6:4) 정도 사용 되었습니다!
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
\- SQLite - DB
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

간단 후기 : 친구들과 대화를 나누던 중 생긴 작은 호기심에서 시작한 도전이, 이렇게 하나의 결과물로 완성되었다는 사실이 참 뿌듯하게 느껴지네요!
비록 아직 고등학교 3학년 학생인 만큼 개발에 대해 모르는 것도 많고, 특성화고에서 3년 동안 소프트웨어를 배웠음에도 여전히 이해하지 못한 개념들이 넘쳐납니다.
그렇지만 이번 프로젝트를 통해 정말 많은 개념과 보안 패치를 실무에서 적용하는 방법 등등 정말! 말로는 다할 수 없는 것들을 배웠습니다.
이번 프로젝트를 토대로, 앞으로도 계속 공부하면서 더욱 실용적이고 효율적인 프로그램을 만들고 싶습니다. 언젠가는 제가 직접 만든 프로그램이나 게임을 무료로 배포하는 것을 목표로 삼고 있어요.
작은 호기심에서 시작해 하나의 결과물을 만들어 낸다는 것. 정말 낭만적이지 않나요?!
글이 너무 장황하긴 하다만 그럼에도 긴 글 읽어 주셔서 감사합니다!
프로그램에 대한 의견이나 개선 사항, 문제점 등이 있다면 k.gidam2008@gmail.com로 연락해 주시면 감사하겠습니다!
