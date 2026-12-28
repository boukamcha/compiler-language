"""
Automated test runner — verifies that each test file fails (or succeeds)
at the expected compiler stage, and that programs print the right output.
"""

import os
import sys

# allow running from the tests directory
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from lexer import Lexer, LexerError
from parser import Parser, ParserError
from semantic import SemanticAnalyzer, SemanticError
from interpreter import Interpreter
from codegen import compile_program
from vm import VM
from runtime import RuntimeErrorInProgram


# Each entry: (filename, expected_outcome)
EXPECTATIONS = [
    ('test_valid.lang',        'success'),
    ('test_if_only.lang',      'success'),
    ('test_nested_if.lang',    'success'),
    ('test_precedence.lang',   'success'),
    ('test_print.lang',        'success'),
    ('test_lex_error.lang',    'lex'),
    ('test_syntax_error.lang', 'syntax'),
    ('test_type_error.lang',   'semantic'),
    ('test_undeclared.lang',   'semantic'),
    ('test_mixed_types.lang',  'semantic'),
    ('test_print_syntax_error.lang', 'syntax'),
    ('test_print_undeclared.lang',   'semantic'),
    ('test_while.lang',              'success'),
    ('test_while_syntax_error.lang', 'syntax'),
    ('test_while_scope.lang',        'semantic'),
    ('test_functions.lang',          'success'),
    ('test_function_errors.lang',    'semantic'),
    ('test_function_nested.lang',    'syntax'),
]

# Each entry: (filename, printed values, runtime error message or None)
RUN_EXPECTATIONS = [
    ('test_print.lang', [5, 11, 'Hello Alice', 'big'], None),
    ('test_run.lang', [14, 20, 3, -3, 'else', 2, 1, 'equal'], None),
    ('test_while.lang', [1, 2, 3, 'never ran', 120, 11, 12, 21, 22, 1, 1], None),
    ('test_functions.lang',
     [5, 120, 55, 'Hello Bob', 1, 0, 'called', 10, 7, 3, 1000], None),
    ('test_function_recursion.lang', ['start'],
     "Line 2: too many nested calls to 'forever'"),
    ('test_bytecode.lang', ['zero', 1], None),
    ('test_run_div_zero.lang', ['before'], 'Line 4: division by zero'),
    ('test_run_no_value.lang', [], "Line 2: variable 'x' has no value yet"),
]

# Each entry: (filename, exact semantic error messages)
ERROR_EXPECTATIONS = [
    ('test_function_errors.lang', [
        "Line 35: function 'twice' already defined",
        "Line 6: variable 'outside' used before declaration in function "
        "'uses_outside' (functions only see their own variables)",
        "Line 9: function 'maybe' can end without returning a value",
        "Line 13: function 'loop' can end without returning a value",
        "Line 18: function 'wrong_type' must return int, not string",
        "Line 22: variable 'a' already declared in this scope",
        "Line 30: function 'twice' expects 1 argument(s), got 2",
        "Line 31: argument 'n' of 'twice' must be int, not string",
        "Line 32: function 'missing' is not defined",
        "Line 33: type mismatch — cannot assign int to string variable 's'",
        "Line 34: 'return' outside a function",
    ]),
]


def semantic_errors(source):
    """Return the list of semantic errors in a program."""
    analyzer = SemanticAnalyzer()
    try:
        analyzer.analyze(Parser(Lexer().tokenize(source)).parse())
    except SemanticError:
        pass
    return analyzer.errors


# Bytecode expected for test_bytecode.lang (covers loops, if/else and calls)
EXPECTED_BYTECODE = """\
<main>:
   0  CLEAR 0 (i)
   1  PUSH 0
   2  STORE 0 (i)
   3  LOAD 0 (i)
   4  PUSH 2
   5  LESS
   6  JUMP_IF_FALSE 15
   7  LOAD 0 (i)
   8  CALL show
   9  POP
  10  LOAD 0 (i)
  11  PUSH 1
  12  ADD
  13  STORE 0 (i)
  14  JUMP 3
  15  HALT

show:
   0  LOAD 0 (n)
   1  PUSH 0
   2  EQUAL
   3  JUMP_IF_FALSE 7
   4  PUSH "zero"
   5  PRINT
   6  JUMP 9
   7  LOAD 0 (n)
   8  PRINT
   9  PUSH 0
  10  RETURN"""


def run_program(source, engine):
    """Run a valid program on the 'interpreter' or the 'vm'.

    Returns (printed values, runtime error or None).
    """
    tree = Parser(Lexer().tokenize(source)).parse()
    SemanticAnalyzer().analyze(tree)
    printed = []
    try:
        if engine == 'vm':
            VM(output=printed.append).run(compile_program(tree))
        else:
            Interpreter(output=printed.append).run(tree)
    except RuntimeErrorInProgram as exc:
        return printed, str(exc)
    return printed, None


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

    print("\nRunning programs:")
    for fname, expected_output, expected_error in RUN_EXPECTATIONS:
        with open(os.path.join(here, fname)) as f:
            source = f.read()
        for engine in ('interpreter', 'vm'):
            actual = run_program(source, engine)
            if actual == (expected_output, expected_error):
                print(f"  ✓ {fname:30s}  {engine}")
                passed += 1
            else:
                print(f"  ✗ {fname:30s}  {engine}")
                print(f"      expected: {(expected_output, expected_error)}")
                print(f"      got:      {actual}")
                failed += 1

    print("\nBytecode:")
    with open(os.path.join(here, 'test_bytecode.lang')) as f:
        tree = Parser(Lexer().tokenize(f.read())).parse()
    SemanticAnalyzer().analyze(tree)
    actual = compile_program(tree).listing()
    if actual == EXPECTED_BYTECODE:
        print("  ✓ test_bytecode.lang")
        passed += 1
    else:
        print("  ✗ test_bytecode.lang, got:")
        print(actual)
        failed += 1

    print("\nError messages:")
    for fname, expected in ERROR_EXPECTATIONS:
        with open(os.path.join(here, fname)) as f:
            actual = semantic_errors(f.read())
        if actual == expected:
            print(f"  ✓ {fname}")
            passed += 1
        else:
            print(f"  ✗ {fname}")
            print("      expected: " + "\n                ".join(expected))
            print("      got:      " + "\n                ".join(actual))
            failed += 1

    print()
    print(f"{passed} passed, {failed} failed")
    sys.exit(0 if failed == 0 else 1)


if __name__ == '__main__':
    main()
