"""
Virtual machine
===============

Runs the bytecode produced by codegen.py. Its whole state is:

  * stack  — temporary values, shared by all functions,
  * frames — one per active function call (the call stack). A frame holds the
    function's code, its variables, and `pc`, the next instruction to run.

Because the VM manages its own frames, calls in the user's program do not
use Python's call stack.
"""

import operator

from codegen import CompiledProgram
from runtime import RuntimeErrorInProgram, divide


# Operations that take two values and cannot fail. DIV is handled separately.
BINARY_OPERATIONS = {
    'ADD': operator.add,                  # adds ints, joins strings
    'SUB': operator.sub,
    'MUL': operator.mul,
    'GREATER': operator.gt,
    'LESS': operator.lt,
    'EQUAL': operator.eq,
    'NOT_EQUAL': operator.ne,
    'GREATER_EQUAL': operator.ge,
    'LESS_EQUAL': operator.le,
}


class Frame:
    """One active function call."""

    def __init__(self, code, args=()):
        self.code = code
        self.pc = 0
        # one slot per variable; None = no value yet
        self.slots = list(args) + [None] * (len(code.slot_names) - len(args))


class VM:
    """Executes a CompiledProgram. `output` is called with each printed value."""

    MAX_CALL_DEPTH = 100_000

    def __init__(self, output=print):
        self.output = output
        self.stack = []
        self.frames = []
        self.executed = 0                 # instructions run, for measurements

    def run(self, program: CompiledProgram):
        self.start(program)
        self.execute()

    def start(self, program: CompiledProgram):
        """Get ready to run a program, without running anything yet."""
        self.program = program
        self.frames.append(Frame(program.main))

    def execute(self, single_step=False):
        """Run to the end, or only one instruction (used by the debugger)."""
        program = self.program
        stack = self.stack
        frame = self.frames[-1]

        while True:
            op, arg, line = frame.code.instructions[frame.pc]
            frame.pc += 1
            self.executed += 1

            if op == 'LOAD':
                value = frame.slots[arg]
                if value is None:
                    raise RuntimeErrorInProgram(
                        f"Line {line}: variable '{frame.code.slot_names[arg]}'"
                        " has no value yet"
                    )
                stack.append(value)

            elif op == 'PUSH':
                stack.append(arg)

            elif op in BINARY_OPERATIONS:
                right = stack.pop()       # pushed last, so removed first
                left = stack.pop()
                stack.append(BINARY_OPERATIONS[op](left, right))

            elif op == 'STORE':
                frame.slots[arg] = stack.pop()

            elif op == 'JUMP_IF_FALSE':
                if not stack.pop():
                    frame.pc = arg

            elif op == 'JUMP':
                frame.pc = arg

            elif op == 'CALL':
                if len(self.frames) > self.MAX_CALL_DEPTH:
                    raise RuntimeErrorInProgram(
                        f"Line {line}: too many nested calls to '{arg}'"
                    )
                code = program.functions[arg]
                first_arg = len(stack) - code.num_params
                args = stack[first_arg:]
                del stack[first_arg:]
                frame = Frame(code, args)
                self.frames.append(frame)

            elif op == 'RETURN':
                # the result is already on the stack, where the caller
                # expects it; the caller continues from its own pc
                self.frames.pop()
                frame = self.frames[-1]

            elif op == 'DIV':
                right = stack.pop()
                left = stack.pop()
                stack.append(divide(left, right, line))

            elif op == 'PRINT':
                self.output(stack.pop())

            elif op == 'CLEAR':
                frame.slots[arg] = None

            elif op == 'POP':
                stack.pop()

            elif op == 'HALT':
                return

            else:
                raise ValueError(f"unknown instruction {op!r}")

            if single_step:
                return
