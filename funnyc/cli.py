"""Unified command-line interface for the Funny compiler."""
import sys


USAGE = """usage: python3 -m funnyc.cli <command> [options]

commands:
  lexer    build the DFA, run lexer tests, export tables, tokenize a file
  tokens   alias for: lexer tokenize FILE
  ast      print the parsed AST
  sema     run semantic analysis and print the annotated AST / errors
  ir       lower the AST to TAC, build CFG and run optimizations
  compile  FILE -o DIR : produce a .class file and funny-runtime.jar
  run      FILE [args] : compile to a temporary directory and run on the JVM
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(USAGE, end="")
        return 0

    command, rest = argv[0], argv[1:]
    if command in ("lexer", "lex"):
        from funnyc.lexer.cli import main as run
    elif command == "tokens":
        from funnyc.lexer.cli import main as run
        rest = ["tokenize"] + rest
    elif command == "ast":
        from funnyc.parser.cli import main as run
    elif command in ("sema", "check"):
        from funnyc.sema.cli import main as run
    elif command in ("ir", "opt"):
        from funnyc.ir.cli import main as run
    elif command in ("compile", "run"):
        from funnyc.codegen.cli import main as run
        rest = [command] + rest
    else:
        print("error: unknown command '%s'\n" % command, file=sys.stderr)
        print(USAGE, end="", file=sys.stderr)
        return 2
    return run(rest) or 0


if __name__ == "__main__":
    raise SystemExit(main())
