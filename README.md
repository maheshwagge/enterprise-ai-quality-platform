# Enterprise AI Quality Engineering Platform

Production-oriented portfolio project for
AI Quality Engineering and Agentic AI testing.

## Objectives

- Enterprise Python automation
- PyTest framework development
- Playwright UI automation
- API and database testing
- LLM evaluation
- RAG evaluation
- Agentic AI testing
- Adversarial AI testing
- Cloud and CI/CD integration

## Technology Stack

Python 3.12, FastAPI, PyTest, Playwright,
MySQL, Qdrant, LangChain, LangGraph,
Docker and Azure.

## Installation

    py -3.12 -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install -e ".[dev]"

## Start Application

    python -m uvicorn banking_ai.main:app --reload

## Execute Tests

    python -m pytest

## Project Status

Sprint 2 - Project Initialization