.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara717 demo

grafico:
	./bin/ara717 grafico assets/grafico.svg

serve:
	./bin/ara717 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara717 grafico /tmp/ara717-grafico-check.svg
	diff assets/grafico.svg /tmp/ara717-grafico-check.svg
	./bin/ara717 demo > /dev/null
	./bin/ara717 analisar exemplo/consultas.sql > /dev/null
	./bin/ara717 explain exemplo/explain.txt > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
