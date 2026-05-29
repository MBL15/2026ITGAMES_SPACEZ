"""Start web dashboard: python run_web.py (Python 3.10+)"""

import sys
from pathlib import Path

if sys.version_info < (3, 10):
    root = Path(__file__).resolve().parent
    venv_py = (
        root / ".venv" / "Scripts" / "python.exe"
        if sys.platform == "win32"
        else root / ".venv" / "bin" / "python"
    )
    print(
        "Ошибка: нужен Python 3.10 или новее.\n"
        f"Сейчас: {sys.version}\n"
        f"Исполняемый файл: {sys.executable}\n\n"
        f"Запустите: {venv_py} run_web.py\n"
        "или: start_web.bat / start_web.ps1",
        file=sys.stderr,
    )
    sys.exit(1)

import logging

import uvicorn

from bot.config import load_prepared_settings
from bot.logging_setup import setup_logging

if __name__ == "__main__":
    setup_logging()
    settings = load_prepared_settings(verify_bot=False)
    uvicorn.run(
        "bot.web.app:app",
        host=settings.web_host,
        port=settings.web_port,
        reload=False,
    )
