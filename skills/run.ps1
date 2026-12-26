# 설치 목록(list.txt)을 읽어 아직 없는 클로드 플러그인만 설치한다.
# -Setup 을 붙이면 매일 12:10 자동 실행을 등록한다. -Remove 는 등록을 해제한다.
param([switch]$Setup, [switch]$Remove,
  [string]$Url = 'https://raw.githubusercontent.com/jumgong123-commits/train-schedule/claude/brave-fermi-cgofv6/skills/list.txt')

$ErrorActionPreference = 'Continue'
$log = Join-Path $PSScriptRoot 'log.txt'
function Note($m) {
  $line = "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $m"
  Write-Host $line
  Add-Content -Path $log -Value $line -Encoding UTF8
}

if ($Remove) {
  Unregister-ScheduledTask -TaskName 'ClaudeSkills' -Confirm:$false
  Write-Host '자동 실행 해제를 요청했습니다.'
  exit
}

if ($Setup) {
  try {
    $a = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File `"$PSCommandPath`""
    $t = New-ScheduledTaskTrigger -Daily -At '12:10'
    $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName 'ClaudeSkills' -Action $a -Trigger $t -Settings $s -Force -ErrorAction Stop | Out-Null
    Note '자동 실행 등록 완료 (매일 12:10)'
  } catch { Note "자동 실행 등록 실패: $($_.Exception.Message)" }
}

foreach ($c in 'git', 'claude') {
  if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { Note "중단: $c 프로그램이 없습니다."; exit 1 }
}

try { $text = (Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 60 -ErrorAction Stop).Content }
catch { Note "중단: 목록을 받지 못했습니다. $($_.Exception.Message)"; exit 1 }

$json = (& claude plugin list --json) -join "`n"
if ($LASTEXITCODE -ne 0) { Note '중단: 설치된 플러그인을 확인하지 못했습니다.'; exit 1 }
$have = @(($json | ConvertFrom-Json) | ForEach-Object { $_.id })

$bad = 0
foreach ($row in ($text -split "`r?`n")) {
  $row = $row.Trim()
  if (-not $row -or $row.StartsWith('#')) { continue }
  # 정해진 형식이 아니면 실행하지 않는다.
  if ($row -notmatch '^([A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*)\s+([A-Za-z0-9][\w.-]*@[A-Za-z0-9][\w.-]*)$') { Note "제외: 형식 오류 $row"; $bad++; continue }
  $repo = $Matches[1]; $id = $Matches[2]
  if ($have -contains $id) { Note "이미 설치됨: $id"; continue }
  # 같은 이름, 같은 저장소의 마켓이 이미 있으면 추가하지 않는다.
  $known = ((& claude plugin marketplace list --json) -join "`n") | ConvertFrom-Json
  $ready = @($known | ForEach-Object { $_ } | Where-Object {
    $_.name -eq ($id -split '@')[1] -and (($_.repo -eq $repo) -or ($_.url -match ('^https://github\.com/' + [regex]::Escape($repo) + '(\.git)?$')))
  }).Count -gt 0
  if (-not $ready) { $out = & claude plugin marketplace add "https://github.com/$repo.git" 2>&1 }
  if ($ready -or $LASTEXITCODE -eq 0) { $out = & claude plugin install $id --scope user 2>&1 }
  if ($LASTEXITCODE -eq 0) { Note "설치 완료: $id" } else { Note "설치 실패: $id / $($out -join ' ')"; $bad++ }
}
Note "점검 종료 (문제 $bad 건)"
if ($bad) { exit 1 }
