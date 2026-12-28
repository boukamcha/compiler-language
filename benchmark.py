"""
Benchmark — times the same programs on the interpreter and on the VM.

Usage:
    python benchmark.py

The two engines take turns, so that other activity on the computer affects
both, and the best time of each is kept. The VM's time includes compiling to
bytecode; lexing, parsing and checking are the same for both and not included.
"""

import time

from lexer import Lexer
from parser import Parser
from semantic import SemanticAnalyzer
from interpreter import Interpreter
from codegen import compile_program
from vm import VM

RUNS = 9

PROGRAMS = {
    'loop (100,000 iterations)': """
        int i;
        int sum;
        i = 0;
        sum = 0;
        while i < 100000 {
            sum = sum + i * 2;
            i = i + 1;
        }
        print sum;
    """,
    'recursive fib(22)': """
        int fib(int n) {
            if n < 2 then { return n; }
            return fib(n - 1) + fib(n - 2);
        }
        print fib(22);
    """,
}


def timed(run):
    """Return (time in seconds, printed values)."""
    printed = []
    start = time.perf_counter()
    run(printed.append)
    return time.perf_counter() - start, printed


def main():
    print(f"{'program':28s} {'interpreter':>12s} {'VM':>10s} {'speedup':>9s}")
    for name, source in PROGRAMS.items():
        tree = Parser(Lexer().tokenize(source)).parse()
        SemanticAnalyzer().analyze(tree)
        slow = fast = float('inf')
        for _ in range(RUNS):
            seconds, expected = timed(lambda out: Interpreter(out).run(tree))
            slow = min(slow, seconds)
            seconds, actual = timed(lambda out: VM(out).run(compile_program(tree)))
            fast = min(fast, seconds)
            assert actual == expected, f"different results for {name}"
        print(f"{name:28s} {slow:10.3f} s {fast:8.3f} s {slow / fast:8.2f}x")


if __name__ == '__main__':
    main()
