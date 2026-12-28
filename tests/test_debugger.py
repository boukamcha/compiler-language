"""
Debugger tests.

Usage:
    python tests/test_debugger.py
"""

import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))

from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from codegen import compile_program
from debugger import Debugger, DebuggerConsole
from run_tests import compile_pipeline, run_program
from fuzz import ProgramGenerator

PROGRAM = """\
int double(int n) {
    int result;
    result = n * 2;
    return result;
}
int x;
x = double(4);
if x > 5 then {
    int x;
    x = 1;
}
print x;
"""


def compiled(source):
    tree = Parser(Lexer().tokenize(source)).parse()
    SemanticAnalyzer().analyze(tree)
    return compile_program(tree)


def equal(actual, expected):
    assert actual == expected, f"expected {expected!r}, got {actual!r}"


def lines_visited(debugger, move):
    lines = [debugger.line]
    while move() and lines[-1] is not None and not debugger.error:
        lines.append(debugger.line)
    return lines


def test_step_enters_functions():
    d = Debugger(compiled(PROGRAM))
    equal(lines_visited(d, d.step), [6, 7, 2, 3, 4, 8, 9, 10, 12, None])
    equal(d.output, [8])


def test_step_over_functions():
    d = Debugger(compiled(PROGRAM))
    equal(lines_visited(d, d.step_over), [6, 7, 8, 9, 10, 12, None])


def test_step_out_and_call_stack():
    d = Debugger(compiled(PROGRAM))
    for _ in range(3):
        d.step()
    equal(d.call_stack(), [('<main>', 7), ('double', 3)])
    equal(d.variables(), {'n': 4, 'result': None})
    d.step_out()
    equal((d.line, d.variables()), (8, {'x': 8}))


def test_inner_variable_hides_outer():
    d = Debugger(compiled(PROGRAM))
    d.breakpoints.add(10)
    d.resume()
    equal((d.line, d.variables()), (10, {'x': None}))
    d.step()
    equal((d.line, d.variables()), (12, {'x': 8}))


def test_breakpoint_in_loop():
    d = Debugger(compiled("int i;\ni = 0;\nwhile i < 3 {\n  i = i + 1;\n}\n"))
    d.breakpoints.add(4)
    seen = []
    while not d.finished:
        d.resume()
        seen.append((d.line, d.variables()['i']))
    equal(seen, [(4, 0), (4, 1), (4, 2), (None, 3)])


def test_crash_keeps_position():
    d = Debugger(compiled("int x;\nx = 0;\nif 1 == 1 then { x = 0; }\nx = 5 / x;\n"))
    d.resume()
    equal(d.error, "Line 4: division by zero")
    equal((d.line, d.variables()), (4, {'x': 0}))
    equal(d.step(), False)


def test_endless_loop_pauses():
    d = Debugger(compiled("while 1 == 1 { }\n"))
    d.MAX_INSTRUCTIONS = 1000
    equal(d.resume(), False)
    equal((d.line, d.finished), (1, False))


def test_console():
    commands = iter(['b 5', 'b 3', 'b x', 'c', 'n', 'what', 'o', 'c', 'n'])

    def read(_prompt):
        try:
            return next(commands)
        except StopIteration:
            raise EOFError

    shown = []
    console = DebuggerConsole(PROGRAM, compiled(PROGRAM), read, shown.append)
    equal(console.run(), True)
    text = '\n'.join(shown)
    for expected in [
        "No statement starts on line 5.",
        "Breakpoint added on line 3.",
        "No statement starts on line x.",
        ">*   3 |     result = n * 2;",
        "calls: <main> line 7 > double line 3",
        "  result = 8",
        "Unknown command. Type h for help.",
        "output: 8",
        "End of the program.",
        "The program has stopped. Type q to quit.",
    ]:
        assert expected in text, f"{expected!r} not displayed in:\n{text}"


def test_same_result_as_vm():
    """Stepping must never change what a program does."""
    sources = [ProgramGenerator(seed).program() for seed in range(300)]
    for path in glob.glob(os.path.join(HERE, '*.lang')):
        # endless recursion is correct but slow to step through
        if 'recursion' not in path:
            with open(path, encoding='utf-8') as f:
                sources.append(f.read())
    for source in sources:
        if compile_pipeline(source) != 'success':
            continue
        for name in ('step', 'step_over', 'resume'):
            d = Debugger(compiled(source))
            while getattr(d, name)() and not (d.finished or d.error):
                d.variables()
                d.call_stack()
            equal((d.output, d.error), run_program(source, 'vm'))


def main():
    tests = [(n, f) for n, f in globals().items() if n.startswith('test_')]
    failed = 0
    for name, test in tests:
        try:
            test()
            print(f"  ✓ {name}")
        except AssertionError as exc:
            print(f"  ✗ {name}: {exc}")
            failed += 1
    print(f"\n{len(tests) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
