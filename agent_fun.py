# agent_fun.py — Weekend Wizard Agent Client

import asyncio
import json
import re
import sys
from contextlib import AsyncExitStack
from typing import Any, Dict, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

try:
    from ollama import chat as ollama_chat
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False
    print("[WARN] ollama not found. Running in STUB mode.")

MODEL = "mistral:7b"

SYSTEM_PROMPT = """\
You are Weekend Wizard. For each user request, output ALL the tool calls you need PLUS the final action, one JSON object per line.

Available tools:
{"action":"get_weather","args":{"latitude":40.7128,"longitude":-74.0060}}
{"action":"book_recs","args":{"topic":"mystery","limit":2}}
{"action":"random_joke","args":{}}
{"action":"random_dog","args":{}}
{"action":"random_cat","args":{}}
{"action":"get_advice","args":{}}
{"action":"get_riddle","args":{}}
{"action":"number_trivia","args":{}}
{"action":"trivia","args":{}}
{"action":"final","answer":"FILL_IN_AFTER_TOOLS"}

RULES:
- Output one JSON object per line, no markdown, no backticks, no explanation.
- Always end with {"action":"final","answer":"I will fill this in after getting tool results"}
- For weather, extract lat/lon from the user message.
- For books, use the topic the user mentioned.

EXAMPLE — user says "give me a joke and a dog pic":
{"action":"random_joke","args":{}}
{"action":"random_dog","args":{}}
{"action":"final","answer":"I will fill this in after getting tool results"}

EXAMPLE — user says "plan my saturday at (40.7128, -74.0060) with mystery books, joke, dog pic":
{"action":"get_weather","args":{"latitude":40.7128,"longitude":-74.0060}}
{"action":"book_recs","args":{"topic":"mystery","limit":2}}
{"action":"random_joke","args":{}}
{"action":"random_dog","args":{}}
{"action":"final","answer":"I will fill this in after getting tool results"}
"""

PLACEHOLDER_MARKERS = [
    "[dog","[url","[joke","[temp","[book","[image",
    "placeholder","dog_image_url","insert ","your_url",
    "fill_in","fill in","tool results",
    "[cat","[advice","[riddle","[fact","[number"
]

def strip_think(text: str) -> str:
    return re.sub(r"<think>[\s\S]*?</think>", "", text).strip()

def extract_all_json(text: str) -> List[Dict]:
    text = strip_think(text).strip()

    results = []

    for line in text.splitlines():
        line = line.strip()

        if not line:
            continue

        try:
            obj = json.loads(line)

            if isinstance(obj, dict) and "action" in obj:
                results.append(obj)

        except json.JSONDecodeError:
            pass

    return results
    
def llm_call(messages: List[Dict], temperature: float = 0.1) -> str:
    resp = ollama_chat(model=MODEL, messages=messages, options={"temperature": temperature})
    return resp["message"]["content"]

def fmt(tool: str, payload: str) -> str:
    try:
        d = json.loads(payload)
        if tool == "get_weather":
            temp  = d.get("temperature_2m","?")
            feels = d.get("apparent_temperature","")
            wind  = d.get("wind_speed_10m","?")
            desc  = d.get("description","")
            hum   = d.get("relative_humidity_2m","")
            out   = f"Condition={desc} Temp={temp}C"
            if feels: out += f" FeelsLike={feels}C"
            if hum:   out += f" Humidity={hum}%"
            out += f" Wind={wind}kmh"
            return f"[tool:get_weather] {out}"
        if tool == "book_recs":
            books = d.get("results",[])
            lines = [f"[tool:book_recs] topic={d.get('topic')}"]
            for i,b in enumerate(books,1):
                yr = f"({b.get('year','')})" if b.get("year") else ""
                lines.append(f"  {i}. {b['title']} by {b.get('author','?')} {yr}")
            return "\n".join(lines)
        if tool == "random_joke":
            return f"[tool:random_joke] {d.get('joke','No joke')}"
        if tool == "random_dog":
            url = d.get("image_url") or d.get("message","?")
            return f"[tool:random_dog] URL={url}"
        if tool == "random_cat":
            url = d.get("image_url") or d.get("message","?")
            return f"[tool:random_cat] URL={url}"
        if tool == "get_riddle":
            return f"[tool:get_riddle] Riddle={d.get('riddle')} | Answer={d.get('answer')}"
        if tool == "number_trivia":
            return f"[tool:number_trivia] Fact={d.get('fact')}"
        if tool == "get_advice":
            return f"[tool:get_advice] {d.get('advice','No advice')}"
        if tool == "trivia":
            opts = " / ".join(d.get("options",[]))
            return (f"[tool:trivia] {d.get('question')} | "
                    f"Options: {opts} | Correct: {d.get('correct_answer')}")
        if "error" in d:
            return f"[tool:{tool}] ERROR: {d['error']}"
        return f"[tool:{tool}] {payload}"
    except:
        return f"[tool:{tool}] {payload}"

def build_final(results: List[str]) -> str:
    """Always build final answer from REAL tool results — never trust LLM for values."""
    out = ["Here's your Weekend Wizard update!\n"]
    for r in results:
        if "tool:get_weather" in r:
            out.append("Weather: " + r.replace("[tool:get_weather] ",""))
        elif "tool:book_recs" in r:
            out.append("\nBooks:\n" + r.replace("[tool:book_recs] ",""))
        elif "tool:random_joke" in r:
            out.append("\nJoke: " + r.replace("[tool:random_joke] ",""))
        elif "tool:random_dog" in r:
            url = r.replace("[tool:random_dog] URL=","")
            out.append(f"\nDog pic: {url}")
        elif "tool:random_cat" in r:
            url = r.replace("[tool:random_cat] URL=","")
            out.append(f"\nCat pic: {url}")
        elif "tool:get_advice" in r:
            out.append("\nAdvice: " + r.replace("[tool:get_advice] ",""))
        elif "tool:get_riddle" in r:
            out.append("\nRiddle: " + r.replace("[tool:get_riddle] ",""))
        elif "tool:number_trivia" in r:
            out.append("\nNumber Fact: " + r.replace("[tool:number_trivia] ",""))
        elif "tool:trivia" in r:
            out.append("\nTrivia: " + r.replace("[tool:trivia] ",""))
    out.append("\nHave an amazing time!")
    return "\n".join(out)

def filter_actions_by_relevance(actions: List[Dict], user_input: str) -> List[Dict]:
    p = user_input.lower()
    if any(w in p for w in ["plan", "weekend", "saturday", "sunday", "cozy", "chill"]):
        return actions

    KEYWORDS = {
        "get_weather": ["weather", "temp", "forecast", "degree", "temperature", "(", ","],
        "book_recs": ["book", "read", "rec", "novel", "literature"],
        "random_joke": ["joke", "funny", "laugh", "humor", "giggle"],
        "random_dog": ["dog", "puppy", "woof", "pet"],
        "random_cat": ["cat", "kitty", "meow", "kitten", "feline"],
        "get_advice": ["advice", "wisdom", "tip"],
        "get_riddle": ["riddle", "brainteaser", "puzzle"],
        "number_trivia": ["number", "math", "digit"],
        "trivia": ["trivia", "quiz", "question", "fact"]
    }

    filtered = []
    for act in actions:
        action_name = act.get("action")
        if action_name == "final":
            filtered.append(act)
            continue

        kws = KEYWORDS.get(action_name)
        if kws:
            if action_name == "random_dog" and any(w in p for w in ["cat", "kitty", "feline"]):
                continue
            if action_name == "trivia" and any(w in p for w in ["number", "math", "riddle", "puzzle"]):
                continue
            if any(w in p for w in kws):
                filtered.append(act)
        else:
            filtered.append(act)

    return filtered

def has_placeholder(text: str) -> bool:
    t = text.lower()
    return any(p in t for p in PLACEHOLDER_MARKERS)

# ---------------------------------------------------------------------------
# STUB — keyword-based, no LLM
# ---------------------------------------------------------------------------
def stub_steps(user_input: str) -> List[Dict]:
    p     = user_input.lower()
    steps = []
    coord = re.search(r"\(?\s*(-?\d+\.?\d*)\s*,\s*(-?\d+\.?\d*)\s*\)?", user_input)

    if any(w in p for w in ["weather","temperature","temp","degrees","forecast"]):
        lat,lon = (coord.group(1),coord.group(2)) if coord else ("40.7128","-74.0060")
        steps.append({"action":"get_weather","args":{"latitude":float(lat),"longitude":float(lon)}})

    if any(w in p for w in ["book","read","mystery","sci-fi","fiction","fantasy","thriller"]):
        topic = next((w for w in ["mystery","sci-fi","fantasy","thriller","romance"] if w in p),"fiction")
        steps.append({"action":"book_recs","args":{"topic":topic,"limit":2}})

    if any(w in p for w in ["joke","funny","laugh","humor"]):
        steps.append({"action":"random_joke","args":{}})

    if any(w in p for w in ["dog","puppy","woof","pet","pic","photo","picture","image"]) and not any(w in p for w in ["cat", "kitty", "feline"]):
        steps.append({"action":"random_dog","args":{}})

    if any(w in p for w in ["cat","kitty","meow","kitten","feline"]):
        steps.append({"action":"random_cat","args":{}})

    if any(w in p for w in ["advice","wisdom","tip"]):
        steps.append({"action":"get_advice","args":{}})

    if any(w in p for w in ["riddle","brainteaser","puzzle"]):
        steps.append({"action":"get_riddle","args":{}})

    if any(w in p for w in ["number","math","digit"]):
        steps.append({"action":"number_trivia","args":{}})

    if any(w in p for w in ["trivia","quiz","question","fact"]) and not any(w in p for w in ["number", "math", "riddle", "puzzle", "brainteaser"]):
        steps.append({"action":"trivia","args":{}})

    if not steps or any(w in p for w in ["plan","weekend","saturday","sunday","cozy","chill"]):
        if not any(s["action"]=="get_weather" for s in steps) and coord:
            steps.insert(0,{"action":"get_weather","args":{"latitude":float(coord.group(1)),"longitude":float(coord.group(2))}})
        if not any(s["action"]=="random_joke" for s in steps):
            steps.append({"action":"random_joke","args":{}})
        if not any(s["action"]=="random_dog" or s["action"]=="random_cat" for s in steps):
            # Default to random dog if neither is requested but we want a random pet pic
            steps.append({"action":"random_dog","args":{}})

    return steps

# ---------------------------------------------------------------------------
# MAIN LOOP
# ---------------------------------------------------------------------------
async def run_agent(session: ClientSession) -> None:
    tools   = (await session.list_tools()).tools
    t_index = {t.name: t for t in tools}

    print("\nConnected! Tools:", ", ".join(t_index.keys()))
    print("-"*60)
    print("Examples:")
    print('  "Give me a dog pic."')
    print('  "Tell me a joke."')
    print('  "What is the weather at (40.7128, -74.0060)?"')
    print('  "Plan a cozy Saturday in New York at (40.7128, -74.0060) with 2 mystery books, joke, and dog pic."')
    print('  "Give me one trivia question."')
    print('Type "exit" to quit.')
    print("-"*60)

    history: List[Dict] = [{"role":"system","content":SYSTEM_PROMPT}]

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye! Have a great weekend!")
            break
        if not user_input: continue
        if user_input.lower() in {"exit","quit","bye","q"}:
            print("Bye! Have a great weekend!")
            break

        history.append({"role":"user","content":user_input})
        results_this_turn: List[str] = []
        tools_called_cli: List[Dict] = []
        print("Thinking...", end="", flush=True)

        try:
            # ----------------------------------------------------------------
            # LLM MODE — mistral gives us all actions at once, we execute them
            # ----------------------------------------------------------------
            if OLLAMA_AVAILABLE:
                raw = llm_call(history)
                actions = extract_all_json(raw)

                if not actions:
                    print("\r[warn] No valid JSON from LLM. Trying stub mode for this turn.")
                    actions = stub_steps(user_input)
                else:
                    # Safeguard: ensure that if a specific keyword matches in stub_steps, it is executed
                    stub = stub_steps(user_input)
                    for s_act in stub:
                        if not any(a.get("action") == s_act["action"] for a in actions):
                            actions.insert(0, s_act)
                actions = filter_actions_by_relevance(actions, user_input)

                # Execute each action in order
                for decision in actions:
                    action = decision.get("action","")

                    if action == "final":
                        # Always build from real tool results
                        print("\r"+" "*50+"\r", end="")
                        answer = build_final(results_this_turn)
                        
                        # Reflection Step
                        print("\rReflecting...", end="", flush=True)
                        ref = await reflect_on_answer(user_input, answer, tools_called_cli)
                        print("\r" + " " * 50 + "\r", end="") # Clear line
                        
                        if ref["modified"]:
                            print(f"[Reflection Override] Original answer modified. Reason: {ref['explanation']}")
                            answer = ref["corrected_answer"]
                        else:
                            print(f"[Reflection Verified] {ref['explanation']}")
                            
                        print(f"\nWeekend Wizard:\n{answer}")
                        history.append({"role":"assistant","content":answer})
                        break

                    elif action in t_index:
                        args = decision.get("args",{})
                        print(f"\rCalling {action}...", end="", flush=True)
                        try:
                            res     = await session.call_tool(action, args)
                            payload = res.content[0].text if res.content else res.model_dump_json()
                            try:
                                raw_data = json.loads(payload)
                            except:
                                raw_data = {"raw": payload}
                        except Exception as e:
                            payload = json.dumps({"error":str(e)})
                            raw_data = {"error":str(e)}
                        
                        formatted = fmt(action, payload)
                        results_this_turn.append(formatted)
                        tools_called_cli.append({
                            "name": action,
                            "args": args,
                            "result": raw_data,
                            "formatted": formatted
                        })
                        print(f"\r{action} done.{' '*20}", end="", flush=True)

                    else:
                        # Unknown action — skip
                        pass

                else:
                    # Loop ended without hitting "final" — build answer anyway
                    if results_this_turn:
                        print("\r"+" "*50+"\r", end="")
                        answer = build_final(results_this_turn)
                        
                        # Reflection Step
                        print("\rReflecting...", end="", flush=True)
                        ref = await reflect_on_answer(user_input, answer, tools_called_cli)
                        print("\r" + " " * 50 + "\r", end="")
                        
                        if ref["modified"]:
                            print(f"[Reflection Override] Original answer modified. Reason: {ref['explanation']}")
                            answer = ref["corrected_answer"]
                        else:
                            print(f"[Reflection Verified] {ref['explanation']}")
                            
                        print(f"\nWeekend Wizard:\n{answer}")
                        history.append({"role":"assistant","content":answer})

            # ----------------------------------------------------------------
            # STUB MODE
            # ----------------------------------------------------------------
            else:
                for step_data in stub_steps(user_input):
                    action = step_data["action"]
                    args   = step_data.get("args",{})
                    if action not in t_index: continue
                    print(f"\rCalling {action}...", end="", flush=True)
                    try:
                        res     = await session.call_tool(action, args)
                        payload = res.content[0].text if res.content else res.model_dump_json()
                        try:
                            raw_data = json.loads(payload)
                        except:
                            raw_data = {"raw": payload}
                    except Exception as e:
                        payload = json.dumps({"error":str(e)})
                        raw_data = {"error":str(e)}
                    
                    formatted = fmt(action, payload)
                    results_this_turn.append(formatted)
                    tools_called_cli.append({
                        "name": action,
                        "args": args,
                        "result": raw_data,
                        "formatted": formatted
                    })
                    print(f"\r{action} done.{' '*20}", end="", flush=True)

                print("\r"+" "*50+"\r", end="")
                answer = build_final(results_this_turn)
                print(f"\nWeekend Wizard:\n{answer}")

        except KeyboardInterrupt:
            print("\n(stopped)")
        except Exception as e:
            print(f"\r[ERROR] {e}")
            import traceback; traceback.print_exc()


REFLECTION_PROMPT = """\
You are an AI reviewer. Your job is to self-correct and reflect on the generated answer compared to the raw tool results and user query.

User Query: {query}
Raw Tool Results:
{tool_results}

Generated Answer:
{answer}

Evaluate the generated answer. Check:
1. Is it factually correct based ONLY on the Raw Tool Results?
2. Does it fully satisfy the User Query?
3. Are there any errors, placeholders, or missing info?

Respond ONLY with a single JSON object (no markdown, no backticks, no wrapping text):
{{
  "is_correct": true or false,
  "explanation": "Brief explanation of your evaluation",
  "corrected_answer": "If is_correct is false, provide the corrected answer. If true, repeat the original answer."
}}
"""

async def reflect_on_answer(user_input: str, original_answer: str, tools_called: List[Dict]) -> Dict[str, Any]:
    """
    Perform a self-correction (Reflexion) step using the LLM.
    Evaluates the generated answer against the actual query and raw tool results.
    """
    if not OLLAMA_AVAILABLE or not tools_called:
        return {
            "modified": False,
            "original_answer": original_answer,
            "explanation": "Ollama is not available or no tools were called; skipped reflection."
        }

    # Format the raw tool results
    tool_summary = []
    for tc in tools_called:
        tool_summary.append(
            f"Tool: {tc['name']}\nArguments: {json.dumps(tc['args'])}\nResult: {json.dumps(tc['result'])}"
        )
    formatted_tools = "\n---\n".join(tool_summary)
    
    prompt = REFLECTION_PROMPT.format(
        query=user_input,
        tool_results=formatted_tools,
        answer=original_answer
    )
    
    try:
        messages = [{"role": "system", "content": prompt}]
        raw = llm_call(messages, temperature=0.1)
        raw = strip_think(raw).strip()
        
        # Extract JSON from potential markdown wrapping
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            data = json.loads(match.group(0))
        else:
            data = json.loads(raw)
            
        is_correct = data.get("is_correct", True)
        explanation = data.get("explanation", "Passed reflection self-review.")
        corrected_answer = data.get("corrected_answer", original_answer)
        
        if not is_correct and corrected_answer and corrected_answer.strip() != original_answer.strip():
            return {
                "modified": True,
                "original_answer": original_answer,
                "corrected_answer": corrected_answer,
                "explanation": explanation
            }
    except Exception as e:
        return {
            "modified": False,
            "original_answer": original_answer,
            "explanation": f"Reflection evaluation failed to parse: {str(e)}"
        }
        
    return {
        "modified": False,
        "original_answer": original_answer,
        "explanation": "Answer verified as correct and complete."
    }

async def process_single_turn_api(user_input: str, history: List[Dict], session: ClientSession) -> Dict[str, Any]:
    """
    Process a single agent turn for API endpoint execution.
    Includes Perceive, Decide, Act, Observe, and Reflect steps.
    """
    tools = (await session.list_tools()).tools
    t_index = {t.name: t for t in tools}

    # Format history
    if not history:
        history = [{"role": "system", "content": SYSTEM_PROMPT}]
    elif history[0].get("role") != "system":
        history.insert(0, {"role": "system", "content": SYSTEM_PROMPT})

    history.append({"role": "user", "content": user_input})
    results_this_turn: List[str] = []
    tools_called = []

    # Decide tool actions based on input
    if OLLAMA_AVAILABLE:
        try:
            raw = llm_call(history)
            actions = extract_all_json(raw)
        except Exception:
            actions = []
        if not actions:
            actions = stub_steps(user_input)
        else:
            # Safeguard keyword execution
            stub = stub_steps(user_input)
            for s_act in stub:
                if not any(a.get("action") == s_act["action"] for a in actions):
                    actions.insert(0, s_act)
    else:
        actions = stub_steps(user_input)

    # Filter by query relevance
    actions = filter_actions_by_relevance(actions, user_input)

    # Act & Observe: Call tools and observe responses
    for decision in actions:
        action = decision.get("action", "")
        if action == "final":
            break
        elif action in t_index:
            args = decision.get("args", {})
            try:
                res = await session.call_tool(action, args)
                payload = res.content[0].text if res.content else res.model_dump_json()
                try:
                    raw_data = json.loads(payload)
                except Exception:
                    raw_data = {"raw": payload}
            except Exception as e:
                payload = json.dumps({"error": str(e)})
                raw_data = {"error": str(e)}

            formatted = fmt(action, payload)
            results_this_turn.append(formatted)
            tools_called.append({
                "name": action,
                "args": args,
                "result": raw_data,
                "formatted": formatted
            })

    # Generate initial answer
    answer = build_final(results_this_turn)
    
    # Reflect: Verify and self-correct
    reflection_log = await reflect_on_answer(user_input, answer, tools_called)
    if reflection_log.get("modified"):
        answer = reflection_log["corrected_answer"]
        
    history.append({"role": "assistant", "content": answer})

    return {
        "answer": answer,
        "tools_called": tools_called,
        "history": history,
        "reflection": reflection_log
    }

# ---------------------------------------------------------------------------
# ENTRY
# ---------------------------------------------------------------------------
async def main() -> None:
    server = sys.argv[1] if len(sys.argv) > 1 else "server_fun.py"
    print("Starting Weekend Wizard...")
    print(f"  Model : {MODEL} | Ollama: {'YES' if OLLAMA_AVAILABLE else 'NO (stub mode)'}")
    async with AsyncExitStack() as stack:
        stdio = await stack.enter_async_context(
            stdio_client(StdioServerParameters(command=sys.executable, args=[server]))
        )
        r_in, w_out = stdio
        session = await stack.enter_async_context(ClientSession(r_in, w_out))
        await session.initialize()
        await run_agent(session)

if __name__ == "__main__":
    asyncio.run(main())