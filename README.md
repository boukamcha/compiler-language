# Compilers — Spring 2026 Project

A basic compiler for a custom programming language, written in Python.
Implements the three milestones from the project description:

1. **Lexical Analysis** — tokenizer based on the `re` module.
2. **Syntax Analysis** — recursive-descent parser that produces an AST.
3. **Semantic Analysis** — symbol-table walker that checks declarations,
   scopes, and types.

---

## Project layout

```
compiler/
├── lexer.py         # Milestone 1 – tokenizer
├── ast_nodes.py     # AST node classes
├── parser.py        # Milestone 2 – recursive-descent parser
├── semantic.py      # Milestone 3 – type / scope checker
├── main.py          # driver that runs the full pipeline
├── tests/
│   ├── test_valid.lang        # exercises every feature
│   ├── test_lex_error.lang    # illegal character
│   ├── test_syntax_error.lang # missing semicolon
│   ├── test_type_error.lang   # string -> int
│   ├── test_undeclared.lang   # use before declaration
│   ├── test_mixed_types.lang  # string + int
│   └── run_tests.py           # automated runner
└── README.md
```

## Running

```bash
# Compile a single program (full output)
python main.py tests/test_valid.lang

# Show only the token list
python main.py tests/test_valid.lang --tokens

# Show only the AST
python main.py tests/test_valid.lang --ast

# Run the whole automated test suite
python tests/run_tests.py
```

## Language features

- **Declarations** — `int x;`, `string name;`
- **Assignments** — `x = 5 + 2;`, `name = "Alice";`
- **Arithmetic** — `+`, `-`, `*`, `/`, parentheses
- **String concatenation** — `"hello" + " world"`
- **Conditionals** — `if x > 10 then { ... } else { ... }`
- **Comparisons** — `>`, `<`, `==`, `!=`, `>=`, `<=`
- **Comments** — `// rest of line`

## Grammar

```
<program>      ::= <statement>*

<statement>    ::= <declaration> | <assignment> | <if_statement>
<declaration>  ::= <type> <id> ";"
<type>         ::= "int" | "string"
<assignment>   ::= <id> "=" <expression> ";"
<if_statement> ::= "if" <condition> "then" "{" <statement>* "}"
                   ( "else" "{" <statement>* "}" )?

<condition>    ::= <expression> <comp_op> <expression>
<comp_op>      ::= ">" | "<" | "==" | "!=" | ">=" | "<="

<expression>   ::= <term>   ( ("+" | "-") <term>   )*
<term>         ::= <factor> ( ("*" | "/") <factor> )*
<factor>       ::= <id> | <num> | <string> | "(" <expression> ")"
```

## Notes

* Pure Python 3 — no external dependencies.
* The lexer uses a single combined regular expression with named groups.
* The parser is hand-written recursive descent, which makes the relationship
  between grammar rules and code very clear.
* The semantic analyzer uses a stack of scopes so variables declared inside
  an `if`/`else` block do not leak to the outer scope.
