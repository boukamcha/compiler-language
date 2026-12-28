# Compilers — Spring 2026 Project

A basic compiler for a custom programming language, written in Python.
Implements the three milestones from the project description:

1. **Lexical Analysis** — tokenizer based on the `re` module.
2. **Syntax Analysis** — recursive-descent parser that produces an AST.
3. **Semantic Analysis** — symbol-table walker that checks declarations,
   scopes, and types.

Valid programs are then executed in one of two ways: by a tree-walking
**interpreter**, or by compiling them to **bytecode** that runs on a stack-based
**virtual machine**. The tests check that both give the same results.

---

## Project layout

```
compiler/
├── lexer.py         # Milestone 1 – tokenizer
├── ast_nodes.py     # AST node classes
├── parser.py        # Milestone 2 – recursive-descent parser
├── semantic.py      # Milestone 3 – type / scope checker
├── interpreter.py   # runs the checked AST directly
├── codegen.py       # compiles the checked AST to bytecode
├── vm.py            # stack-based virtual machine that runs the bytecode
├── debugger.py      # runs a program step by step, with breakpoints
├── runtime.py       # rules shared by the interpreter and the VM
├── benchmark.py     # times the interpreter against the VM
├── main.py          # driver that runs the full pipeline
├── examples/
│   └── average_bug.lang      # a program with a bug to find
├── tests/
│   ├── test_valid.lang        # exercises every feature
│   ├── test_lex_error.lang    # illegal character
│   ├── test_syntax_error.lang # missing semicolon
│   ├── test_type_error.lang   # string -> int
│   ├── test_undeclared.lang   # use before declaration
│   ├── test_mixed_types.lang  # string + int
│   ├── test_print.lang       # print with ints and strings
│   ├── test_print_syntax_error.lang # print with no expression
│   ├── test_print_undeclared.lang   # print an undeclared variable
│   ├── test_run.lang         # checks printed results
│   ├── test_run_div_zero.lang # runtime error: division by zero
│   ├── test_run_no_value.lang # runtime error: variable without a value
│   ├── test_while.lang       # counting, factorial, nested loops, scope
│   ├── test_while_syntax_error.lang # loop without a condition
│   ├── test_while_scope.lang # loop variable used after the loop
│   ├── test_functions.lang   # calls, recursion, separate variables
│   ├── test_function_errors.lang # every semantic error about functions
│   ├── test_function_nested.lang # function defined inside a block
│   ├── test_function_recursion.lang # runtime error: endless recursion
│   ├── test_bytecode.lang    # checked against its exact bytecode
│   ├── fuzz.py               # random programs, interpreter vs VM
│   ├── test_debugger.py      # tests of the debugger
│   └── run_tests.py           # automated runner
└── README.md
```

## Running

```bash
# Compile and run a single program (full output)
python main.py tests/test_valid.lang

# Run a program and show only what it prints
python main.py tests/test_print.lang --run

# The same, on the bytecode VM
python main.py tests/test_print.lang --vm

# Show the bytecode without running
python main.py tests/test_bytecode.lang --bytecode

# Run step by step in the debugger
python main.py examples/average_bug.lang --debug

# Show the tokens without running
python main.py tests/test_valid.lang --tokens

# Show the AST without running
python main.py tests/test_valid.lang --ast

# Run the whole automated test suite
python tests/run_tests.py

# Test the debugger
python tests/test_debugger.py

# Compare the interpreter and the VM on 1000 random programs
python tests/fuzz.py

# Time the interpreter against the VM
python benchmark.py
```

## Debugger

`--debug` pauses before each statement and shows the variables, what changed
and the active function calls:

```
(debug) n

    10 | i = 0;
    11 | while i < 5 {
>   12 |     total = total + i * 10;
    13 |     i = i + 1;
    14 |     count = count - 1;
  total = 0
  count = 5
  i = 0
```

| Command | Effect |
|---|---|
| `n` or Enter | run one statement, entering functions |
| `o` | run one statement without stopping inside functions |
| `u` | run until the current function returns |
| `c` | run to the next breakpoint, a crash or the end |
| `b 5` | add or remove a breakpoint on line 5 |
| `l` / `h` / `q` | show the program / help / quit |

## Performance

Measured with `benchmark.py` on Python 3.11 (Windows 11):

| Program | Interpreter | VM | Speedup |
|---|---|---|---|
| Loop, 100,000 iterations | 0.46 s | 0.33 s | 1.4x |
| Recursive `fib(22)` | 0.48 s | 0.13 s | 3.7x |

## Language features

- **Declarations** — `int x;`, `string name;`
- **Assignments** — `x = 5 + 2;`, `name = "Alice";`
- **Arithmetic** — `+`, `-`, `*`, `/`, parentheses
- **String concatenation** — `"hello" + " world"`
- **Conditionals** — `if x > 10 then { ... } else { ... }`
- **Comparisons** — `>`, `<`, `==`, `!=`, `>=`, `<=`
- **Loops** — `while x <= 10 { ... }`
- **Functions** — `int add(int a, int b) { return a + b; }`, called with `add(1, 2)`; recursion works
- **Print** — `print x + 1;`, `print "hello";`
- **Comments** — `// rest of line`

## Grammar

```
<program>      ::= ( <function> | <statement> )*

<function>     ::= <type> <id> "(" <parameters>? ")" "{" <statement>* "}"
<parameters>   ::= <type> <id> ( "," <type> <id> )*

<statement>    ::= <declaration> | <assignment> | <if_statement>
                 | <print_statement> | <while_statement>
                 | <return_statement> | <call> ";"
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

<expression>   ::= <term>   ( ("+" | "-") <term>   )*
<term>         ::= <factor> ( ("*" | "/") <factor> )*
<factor>       ::= <id> | <call> | <num> | <string> | "(" <expression> ")"
```

## Notes

* Integer division drops the fraction: `7 / 2` is `3`, `(0 - 7) / 2` is `-3`.
* Functions only see their own parameters and variables, and must return a
  value on every path. They can be called before they are defined.
* Division by zero and reading a variable before it has a value stop the
  program with a runtime error that gives the line number.
* Pure Python 3 — no external dependencies.
* The lexer uses a single combined regular expression with named groups.
* The parser is hand-written recursive descent, which makes the relationship
  between grammar rules and code very clear.
* The semantic analyzer uses a stack of scopes so variables declared inside
  an `if`/`else` or `while` block do not leak to the outer scope.
