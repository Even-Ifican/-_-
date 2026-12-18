#!/usr/bin/env bash

cd "$(dirname "$0")" || exit 1

echo "=========================================="
echo "       ТРАНСЛЯТОР КОНФИГУРАЦИЙ"
echo "              ВАРИАНТ 14"
echo "=========================================="

# Выбираем Python из виртуального окружения PyCharm
if [ -x ".venv/Scripts/python.exe" ]; then
    PYTHON="./.venv/Scripts/python.exe"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
else
    echo "ОШИБКА: Python не найден!"
    read -r -p "Нажмите Enter для выхода..."
    exit 1
fi

echo ""
echo "Используется Python: $PYTHON"

# Проверяем библиотеку Lark
if ! "$PYTHON" -c "import lark" 2>/dev/null; then
    echo "Устанавливаем необходимые зависимости..."
    "$PYTHON" -m pip install -r requirements.txt
fi

SUCCESS=0
FAILED=0

for name in monitoring server store
do
    echo ""
    echo "------------------------------------------"
    echo "Обработка: $name.conf"
    echo "------------------------------------------"

    INPUT="examples/$name.conf"
    OUTPUT="$name.toml"

    if [ ! -f "$INPUT" ]; then
        echo "ОШИБКА: файл $INPUT не найден!"
        FAILED=$((FAILED + 1))
        continue
    fi

    echo "Входной файл: $INPUT"
    echo "Выходной файл: $OUTPUT"

    if "$PYTHON" -u src/main.py "$OUTPUT" < "$INPUT"; then
        echo ""
        echo "[УСПЕХ] Файл обработан!"

        echo ""
        echo "Результат преобразования:"
        echo "------------------------------------------"
        cat "$OUTPUT"
        echo ""
        SUCCESS=$((SUCCESS + 1))
    else
        echo ""
        echo "[ОШИБКА] Не удалось обработать $INPUT"
        FAILED=$((FAILED + 1))
    fi
done

echo ""
echo "=========================================="
echo "          ИТОГИ ДЕМОНСТРАЦИИ"
echo "=========================================="
echo "Успешно обработано: $SUCCESS"
echo "Ошибок: $FAILED"
echo "=========================================="

read -r -p "Нажмите Enter для выхода..."
