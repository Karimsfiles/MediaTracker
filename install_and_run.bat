@echo off
echo Установка и запуск Медиа-Трекера
echo.

REM Создаем виртуальное окружение
python -m venv venv
call venv\Scripts\activate

REM Устанавливаем зависимости
pip install Pillow

REM Запускаем приложение
python media_tracker.py

pause