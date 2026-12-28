"""
Milestone 3 — Semantic Analyzer
===============================

Walks the AST produced by the parser and verifies that the program is
*meaningful*:

  * every variable is declared before it is used or assigned,
  * a variable is declared only once (in the same scope),
  * the value being assigned matches the variable's declared type,
  * + works for int+int and string+string, but not int+string,
  * -, *, /, and the comparison operators are only valid on integers,
  * the two sides of a comparison have compatible types,
  * functions are called with the right number and types of arguments,
  * every function returns a value of its declared type on every path,
  * functions only use their own parameters and variables.

It does not modify the AST; it only collects errors (and a symbol table).
"""

from ast_nodes import (
    Program, Declaration, Assignment, IfStatement, PrintStatement,
    WhileStatement, FunctionDefinition, ReturnStatement, FunctionCall,
    BinaryOp, Identifier, Number, StringLiteral,
)


# ---------------------------------------------------------------------------
class SemanticError(Exception):
    pass


# ---------------------------------------------------------------------------
# Symbol table — supports nested scopes (used for if/else and while blocks).
# ---------------------------------------------------------------------------
class SymbolTable:
    def __init__(self):
        # stack of dicts; index 0 is global scope
        self.scopes = [{}]

    def enter_scope(self):
        self.scopes.append({})

    def exit_scope(self):
        self.scopes.pop()

    def declare(self, name, var_type, line=None):
        if name in self.scopes[-1]:
            raise SemanticError(
                f"Line {line}: variable '{name}' already declared in this scope"
            )
        self.scopes[-1][name] = var_type

    def lookup(self, name):
        """Walk scopes from innermost to outermost; return type or None."""
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def flat(self):
        """Flat dict for printing/debugging."""
        out = {}
        for scope in self.scopes:
            out.update(scope)
        return out


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------
class SemanticAnalyzer:
    """Type-checks and scope-checks the AST."""

    INT_OPS = {'-', '*', '/'}
    COMP_OPS = {'>', '<', '==', '!=', '>=', '<='}

    def __init__(self):
        self.symbols = SymbolTable()
        self.errors = []
        self.functions = {}               # name -> FunctionDefinition
        self.current_function = None      # None = top level of the program

    # ---- entry point --------------------------------------------------
    def analyze(self, program: Program):
        # collect every function first, so that functions can be called before
        # their definition and can call themselves or each other
        for stmt in program.statements:
            if isinstance(stmt, FunctionDefinition):
                if stmt.name in self.functions:
                    self.errors.append(
                        f"Line {stmt.line}: function '{stmt.name}' already defined"
                    )
                else:
                    self.functions[stmt.name] = stmt

        for stmt in program.statements:
            self._visit(stmt)
        if self.errors:
            joined = '\n  - ' + '\n  - '.join(self.errors)
            raise SemanticError(f"Semantic errors found:{joined}")
        return self.symbols

    # ---- dispatcher ---------------------------------------------------
    def _visit(self, node):
        method = getattr(self, f'_visit_{type(node).__name__}',
                         self._generic_visit)
        return method(node)

    def _generic_visit(self, node):
        raise SemanticError(f"No visitor for node type {type(node).__name__}")

    def _report_undeclared(self, node):
        message = f"Line {node.line}: variable '{node.name}' used before declaration"
        if self.current_function is not None:
            message += (f" in function '{self.current_function.name}'"
                        " (functions only see their own variables)")
        self.errors.append(message)

    # ---- functions ----------------------------------------------------
    def _visit_FunctionDefinition(self, node: FunctionDefinition):
        # a fresh symbol table: the function does not see outside variables
        outer_symbols = self.symbols
        self.symbols = SymbolTable()
        self.current_function = node

        # parameters and body share one scope, so a parameter cannot be
        # declared again in the body
        for statement in node.params + node.body:
            self._visit(statement)
        if not self._always_returns(node.body):
            self.errors.append(
                f"Line {node.line}: function '{node.name}' can end "
                f"without returning a value"
            )

        self.symbols = outer_symbols
        self.current_function = None

    def _always_returns(self, statements):
        """True if running these statements is certain to reach a return."""
        for s in statements:
            if isinstance(s, ReturnStatement):
                return True
            if (isinstance(s, IfStatement) and s.else_branch
                    and self._always_returns(s.then_branch)
                    and self._always_returns(s.else_branch)):
                return True
        # a while body may run zero times, so its returns do not count
        return False

    def _visit_ReturnStatement(self, node: ReturnStatement):
        expr_type = self._visit(node.expression)
        function = self.current_function
        if function is None:
            self.errors.append(f"Line {node.line}: 'return' outside a function")
        elif expr_type is not None and expr_type != function.return_type:
            self.errors.append(
                f"Line {node.line}: function '{function.name}' must return "
                f"{function.return_type}, not {expr_type}"
            )

    def _visit_FunctionCall(self, node: FunctionCall):
        arg_types = [self._visit(arg) for arg in node.args]
        function = self.functions.get(node.name)
        if function is None:
            self.errors.append(
                f"Line {node.line}: function '{node.name}' is not defined"
            )
            return None

        if len(arg_types) != len(function.params):
            self.errors.append(
                f"Line {node.line}: function '{node.name}' expects "
                f"{len(function.params)} argument(s), got {len(arg_types)}"
            )
        else:
            for param, arg_type in zip(function.params, arg_types):
                if arg_type is not None and arg_type != param.var_type:
                    self.errors.append(
                        f"Line {node.line}: argument '{param.name}' of "
                        f"'{node.name}' must be {param.var_type}, not {arg_type}"
                    )
        return function.return_type

    # ---- statements ---------------------------------------------------
    def _visit_Declaration(self, node: Declaration):
        try:
            self.symbols.declare(node.name, node.var_type, line=node.line)
        except SemanticError as exc:
            self.errors.append(str(exc))

    def _visit_Assignment(self, node: Assignment):
        var_type = self.symbols.lookup(node.name)
        if var_type is None:
            self._report_undeclared(node)
            # still try to type the expression so we collect more errors
            self._visit(node.expression)
            return

        expr_type = self._visit(node.expression)
        if expr_type is not None and expr_type != var_type:
            self.errors.append(
                f"Line {node.line}: type mismatch — cannot assign "
                f"{expr_type} to {var_type} variable '{node.name}'"
            )

    def _visit_IfStatement(self, node: IfStatement):
        cond_type = self._visit(node.condition)
        if cond_type is not None and cond_type != 'bool':
            self.errors.append(
                f"Line {node.line}: condition of 'if' must be a comparison"
            )
        self._visit_block(node.then_branch)
        if node.else_branch:
            self._visit_block(node.else_branch)

    def _visit_WhileStatement(self, node: WhileStatement):
        cond_type = self._visit(node.condition)
        if cond_type is not None and cond_type != 'bool':
            self.errors.append(
                f"Line {node.line}: condition of 'while' must be a comparison"
            )
        self._visit_block(node.body)

    def _visit_block(self, statements):
        # nested scope so variables declared inside the block don't leak out
        self.symbols.enter_scope()
        for s in statements:
            self._visit(s)
        self.symbols.exit_scope()

    def _visit_PrintStatement(self, node: PrintStatement):
        # int and string are both printable, so only the expression itself
        # needs checking (undeclared variables, mixed types, ...)
        self._visit(node.expression)

    # ---- expressions: each returns the type ('int', 'string', 'bool') -
    def _visit_Number(self, node: Number):
        return 'int'

    def _visit_StringLiteral(self, node: StringLiteral):
        return 'string'

    def _visit_Identifier(self, node: Identifier):
        t = self.symbols.lookup(node.name)
        if t is None:
            self._report_undeclared(node)
            return None
        return t

    def _visit_BinaryOp(self, node: BinaryOp):
        lt = self._visit(node.left)
        rt = self._visit(node.right)
        if lt is None or rt is None:
            return None  # already reported

        # comparison operators -> bool
        if node.op in self.COMP_OPS:
            if lt != rt:
                self.errors.append(
                    f"Line {node.line}: cannot compare {lt} with {rt}"
                )
            return 'bool'

        # arithmetic-only operators
        if node.op in self.INT_OPS:
            if lt != 'int' or rt != 'int':
                self.errors.append(
                    f"Line {node.line}: operator '{node.op}' requires int operands"
                    f" (got {lt} and {rt})"
                )
                return None
            return 'int'

        # '+' is overloaded: int+int -> int, string+string -> string
        if node.op == '+':
            if lt == 'int' and rt == 'int':
                return 'int'
            if lt == 'string' and rt == 'string':
                return 'string'
            self.errors.append(
                f"Line {node.line}: cannot apply '+' to {lt} and {rt}"
            )
            return None

        self.errors.append(f"Line {node.line}: unknown operator '{node.op}'")
        return None


# ---------------------------------------------------------------------------
def analyze(program):
    """Module-level helper."""
    return SemanticAnalyzer().analyze(program)


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    from lexer import tokenize
    from parser import parse

    good = """
    int x;
    string name;
    x = 5 + 2;
    name = "Alice";
    if x > 3 then { x = x + 1; } else { x = x - 1; }
    """
    print("=== Valid program ===")
    sem = analyze(parse(tokenize(good)))
    print("Symbol table:", sem.flat())

    bad = """
    int x;
    x = "hello";       // type error
    y = 5;             // undeclared
    int x;             // duplicate
    """
    print("\n=== Program with errors ===")
    try:
        analyze(parse(tokenize(bad)))
    except SemanticError as e:
        print(e)
