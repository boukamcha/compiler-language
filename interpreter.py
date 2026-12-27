"""
Interpreter
===========

Runs a program by walking its AST. It expects a tree that has already passed
semantic analysis, so types and declarations are not checked again here.

Two kinds of methods:

  * _exec_<Node> — statements: do something, return nothing,
  * _eval_<Node> — expressions: return a value (int, str or bool).

Only problems that depend on runtime values are reported here:

  * reading a variable that has not been given a value yet,
  * division by zero.
"""

from ast_nodes import (
    Program, Declaration, Assignment, IfStatement, PrintStatement,
    WhileStatement,
    BinaryOp, Identifier, Number, StringLiteral,
)


# ---------------------------------------------------------------------------
class RuntimeErrorInProgram(Exception):
    """An error in the user's program that only shows up while it runs."""


# ---------------------------------------------------------------------------
# Environment — the program's memory: variable names and their values.
# ---------------------------------------------------------------------------
class Environment:
    """Like SymbolTable in semantic.py, but stores values instead of types."""

    def __init__(self):
        # stack of dicts; index 0 is global scope
        self.scopes = [{}]

    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        self.scopes.pop()

    def declare(self, name):
        self.scopes[-1][name] = None      # None = declared, no value yet

    def _find_scope(self, name):
        """Return the innermost scope that contains the variable."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope
        raise KeyError(name)              # impossible after semantic analysis

    def assign(self, name, value):
        self._find_scope(name)[name] = value

    def get(self, name):
        return self._find_scope(name)[name]


# ---------------------------------------------------------------------------
# Interpreter
# ---------------------------------------------------------------------------
class Interpreter:
    """Executes the AST. `output` is called with each printed value."""

    def __init__(self, output=print):
        self.env = Environment()
        self.output = output

    # ---- entry point --------------------------------------------------
    def run(self, program: Program):
        for stmt in program.statements:
            self._exec(stmt)

    # ---- dispatchers --------------------------------------------------
    def _exec(self, node):
        getattr(self, f'_exec_{type(node).__name__}')(node)

    def _eval(self, node):
        return getattr(self, f'_eval_{type(node).__name__}')(node)

    # ---- statements ---------------------------------------------------
    def _exec_Declaration(self, node: Declaration):
        self.env.declare(node.name)

    def _exec_Assignment(self, node: Assignment):
        self.env.assign(node.name, self._eval(node.expression))

    def _exec_PrintStatement(self, node: PrintStatement):
        self.output(self._eval(node.expression))

    def _exec_IfStatement(self, node: IfStatement):
        if self._eval(node.condition):
            self._exec_block(node.then_branch)
        elif node.else_branch:
            self._exec_block(node.else_branch)

    def _exec_WhileStatement(self, node: WhileStatement):
        # the condition is evaluated again before every iteration
        while self._eval(node.condition):
            self._exec_block(node.body)

    def _exec_block(self, statements):
        """Run the statements of a { ... } block in their own scope."""
        self.env.enter_scope()
        for stmt in statements:
            self._exec(stmt)
        self.env.exit_scope()

    # ---- expressions --------------------------------------------------
    def _eval_Number(self, node: Number):
        return node.value

    def _eval_StringLiteral(self, node: StringLiteral):
        return node.value

    def _eval_Identifier(self, node: Identifier):
        value = self.env.get(node.name)
        if value is None:
            raise RuntimeErrorInProgram(
                f"Line {node.line}: variable '{node.name}' has no value yet"
            )
        return value

    def _eval_BinaryOp(self, node: BinaryOp):
        left = self._eval(node.left)
        right = self._eval(node.right)
        op = node.op

        if op == '+':
            return left + right           # adds ints, joins strings
        if op == '-':
            return left - right
        if op == '*':
            return left * right
        if op == '/':
            return self._divide(left, right, node.line)
        if op == '>':
            return left > right
        if op == '<':
            return left < right
        if op == '>=':
            return left >= right
        if op == '<=':
            return left <= right
        if op == '==':
            return left == right
        if op == '!=':
            return left != right
        raise ValueError(f"unknown operator {op!r}")

    @staticmethod
    def _divide(left, right, line):
        """Integer division that drops the fraction, as in C (-7 / 2 = -3)."""
        if right == 0:
            raise RuntimeErrorInProgram(f"Line {line}: division by zero")
        quotient = abs(left) // abs(right)
        return quotient if (left < 0) == (right < 0) else -quotient
