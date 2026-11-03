@echo off
rem I run the tests under both Pythons this machine has before every pull request:
rem "py" is the one a double-click uses, "python" is the hermes venv (see the vault,
rem "python is not py on this machine"). Either one red stops here with exit code 1.
cd /d "%~dp0.."
py -m pytest -q -p no:cacheprovider || exit /b 1
python -m pytest -q -p no:cacheprovider || exit /b 1
echo Tudo verde nos dois Pythons.
