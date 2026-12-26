"""A bounded tool-calling agent for site operations reports."""
import argparse
import json
import sqlite3
from urllib.parse import urlencode
from urllib.request import urlopen


def init_db():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE sites (name TEXT PRIMARY KEY, latitude REAL, longitude REAL)")
    db.executemany("INSERT INTO sites VALUES (?,?,?)", [
        ("london", 51.5, -0.12), ("paris", 48.86, 2.35)])
    return db


def lookup_site(db, name):
    row = db.execute("SELECT name, latitude, longitude FROM sites WHERE name = ?",
                     (name.lower(),)).fetchone()
    return dict(zip(("name", "latitude", "longitude"), row)) if row else {"error": "Unknown site"}


def get_weather(latitude, longitude):
    query = urlencode({"latitude": latitude, "longitude": longitude,
                       "current": "temperature_2m", "timezone": "UTC"})
    with urlopen("https://api.open-meteo.com/v1/forecast?" + query, timeout=15) as response:
        return json.load(response)["current"]


def tool(name, description, properties):
    return {"type": "function", "function": {
        "name": name, "description": description, "strict": True,
        "parameters": {"type": "object", "properties": properties,
                       "required": list(properties), "additionalProperties": False}}}


TOOLS = [
    tool("lookup_site", "Find site coordinates in the database",
         {"name": {"type": "string"}}),
    tool("get_weather", "Get current temperature at coordinates",
         {"latitude": {"type": "number"}, "longitude": {"type": "number"}}),
]


def dispatch(db, name, args):
    if name == "lookup_site":
        return lookup_site(db, args["name"])
    if name == "get_weather":
        return get_weather(args["latitude"], args["longitude"])
    return {"error": "Unknown tool"}


def run(question, db, model, max_rounds=6):
    from openai import OpenAI

    client = OpenAI()
    messages = [
        {"role": "system", "content": "Use the site database and weather tools to "
         "answer. Return a concise report with site, timestamp (UTC), temperature "
         "in Celsius, and any limitations. Never invent readings."},
        {"role": "user", "content": question},
    ]
    for _ in range(max_rounds):
        response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
        message = response.choices[0].message
        if not message.tool_calls:
            return message.content or "No report returned."
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            try:
                result = dispatch(db, call.function.name, json.loads(call.function.arguments))
            except (ValueError, KeyError, TypeError, OSError) as exc:
                result = {"error": str(exc)}
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result)})
    raise RuntimeError("Tool round limit reached")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", nargs="?", default="Report the temperature in London.")
    parser.add_argument("--model", default="gpt-4o-mini")
    parser.add_argument("--demo", action="store_true", help="Show database lookup without API calls")
    args = parser.parse_args()
    with init_db() as db:
        if args.demo:
            print(json.dumps(lookup_site(db, "london"), indent=2))
        else:
            print(run(args.question, db, args.model))


if __name__ == "__main__":
    main()
