$ApiUrl = "https://campus-companion-3gsv.onrender.com"
$WebUrl = "https://campus-companion-brown-six.vercel.app"

$root = $PSScriptRoot
function Step($name) { Write-Host "`n== $name ==" -ForegroundColor Cyan }

Step "Git status (no .env or venv should be listed)"
Set-Location $root
git status --short

Set-Location "$root\backend"
. .\venv\Scripts\Activate.ps1

Step "Python version (want 3.12.x)"
python --version

Step "Tests"
python -m pytest -q

Step "DNS for the Neon host"
$dbHost = python -c "from app.database import engine; print(engine.url.host)"
$result = nslookup $dbHost 2>&1 | Out-String
if ($result -match "Name:\s") {
    Write-Host "OK: Neon host resolves" -ForegroundColor Green
} else {
    Write-Host "FAIL: cannot resolve Neon. Set public DNS or use the phone hotspot." -ForegroundColor Red
}

Step "Database connection"
python check_db.py

Step "Migrations (should end with (head))"
alembic current 2>$null | Select-Object -Last 3

Step "Live API"
try { Write-Host ("API /health: " + (Invoke-RestMethod "$ApiUrl/health").status) -ForegroundColor Green }
catch { Write-Host "FAIL: live API unreachable (it may be waking up; try again in a minute)" -ForegroundColor Red }

Step "Live frontend"
try { Write-Host ("Frontend HTTP " + (Invoke-WebRequest $WebUrl -UseBasicParsing).StatusCode) -ForegroundColor Green }
catch { Write-Host "FAIL: frontend unreachable" -ForegroundColor Red }

Set-Location $root
Write-Host "`nNow check by eye: UptimeRobot is Up, latest GitHub Actions run is green, Render says Live." -ForegroundColor Yellow