"""
Debugger
========

Runs a program on the VM one statement at a time and shows its variables.

Two layers:

  * Debugger        — runs the VM up to a chosen place (no input or output),
  * DebuggerConsole — reads commands and displays the program.
"""

from runtime import RuntimeErrorInProgram
from vm import VM


# ---------------------------------------------------------------------------
class Debugger:
    """Moves through a program from statement to statement.

    A "stop" is the start of a statement, or the end of the program. The
    statement at the current stop has not run yet. The bytecode compiler
    records every stop, with its line and the variables visible there.
    """

    # Pause after this many instructions, in case the program never ends.
    MAX_INSTRUCTIONS = 1_000_000

    def __init__(self, program):
        self.output = []                  # values printed so far
        self.vm = VM(output=self.output.append)
        self.vm.start(program)
        self.breakpoints = set()          # line numbers
        self.error = None                 # message, once the program crashed
        self.lines = {stop.line           # lines where a statement starts
                      for code in [program.main, *program.functions.values()]
                      for stop in code.stops.values()} - {None}

    # ---- where are we? ------------------------------------------------
    @property
    def depth(self):
        """Number of active calls, counting the main program."""
        return len(self.vm.frames)

    @property
    def finished(self):
        frame = self.vm.frames[-1]
        return frame.code.instructions[frame.pc][0] == 'HALT'

    def _stop(self, frame):
        """The statement that a frame is running, or is about to run."""
        stops = frame.code.stops
        if frame is self.vm.frames[-1] and frame.pc in stops:
            return stops[frame.pc]
        # Inside a statement (waiting for a call, or after a crash). pc has
        # already moved past the instruction, hence `<` and not `<=`.
        return stops[max(p for p in stops if p < frame.pc)]

    @property
    def line(self):
        """Line of the current statement; None at the end of the program."""
        return self._stop(self.vm.frames[-1]).line

    def variables(self):
        """Variables visible here: name -> value (None = no value yet)."""
        frame = self.vm.frames[-1]
        return {name: frame.slots[slot]
                for name, slot in self._stop(frame).variables.items()}

    def call_stack(self):
        """Active calls, outermost first: list of (function name, line)."""
        return [(f.code.name, self._stop(f).line) for f in self.vm.frames]

    # ---- moving -------------------------------------------------------
    def step(self):
        """Run one statement, stopping inside any function it calls.

        Return False if the program has already finished or crashed.
        """
        if self.finished or self.error:
            return False
        try:
            self.vm.execute(single_step=True)
            while self.vm.frames[-1].pc not in self.vm.frames[-1].code.stops:
                self.vm.execute(single_step=True)
        except RuntimeErrorInProgram as exc:
            self.error = str(exc)
        return True

    def _run_until(self, reached):
        """Step until reached(), a breakpoint, a crash or the end.

        Return False if it paused because the program ran for very long.
        """
        limit = self.vm.executed + self.MAX_INSTRUCTIONS
        while self.step():
            if reached() or self.line in self.breakpoints:
                break
            if self.vm.executed > limit:
                return False
        return True

    def step_over(self):
        """Run one statement, including all of the functions it calls."""
        depth = self.depth
        return self._run_until(lambda: self.depth <= depth)

    def step_out(self):
        """Run until the current function has returned."""
        depth = self.depth
        return self._run_until(lambda: self.depth < depth)

    def resume(self):
        """Run to the next breakpoint, a crash or the end."""
        return self._run_until(lambda: False)


# ---------------------------------------------------------------------------
HELP = """\
  n  next      run one statement, entering functions (or just press Enter)
  o  over      run one statement without stopping inside functions
  u  out       run until the current function returns
  c  continue  run to the next breakpoint, a crash or the end
  b 5          add a breakpoint on line 5, or remove it
  l  list      show the whole program
  h  help      show this help
  q  quit"""


class DebuggerConsole:
    """Text interface. `read` and `write` can be replaced for testing."""

    CONTEXT = 2                           # lines shown around the current one
    MAX_CALLS_SHOWN = 5

    def __init__(self, source, program, read=input, write=print):
        self.source_lines = source.splitlines()
        self.debugger = Debugger(program)
        self.read = read
        self.write = write
        self.printed = 0                  # how much output was displayed

    def run(self):
        """Read commands until the user quits. Return False after a crash."""
        moves = {
            'n': self.debugger.step, 'next': self.debugger.step,
            'o': self.debugger.step_over, 'over': self.debugger.step_over,
            'u': self.debugger.step_out, 'out': self.debugger.step_out,
            'c': self.debugger.resume, 'continue': self.debugger.resume,
        }
        self.write(HELP)
        self._show_position()
        while True:
            try:
                words = self.read('\n(debug) ').split() or ['n']
            except (EOFError, KeyboardInterrupt):
                break
            command, args = words[0].lower(), words[1:]

            if command in moves and not args:
                self._move(moves[command])
            elif command in ('b', 'break') and len(args) == 1:
                self._toggle_breakpoint(args[0])
            elif command in ('l', 'list') and not args:
                self._show_source(1, len(self.source_lines))
            elif command in ('h', 'help'):
                self.write(HELP)
            elif command in ('q', 'quit'):
                break
            else:
                self.write("Unknown command. Type h for help.")
        return self.debugger.error is None

    # ---- commands -----------------------------------------------------
    def _move(self, move):
        if self.debugger.error or self.debugger.finished:
            self.write("The program has stopped. Type q to quit.")
            return
        before = self._slots()
        completed = move()
        for value in self.debugger.output[self.printed:]:
            self.write(f"output: {value}")
        self.printed = len(self.debugger.output)
        if not completed:
            self.write("Paused: the program has been running for a long time "
                       "(endless loop?). Type c to go on.")
        self._show_position(before)

    def _toggle_breakpoint(self, text):
        line = int(text) if text.isdecimal() else None
        if line not in self.debugger.lines:
            self.write(f"No statement starts on line {text}.")
        elif line in self.debugger.breakpoints:
            self.debugger.breakpoints.remove(line)
            self.write(f"Breakpoint removed from line {line}.")
        else:
            self.debugger.breakpoints.add(line)
            self.write(f"Breakpoint added on line {line}.")

    # ---- display ------------------------------------------------------
    def _slots(self):
        """Current frame and a copy of its values, to notice changes."""
        frame = self.debugger.vm.frames[-1]
        return frame, list(frame.slots)

    def _show_position(self, before=None):
        debugger = self.debugger
        self.write('')
        if debugger.error:
            self.write(f"CRASH: {debugger.error}")
        if debugger.line is None:
            self.write("End of the program.")
        else:
            self._show_source(debugger.line - self.CONTEXT,
                              debugger.line + self.CONTEXT)
        if debugger.depth > 1:
            self._show_call_stack()
        self._show_variables(before)

    def _show_source(self, first, last):
        for number in range(max(first, 1), min(last, len(self.source_lines)) + 1):
            arrow = '>' if number == self.debugger.line else ' '
            dot = '*' if number in self.debugger.breakpoints else ' '
            text = self.source_lines[number - 1]
            self.write(f"{arrow}{dot}{number:4d} | {text}".rstrip())

    def _show_call_stack(self):
        calls = [name if line is None else f"{name} line {line}"
                 for name, line in self.debugger.call_stack()]
        if len(calls) > self.MAX_CALLS_SHOWN:
            hidden = len(calls) - self.MAX_CALLS_SHOWN
            calls = [f"({hidden} more)"] + calls[-self.MAX_CALLS_SHOWN:]
        self.write("calls: " + " > ".join(calls))

    def _show_variables(self, before):
        frame = self.debugger.vm.frames[-1]
        slots = self.debugger._stop(frame).variables
        for name, value in self.debugger.variables().items():
            text = f"  {name} = {self._format(value)}"
            if before is not None and before[0] is frame:
                old = before[1][slots[name]]
                if old is not None and old != value:
                    text += f"   (was {self._format(old)})"
            self.write(text)

    @staticmethod
    def _format(value):
        if value is None:
            return "(no value yet)"
        return f'"{value}"' if isinstance(value, str) else str(value)
