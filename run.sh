#!/bin/bash

echo "Тест 1: Все четыре команды УВМ (режим тестирования)"
echo "Программа tests/programs/spec_tests.asm:"
cat tests/programs/spec_tests.asm
echo '$ python src/main.py tests/programs/spec_tests.asm out.bin --test'
python src/main.py tests/programs/spec_tests.asm out.bin --test

echo ""
echo "Тест 2: Та же программа без режима тестирования"
echo '$ python src/main.py tests/programs/spec_tests.asm out.bin'
python src/main.py tests/programs/spec_tests.asm out.bin

echo ""
echo "Тест 3: Содержимое двоичного файла out.bin"
echo '$ python -c "print(open(...).read().hex(...))"'
python -c "print(open('out.bin', 'rb').read().hex(' '))"

echo ""
echo "Тест 4: Ошибка - файл не найден"
echo '$ python src/main.py no_such_file.asm out.bin --test'
python src/main.py no_such_file.asm out.bin --test

echo ""
echo "Тест 5: Ошибка - неизвестная команда"
echo "Программа tests/programs/bad_command.asm:"
cat tests/programs/bad_command.asm
echo '$ python src/main.py tests/programs/bad_command.asm out.bin --test'
python src/main.py tests/programs/bad_command.asm out.bin --test

echo ""
echo "Тест 6: Ошибка - число не помещается в поле команды"
echo "Программа tests/programs/too_big.asm:"
cat tests/programs/too_big.asm
echo '$ python src/main.py tests/programs/too_big.asm out.bin --test'
python src/main.py tests/programs/too_big.asm out.bin --test

echo ""
echo "Тест 7: Автоматические тесты"
echo '$ python -m unittest discover -s tests'
python -m unittest discover -s tests