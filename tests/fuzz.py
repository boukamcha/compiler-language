"""
Fuzz test — generates random valid programs, runs each one on both the
interpreter and the VM, and checks that output and runtime errors are the same.

Usage:
    python tests/fuzz.py                 # 1000 programs
    python tests/fuzz.py <count> <seed>  # choose how many, and the first seed

Each program depends only on its seed, so a failure can be reproduced with
`python tests/fuzz.py 1 <seed>`.
"""

import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from run_tests import run_program

TYPES = ['int', 'string']
COMPARISONS = ['<', '>', '==', '!=', '<=', '>=']


class ProgramGenerator:
    """Builds the source code of one random program.

    `scope` maps each visible variable to (type, can be assigned). Loop
    counters cannot be assigned by random code, so every loop ends. Functions
    only call functions defined before them, so there is no endless recursion.
    """

    MAX_EXPRESSION_DEPTH = 3

    def __init__(self, seed):
        self.random = random.Random(seed)
        self.functions = []               # (return type, name, parameter types)
        self.loops = 0

    def program(self):
        parts = [self.function(i) for i in range(self.random.randint(0, 3))]
        parts.append(self.block({}, depth=0))
        return '\n'.join(parts)

    def function(self, number):
        return_type = self.random.choice(TYPES)
        param_types = [self.random.choice(TYPES)
                       for _ in range(self.random.randint(0, 3))]
        scope = {f"p{i}": (t, True) for i, t in enumerate(param_types)}
        params = ', '.join(f"{t} p{i}" for i, t in enumerate(param_types))
        body = self.block(scope, depth=0, return_type=return_type)
        result = self.expression(return_type, scope)
        name = f"f{number}"
        self.functions.append((return_type, name, param_types))
        return f"{return_type} {name}({params}) {{\n{body}\nreturn {result};\n}}"

    def block(self, outer_scope, depth, return_type=None):
        scope = dict(outer_scope)
        declared = set()                  # names declared in this block
        lines = []
        for _ in range(self.random.randint(1, 5)):
            assignable = [n for n, (_, ok) in scope.items() if ok]
            choice = self.random.random()

            if choice < 0.25:             # declaration, usually with a value
                name = self.random.choice('uvwxyz')
                if name in declared:
                    continue
                var_type = self.random.choice(TYPES)
                value = self.expression(var_type, {
                    n: v for n, v in scope.items() if n != name})
                declared.add(name)
                scope[name] = (var_type, True)
                lines.append(f"{var_type} {name};")
                if self.random.random() < 0.85:
                    lines.append(f"{name} = {value};")

            elif choice < 0.5 and assignable:
                name = self.random.choice(assignable)
                value = self.expression(scope[name][0], scope)
                lines.append(f"{name} = {value};")

            elif choice < 0.7:
                value = self.expression(self.random.choice(TYPES), scope)
                lines.append(f"print {value};")

            elif choice < 0.85 and depth < 3:
                then = self.block(scope, depth + 1, return_type)
                text = f"if {self.condition(scope)} then {{\n{then}\n}}"
                if self.random.random() < 0.5:
                    other = self.block(scope, depth + 1, return_type)
                    text += f" else {{\n{other}\n}}"
                lines.append(text)

            elif depth < 2:
                self.loops += 1
                counter = f"c{self.loops}"
                body = self.block({**scope, counter: ('int', False)},
                                  depth + 1, return_type)
                lines.append(
                    f"int {counter};\n{counter} = 0;\n"
                    f"while {counter} < {self.random.randint(0, 3)} {{\n"
                    f"{counter} = {counter} + 1;\n{body}\n}}"
                )

            elif return_type:
                lines.append(f"return {self.expression(return_type, scope)};")
        return '\n'.join(lines)

    def condition(self, scope):
        side_type = self.random.choice(TYPES)
        left = self.expression(side_type, scope)
        right = self.expression(side_type, scope)
        return f"{left} {self.random.choice(COMPARISONS)} {right}"

    def expression(self, wanted, scope, depth=0):
        variables = [n for n, (t, _) in scope.items() if t == wanted]
        functions = [f for f in self.functions if f[0] == wanted]
        choice = self.random.random()

        if variables and choice < 0.4:
            return self.random.choice(variables)
        if depth < self.MAX_EXPRESSION_DEPTH:
            if functions and choice < 0.5:
                _, name, param_types = self.random.choice(functions)
                args = ', '.join(self.expression(t, scope, depth + 1)
                                 for t in param_types)
                return f"{name}({args})"
            if choice < 0.8:
                op = self.random.choice('+-*/') if wanted == 'int' else '+'
                left = self.expression(wanted, scope, depth + 1)
                right = self.expression(wanted, scope, depth + 1)
                return f"({left} {op} {right})"
        if wanted == 'int':
            return str(self.random.randint(0, 9))
        return f'"{self.random.choice("abc")}"'


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    first_seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    finished = 0
    for seed in range(first_seed, first_seed + count):
        source = ProgramGenerator(seed).program()
        expected = run_program(source, 'interpreter')
        actual = run_program(source, 'vm')
        if actual != expected:
            print(f"MISMATCH for seed {seed}\n\n{source}\n")
            print(f"interpreter: {expected}")
            print(f"vm:          {actual}")
            sys.exit(1)
        if expected[1] is None:
            finished += 1
    print(f"{count} random programs gave the same result on both engines "
          f"({finished} finished, {count - finished} stopped with the same "
          f"runtime error)")


if __name__ == '__main__':
    main()
