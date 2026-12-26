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

# 설치된 플러그인의 버전(커밋 번호)을 읽는다.
$conf = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME '.claude' }
$record = Join-Path $conf 'plugins/installed_plugins.json'
$installed = if (Test-Path $record) { (Get-Content $record -Raw -Encoding UTF8 | ConvertFrom-Json).plugins }
function Get-Sha($id) {
  $p = if ($installed) { $installed.PSObject.Properties[$id] }
  if ($p) { @($p.Value | Where-Object { $_.scope -eq 'user' })[0].gitCommitSha }
}

# 점검한 커밋 하나만 내려받고, 받은 것이 그 커밋인지 확인한다.
function Get-Pinned($repo, $sha, $dir) {
  if (-not (Test-Path (Join-Path $dir '.git'))) { & git init -q $dir 2>&1 | Out-Null }
  & git -C $dir config core.autocrlf false
  & git -C $dir config core.longpaths true
  & git -C $dir fetch -q --depth 1 "https://github.com/$repo.git" $sha 2>&1 | Out-Null
  if ($LASTEXITCODE -ne 0) { return $false }
  & git -C $dir checkout -q --force --detach $sha 2>&1 | Out-Null
  if ($LASTEXITCODE -ne 0) { return $false }
  return ((& git -C $dir rev-parse HEAD) -eq $sha)
}

$bad = 0
$official = 'anthropics/claude-plugins-official'
$name = '[A-Za-z0-9][\w.-]*'
foreach ($row in ($text -split "`r?`n")) {
  $row = $row.Trim()
  if (-not $row -or $row.StartsWith('#')) { continue }
  # 정해진 형식이 아니면 실행하지 않는다. 커밋 번호 대신 official 은 앤트로픽 공식 목록에만 쓴다.
  if ($row -cnotmatch "^($name/$name)\s+($name@($name))\s+([0-9a-f]{40}|official)$") { Note "제외: 형식 오류 $row"; $bad++; continue }
  $repo = $Matches[1]; $id = $Matches[2]; $market = $Matches[3]; $sha = $Matches[4]
  if (($sha -eq 'official') -ne ($repo -eq $official)) { Note "제외: 버전 지정 오류 $row"; $bad++; continue }

  if ($have -contains $id) {
    if ($sha -eq 'official') { Note "이미 설치됨: $id (공식)" }
    elseif ((Get-Sha $id) -eq $sha) { Note "이미 설치됨: $id (점검한 버전)" }
    else { Note "주의: $id 는 점검한 버전이 아님. claude plugin uninstall $id 실행 후 다시 설치"; $bad++ }
    continue
  }

  $known = ((& claude plugin marketplace list --json) -join "`n") | ConvertFrom-Json
  $m = @($known | ForEach-Object { $_ } | Where-Object { $_.name -eq $market })[0]
  if ($sha -eq 'official') {
    $source = "https://github.com/$repo.git"
    $same = $m -and ($m.repo -eq $repo -or $m.url -eq $source)
  } else {
    $source = Join-Path (Join-Path $PSScriptRoot 'src') $market
    $same = $m -and $m.path -eq $source
    if (-not (Get-Pinned $repo $sha $source)) { Note "설치 실패: $id / 점검한 버전을 받지 못함"; $bad++; continue }
  }
  if ($m -and -not $same) { Note "설치 실패: $id / 다른 곳에서 등록한 $market 마켓이 있음. claude plugin marketplace remove $market 실행 후 다시 설치"; $bad++; continue }

  $ok = $true
  if (-not $m) { $out = & claude plugin marketplace add $source 2>&1; $ok = $LASTEXITCODE -eq 0 }
  if ($ok) { $out = & claude plugin install $id --scope user 2>&1; $ok = $LASTEXITCODE -eq 0 }
  if ($ok) { Note "설치 완료: $id" } else { Note "설치 실패: $id / $($out -join ' ')"; $bad++ }
}
Note "점검 종료 (문제 $bad 건)"
if ($bad) { exit 1 }
