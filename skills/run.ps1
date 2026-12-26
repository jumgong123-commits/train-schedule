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
$listed = @()
$official = 'anthropics/claude-plugins-official'
$name = '[A-Za-z0-9][\w.-]*'
foreach ($row in ($text -split "`r?`n")) {
  $row = $row.Trim()
  if (-not $row -or $row.StartsWith('#')) { continue }
  # 정해진 형식이 아니면 실행하지 않는다. 커밋 번호 대신 official 은 앤트로픽 공식 목록에만 쓴다.
  if ($row -cnotmatch "^($name/$name)\s+($name@($name))\s+([0-9a-f]{40}|official)$") { Note "제외: 형식 오류 $row"; $bad++; continue }
  $repo = $Matches[1]; $id = $Matches[2]; $market = $Matches[3]; $sha = $Matches[4]
  $listed += $id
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
# 중복 정리: 7일에 한 번, 하나씩 물어보고 동의한 것만 지운다.
function Ask($q) {
  # 예(6)일 때만 참. 기본 선택은 아니요, 10분 동안 답이 없어도 지우지 않는다.
  try { return (New-Object -ComObject WScript.Shell).Popup($q, 600, '클로드 스킬 중복 정리', 4 + 32 + 256 + 4096) -eq 6 }
  catch { Note "중복 확인 창을 띄우지 못함: $($_.Exception.Message)"; return $false }
}
function Get-SkillNames($root) {
  # 플러그인에 든 스킬 폴더 이름. plugin.json 에 따로 적힌 경로도 읽는다.
  $dirs = @(Join-Path $root 'skills')
  $mf = Join-Path $root '.claude-plugin/plugin.json'
  if (Test-Path $mf) { $dirs += @((Get-Content $mf -Raw -Encoding UTF8 | ConvertFrom-Json).skills | Where-Object { $_ -is [string] } | ForEach-Object { Join-Path $root $_ }) }
  $names = foreach ($d in $dirs) {
    if (Test-Path (Join-Path $d 'SKILL.md')) { Split-Path $d -Leaf }
    elseif (Test-Path $d) { Get-ChildItem $d -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'SKILL.md') } | ForEach-Object { $_.Name } }
  }
  return @($names | Sort-Object -Unique)
}
function Get-UserPlugins {
  $j = (& claude plugin list --json) -join "`n"
  if ($LASTEXITCODE -ne 0) { return }
  ($j | ConvertFrom-Json) | ForEach-Object { $_ } | Where-Object { $_.scope -eq 'user' -and $_.installPath }
}

$stamp = Join-Path $PSScriptRoot 'dup.txt'
$week = (Get-Date).AddDays(-7)
if (-not (Test-Path $stamp) -or (Get-Item $stamp).LastWriteTime -lt $week) {
  Set-Content -Path $stamp -Value (Get-Date -Format 'yyyy-MM-dd') -Encoding UTF8

  # 1) 이름이 같은 플러그인: 목록에 있는 것을 남기고 나머지를 묻는다.
  foreach ($g in @(Get-UserPlugins | Group-Object { ($_.id -split '@')[0] } | Where-Object { $_.Count -gt 1 })) {
    $keep = @($g.Group | Where-Object { $listed -contains $_.id })
    if ($keep.Count -ne 1) { Note "중복(직접 확인 필요): $(@($g.Group.id) -join ', ')"; continue }
    foreach ($x in @($g.Group | Where-Object { $_.id -ne $keep[0].id })) {
      if (Ask "같은 이름의 플러그인이 두 개 있습니다.`n`n남길 것: $($keep[0].id)`n삭제할 것: $($x.id)`n`n삭제할까요?") {
        $out = & claude plugin uninstall $x.id --scope user 2>&1
        if ($LASTEXITCODE -eq 0) { Note "중복 삭제: $($x.id)" } else { Note "중복 삭제 실패: $($x.id) / $($out -join ' ')"; $bad++ }
      } else { Note "중복 유지: $($x.id)" }
    }
  }

  # 2) 플러그인에도 있는 개별 스킬 폴더: 지우지 않고 backup 폴더로 옮긴다.
  $owner = @{}
  foreach ($x in @(Get-UserPlugins)) { foreach ($n in (Get-SkillNames $x.installPath)) { $owner[$n] = @($owner[$n]) + $x.id | Where-Object { $_ } } }
  $own = Join-Path $conf 'skills'
  if (Test-Path $own) {
    foreach ($d in @(Get-ChildItem $own -Directory | Where-Object { $owner.ContainsKey($_.Name) })) {
      if (Ask "같은 이름의 스킬이 두 곳에 있습니다.`n`n남길 것: $(@($owner[$d.Name]) -join ', ') 의 $($d.Name)`n치울 것: $($d.FullName)`n`n치울까요? 내용은 skills\backup 폴더에 보관됩니다.") {
        try {
          $b = Join-Path $PSScriptRoot 'backup'
          New-Item -ItemType Directory -Force -Path $b | Out-Null
          Move-Item -LiteralPath $d.FullName -Destination (Join-Path $b "$($d.Name)-$(Get-Date -Format 'yyyyMMddHHmmss')") -ErrorAction Stop
          Note "중복 정리(backup 으로 이동): $($d.Name)"
        } catch { Note "중복 정리 실패: $($d.Name) / $($_.Exception.Message)"; $bad++ }
      } else { Note "중복 유지: $($d.Name)" }
    }
  }

  # 3) 서로 다른 플러그인에 든 같은 이름의 스킬: 하나만 뺄 수 없어 알리기만 한다.
  foreach ($n in @($owner.Keys | Sort-Object)) { if (@($owner[$n]).Count -gt 1) { Note "참고: 스킬 $n 이(가) 여러 플러그인에 있음: $(@($owner[$n]) -join ', ')" } }
}
Note "점검 종료 (문제 $bad 건)"
if ($bad) { exit 1 }
