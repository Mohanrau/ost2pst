# OST2PST Converter Installation Script for Windows
# Run this script in PowerShell as Administrator

Write-Host "OST2PST Converter Installation Script" -ForegroundColor Green
Write-Host "=====================================" -ForegroundColor Green

# Check if Python is installed
try {
    $pythonVersion = python --version 2>$null
    Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.8+ first." -ForegroundColor Red
    Write-Host "Download from: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# Check if pip is available
try {
    $pipVersion = pip --version 2>$null
    Write-Host "✓ pip found: $pipVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ pip not found. Please install pip first." -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host "`nCreating virtual environment..." -ForegroundColor Yellow
python -m venv ost2pst_env

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\ost2pst_env\Scripts\Activate.ps1"

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install basic requirements
Write-Host "Installing basic requirements..." -ForegroundColor Yellow
pip install tqdm click colorama python-magic-bin email-validator

# Try to install specialized libraries
Write-Host "`nInstalling specialized libraries..." -ForegroundColor Yellow

# Install pypff (may require compilation)
Write-Host "Attempting to install pypff..." -ForegroundColor Yellow
try {
    pip install pypff
    Write-Host "✓ pypff installed successfully" -ForegroundColor Green
} catch {
    Write-Host "✗ pypff installation failed - using fallback methods" -ForegroundColor Yellow
}

# Install pyesedb
Write-Host "Attempting to install pyesedb..." -ForegroundColor Yellow
try {
    pip install pyesedb
    Write-Host "✓ pyesedb installed successfully" -ForegroundColor Green
} catch {
    Write-Host "✗ pyesedb installation failed - using fallback methods" -ForegroundColor Yellow
}

# Install olefile
Write-Host "Installing olefile..." -ForegroundColor Yellow
pip install olefile

# Create launcher scripts
Write-Host "`nCreating launcher scripts..." -ForegroundColor Yellow

# Create basic launcher
@"
@echo off
echo Starting OST2PST Converter...
cd /d "%~dp0"
call ost2pst_env\Scripts\activate.bat
python ost2pst_converter.py %*
pause
"@ | Out-File -FilePath "run_converter.bat" -Encoding ASCII

# Create enhanced launcher
@"
@echo off
echo Starting Enhanced OST2PST Converter...
cd /d "%~dp0"
call ost2pst_env\Scripts\activate.bat
python enhanced_ost2pst_converter.py %*
pause
"@ | Out-File -FilePath "run_enhanced_converter.bat" -Encoding ASCII

# Create PowerShell launcher
@"
# PowerShell launcher for OST2PST Converter
Set-Location $PSScriptRoot
& ".\ost2pst_env\Scripts\Activate.ps1"

Write-Host "OST2PST Converter Environment Activated" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Usage examples:" -ForegroundColor Yellow
Write-Host "  python ost2pst_converter.py input.ost output.pst"
Write-Host "  python enhanced_ost2pst_converter.py input.ost output.pst --method pypff"
Write-Host "  python enhanced_ost2pst_converter.py input.ost output.pst --analyze-only"
Write-Host ""
Write-Host "Type 'deactivate' to exit the environment" -ForegroundColor Cyan
"@ | Out-File -FilePath "activate_env.ps1" -Encoding UTF8

Write-Host "`n✓ Installation completed!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Launcher scripts created:" -ForegroundColor Yellow
Write-Host "  run_converter.bat - Basic converter"
Write-Host "  run_enhanced_converter.bat - Enhanced converter"
Write-Host "  activate_env.ps1 - PowerShell environment"
Write-Host ""
Write-Host "To use the converter:" -ForegroundColor Cyan
Write-Host "1. Double-click run_converter.bat, or"
Write-Host "2. Run: .\activate_env.ps1 then use python commands"
Write-Host ""
Write-Host "Example usage:" -ForegroundColor Green
Write-Host "  python ost2pst_converter.py C:\path\to\file.ost C:\path\to\output.pst"