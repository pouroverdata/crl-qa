# Makefile
.PHONY: help install test dashboard parse clean

help:
	@echo "Available commands:"
	@echo "  install    Install dependencies"
	@echo "  test       Run tests"
	@echo "  dashboard  Launch Streamlit app"
	@echo "  parse      Batch parse PDFs"
	@echo "  clean      Clean cache files"

install:
	uv pip install -r requirements.txt

test:
	python tests/test_parser.py

dashboard:
	streamlit run app/dashboard.py

parse:
	python tools/batch_parse.py

clean:
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	rm -rf data/temp/*
