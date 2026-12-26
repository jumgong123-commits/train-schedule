# 클로드 스킬 자동 설치 (윈도우)

- `list.txt`: 설치 목록. 한 줄에 `저장소 플러그인@마켓이름 커밋번호` 형식으로 적는다. 커밋 번호는 점검을 마친 버전이며, 그 버전만 설치된다.
- 앤트로픽 공식 목록은 버전을 고정할 수 없어 `official`로 적는다.
- `run.ps1`: 목록에서 아직 없는 플러그인만 설치한다. 매일 12:10에 실행된다.

## 최초 1회 등록 (컴퓨터마다 PowerShell에서 실행)

```powershell
mkdir "$HOME\skills" -Force
iwr -UseBasicParsing https://raw.githubusercontent.com/jumgong123-commits/train-schedule/claude/brave-fermi-cgofv6/skills/run.ps1 -OutFile "$HOME\skills\run.ps1"
powershell -ExecutionPolicy RemoteSigned -File "$HOME\skills\run.ps1" -Setup
```

- 바로 설치: 위 마지막 줄에서 `-Setup`을 빼고 실행한다.
- 자동 실행 해제: `-Setup` 대신 `-Remove`를 붙인다.
- 결과 확인: `내 사용자 폴더\skills\log.txt`
- 플러그인 삭제: `list.txt`에서 해당 줄을 지운 후 컴퓨터에서 `claude plugin uninstall 플러그인@마켓이름`을 실행한다.
- 중복 정리: 7일에 한 번 확인 창으로 묻고, "예"를 누른 것만 정리한다. 이름이 같은 플러그인은 삭제하고, 개별 스킬 폴더는 `skills\backup`으로 옮긴다. 바로 확인하려면 `skills\dup.txt`를 지우고 다시 실행한다.
- 이미 설치된 플러그인은 바꾸지 않는다. 점검한 버전과 다르면 `log.txt`에 주의로 기록한다.
- 새 버전으로 바꾸려면 점검 후 커밋 번호를 고치고, 컴퓨터에서 플러그인을 삭제한 뒤 다시 실행한다.
