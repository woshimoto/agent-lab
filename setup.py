from setuptools import find_packages, setup


setup(
    name="agent-lab",
    version="0.1.0",
    description="A local-first multi-agent LLM workflow lab with RAG, tool use, memory, and critique loops.",
    package_dir={"": "src"},
    packages=find_packages("src"),
    python_requires=">=3.9",
    entry_points={"console_scripts": ["agent-lab=agent_lab.cli:main"]},
)
