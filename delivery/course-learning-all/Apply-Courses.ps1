param([switch]$Apply)
$ErrorActionPreference='Stop'
$root=git rev-parse --show-toplevel
if ($LASTEXITCODE -or !$root) { throw 'Run in the target Git repository' }
Push-Location $root
try {
  $dirty=git status --porcelain
  if ($LASTEXITCODE -or $dirty) { throw 'Save local changes first. Keep the extracted package outside the repository.' }
  foreach ($f in @('backend/migrations/versions/0049_diagnostic_candidates.py','backend/app/api/tutor.py','frontend/src/LearningTutor.tsx','frontend/src/LearningReplanning.tsx')) {
    if (!(Test-Path -LiteralPath $f)) { throw "Missing required baseline file $f" }
  }
  $patch='course-learning-all.patch'
  if (Test-Path backend/migrations/versions/0052_course_video.py) {throw '0052 exists. Check the current version before applying anything.'}
  if (Test-Path backend/migrations/versions/0051_public_study.py) {$patch='from-0051.patch'}
  elseif (Test-Path backend/migrations/versions/0050_course_offerings.py) {
    if (!(Test-Path backend/app/services/offering_guide.py)) {throw 'Finish phases 5 and 6 first.'}
    $patch='from-0050.patch'
  }
  $path=Join-Path $PSScriptRoot $patch
  $checks=Get-Content -Raw (Join-Path $PSScriptRoot 'checksums.json') | ConvertFrom-Json
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash -ne $checks.$patch) {throw 'Patch checksum mismatch. Download the original ZIP again.'}
  Write-Output "Selected $patch"
  git apply --index --check --whitespace=nowarn $path
  if ($LASTEXITCODE) {throw 'Patch conflicts with this project. Do not overwrite files.'}
  if ($Apply) {
    git apply --index --whitespace=nowarn $path
    if ($LASTEXITCODE) {throw 'Patch failed. Inspect git status.'}
    git diff --cached --stat
  } else {Write-Output 'Preflight OK. Run again with -Apply to stage the update.'}
} finally { Pop-Location }
