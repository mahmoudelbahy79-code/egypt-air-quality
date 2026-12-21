.PHONY: install data report test clean

install:
	python -m pip install -r requirements-dev.txt

data:
	PYTHONPATH=src python -m air_egypt fetch
	PYTHONPATH=src python -m air_egypt build

report: data
	PYTHONPATH=src python -m air_egypt report

test:
	PYTHONPATH=src pytest -q

clean:
	rm -rf .pytest_cache
