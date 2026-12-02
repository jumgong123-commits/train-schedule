@echo off
chcp 65001 >nul
setlocal
echo ==================================================
echo  Claude Code 플러그인 일괄 설치
echo ==================================================
echo.

where claude >nul 2>nul
if errorlevel 1 (
  echo [중단] Claude Code가 설치되어 있지 않습니다.
  echo        설치방법.txt 의 1단계를 먼저 진행하십시오.
  pause
  exit /b 1
)

echo [1/3] 플러그인 저장소 등록
call claude plugin marketplace add thedotmack/claude-mem
call claude plugin marketplace add anthropics/claude-plugins-official
call claude plugin marketplace add anthropics/skills

echo.
echo [2/3] 플러그인 설치
call claude plugin install claude-mem@thedotmack
call claude plugin install claude-code-setup@claude-plugins-official
call claude plugin install skill-creator@claude-plugins-official
call claude plugin install document-skills@anthropic-agent-skills
call claude plugin install example-skills@anthropic-agent-skills

echo.
echo [3/3] claude-mem 실행 프로그램 설치
where bun >nul 2>nul
if errorlevel 1 (
  powershell -NoProfile -ExecutionPolicy Bypass -Command "irm bun.sh/install.ps1 | iex"
  set "PATH=%USERPROFILE%\.bun\bin;%PATH%"
)
for /d %%D in ("%USERPROFILE%\.claude\plugins\cache\thedotmack\claude-mem\*") do (
  pushd "%%D"
  call bun install
  popd
)

echo.
echo ==================================================
echo  설치 완료. Claude Code를 종료 후 다시 실행하십시오.
echo ==================================================
call claude plugin list
pause
