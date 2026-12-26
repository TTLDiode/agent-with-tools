# Agent with Tools

A bounded OpenAI tool-calling loop produces a site operations report. The agent
can look up a site in SQLite and retrieve current temperature from Open-Meteo.
Tool results are returned to the model until it produces a report or reaches
the round limit.

## Quick start

Use Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python agent.py --demo
python -m unittest discover
```

The offline demo displays a database lookup. Tests also cover unknown sites and
tool dispatch.

## Run the agent

Set `OPENAI_API_KEY` in your environment, then run

```bash
python agent.py "Compare current temperatures in London and Paris."
```

The OpenAI and [Open-Meteo](https://open-meteo.com/en/docs) APIs require network
access. OpenAI usage may incur charges. The site database is seeded in memory
for each run. Tool dispatch uses a fixed set of functions and parameterized SQL.
The loop is limited to six model rounds.
