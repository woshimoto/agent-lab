.PHONY: test demo trace

test:
	PYTHONPATH=src python -m unittest discover -s tests

demo:
	agent-lab run "Build an interview-ready LLM agent project with RAG, tools, memory, and evaluation."

trace:
	@echo "Usage: make trace RUN_ID=run-xxxxxxxxxxxx"
	agent-lab show-trace $(RUN_ID) --db runs/demo/agent_memory.sqlite
