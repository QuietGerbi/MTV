.PHONY: test runtime e2e golden clean

# JASMIN_JAR можно задать окружением; по умолчанию берём lib/jasmin.jar
JASMIN_JAR ?= lib/jasmin.jar

test:
	python3 tests/parser/run_tests.py
	python3 tests/parser/run_lexer_regression.py
	python3 tests/lexer/regex_equivalence_test.py
	python3 tests/sema/run_sema_tests.py
	python3 tests/ir/run_ir_tests.py
	$(MAKE) golden
	$(MAKE) e2e

runtime:
	python3 -c "from funnyc.codegen.cli import runtime_jar; print(runtime_jar())"

golden:
	PYTHONDONTWRITEBYTECODE=1 python3 tests/golden_test.py

e2e:
	JASMIN_JAR=$(JASMIN_JAR) python3 tests/e2e/run_e2e.py

clean:
	rm -rf build out
