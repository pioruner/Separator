@echo off
setlocal EnableExtensions

rem Separator environment setup for Windows and LabVIEW 2023 Q3 x64.
rem Run this file on the target computer. Do not copy a venv from another PC.

set "PYTHON_SPEC=-3.10-64"
set "PROJECT_ROOT=%~dp0"
set "VENV_DIR=%PROJECT_ROOT%venv"
set "VENV_PYTHON=%VENV_DIR%\Scripts\python.exe"
set "RECREATE=0"

if /I "%~1"=="--recreate" set "RECREATE=1"
if not "%~1"=="" if /I not "%~1"=="--recreate" goto :usage

echo ============================================================
echo Separator: Python environment setup
echo ============================================================
echo Project: %PROJECT_ROOT%
echo.

rem Work from the project directory even when launched by double-click.
pushd "%PROJECT_ROOT%" >nul 2>&1
if errorlevel 1 goto :project_path_error

if not exist "requirements.txt" goto :missing_project_files
if not exist "labview_api.py" goto :missing_project_files
if not exist "scripts\verify_environment.py" goto :missing_project_files

rem The official Python installer normally provides the py launcher.
where py >nul 2>&1
if errorlevel 1 goto :python_missing

set "BASE_VERSION="
for /f "usebackq delims=" %%V in (`py %PYTHON_SPEC% -c "import sys; print(str(sys.version_info.major) + '.' + str(sys.version_info.minor))" 2^>nul`) do set "BASE_VERSION=%%V"
if not "%BASE_VERSION%"=="3.10" goto :python_missing

set "BASE_BITS="
for /f "usebackq delims=" %%B in (`py %PYTHON_SPEC% -c "import struct; print(struct.calcsize('P') * 8)" 2^>nul`) do set "BASE_BITS=%%B"
if not "%BASE_BITS%"=="64" goto :python_bitness_error

echo [OK] CPython %BASE_VERSION% x%BASE_BITS% is installed.

if "%RECREATE%"=="1" (
    if exist "%VENV_DIR%" (
        echo [INFO] Removing the existing venv because --recreate was requested.
        rmdir /s /q "%VENV_DIR%"
        if exist "%VENV_DIR%" goto :venv_remove_error
    )
) else (
    if exist "%VENV_DIR%" (
        call :validate_existing_venv
        if errorlevel 1 (
            echo [WARNING] The existing venv is invalid or was copied from another computer.
            choice /C YN /N /M "Delete and recreate it? [Y/N]: "
            if errorlevel 2 goto :cancelled
            rmdir /s /q "%VENV_DIR%"
            if exist "%VENV_DIR%" goto :venv_remove_error
        )
    )
)

if not exist "%VENV_PYTHON%" (
    echo [STEP 1/4] Creating a local Python 3.10 x64 virtual environment...
    py %PYTHON_SPEC% -m venv "%VENV_DIR%"
    if errorlevel 1 goto :venv_create_error
) else (
    echo [STEP 1/4] Reusing the validated local virtual environment.
)

echo [STEP 2/4] Installing pinned dependencies from requirements.txt...
"%VENV_PYTHON%" -m pip install --disable-pip-version-check -r "requirements.txt"
if errorlevel 1 goto :dependency_error

echo [STEP 3/4] Running the environment and detector self-test...
"%VENV_PYTHON%" "scripts\verify_environment.py"
if errorlevel 1 goto :verification_error

echo [STEP 4/4] Running unit tests...
"%VENV_PYTHON%" -m unittest discover -s "tests" -v
if errorlevel 1 goto :test_error

echo.
echo ============================================================
echo SETUP COMPLETED SUCCESSFULLY
echo ============================================================
echo LabVIEW function: Open Virtual Environment Session
echo Virtual environment path: %VENV_DIR%
echo Python module path: %PROJECT_ROOT%labview_api.py
echo.
popd
pause
exit /b 0

:validate_existing_venv
if not exist "%VENV_PYTHON%" exit /b 1
"%VENV_PYTHON%" -c "import struct,sys; raise SystemExit(0 if sys.version_info[:2] == (3,10) and struct.calcsize('P') * 8 == 64 else 1)" >nul 2>&1
if errorlevel 1 exit /b 1
exit /b 0

:usage
echo Usage: setup_windows.bat [--recreate]
echo   no argument  Validate or create the environment.
echo   --recreate   Delete and rebuild the environment without prompting.
goto :failed_no_popd

:project_path_error
echo [ERROR] Cannot access the project directory: %PROJECT_ROOT%
goto :failed_no_popd

:missing_project_files
echo [ERROR] Required project files are missing.
echo Keep setup_windows.bat in the root of the complete Separator project.
goto :failed

:python_missing
echo [ERROR] CPython 3.10 x64 was not found through the Windows py launcher.
echo Install the official Python 3.10.11 x64 build on this target computer:
echo https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe
echo Then close this window and run setup_windows.bat again.
goto :failed

:python_bitness_error
echo [ERROR] Python 3.10 was found, but it is not 64-bit.
echo LabVIEW 2023 Q3 x64 requires Python x64.
goto :failed

:venv_remove_error
echo [ERROR] The old venv could not be removed.
echo Close LabVIEW and any Python process using: %VENV_DIR%
goto :failed

:venv_create_error
echo [ERROR] Python could not create the virtual environment.
goto :failed

:dependency_error
echo [ERROR] Dependency installation failed.
echo Check the internet connection, proxy settings and the pip error above.
goto :failed

:verification_error
echo [ERROR] The environment self-test failed. Review the error above.
goto :failed

:test_error
echo [ERROR] One or more detector unit tests failed. Review the output above.
goto :failed

:cancelled
echo [INFO] Setup cancelled. No environment was removed.
goto :failed

:failed
popd
:failed_no_popd
echo.
echo SETUP DID NOT COMPLETE.
pause
exit /b 1
