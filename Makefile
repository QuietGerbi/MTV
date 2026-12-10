.PHONY: test runtime e2e clean

test:
	python3 tests/parser/run_tests.py
	python3 tests/parser/run_lexer_regression.py
	python3 tests/lexer/regex_equivalence_test.py
	python3 tests/sema/run_sema_tests.py
	python3 tests/ir/run_ir_tests.py
	$(MAKE) e2e

runtime:
	python3 -c "from funnyc.codegen.cli import runtime_jar; print(runtime_jar())"

e2e:
	python3 tests/e2e/run_e2e.py

clean:
	rm -rf build out
