"""
AST node definitions for the custom language.
Each node has a short __repr__ so we can print readable trees.
"""


class Node:
    """Base class for every AST node."""
    def pretty(self, indent=0):
        """Return an indented multi-line string representation of the tree."""
        pad = '  ' * indent
        return f"{pad}{self!r}"


# ---------------------------------------------------------------------------
# Top-level container
# ---------------------------------------------------------------------------
class Program(Node):
    def __init__(self, statements):
        self.statements = statements

    def __repr__(self):
        return f"Program({len(self.statements)} stmt)"

    def pretty(self, indent=0):
        pad = '  ' * indent
        out = [f"{pad}Program"]
        for s in self.statements:
            out.append(s.pretty(indent + 1))
        return '\n'.join(out)


# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------
class Declaration(Node):
    """int x;   or   string name;"""
    def __init__(self, var_type, name, line=None):
        self.var_type = var_type      # 'int' or 'string'
        self.name = name              # identifier
        self.line = line

    def __repr__(self):
        return f"Declaration(type={self.var_type}, name={self.name})"


class Assignment(Node):
    """x = expr;"""
    def __init__(self, name, expression, line=None):
        self.name = name
        self.expression = expression
        self.line = line

    def __repr__(self):
        return f"Assignment(name={self.name})"

    def pretty(self, indent=0):
        pad = '  ' * indent
        out = [f"{pad}Assignment(name={self.name})"]
        out.append(self.expression.pretty(indent + 1))
        return '\n'.join(out)


class IfStatement(Node):
    """if cond then { ... } else { ... }"""
    def __init__(self, condition, then_branch, else_branch=None, line=None):
        self.condition = condition
        self.then_branch = then_branch    # list[Node]
        self.else_branch = else_branch    # list[Node] or None
        self.line = line

    def __repr__(self):
        return "IfStatement"

    def pretty(self, indent=0):
        pad = '  ' * indent
        out = [f"{pad}IfStatement"]
        out.append(f"{pad}  Condition:")
        out.append(self.condition.pretty(indent + 2))
        out.append(f"{pad}  Then:")
        for s in self.then_branch:
            out.append(s.pretty(indent + 2))
        if self.else_branch:
            out.append(f"{pad}  Else:")
            for s in self.else_branch:
                out.append(s.pretty(indent + 2))
        return '\n'.join(out)


class WhileStatement(Node):
    """while cond { ... }"""
    def __init__(self, condition, body, line=None):
        self.condition = condition
        self.body = body                  # list[Node]
        self.line = line

    def __repr__(self):
        return "WhileStatement"

    def pretty(self, indent=0):
        pad = '  ' * indent
        out = [f"{pad}WhileStatement"]
        out.append(f"{pad}  Condition:")
        out.append(self.condition.pretty(indent + 2))
        out.append(f"{pad}  Body:")
        for s in self.body:
            out.append(s.pretty(indent + 2))
        return '\n'.join(out)


class PrintStatement(Node):
    """print expr;"""
    def __init__(self, expression, line=None):
        self.expression = expression
        self.line = line

    def __repr__(self):
        return "PrintStatement"

    def pretty(self, indent=0):
        pad = '  ' * indent
        out = [f"{pad}PrintStatement"]
        out.append(self.expression.pretty(indent + 1))
        return '\n'.join(out)


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------
class BinaryOp(Node):
    """left OP right  — covers arithmetic AND comparisons."""
    def __init__(self, op, left, right, line=None):
        self.op = op
        self.left = left
        self.right = right
        self.line = line

    def __repr__(self):
        return f"BinaryOp({self.op})"

    def pretty(self, indent=0):
        pad = '  ' * indent
        out = [f"{pad}BinaryOp({self.op})"]
        out.append(self.left.pretty(indent + 1))
        out.append(self.right.pretty(indent + 1))
        return '\n'.join(out)


class Identifier(Node):
    def __init__(self, name, line=None):
        self.name = name
        self.line = line

    def __repr__(self):
        return f"Identifier({self.name})"


class Number(Node):
    def __init__(self, value, line=None):
        self.value = value
        self.line = line

    def __repr__(self):
        return f"Number({self.value})"


class StringLiteral(Node):
    def __init__(self, value, line=None):
        self.value = value
        self.line = line

    def __repr__(self):
        return f'StringLiteral("{self.value}")'
