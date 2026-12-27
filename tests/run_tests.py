"""
Automated test runner — verifies that each test file fails (or succeeds)
at the expected compiler stage.
"""

import os
import sys

# allow running from the tests directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError


# Each entry: (filename, expected_outcome)
EXPECTATIONS = [
    ('test_valid.lang',        'success'),
    ('test_if_only.lang',      'success'),
    ('test_nested_if.lang',    'success'),
    ('test_precedence.lang',   'success'),
    ('test_lex_error.lang',    'lex'),
    ('test_syntax_error.lang', 'syntax'),
    ('test_type_error.lang',   'semantic'),
    ('test_undeclared.lang',   'semantic'),
    ('test_mixed_types.lang',  'semantic'),
]


def compile_pipeline(source):
    """Run the full pipeline; return outcome string."""
    try:
        tokens = Lexer().tokenize(source)
    except LexerError:
        return 'lex'
    try:
        tree = Parser(tokens).parse()
    except ParserError:
        return 'syntax'
    try:
        SemanticAnalyzer().analyze(tree)
    except SemanticError:
        return 'semantic'
    return 'success'


def main():
    here = os.path.dirname(__file__)
    passed = 0
    failed = 0
    for fname, expected in EXPECTATIONS:
        path = os.path.join(here, fname)
        with open(path) as f:
            source = f.read()
        actual = compile_pipeline(source)
        ok = actual == expected
        mark = '✓' if ok else '✗'
        print(f"  {mark} {fname:30s}  expected={expected:9s}  got={actual}")
        if ok:
            passed += 1
        else:
            failed += 1

    print()
    print(f"{passed} passed, {failed} failed")
    sys.exit(0 if failed == 0 else 1)


if __name__ == '__main__':
    main()
