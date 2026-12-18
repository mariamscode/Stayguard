# 04 – Build Your First AI Agent (Grok + Python)

How to read this: examples follow the current docs (https://docs.grok.com/developers/…, see 02) **and** were checked in two ways I could do without an API key: (1) the imports/function signatures exist in `xai-sdk 1.21.0` (I installed it), (2) the loop logic was run against a fake chat object (parallel calls, a tool that crashes, an unknown tool, max-steps). **The calls against the real Grok API are untested** – run Step 3 first tomorrow. Everything here is a *learning exercise with a toy tool*, not project code (see 09 for the pre-12:00 caveat).

## What an "agent" is (2 minutes)
A chatbot answers once. An agent runs a **loop**: the model either asks for a tool (a Python function you wrote) or gives a final answer. Python runs the tool and feeds the result back. Repeat until the model says it is done (or we stop it).
The model never runs your code. It only returns text like "call `get_temperature` with `{"city":"Vienna"}`". **Your Python decides what actually executes.**

```
you ─► model ──(tool_call: name+JSON args)──► your Python function ──(result)──► model ─► … ─► final answer
```

## Step 1 – Get and configure a key
1. Account at https://console.x.ai → load credits (docs: "load it with credits") → API Keys page → create key **[V]**. At the hackathon: credits are distributed on-site; ask how to get the key **[V/?]**.
2. Put it in a `.env` file (never commit it):
```
XAI_API_KEY=xai-...your key...
```
3. `.gitignore` must contain `.env`.

## Step 2 – Install
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install xai-sdk python-dotenv pydantic streamlit
```
(`openai` only if you choose the OpenAI client, see §Comparison.)

## Step 3 – First request
```python
# hello.py
import os
from dotenv import load_dotenv
from xai_sdk import Client
from xai_sdk.chat import system, user

load_dotenv()
client = Client(api_key=os.getenv("XAI_API_KEY"))

chat = client.chat.create(model="grok-4.7")          # model name from the docs [V]; if rejected, try "grok-4.3"
chat.append(system("You answer in one short sentence."))
chat.append(user("What can an AI agent do that a chatbot cannot?"))
response = chat.sample()
print(response.content)
print("cost (USD):", response.cost_usd)               # attribute exists in the SDK [V]; useful for our cost metric
```
If this prints an answer: your key, network and SDK work. Errors: 401 = wrong key; 429 = rate limit (wait); model-not-found = change the name (the SDK's type hints list older names but accept any string **[V]**).

## Step 4 – Define a Python function as a tool
Two things: the **function** and its **description** (name + JSON schema). The model only sees the description, so write it clearly.
```python
def get_temperature(city: str) -> dict:
    """Pretend weather lookup (toy)."""
    fake_db = {"vienna": 4, "cairo": 21}
    t = fake_db.get(city.lower())
    if t is None:
        return {"ok": False, "error": f"no data for {city}"}   # return errors as data, don't raise
    return {"ok": True, "city": city, "temp_c": t}
```
```python
from xai_sdk.chat import tool

TOOLS = [
    tool(
        name="get_temperature",
        description="Current temperature in Celsius for a city. Use when the user asks about weather.",
        parameters={
            "type": "object",
            "properties": {"city": {"type": "string", "description": "City name, e.g. Vienna"}},
            "required": ["city"],
        },
    )
]
REGISTRY = {"get_temperature": get_temperature}    # name -> function
```

## Step 5 – How Grok decides to call it
You pass `tools=TOOLS` when creating the chat. With `tool_choice="auto"` (default) the model decides per turn: answer in text, or return one or more tool calls. `"required"` forces a call, `"none"` disables, and you can force a specific function **[V]** function-calling docs. Descriptions are the "API documentation for the model": vague description → wrong or missing calls.

## Steps 6–9 – Execute, return results, loop, handle multiple calls
```python
# agent_loop.py  (the whole "agent" is this ~25-line function)
import json
from xai_sdk.chat import tool_result
from xai_sdk.tools import get_tool_call_type

def run_agent(chat, registry: dict, max_steps: int = 10, on_event=print) -> str:
    for step in range(1, max_steps + 1):
        response = chat.sample()                                   # one model call
        calls = [tc for tc in (response.tool_calls or [])
                 if get_tool_call_type(tc) == "client_side_tool"]  # only OUR functions; built-in tools (web_search) are run by xAI
        if not calls:                                              # no function requested -> this is the final answer
            return response.content
        chat.append(response)                                      # keep the model's turn (with its tool calls) in the history
        for tc in calls:                                           # parallel tool calls: answer ALL of them
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)           # arguments arrive as a JSON string
                on_event({"step": step, "tool": name, "args": args})
                result = registry[name](**args)                    # <- YOUR Python runs here
            except Exception as e:                                 # never let a tool crash the agent
                result = {"ok": False, "error": f"{type(e).__name__}: {e}"}
            on_event({"step": step, "tool": name, "result": result})
            chat.append(tool_result(json.dumps(result), tool_call_id=tc.id))   # send the result back
    return "STOPPED: max_steps reached"                            # stopping condition #2
```
```python
# run_toy.py
import os
from dotenv import load_dotenv
from xai_sdk import Client
from xai_sdk.chat import system, user
from agent_loop import run_agent
from tools_toy import TOOLS, REGISTRY      # the Step 4 code

load_dotenv()
client = Client(api_key=os.getenv("XAI_API_KEY"))
chat = client.chat.create(model="grok-4.7", tools=TOOLS)
chat.append(system("Use tools for facts. Be brief."))
chat.append(user("Is it warmer in Vienna or Cairo right now, and by how much?"))
print(run_agent(chat, REGISTRY))
```
What you should see: one step where the model asks for **two** `get_temperature` calls at once (parallel calls are on by default **[V]**), then a final answer. That is the whole mechanism: call → result → call → … → answer. Verified-by-fake-chat behaviours: two calls in one response are both answered; a raising tool becomes `{"ok": False, "error": …}` and the loop continues; an unknown tool name is reported as an error instead of crashing.

Mixing with built-in tools (what StayGuard does): add `from xai_sdk.tools import web_search` and pass `tools=[*TOOLS, web_search()]`. xAI executes web search on its servers; `response.tool_calls` may then contain both kinds, which is why the loop filters with `get_tool_call_type(...) == "client_side_tool"` **[V]**. Citations: `response.citations` (attribute exists **[V]**) – copy these URLs into your evidence provenance set.

## Step 10 – Structured JSON results
Use Pydantic; the API then guarantees the shape (for supported schema features) **[V]** structured-outputs docs.
```python
from pydantic import BaseModel
from xai_sdk.chat import user

class Comparison(BaseModel):
    warmer_city: str
    difference_c: float
    note: str

report_chat = client.chat.create(model="grok-4.7")     # a fresh chat WITHOUT tools is the most robust way
report_chat.append(user('Data: {"vienna": 4, "cairo": 21}. Which city is warmer and by how much?'))
response, result = report_chat.parse(Comparison)         # returns (raw response, Comparison instance) [V]
print(result.warmer_city, result.difference_c)
```
Alternative on the OpenAI client: `client.responses.parse(..., text_format=Comparison)` and read `output_parsed` **[V]**. Limits: no recursive refs via `definitions` (use `$defs`), no empty `enum`, regex without `\b`/`\p{}` **[V]**.
For StayGuard: **let the agent loop gather evidence; let a second tool-less call write the report from the ledger** (03 §12).

Images in a request (needed for the listing screenshot):
```python
import base64
from xai_sdk.chat import user, image

b64 = base64.b64encode(open("room.jpg", "rb").read()).decode()
chat.append(user("Extract name, address and price from this screenshot.",
                 image(f"data:image/jpeg;base64,{b64}", detail="high")))
```
(`image(url, detail=…)` exists with `detail` in {auto, low, high} **[V signature]**; base64 data URLs and https URLs are documented **[V]**; ≤25 MiB, JPEG/PNG/WebP/ICO.)

## Step 11 – Connect to Streamlit
Make the loop a **generator** that yields events; Streamlit renders them as they arrive.
```python
# iter_agent.py
import json
from xai_sdk.chat import tool_result
from xai_sdk.tools import get_tool_call_type

def iter_agent(chat, registry, max_steps=10):
    for step in range(1, max_steps + 1):
        response = chat.sample()
        calls = [tc for tc in (response.tool_calls or []) if get_tool_call_type(tc) == "client_side_tool"]
        if not calls:
            yield {"type": "final", "text": response.content}
            return
        chat.append(response)
        for tc in calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments)
                yield {"type": "tool_call", "step": step, "tool": name, "args": args}
                result = registry[name](**args)
            except Exception as e:
                result = {"ok": False, "error": f"{type(e).__name__}: {e}"}
            yield {"type": "tool_result", "step": step, "tool": name, "result": result}
            chat.append(tool_result(json.dumps(result), tool_call_id=tc.id))
    yield {"type": "final", "text": "STOPPED: max_steps reached"}
```
```python
# app_toy.py  ->  streamlit run app_toy.py
import os, streamlit as st
from dotenv import load_dotenv
from xai_sdk import Client
from xai_sdk.chat import system, user
from iter_agent import iter_agent
from tools_toy import TOOLS, REGISTRY

load_dotenv()
st.title("Toy agent")
question = st.text_input("Ask something", "Is it warmer in Vienna or Cairo?")
if st.button("Run") and question:
    client = Client(api_key=os.getenv("XAI_API_KEY"))
    chat = client.chat.create(model="grok-4.7", tools=TOOLS)
    chat.append(system("Use tools for facts. Be brief."))
    chat.append(user(question))
    log = st.container()
    for ev in iter_agent(chat, REGISTRY):                  # runs step by step; UI updates live
        with log:
            if ev["type"] == "tool_call":
                st.write(f"🔧 **{ev['tool']}** `{ev['args']}`")
            elif ev["type"] == "tool_result":
                st.write("↳", ev["result"])
            else:
                st.success(ev["text"])
```
No threads or async are needed; a blocking generator is fine for a 1–2 minute investigation.

## Comparison: which client/framework?

| Option | Pros | Cons | Verdict for us |
|---|---|---|---|
| **xAI SDK** (`xai-sdk`) | Official; built-in `web_search` helpers, `chat.parse(Pydantic)`, `get_tool_call_type`, `response.cost_usd`, `citations`; no base URL to guess (SDK talks to `api.x.ai` internally **[V from package]**) | gRPC-style objects; fewer Stack Overflow answers | **Recommended** |
| OpenAI SDK + Responses API | You may already know it; docs show a full tool loop with `previous_response_id` | Docs disagree on base URL (`api.grok.com/v1` vs `api.x.ai/v1`) → 5 min of guessing **[V]**; you manage `function_call_output` items by hand | Good fallback if the xAI SDK misbehaves |
| Frameworks (LangChain `langchain-xai`, LangGraph, CrewAI…) | Prebuilt patterns | More abstractions to debug at hour 4; you learn less; xAI-specific features lag; the jury sees Python glue either way | **Avoid** – our loop is 25 lines |

Fallback loop shape on the OpenAI client (from the docs' description; not run): `client.responses.create(model, input, tools)` → for each `item` in `response.output` with `item.type == "function_call"`: run it, build `{"type":"function_call_output","call_id": item.call_id, "output": json.dumps(result)}` → send all outputs with `previous_response_id=response.id` → read items with `item.type == "message"` **[V]**. Function tools on that API are defined flat (`{"type":"function","name":…,"description":…,"parameters":…}`) **[A – OpenAI Responses convention, not shown in the page excerpt I read]**.

## Debugging cheatsheet
- Print every `on_event`. If the model never calls your tool: improve `description`, or test with `tool_choice="required"`.
- Tool args wrong/missing: tighten the JSON schema (`required`, `enum`, `description`).
- Loops forever: `max_steps`, and tell it "Maximum 12 tool rounds" in the system prompt.
- Cost: sum `response.cost_usd` (if present) and log built-in tool use (`response.server_side_tool_usage` exists **[V]**).
- Slow: use `grok-4.3` ($1.25/$2.50 per 1M tokens) for dev/testing, `grok-4.7` for the demo **[V prices]**; set `reasoning_effort="low"` where supported (parameter exists in the SDK **[V]**, effect not measured).

## Self-test (20 min tomorrow morning, before 12:00)
1. Step 3 prints an answer. 2. Toy loop calls two tools in parallel. 3. `parse()` returns a `Comparison`. 4. Streamlit shows live events. If any step fails, fix it **before** 12:00; it will cost you 30 minutes if you find out at 13:00.
