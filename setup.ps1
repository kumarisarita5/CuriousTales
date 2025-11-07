# YouTube Shorts Bot Setup Script
Write-Host "🎬 YouTube Shorts Automation Bot Setup" -ForegroundColor Green
Write-Host "=" * 50

# Check Python installation
Write-Host "`n📋 Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✅ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python not found. Please install Python 3.8+ first." -ForegroundColor Red
    exit 1
}

# Remove existing virtual environment to avoid conflicts
Write-Host "`n🧹 Cleaning up previous installation..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "Removing existing virtual environment to avoid conflicts..." -ForegroundColor Cyan
    Remove-Item -Recurse -Force "venv"
}

# Create fresh virtual environment
Write-Host "`n🔧 Creating virtual environment..." -ForegroundColor Yellow
python -m venv venv
Write-Host "✅ Virtual environment created" -ForegroundColor Green

# Activate virtual environment and install requirements
Write-Host "`n📦 Installing dependencies..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Upgrade pip first
Write-Host "Upgrading pip..." -ForegroundColor Cyan
pip install --upgrade pip

# Install specific problematic packages first to ensure compatibility
Write-Host "Installing core dependencies with compatibility fixes..." -ForegroundColor Cyan
pip install "pydantic>=2.0.0,<3.0.0"
pip install "semantic-kernel>=1.3.0"

# Install remaining requirements
pip install -r requirements.txt

Write-Host "✅ Dependencies installed" -ForegroundColor Green

# Create necessary directories
Write-Host "`n📁 Creating directories..." -ForegroundColor Yellow
$dirs = @("temp_output\", "temp_assets\")
foreach ($dir in $dirs) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir | Out-Null
        Write-Host "✅ Created directory: $dir" -ForegroundColor Green
    }
}

# Check for configuration files
Write-Host "`n⚙️ Checking configuration..." -ForegroundColor Yellow

if (!(Test-Path ".env")) {
    Write-Host "⚠️  .env file not found. Please add .env file..." -ForegroundColor Yellow
}

if (!(Test-Path "client_secrets.json")) {
    Write-Host "⚠️  client_secrets.json not found" -ForegroundColor Yellow
    Write-Host "📝 Please download from Google Cloud Console and place here" -ForegroundColor Cyan
}

# Test imports with better error handling
Write-Host "`n🧪 Testing imports..." -ForegroundColor Yellow
$testScript = @"
import sys
import traceback

def test_import(module_name, package_name=None):
    try:
        __import__(module_name)
        print(f"✅ {package_name or module_name}")
        return True
    except ImportError as e:
        print(f"❌ {package_name or module_name}: {e}")
        return False
    except Exception as e:
        print(f"⚠️  {package_name or module_name}: {e}")
        return False

print("Testing core dependencies:")
success = True
success &= test_import("semantic_kernel", "Semantic Kernel")
success &= test_import("azure.cognitiveservices.speech", "Azure Speech")
success &= test_import("moviepy", "MoviePy")
success &= test_import("google.auth", "Google Auth")
success &= test_import("pydantic", "Pydantic")

if success:
    print("\n🎉 All imports successful!")
    sys.exit(0)
else:
    print("\n❌ Some imports failed")
    sys.exit(1)
"@

$testScript | python

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✅ All dependencies imported successfully" -ForegroundColor Green
} else {
    Write-Host "`n❌ Import test failed - attempting fix..." -ForegroundColor Red
    Write-Host "Running dependency resolution fix..." -ForegroundColor Yellow
    
    # Try to fix dependency conflicts
    pip uninstall -y pydantic semantic-kernel
    pip install "pydantic>=2.5.0,<3.0.0"
    pip install "semantic-kernel>=1.3.0"
    
    Write-Host "Retesting imports..." -ForegroundColor Yellow
    $testScript | python
}

Write-Host "`n🎬 Setup complete!" -ForegroundColor Green
Write-Host "`n📋 Next steps:" -ForegroundColor Yellow
Write-Host "1. Edit .env with your Azure credentials"
Write-Host "2. Add client_secrets.json from Google Cloud Console"
Write-Host "3. Run: python main.py to start the bot"
Write-Host "`n🚀 Ready to create YouTube Shorts!" -ForegroundColor Green