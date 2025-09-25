Write-Host "🚀 Starting Football Analysis API..." -ForegroundColor Green
Write-Host "📊 Backend ready for tactical analysis" -ForegroundColor Cyan
Write-Host "🌐 API will be available at: http://localhost:8000" -ForegroundColor Yellow
Write-Host "📖 API docs at: http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Red
Write-Host ""

$pythonPath = "C:\Users\danie\AppData\Local\Programs\Python\Python313\python.exe"

if (Test-Path $pythonPath) {
    Write-Host "✅ Python found at: $pythonPath" -ForegroundColor Green
    & $pythonPath ../backend/api/main.py
} else {
    Write-Host "❌ Python not found at: $pythonPath" -ForegroundColor Red
    Write-Host "Please check your Python installation." -ForegroundColor Red
    Read-Host "Press Enter to exit"
}
