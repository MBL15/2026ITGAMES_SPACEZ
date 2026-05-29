"""Start web dashboard: python run_web.py (Python 3.10+; use .venv\\Scripts\\python.exe)"""

import sys

if sys.version_info < (3, 10):
    print(
        "Ошибка: нужен Python 3.10 или новее.\n"
        f"Сейчас: {sys.version}\n"
        f"Исполняемый файл: {sys.executable}\n\n"
        "Запустите так:\n"
        r"  D:\TrueConfProject\.venv\Scripts\python.exe run_web.py\n"
        "или дважды щёлкните start_web.bat",
        file=sys.stderr,
    )
    sys.exit(1)

import logging

import uvicorn

from bot.config import load_settings
from bot.logging_setup import setup_logging

if __name__ == "__main__":
    setup_logging()
    settings = load_settings()
    uvicorn.run(
        "bot.web.app:app",
        host=settings.web_host,
        port=settings.web_port,
        reload=False,
    )
