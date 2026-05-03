"""
Compiler driver — runs all three milestones on a source file.

Usage:
    python main.py <source-file>           # full pipeline
    python main.py <source-file> --tokens  # show tokens only
    python main.py <source-file> --ast     # show AST only
"""

import sys
from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError


def compile_source(source: str, show_tokens=True, show_ast=True, show_symbols=True):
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
    return True


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    path = sys.argv[1]
    flags = set(sys.argv[2:])
    show_tokens = '--ast' not in flags  # if user just wants AST, hide tokens
    show_ast = '--tokens' not in flags  # if user just wants tokens, hide AST

    with open(path) as f:
        source = f.read()

    print(f"\n>>> Compiling {path}\n")
    print("Source code:")
    for i, line in enumerate(source.splitlines(), 1):
        print(f"  {i:3d} | {line}")
    print()

    ok = compile_source(source, show_tokens=show_tokens, show_ast=show_ast)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
