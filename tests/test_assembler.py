"""Тесты ассемблера УВМ."""
import os
import subprocess
import sys
import tempfile
import unittest

SRC_DIR = os.path.join(os.path.dirname(__file__), os.pardir, "src")
sys.path.insert(0, os.path.abspath(SRC_DIR))

from main import (MAX_ADDRESS, MAX_CONST, assemble, bytes_to_text,
                  parse_program)

TESTS_DIR = os.path.dirname(__file__)
SPEC_FILE = os.path.join(TESTS_DIR, "programs", "spec_tests.asm")
MAIN_FILE = os.path.join(TESTS_DIR, os.pardir, "src", "main.py")


class SpecTests(unittest.TestCase):
    """Тесты из спецификации УВМ."""

    def test_load_constant(self):
        """Загрузка константы: A=3, B=390."""
        result = parse_program("acc = 390")
        self.assertEqual(result, [{"A": 3, "B": 390}])

    def test_read_memory(self):
        """Чтение из памяти: A=6."""
        result = parse_program("acc = mem[acc]")
        self.assertEqual(result, [{"A": 6}])

    def test_write_memory(self):
        """Запись в память: A=0, B=704."""
        result = parse_program("mem[704] = acc")
        self.assertEqual(result, [{"A": 0, "B": 704}])

    def test_bswap(self):
        """Команда bswap(): A=5, B=38."""
        result = parse_program("mem[acc] = bswap(mem[38])")
        self.assertEqual(result, [{"A": 5, "B": 38}])

    def test_machine_code(self):
        """Байты команд совпадают с тестами из спецификации."""
        cases = [
            ("acc = 390", "0x33, 0x0C, 0x00, 0x00"),
            ("acc = mem[acc]", "0x06, 0x00, 0x00, 0x00"),
            ("mem[704] = acc", "0x00, 0x16, 0x00, 0x00"),
            ("mem[acc] = bswap(mem[38])", "0x35, 0x01, 0x00, 0x00"),
        ]
        for source, expected in cases:
            code = assemble(parse_program(source))
            self.assertEqual(bytes_to_text(code), [expected])

    def test_command_size(self):
        """Каждая команда занимает 4 байта."""
        code = assemble(parse_program("acc = 1\nacc = mem[acc]"))
        self.assertEqual(len(code), 8)

    def test_max_values_machine_code(self):
        """Наибольшие значения полей помещаются в 4 байта."""
        code = assemble(parse_program(f"acc = {MAX_CONST}"))
        self.assertEqual(bytes_to_text(code), ["0xFB, 0xFF, 0xFF, 0x01"])

    def test_spec_file(self):
        """Файл spec_tests.asm содержит все тесты спецификации."""
        with open(SPEC_FILE, encoding="utf-8") as file:
            result = parse_program(file.read())
        self.assertEqual(result, [
            {"A": 3, "B": 390},
            {"A": 6},
            {"A": 0, "B": 704},
            {"A": 5, "B": 38},
        ])


class SyntaxTests(unittest.TestCase):
    """Правила записи программы."""

    def test_comments_and_empty_lines(self):
        """Комментарии и пустые строки пропускаются."""
        result = parse_program("# текст\n\nacc = 1  # еще текст\n")
        self.assertEqual(result, [{"A": 3, "B": 1}])

    def test_hex_number(self):
        """Число можно писать в шестнадцатеричном виде."""
        result = parse_program("acc = 0x186")
        self.assertEqual(result, [{"A": 3, "B": 390}])

    def test_leading_zero(self):
        """Число с нулями в начале читается как десятичное."""
        result = parse_program("acc = 010")
        self.assertEqual(result, [{"A": 3, "B": 10}])

    def test_max_values(self):
        """Наибольшие допустимые значения принимаются."""
        result = parse_program(f"acc = {MAX_CONST}\nmem[{MAX_ADDRESS}] = acc")
        self.assertEqual(result[0]["B"], MAX_CONST)
        self.assertEqual(result[1]["B"], MAX_ADDRESS)


class ErrorTests(unittest.TestCase):
    """Ошибки в программе."""

    def check_error(self, source, fragment):
        """Проверяет, что программа дает ошибку с нужным текстом."""
        with self.assertRaises(ValueError) as context:
            parse_program(source)
        self.assertIn(fragment, str(context.exception))

    def test_unknown_command(self):
        """Неизвестная команда."""
        self.check_error("jump 5", "неизвестная команда")

    def test_not_a_number(self):
        """Вместо числа текст."""
        self.check_error("acc = abc", "не является числом")

    def test_binary_number_not_allowed(self):
        """Двоичная запись 0b101 не поддерживается."""
        self.check_error("acc = 0b101", "не является числом")

    def test_constant_too_big(self):
        """Константа больше 22 бит."""
        self.check_error(f"acc = {MAX_CONST + 1}", "вне диапазона")

    def test_negative_constant(self):
        """Отрицательная константа."""
        self.check_error("acc = -1", "вне диапазона")

    def test_address_too_big(self):
        """Адрес больше 12 бит."""
        self.check_error(f"mem[{MAX_ADDRESS + 1}] = acc", "вне диапазона")

    def test_line_number(self):
        """В ошибке указан номер строки."""
        self.check_error("acc = 1\n\nfoo", "строка 3")


class CommandLineTests(unittest.TestCase):
    """Запуск программы из командной строки."""

    def run_main(self, *args):
        """Запускает src/main.py и возвращает результат."""
        command = [sys.executable, MAIN_FILE, *args]
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(command, capture_output=True, env=env)

    def test_test_mode(self):
        """Режим --test печатает байты команд и размер файла."""
        with tempfile.TemporaryDirectory() as folder:
            output = os.path.join(folder, "out.bin")
            result = self.run_main(SPEC_FILE, output, "--test")
        lines = result.stdout.decode("utf-8").splitlines()
        self.assertEqual(lines, [
            "0x33, 0x0C, 0x00, 0x00",
            "0x06, 0x00, 0x00, 0x00",
            "0x00, 0x16, 0x00, 0x00",
            "0x35, 0x01, 0x00, 0x00",
            "Размер двоичного файла: 16 байт",
        ])

    def test_binary_file(self):
        """Результат записывается в двоичный файл."""
        with tempfile.TemporaryDirectory() as folder:
            output = os.path.join(folder, "out.bin")
            result = self.run_main(SPEC_FILE, output)
            with open(output, "rb") as file:
                data = file.read()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(data), 16)
        self.assertEqual(data[:4], bytes([0x33, 0x0C, 0x00, 0x00]))

    def test_size_message(self):
        """Без --test печатается только размер файла в байтах."""
        with tempfile.TemporaryDirectory() as folder:
            output = os.path.join(folder, "out.bin")
            result = self.run_main(SPEC_FILE, output)
        text = result.stdout.decode("utf-8").strip()
        self.assertEqual(text, "Размер двоичного файла: 16 байт")

    def test_missing_file(self):
        """Если файла нет, программа завершается с ошибкой."""
        result = self.run_main("no_such_file.asm", "out.bin")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()