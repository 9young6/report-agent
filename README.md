# Report Agent

A configuration-driven report generation agent in Python.

## Features

- Parse Markdown templates with placeholders
- Execute DAG workflows (RAG retrieval, calculations, LLM generation)
- Export final reports as DOCX

## Installation

```bash
pip install -e ".[dev]"
```

## Quick Start

```bash
report-agent --help
```

## Development

Run tests:

```bash
pytest tests/ -v
```
