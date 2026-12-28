"""
Milestone 2 — Syntax Analyzer (Parser)
======================================

Recursive-descent parser. Consumes the token list produced by the lexer
and builds an Abstract Syntax Tree (AST) using the classes in `ast_nodes`.

------------------------------------------------------------------
Grammar (BNF) — combines the language features described in 2.1
                with the conditional-control example from 1.1.
------------------------------------------------------------------

<program>      ::= ( <function> | <statement> )*

<function>     ::= <type> <id> "(" <parameters>? ")" "{" <statement>* "}"
<parameters>   ::= <type> <id> ( "," <type> <id> )*

<statement>    ::= <declaration>
                 | <assignment>
                 | <if_statement>
                 | <print_statement>
                 | <while_statement>
                 | <return_statement>
                 | <call> ";"

<declaration>  ::= <type> <id> ";"
<type>         ::= "int" | "string"

<assignment>   ::= <id> "=" <expression> ";"

<if_statement> ::= "if" <condition> "then" "{" <statement>* "}"
                   ( "else" "{" <statement>* "}" )?

<print_statement> ::= "print" <expression> ";"

<while_statement> ::= "while" <condition> "{" <statement>* "}"

<return_statement> ::= "return" <expression> ";"

<call>         ::= <id> "(" ( <expression> ( "," <expression> )* )? ")"

<condition>    ::= <expression> <comp_op> <expression>
<comp_op>      ::= ">" | "<" | "==" | "!=" | ">=" | "<="

<expression>   ::= <term> ( ("+" | "-") <term> )*
<term>         ::= <factor> ( ("*" | "/") <factor> )*
<factor>       ::= <id>
                 | <call>
                 | <num>
                 | <string>
                 | "(" <expression> ")"
"""

from ast_nodes import (
    Program, Declaration, Assignment, IfStatement, PrintStatement,
    WhileStatement, FunctionDefinition, ReturnStatement, FunctionCall,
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
            if self._at_function():
                statements.append(self._function())
            else:
                statements.append(self._statement())
        return Program(statements)

    # ------------------------------------------------------------ functions
    def _at_function(self):
        """True at `type name (` — the '(' tells it apart from `type name ;`."""
        type_tok, name_tok, paren = (self._peek(i) for i in range(3))
        return (type_tok.type == 'KW' and type_tok.value in ('int', 'string')
                and name_tok is not None and name_tok.type == 'ID'
                and paren is not None and paren.type == 'OP'
                and paren.value == '(')

    def _function(self):
        type_tok = self._advance()                    # return type
        name_tok = self._advance()                    # function name
        self._expect('OP', '(')
        params = self._comma_list(self._parameter)
        body = self._block()
        return FunctionDefinition(type_tok.value, name_tok.value, params, body,
                                  line=type_tok.line)

    def _parameter(self):
        tok = self._peek()
        if tok is not None and tok.type == 'KW' and tok.value in ('int', 'string'):
            self._advance()
            return Declaration(tok.value, self._expect('ID').value, line=tok.line)
        self._expect('KW', 'int or string')           # always raises

    def _call(self):
        name_tok = self._advance()                    # function name
        self._expect('OP', '(')
        args = self._comma_list(self._expression)
        return FunctionCall(name_tok.value, args, line=name_tok.line)

    def _comma_list(self, parse_item):
        """Parse `item, item, ... )`, including the closing parenthesis."""
        items = []
        if not self._check('OP', ')'):
            items.append(parse_item())
            while self._check('OP', ','):
                self._advance()
                items.append(parse_item())
        self._expect('OP', ')')
        return items

    def _at_call(self):
        """True at `name (`."""
        paren = self._peek(1)
        return (self._check('ID') and paren is not None
                and paren.type == 'OP' and paren.value == '(')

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

        # return-statement
        if tok.type == 'KW' and tok.value == 'return':
            return self._return_statement()

        # function call used as a statement: f(...);
        if self._at_call():
            call = self._call()
            self._expect('OP', ';')
            return call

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
        if self._check('OP', '('):
            raise ParserError(
                f"Syntax error at line {name_tok.line}, col {name_tok.column}: "
                f"function '{name_tok.value}' cannot be defined inside a block"
            )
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

    def _return_statement(self):
        return_tok = self._advance()                  # 'return'
        expr = self._expression()
        self._expect('OP', ';')
        return ReturnStatement(expr, line=return_tok.line)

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

        if self._at_call():
            return self._call()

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
