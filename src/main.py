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

COMMAND_SIZE = 4
FIELD_B_SHIFT = 3
BYTE_ORDER = "little"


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


def command_to_bytes(command):
    """Переводит команду в 4 байта машинного кода.

    Поле A занимает младшие 3 бита, поле B идет сразу за ним.
    Байты записываются от младшего к старшему.
    Если поля B нет (команда чтения), оно считается нулем.

    Примеры:
        {"A": 3, "B": 390}  ->  0x33, 0x0C, 0x00, 0x00
        {"A": 6}            ->  0x06, 0x00, 0x00, 0x00
    """
    value = command["A"] | (command.get("B", 0) << FIELD_B_SHIFT)
    return value.to_bytes(COMMAND_SIZE, BYTE_ORDER)


def assemble(program):
    """Переводит список команд в машинный код (объект bytes).

    Пример:
        [{"A": 3, "B": 390}, {"A": 6}]  ->  8 байт (по 4 на команду)
    """
    return b"".join(command_to_bytes(command) for command in program)


def bytes_to_text(code):
    """Превращает машинный код в строки вида '0x33, 0x0C, 0x00, 0x00'.

    Одна строка соответствует одной команде.
    """
    lines = []
    for start in range(0, len(code), COMMAND_SIZE):
        chunk = code[start:start + COMMAND_SIZE]
        lines.append(", ".join(f"0x{byte:02X}" for byte in chunk))
    return lines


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
        main(["prog.asm", "out.bin", "--test"])  ->  байты команд, 0
        main(["нет_файла.asm", "out.bin"])       ->  печатает ошибку, 1
    """
    args = parse_args(argv)
    try:
        with open(args.source, encoding="utf-8") as file:
            code = assemble(parse_program(file.read()))
        with open(args.output, "wb") as file:
            file.write(code)
    except (OSError, ValueError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return EXIT_ERROR
    if args.test:
        print("\n".join(bytes_to_text(code)))
    print(f"Размер двоичного файла: {len(code)} байт")
    return 0


if __name__ == "__main__":
    sys.exit(main())