"""
Rules shared by the two ways of running a program (interpreter.py and vm.py),
so that both behave in exactly the same way.
"""


class RuntimeErrorInProgram(Exception):
    """An error in the user's program that only shows up while it runs."""


def divide(left, right, line):
    """Integer division that drops the fraction, as in C (-7 / 2 = -3)."""
    if right == 0:
        raise RuntimeErrorInProgram(f"Line {line}: division by zero")
    quotient = abs(left) // abs(right)
    return quotient if (left < 0) == (right < 0) else -quotient
