#!/usr/bin/env pwsh
# Quick Start Script for Event Creation Automation
# Run this script to set up and verify the framework

Write-Host "🚀 Event Creation Automation - Quick Start" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan

# 1. Activate virtual environment
Write-Host "`n1️⃣  Activating virtual environment..." -ForegroundColor Yellow
if (Test-Path ".\venv\Scripts\Activate.ps1") {
    & ".\venv\Scripts\Activate.ps1"
    Write-Host "✓ Virtual environment activated" -ForegroundColor Green
} else {
    Write-Host "✗ Virtual environment not found" -ForegroundColor Red
    Write-Host "  Create with: python -m venv venv" -ForegroundColor Yellow
    exit 1
}

# 2. Install dependencies
Write-Host "`n2️⃣  Installing dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to install dependencies" -ForegroundColor Red
    exit 1
}

# 3. Install Playwright browsers
Write-Host "`n3️⃣  Installing Playwright browsers..." -ForegroundColor Yellow
python -m playwright install chromium --with-deps *>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Playwright browsers installed" -ForegroundColor Green
} else {
    Write-Host "⚠ Playwright browser installation may have issues" -ForegroundColor Yellow
}

# 4. Verify setup
Write-Host "`n4️⃣  Verifying setup..." -ForegroundColor Yellow
python verify_setup.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "`n❌ Setup verification failed" -ForegroundColor Red
    exit 1
}

# 5. Create Excel test data
Write-Host "`n5️⃣  Creating Excel test data..." -ForegroundColor Yellow
if (-not (Test-Path "test_data/EventTestCases.xlsx")) {
    python tests/create_test_excel.py
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Excel test data created" -ForegroundColor Green
    }
} else {
    Write-Host "✓ Excel test data already exists" -ForegroundColor Green
}

# Success message
Write-Host "`n✅ Setup complete!" -ForegroundColor Green
Write-Host "`n📋 Next steps:" -ForegroundColor Cyan
Write-Host "1. Update test credentials in tests/test_event_creation.py" -ForegroundColor White
Write-Host "2. Customize test data in test_data/EventTestCases.xlsx" -ForegroundColor White
Write-Host "3. Run tests: pytest tests/test_event_creation.py -v -s" -ForegroundColor White
Write-Host "`n📖 For more information:" -ForegroundColor Cyan
Write-Host "- README.md" -ForegroundColor White
Write-Host "- EVENT_CREATION_GUIDE.md" -ForegroundColor White
