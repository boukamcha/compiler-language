"""
Compiler driver — checks a source file with all three milestones, then runs it.

Usage:
    python main.py <source-file>           # full pipeline, then run
    python main.py <source-file> --run     # program output only
    python main.py <source-file> --vm      # same, but run on the bytecode VM
    python main.py <source-file> --bytecode  # show bytecode, do not run
    python main.py <source-file> --debug   # run step by step
    python main.py <source-file> --tokens  # show tokens, do not run
    python main.py <source-file> --ast     # show AST, do not run
"""

import sys
from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError
from interpreter import Interpreter
from codegen import compile_program
from vm import VM
from debugger import DebuggerConsole
from runtime import RuntimeErrorInProgram


def compile_source(source: str, show_tokens=True, show_ast=True, show_symbols=True,
                   execute=True):
    print("=" * 60)
    print("STAGE 1 — Lexical Analysis")
    print("=" * 60)
    try:
        tokens = Lexer().tokenize(source)
    except LexerError as exc:
        print(f"[LEXER ERROR] {exc}")
        return False
    print(f"  {len(tokens)} tokens produced.")
    if show_tokens:
        print("  Tokens:")
        print(f"    {tokens}")

    print("\n" + "=" * 60)
    print("STAGE 2 — Syntax Analysis")
    print("=" * 60)
    try:
        tree = Parser(tokens).parse()
    except ParserError as exc:
        print(f"[PARSER ERROR] {exc}")
        return False
    print(f"  AST built: {len(tree.statements)} top-level statement(s).")
    if show_ast:
        print("  Tree:")
        for line in tree.pretty().splitlines():
            print("    " + line)

    print("\n" + "=" * 60)
    print("STAGE 3 — Semantic Analysis")
    print("=" * 60)
    try:
        symbols = SemanticAnalyzer().analyze(tree)
    except SemanticError as exc:
        print(f"[SEMANTIC ERROR] {exc}")
        return False
    print("  Program is semantically valid.")
    if show_symbols:
        print(f"  Symbol table: {symbols.flat()}")

    print("\n" + "=" * 60)
    print(" Compilation succeeded ".center(60, "="))
    print("=" * 60)

    if execute:
        print("\nProgram output:")
        try:
            Interpreter().run(tree)
        except RuntimeErrorInProgram as exc:
            print(f"[RUNTIME ERROR] {exc}")
            return False
    return True


def run_source(source: str, mode='--run'):
    """Check a program, then run it, debug it or show its bytecode."""
    try:
        tree = Parser(Lexer().tokenize(source)).parse()
        SemanticAnalyzer().analyze(tree)
        if mode == '--bytecode':
            print(compile_program(tree).listing())
        elif mode == '--debug':
            return DebuggerConsole(source, compile_program(tree)).run()
        elif mode == '--vm':
            VM().run(compile_program(tree))
        else:
            Interpreter().run(tree)
    except (LexerError, ParserError, SemanticError, RuntimeErrorInProgram) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return False
    return True


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    path = sys.argv[1]
    flags = set(sys.argv[2:])
    show_tokens = '--ast' not in flags  # if user just wants AST, hide tokens
    show_ast = '--tokens' not in flags  # if user just wants tokens, hide AST

    with open(path, encoding='utf-8') as f:
        source = f.read()

    for mode in ('--bytecode', '--debug', '--vm', '--run'):
        if mode in flags:
            sys.exit(0 if run_source(source, mode) else 1)

    print(f"\n>>> Compiling {path}\n")
    print("Source code:")
    for i, line in enumerate(source.splitlines(), 1):
        print(f"  {i:3d} | {line}")
    print()

    execute = not flags & {'--tokens', '--ast'}
    ok = compile_source(source, show_tokens=show_tokens, show_ast=show_ast,
                        execute=execute)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
