"""Ассемблер для учебной виртуальной машины (УВМ), вариант 16."""
import argparse
import sys

OP_WRITE = 0
OP_LOAD = 3
OP_BSWAP = 5
OP_READ = 6

MIN_VALUE = 0
MAX_CONST = 2 ** 22 - 1
MAX_ADDRESS = 2 ** 12 - 1

COMMENT_MARK = "#"
HEX_MARK = "0x"
HEX_BASE = 16
DEC_BASE = 10
EXIT_ERROR = 1


def to_number(text, name, maximum):
    """Переводит текст в число и проверяет, что оно от 0 до maximum.

    Число может быть десятичным (390) или шестнадцатеричным (0x186).

    Например,
        to_number("390", "константа", MAX_CONST)    ->  390
        to_number("0x186", "константа", MAX_CONST)  ->  390
        to_number("abc", "адрес", MAX_ADDRESS)      ->  ошибка
    """
    base = HEX_BASE if text.lower().startswith(HEX_MARK) else DEC_BASE
    try:
        value = int(text, base)
    except ValueError:
        raise ValueError(f"{name} '{text}' не является числом") from None
    if value < MIN_VALUE or value > maximum:
        raise ValueError(
            f"{name} {value} вне диапазона {MIN_VALUE}..{maximum}"
        )
    return value


def between(text, start, end):
    """Если text начинается с start и кончается на end, возвращает
    середину, иначе None.

    Например,
        between("mem[704]=acc", "mem[", "]=acc")  ->  "704"
        between("acc=390", "mem[", "]=acc")       ->  None
    """
    if text.startswith(start) and text.endswith(end):
        return text[len(start):len(text) - len(end)]
    return None


def parse_line(line):
    """Переводит одну строку программы в команду-словарь.

    Для пустой строки и комментария возвращает None.

    Примеры:
        "acc = 390"                  ->  {"A": 3, "B": 390}
        "acc = mem[acc]"             ->  {"A": 6}
        "mem[704] = acc"             ->  {"A": 0, "B": 704}
        "mem[acc] = bswap(mem[38])"  ->  {"A": 5, "B": 38}
        "# просто комментарий"       ->  None
    """
    code = line.split(COMMENT_MARK)[0]
    code = "".join(code.split())
    if not code:
        return None
    if code == "acc=mem[acc]":
        return {"A": OP_READ}
    text = between(code, "mem[acc]=bswap(mem[", "])")
    if text is not None:
        return {"A": OP_BSWAP, "B": to_number(text, "адрес", MAX_ADDRESS)}
    text = between(code, "mem[", "]=acc")
    if text is not None:
        return {"A": OP_WRITE, "B": to_number(text, "адрес", MAX_ADDRESS)}
    text = between(code, "acc=", "")
    if text is not None:
        return {"A": OP_LOAD, "B": to_number(text, "константа", MAX_CONST)}
    raise ValueError(f"неизвестная команда: {line.strip()}")


def parse_program(text):
    """Переводит весь текст программы в список команд.

    Пример:
        строки "acc = 390" и "acc = mem[acc]"
        ->  [{"A": 3, "B": 390}, {"A": 6}]
    """
    program = []
    for number, line in enumerate(text.splitlines(), start=1):
        try:
            command = parse_line(line)
        except ValueError as err:
            raise ValueError(f"строка {number}: {err}") from None
        if command is not None:
            program.append(command)
    return program


def command_to_text(command):
    """Превращает команду в текст вида 'A=3, B=390'.

    Примеры:
        {"A": 3, "B": 390}  ->  "A=3, B=390"
        {"A": 6}            ->  "A=6"
    """
    parts = []
    for name, value in command.items():
        parts.append(f"{name}={value}")
    return ", ".join(parts)


def parse_args(argv):
    """Разбирает аргументы командной строки."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("source", help="файл с текстом программы")
    parser.add_argument("output", help="двоичный файл-результат")
    parser.add_argument("--test", action="store_true",
                        help="режим тестирования: показать команды")
    return parser.parse_args(argv)


def main(argv=None):
    """Запускает ассемблер и возвращает код завершения.

    Примеры:
        main(["prog.asm", "out.bin", "--test"])  ->  печатает команды, 0
        main(["нет_файла.asm", "out.bin"])       ->  печатает ошибку, 1
    """
    args = parse_args(argv)
    try:
        with open(args.source, encoding="utf-8") as file:
            program = parse_program(file.read())
    except (OSError, ValueError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return EXIT_ERROR
    if args.test:
        for command in program:
            print(command_to_text(command))
    else:
        print(f"Ассемблировано команд: {len(program)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
