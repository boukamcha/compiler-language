"""
Milestone 1 — Lexical Analyzer (Scanner)
========================================
Reads raw source code and produces a stream of tokens.

Token types:
    KW      — keywords  (int, string, if, then, else, print, while, return)
    ID      — identifiers (variable names)
    NUM     — integer literals
    STR     — string literals
    OP      — operators and punctuation (+, -, *, /, =, >, <, ==, !=, >=, <=, (, ), {, }, ;, ,)

Implementation: regex-based scanning with the `re` module.
"""

import re


# ---------------------------------------------------------------------------
# Token class
# ---------------------------------------------------------------------------
class Token:
    """A single lexical token."""

    def __init__(self, type_, value, line, column):
        self.type = type_         # 'KW', 'ID', 'NUM', 'STR', 'OP'
        self.value = value        # the actual lexeme
        self.line = line          # line number (1-indexed)
        self.column = column      # column number (1-indexed)

    def __repr__(self):
        # Pretty form so that tests look like the project description
        if self.type == 'ID':
            return f"ID('{self.value}')"
        if self.type == 'NUM':
            return f"NUM({self.value})"
        if self.type == 'STR':
            return f'STR("{self.value}")'
        if self.type == 'KW':
            return f"KW('{self.value}')"
        # operators printed as their literal symbol
        return f"'{self.value}'"

    def __eq__(self, other):
        return (isinstance(other, Token)
                and self.type == other.type
                and self.value == other.value)


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------
class LexerError(Exception):
    pass


class Lexer:
    """Converts a source string into a list of Tokens."""

    KEYWORDS = {'int', 'string', 'if', 'then', 'else', 'print', 'while', 'return'}

    # Order matters: COMMENT before OP (so // beats /), longer operators
    # (==, !=, >=, <=) before single-char ones.
    TOKEN_SPEC = [
        ('COMMENT', r'//[^\n]*'),                  # line comments (bonus)
        ('NUM',     r'\d+'),                       # integer literal
        ('STR',     r'"[^"\n]*"'),                 # string literal
        ('ID',      r'[A-Za-z_][A-Za-z0-9_]*'),    # identifier or keyword
        ('OP',      r'==|!=|>=|<=|[+\-*/=><(){};,]'),  # operators / punctuation
        ('NEWLINE', r'\n'),                        # newline -> track line number
        ('SKIP',    r'[ \t]+'),                    # whitespace
        ('MISMATCH', r'.'),                        # any other char -> error
    ]

    def __init__(self):
        # Combine specs into one master regex with named groups.
        master_pattern = '|'.join(
            f'(?P<{name}>{pattern})' for name, pattern in self.TOKEN_SPEC
        )
        self._regex = re.compile(master_pattern)

    # ------------------------------------------------------------------
    def tokenize(self, source: str):
        tokens = []
        line_num = 1
        line_start = 0

        for match in self._regex.finditer(source):
            kind = match.lastgroup
            value = match.group()
            column = match.start() - line_start + 1

            if kind == 'NUM':
                tokens.append(Token('NUM', int(value), line_num, column))

            elif kind == 'STR':
                # strip the surrounding quotes
                tokens.append(Token('STR', value[1:-1], line_num, column))

            elif kind == 'ID':
                if value in self.KEYWORDS:
                    tokens.append(Token('KW', value, line_num, column))
                else:
                    tokens.append(Token('ID', value, line_num, column))

            elif kind == 'OP':
                tokens.append(Token('OP', value, line_num, column))

            elif kind == 'NEWLINE':
                line_num += 1
                line_start = match.end()

            elif kind in ('SKIP', 'COMMENT'):
                continue

            elif kind == 'MISMATCH':
                raise LexerError(
                    f"Unexpected character {value!r} at line {line_num}, col {column}"
                )

        return tokens


# ---------------------------------------------------------------------------
# Convenience function
# ---------------------------------------------------------------------------
def tokenize(source: str):
    """Module-level helper so callers can do `from lexer import tokenize`."""
    return Lexer().tokenize(source)


# ---------------------------------------------------------------------------
# Demo / smoke test
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    samples = [
        'x = 5 + 2;',
        'z = x * (y - 3);',
        'if a > b then { a = a + 1; } else { b = b - 1; }',
        'string name; name = "Alice";',
    ]
    lex = Lexer()
    for src in samples:
        print(f"INPUT : {src}")
        print(f"OUTPUT: {lex.tokenize(src)}\n")
