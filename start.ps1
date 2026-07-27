# Arani Face Detection System - Windows Start Script
# Run this script to start the application

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "   🎯 Arani Face Detection System" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is installed
Write-Host "Checking prerequisites..." -ForegroundColor Yellow

try {
    $dockerVersion = docker --version
    Write-Host "✅ Docker found: $dockerVersion" -ForegroundColor Green
    $hasDocker = $true
} catch {
    Write-Host "❌ Docker not found" -ForegroundColor Red
    $hasDocker = $false
}

Write-Host ""
Write-Host "Select startup method:" -ForegroundColor Yellow
Write-Host "1. Docker (GPU support)" -ForegroundColor White
Write-Host "2. Docker (CPU only)" -ForegroundColor White
Write-Host "3. Manual Setup (Python + Node.js)" -ForegroundColor White
Write-Host "4. Exit" -ForegroundColor White
Write-Host ""

$choice = Read-Host "Enter your choice (1-4)"

switch ($choice) {
    "1" {
        if (-not $hasDocker) {
            Write-Host "❌ Docker is required for this option" -ForegroundColor Red
            exit
        }
        
        Write-Host ""
        Write-Host "🚀 Starting with Docker (GPU support)..." -ForegroundColor Green
        Write-Host "This may take a few minutes on first run..." -ForegroundColor Yellow
        Write-Host ""
        
        # Check if .env exists
        if (-not (Test-Path ".env")) {
            Copy-Item ".env.example" ".env"
            Write-Host "✅ Created .env file" -ForegroundColor Green
        }
        
        # Start Docker Compose
        docker-compose up --build
    }
    
    "2" {
        if (-not $hasDocker) {
            Write-Host "❌ Docker is required for this option" -ForegroundColor Red
            exit
        }
        
        Write-Host ""
        Write-Host "🚀 Starting with Docker (CPU only)..." -ForegroundColor Green
        Write-Host "This may take a few minutes on first run..." -ForegroundColor Yellow
        Write-Host ""
        
        # Check if .env exists
        if (-not (Test-Path ".env")) {
            Copy-Item ".env.example" ".env"
            Write-Host "✅ Created .env file" -ForegroundColor Green
        }
        
        # Start Docker Compose CPU version
        docker-compose -f docker-compose-cpu.yml up --build
    }
    
    "3" {
        Write-Host ""
        Write-Host "🚀 Manual Setup Selected" -ForegroundColor Green
        Write-Host ""
        Write-Host "Please open TWO terminal windows and run:" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Terminal 1 (Backend):" -ForegroundColor Cyan
        Write-Host "  cd backend" -ForegroundColor White
        Write-Host "  python -m venv venv" -ForegroundColor White
        Write-Host "  venv\Scripts\activate" -ForegroundColor White
        Write-Host "  pip install -r requirements.txt" -ForegroundColor White
        Write-Host "  python main.py" -ForegroundColor White
        Write-Host ""
        Write-Host "Terminal 2 (Frontend):" -ForegroundColor Cyan
        Write-Host "  cd frontend" -ForegroundColor White
        Write-Host "  npm install" -ForegroundColor White
        Write-Host "  npm run dev" -ForegroundColor White
        Write-Host ""
        Write-Host "Then open: http://localhost:5173" -ForegroundColor Green
        Write-Host ""
        pause
    }
    
    "4" {
        Write-Host "Goodbye! 👋" -ForegroundColor Cyan
        exit
    }
    
    default {
        Write-Host "❌ Invalid choice" -ForegroundColor Red
        exit
    }
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Application started! 🎉" -ForegroundColor Green
Write-Host ""
Write-Host "Access the application:" -ForegroundColor Yellow
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor Cyan
Write-Host "  Backend API: http://localhost:8000" -ForegroundColor Cyan
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Cyan
