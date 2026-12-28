"""
Bytecode compiler
=================

Walks a checked AST once and writes a flat list of simple instructions for
the stack-based virtual machine in vm.py.

    x = x + 2;      becomes      LOAD x
                                 PUSH 2
                                 ADD
                                 STORE x

Instructions (the "stack" holds temporary values):

    PUSH value          put a constant on the stack
    LOAD slot           put a variable's value on the stack
    STORE slot          remove the top value and save it in a variable
    CLEAR slot          mark a variable as having no value (declaration)
    POP                 remove the top value and ignore it
    ADD SUB MUL DIV     replace the top two values with the result
    GREATER LESS EQUAL NOT_EQUAL GREATER_EQUAL LESS_EQUAL
                        replace the top two values with true or false
    JUMP target         continue at instruction number `target`
    JUMP_IF_FALSE target    remove the top value; jump if it is false
    CALL name           call a function; its arguments are on the stack
    RETURN              leave the function; the result stays on the stack
    PRINT               remove the top value and display it
    HALT                end of the program

Variables have no names at run time. Each one gets a numbered slot here, so
the VM never has to search for a variable by name.
"""

from typing import NamedTuple, Optional

from ast_nodes import (
    Program, Declaration, Assignment, IfStatement, PrintStatement,
    WhileStatement, FunctionDefinition, ReturnStatement, FunctionCall,
    BinaryOp, Identifier, Number, StringLiteral,
)


BINARY_OPCODES = {
    '+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV',
    '>': 'GREATER', '<': 'LESS', '==': 'EQUAL', '!=': 'NOT_EQUAL',
    '>=': 'GREATER_EQUAL', '<=': 'LESS_EQUAL',
}


# ---------------------------------------------------------------------------
class Stop(NamedTuple):
    """Information for the debugger about the start of a statement."""
    line: Optional[int]                   # None = end of the program
    variables: dict                       # visible variables: name -> slot


class CodeObject:
    """The instructions of one function, or of the main program."""

    def __init__(self, name, num_params=0):
        self.name = name
        self.num_params = num_params
        self.instructions = []            # list of (opcode, argument, line)
        self.slot_names = []              # slot number -> variable name
        self.stops = {}                   # instruction number -> Stop

    def listing(self):
        """Readable version of the instructions, one per line."""
        out = [f"{self.name}:"]
        for i, (op, arg, _line) in enumerate(self.instructions):
            if op in ('LOAD', 'STORE', 'CLEAR'):
                text = f"{op} {arg} ({self.slot_names[arg]})"
            elif op == 'PUSH' and isinstance(arg, str):
                text = f'{op} "{arg}"'
            elif arg is not None:
                text = f"{op} {arg}"
            else:
                text = op
            out.append(f"{i:4d}  {text}")
        return '\n'.join(out)


class CompiledProgram:
    def __init__(self, main, functions):
        self.main = main                  # CodeObject
        self.functions = functions        # name -> CodeObject

    def listing(self):
        codes = [self.main, *self.functions.values()]
        return '\n\n'.join(code.listing() for code in codes)


# ---------------------------------------------------------------------------
def compile_program(program: Program):
    """Compile a checked AST into a CompiledProgram."""
    functions = {}
    main_statements = []
    for stmt in program.statements:
        if isinstance(stmt, FunctionDefinition):
            functions[stmt.name] = _CodeGenerator(stmt.name).function(stmt)
        else:
            main_statements.append(stmt)
    main = _CodeGenerator('<main>').main_program(main_statements)
    return CompiledProgram(main, functions)


class _CodeGenerator:
    """Generates the instructions of a single CodeObject."""

    def __init__(self, name):
        self.code = CodeObject(name)
        self.scopes = [{}]                # variable name -> slot, per block

    def main_program(self, statements):
        for stmt in statements:
            self._gen_statement(stmt)
        self._add_stop(None)
        self._emit('HALT')
        return self.code

    def function(self, node: FunctionDefinition):
        # parameters take the first slots; the VM fills them on each call
        for param in node.params:
            self._new_slot(param.name)
        self.code.num_params = len(node.params)
        for stmt in node.body:
            self._gen_statement(stmt)
        return self.code

    # ---- helpers ------------------------------------------------------
    def _emit(self, op, arg=None, line=None):
        """Add an instruction and return its position."""
        self.code.instructions.append((op, arg, line))
        return len(self.code.instructions) - 1

    def _next_position(self):
        return len(self.code.instructions)

    def _add_stop(self, line):
        """Record that a statement starts at the next instruction."""
        visible = {}
        for scope in self.scopes:         # inner variables hide outer ones
            visible.update(scope)
        self.code.stops[self._next_position()] = Stop(line, visible)

    def _set_target(self, position):
        """Make the jump at `position` lead to the next instruction.

        A forward jump is written before its target is known, so it is
        emitted without one and filled in here.
        """
        op, _, line = self.code.instructions[position]
        self.code.instructions[position] = (op, self._next_position(), line)

    def _new_slot(self, name):
        slot = len(self.code.slot_names)
        self.code.slot_names.append(name)
        self.scopes[-1][name] = slot
        return slot

    def _slot(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        raise KeyError(name)              # impossible after semantic analysis

    def _gen(self, node):
        getattr(self, f'_gen_{type(node).__name__}')(node)

    # ---- statements ---------------------------------------------------
    def _gen_statement(self, node):
        self._add_stop(node.line)
        self._gen(node)
        if isinstance(node, FunctionCall):
            self._emit('POP', line=node.line)     # f(); ignores the result

    def _gen_Declaration(self, node: Declaration):
        # CLEAR matters in loops: the variable is new in every iteration
        self._emit('CLEAR', self._new_slot(node.name), node.line)

    def _gen_Assignment(self, node: Assignment):
        self._gen(node.expression)
        self._emit('STORE', self._slot(node.name), node.line)

    def _gen_PrintStatement(self, node: PrintStatement):
        self._gen(node.expression)
        self._emit('PRINT', line=node.line)

    def _gen_ReturnStatement(self, node: ReturnStatement):
        self._gen(node.expression)
        self._emit('RETURN', line=node.line)

    def _gen_IfStatement(self, node: IfStatement):
        self._gen(node.condition)
        to_else = self._emit('JUMP_IF_FALSE', line=node.line)
        self._gen_block(node.then_branch)
        if node.else_branch:
            to_end = self._emit('JUMP', line=node.line)
            self._set_target(to_else)
            self._gen_block(node.else_branch)
            self._set_target(to_end)
        else:
            self._set_target(to_else)

    def _gen_WhileStatement(self, node: WhileStatement):
        condition = self._next_position()
        self._gen(node.condition)
        to_end = self._emit('JUMP_IF_FALSE', line=node.line)
        self._gen_block(node.body)
        self._emit('JUMP', condition, node.line)
        self._set_target(to_end)

    def _gen_block(self, statements):
        self.scopes.append({})
        for stmt in statements:
            self._gen_statement(stmt)
        self.scopes.pop()

    # ---- expressions: each leaves exactly one value on the stack ------
    def _gen_Number(self, node: Number):
        self._emit('PUSH', node.value, node.line)

    def _gen_StringLiteral(self, node: StringLiteral):
        self._emit('PUSH', node.value, node.line)

    def _gen_Identifier(self, node: Identifier):
        self._emit('LOAD', self._slot(node.name), node.line)

    def _gen_BinaryOp(self, node: BinaryOp):
        self._gen(node.left)
        self._gen(node.right)
        self._emit(BINARY_OPCODES[node.op], line=node.line)

    def _gen_FunctionCall(self, node: FunctionCall):
        for arg in node.args:
            self._gen(arg)
        self._emit('CALL', node.name, node.line)
