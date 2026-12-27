"""
Milestone 2 — Syntax Analyzer (Parser)
======================================

Recursive-descent parser. Consumes the token list produced by the lexer
and builds an Abstract Syntax Tree (AST) using the classes in `ast_nodes`.

------------------------------------------------------------------
Grammar (BNF) — combines the language features described in 2.1
                with the conditional-control example from 1.1.
------------------------------------------------------------------

<program>      ::= <statement>*

<statement>    ::= <declaration>
                 | <assignment>
                 | <if_statement>
                 | <print_statement>
                 | <while_statement>

<declaration>  ::= <type> <id> ";"
<type>         ::= "int" | "string"

<assignment>   ::= <id> "=" <expression> ";"

<if_statement> ::= "if" <condition> "then" "{" <statement>* "}"
                   ( "else" "{" <statement>* "}" )?

<print_statement> ::= "print" <expression> ";"

<while_statement> ::= "while" <condition> "{" <statement>* "}"

<condition>    ::= <expression> <comp_op> <expression>
<comp_op>      ::= ">" | "<" | "==" | "!=" | ">=" | "<="

<expression>   ::= <term> ( ("+" | "-") <term> )*
<term>         ::= <factor> ( ("*" | "/") <factor> )*
<factor>       ::= <id>
                 | <num>
                 | <string>
                 | "(" <expression> ")"
"""

from ast_nodes import (
    Program, Declaration, Assignment, IfStatement, PrintStatement,
    WhileStatement,
    BinaryOp, Identifier, Number, StringLiteral,
)


# ---------------------------------------------------------------------------
class ParserError(Exception):
    pass


# ---------------------------------------------------------------------------
class Parser:
    """Recursive-descent parser."""

    COMP_OPS = {'>', '<', '==', '!=', '>=', '<='}

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ------------------------------------------------------------------ utils
    def _peek(self, offset=0):
        i = self.pos + offset
        return self.tokens[i] if i < len(self.tokens) else None

    def _advance(self):
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _check(self, type_, value=None):
        tok = self._peek()
        if tok is None:
            return False
        if tok.type != type_:
            return False
        return value is None or tok.value == value

    def _expect(self, type_, value=None):
        tok = self._peek()
        if tok is None:
            raise ParserError(
                f"Unexpected end of input; expected {value or type_}"
            )
        if tok.type != type_ or (value is not None and tok.value != value):
            raise ParserError(
                f"Syntax error at line {tok.line}, col {tok.column}: "
                f"expected {value or type_!r}, got {tok.value!r}"
            )
        return self._advance()

    # ----------------------------------------------------------- entry point
    def parse(self):
        statements = []
        while self.pos < len(self.tokens):
            statements.append(self._statement())
        return Program(statements)

    # ----------------------------------------------------------- statements
    def _statement(self):
        tok = self._peek()
        if tok is None:
            raise ParserError("Unexpected end of input")

        # declaration: int / string
        if tok.type == 'KW' and tok.value in ('int', 'string'):
            return self._declaration()

        # if-statement
        if tok.type == 'KW' and tok.value == 'if':
            return self._if_statement()

        # print-statement: print expr ;
        if tok.type == 'KW' and tok.value == 'print':
            return self._print_statement()

        # while-statement
        if tok.type == 'KW' and tok.value == 'while':
            return self._while_statement()

        # assignment: id = expr ;
        if tok.type == 'ID':
            return self._assignment()

        raise ParserError(
            f"Syntax error at line {tok.line}, col {tok.column}: "
            f"unexpected token {tok.value!r}"
        )

    def _declaration(self):
        type_tok = self._advance()                    # int / string
        name_tok = self._expect('ID')
        self._expect('OP', ';')
        return Declaration(type_tok.value, name_tok.value, line=type_tok.line)

    def _assignment(self):
        name_tok = self._advance()                    # identifier
        self._expect('OP', '=')
        expr = self._expression()
        self._expect('OP', ';')
        return Assignment(name_tok.value, expr, line=name_tok.line)

    def _if_statement(self):
        if_tok = self._advance()                      # 'if'
        condition = self._condition()
        self._expect('KW', 'then')
        then_branch = self._block()

        else_branch = None
        if self._check('KW', 'else'):
            self._advance()                           # 'else'
            else_branch = self._block()

        return IfStatement(condition, then_branch, else_branch, line=if_tok.line)

    def _while_statement(self):
        while_tok = self._advance()                   # 'while'
        condition = self._condition()
        body = self._block()
        return WhileStatement(condition, body, line=while_tok.line)

    def _block(self):
        """Parse '{' statement* '}' and return the list of statements."""
        self._expect('OP', '{')
        statements = []
        while not self._check('OP', '}'):
            statements.append(self._statement())
        self._expect('OP', '}')
        return statements

    def _print_statement(self):
        print_tok = self._advance()                   # 'print'
        expr = self._expression()
        self._expect('OP', ';')
        return PrintStatement(expr, line=print_tok.line)

    # ----------------------------------------------------------- expressions
    def _condition(self):
        left = self._expression()
        tok = self._peek()
        if tok is None or tok.type != 'OP' or tok.value not in self.COMP_OPS:
            raise ParserError(
                f"Expected comparison operator in condition at line "
                f"{tok.line if tok else '?'}"
            )
        op = self._advance().value
        right = self._expression()
        return BinaryOp(op, left, right, line=left.line)

    def _expression(self):
        """expression ::= term (('+' | '-') term)*"""
        node = self._term()
        while self._check('OP', '+') or self._check('OP', '-'):
            op = self._advance().value
            right = self._term()
            node = BinaryOp(op, node, right, line=node.line)
        return node

    def _term(self):
        """term ::= factor (('*' | '/') factor)*"""
        node = self._factor()
        while self._check('OP', '*') or self._check('OP', '/'):
            op = self._advance().value
            right = self._factor()
            node = BinaryOp(op, node, right, line=node.line)
        return node

    def _factor(self):
        tok = self._peek()
        if tok is None:
            raise ParserError("Unexpected end of input in expression")

        if tok.type == 'NUM':
            self._advance()
            return Number(tok.value, line=tok.line)

        if tok.type == 'STR':
            self._advance()
            return StringLiteral(tok.value, line=tok.line)

        if tok.type == 'ID':
            self._advance()
            return Identifier(tok.value, line=tok.line)

        if tok.type == 'OP' and tok.value == '(':
            self._advance()
            expr = self._expression()
            self._expect('OP', ')')
            return expr

        raise ParserError(
            f"Syntax error at line {tok.line}, col {tok.column}: "
            f"unexpected token {tok.value!r} in expression"
        )


# ---------------------------------------------------------------------------
def parse(tokens):
    """Module-level helper."""
    return Parser(tokens).parse()


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    from lexer import tokenize

    src = """
    int x;
    string name;
    x = 5 + 2 * 3;
    name = "Alice";
    if x > 10 then {
        x = x - 1;
    } else {
        x = x + 1;
    }
    """
    tokens = tokenize(src)
    tree = parse(tokens)
    print(tree.pretty())
