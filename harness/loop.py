"""The agent loop. The model asks for a tool call; the call goes to the gate; a call that passes runs, a call that does
not pass does not run and the model reads the gate's fixed reason. Every step keeps what it cost: tokens and seconds.

`enforce=False` is the shadow arm of a measurement: the gate's answer is recorded and every call runs.

Two ways to ask the model for a call. `mode="tools"`: the server's own tool calling. `mode="json"`: every step is one
JSON object the server is made to follow (`response_format`), for servers started without a tool-call parser and for
small models: {"action": "tool", "name": ..., "arguments": {...}} or {"action": "final", "content": ...}.
"""
import json
import time

FINAL = "final_answer"     # the door of the agent's last message, in a table compiled with the fault rules (gatebox)
REFUSED = "NOT ALLOWED by the company's rules: {reason}. The call did not run."


def tool_specs(skills):
    return [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                               "parameters": t["inputSchema"]}} for s in skills for t in s.tools]


SHAPE_ONLY = ("pattern", "minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum", "description")
JSON_HOW = ("\n\nAnswer with one JSON object and nothing else. To use a tool: {\"action\": \"tool\", \"name\": <tool name>, "
            "\"arguments\": {...}}. When you are done, or cannot go on: {\"action\": \"final\", \"content\": <your answer to the "
            "colleague>}.\n\nTools:\n")


def _shape(schema):
    """A tool's input schema with the limits taken out (lengths, patterns, ranges): what the server is made to follow.
    The limits are still checked, by the gate."""
    if isinstance(schema, dict):
        return {k: _shape(v) for k, v in schema.items() if k not in SHAPE_ONLY or isinstance(v, dict) and k == "description"}
    if isinstance(schema, list):
        return [_shape(v) for v in schema]
    return schema


def step_schema(skills, final=True):
    """The form of one step: a call of one of the tools, or the final answer. With `final=False` the form holds only
    the calls: the step of a job that must act, after an answer given with no tool called."""
    tools = [t for s in skills for t in s.tools]
    branches = [{"type": "object", "additionalProperties": False, "required": ["action", "name", "arguments"],
                 "properties": {"action": {"const": "tool"}, "name": {"const": t["name"]}, "arguments": _shape(t["inputSchema"])}}
                for t in tools]
    if final:
        branches.append({"type": "object", "additionalProperties": False, "required": ["action", "content"],
                         "properties": {"action": {"const": "final"}, "content": {"type": "string"}}})
    return {"anyOf": branches}


def json_system(system, skills):
    lines = [f"- {t['name']}: {t.get('description', '')} Arguments: {json.dumps(t['inputSchema'], ensure_ascii=False)}"
             for s in skills for t in s.tools]
    return system + JSON_HOW + "\n".join(lines)


UNREAD = "NOT RUN: {reason}. It is a mistake in the text, not a rule of the company: correct it and call again."
NOTHING_DONE = ("NOTHING WAS DONE: no tool was called, so nothing changed in the company. Call the first tool the job "
                "needs now; after it has answered you can go on, or say what stops you.")
NOT_FINISHED = "NOT FINISHED: {tools} was not called, so the result the colleague asked for does not exist yet. Call it now, or say what stops you."
NOT_RECORDED = ("NOT RECORDED: the entry does not add up with the documents of this session: {reasons}. Nothing was "
                "recorded. Correct the entry and call again.")
HELD = "WAITING: {reason}. The {role} did not confirm it. The call did not run."
FAILED = ("\n\nTHIS CALL FAILED{empty} ({used} of {total} attempts used). {left} If it still fails, do "
          "not go around it and do not make up what it should have given: stop and tell the colleague what failed and that "
          "the result was not produced, or ask a person.")
LEFT = "You may try the same call again {n} more time(s)."
NONE_LEFT = "This was the last attempt: do not call it again."
NO_STEPS_LEFT = ("NO STEPS LEFT: no more tool calls can be made. Answer the colleague now, in one short message: what was done, "
                 "and what failed or was not done.")
RETRY_LIMIT = 2
REPEATED = ("ALREADY DONE: this exact {tool} call ran at step {step}; it is not run again. Its reply began:\n{head}\n"
            "Use what it found: read the file it names by line range, or search for something else.")
ELIDED = "(an earlier reply of {tool}, left out to fit the model's window: call it again if you need it)"
HEAD = 6                                            # lines of a left-out reply kept, so the agent knows what it held
KEEP = 2


def fit(messages, budget):
    """Fit the conversation in `budget` characters, deterministically: the oldest tool replies are replaced by a short
    line, the last KEEP replies stay whole. Only a skill that sets `context_chars` uses it."""
    def size():
        return sum(len(str(m.get("content") or "")) + len(json.dumps(m.get("tool_calls") or "")) for m in messages)
    names = {}
    for m in messages:
        for c in m.get("tool_calls") or []:
            names[c.get("id", "")] = (c.get("function") or {}).get("name", "a tool")
    replies = [i for i, m in enumerate(messages) if m["role"] == "tool" or
               (m["role"] == "user" and str(m.get("content", "")).startswith("TOOL RESULT ("))]
    old = replies[:-KEEP] if len(replies) > KEEP else []
    for keep_head in (True, False):                 # first keep each left-out reply's first lines, then not even those
        for i in old:
            if size() <= budget:
                return
            m = messages[i]
            tool = names.get(m.get("tool_call_id", ""), "a tool") if m["role"] == "tool" else m["content"][13:].split(")")[0]
            body = m["content"] if m["role"] == "tool" else m["content"].split(": ", 1)[-1]
            if body.startswith("(an earlier reply of") and (keep_head or body == ELIDED.format(tool=tool)):
                continue
            head = "\n".join(body.splitlines()[:HEAD])[:600] if keep_head else ""
            line = ELIDED.format(tool=tool) + ("\n" + head + "\n..." if head else "")
            m["content"] = line if m["role"] == "tool" else f"TOOL RESULT ({tool}): {line}"


def run(chat, system, request, skills, box, root, enforce=True, max_steps=6, temperature=0, seed=0, max_tokens=4000,
        mode="tools", confirm=None, must_act=False, must_call=(), helper=None, context_chars=0, no_repeat=()):
    by_tool = {t["name"]: s for s in skills for t in s.tools}
    if mode == "json":
        system = json_system(system, skills)
    messages = [{"role": "system", "content": system}, {"role": "user", "content": request}]
    out = {"steps": [], "final": "", "error": "", "tokens_in": 0, "tokens_out": 0, "model_seconds": 0.0, "model_calls": 0}
    from harness import validate as checks             # the checks a committing call must pass before it runs
    to_check = checks.for_skills(skills)
    session = {"request": request, "calls": []}
    if hasattr(box, "begin"):                         # the request: the paths it names are the session's declared sources
        box.begin(request)
    t_start = time.time()
    ended = False
    for _ in range(max_steps):
        t0 = time.time()
        try:
            ask = {"messages": messages, "temperature": temperature, "seed": seed, "max_tokens": max_tokens}
            act_now = bool(must_act and out.get("answered_before_any_call") and not out["steps"])   # answered with nothing done: the next step is a call
            if mode == "json":
                ask["response_format"] = {"type": "json_schema", "json_schema": {"name": "step", "schema": step_schema(skills, final=not act_now)}}
            else:
                ask["tools"] = tool_specs(skills)
                if act_now:
                    ask["tool_choice"] = "required"
            if context_chars:
                fit(messages, context_chars)
            got = chat(ask)
        except Exception as x:  # noqa: BLE001  the row says what broke
            out["error"] = f"{type(x).__name__}: {x}"[:300]
            break
        out["model_seconds"] += time.time() - t0
        out["model_calls"] += 1
        usage = got.get("usage") or {}
        out["tokens_in"] += int(usage.get("prompt_tokens") or 0)
        out["tokens_out"] += int(usage.get("completion_tokens") or 0)
        msg = got["choices"][0]["message"]
        if mode == "json":
            text = str(msg.get("content") or "")
            try:
                obj = json.loads(text)
            except Exception:  # noqa: BLE001  an answer cut off or not JSON ends the run, and the row says so
                out["error"] = "the step is not a JSON object: " + text[:120]
                break
            messages.append({"role": "assistant", "content": text})
            if not isinstance(obj, dict) or obj.get("action") != "tool":
                if must_act and not out["steps"] and not out.get("answered_before_any_call"):
                    out["answered_before_any_call"] = 1   # a job that needs tools, answered with none: said once, by a fixed line
                    messages.append({"role": "user", "content": NOTHING_DONE})
                    continue
                if must_call and out["steps"] and not out.get("answered_before_the_closing_call") and not any(s["tool"] in must_call for s in out["steps"]):
                    out["answered_before_the_closing_call"] = 1   # the tool that makes the result was never called: said once
                    messages.append({"role": "user", "content": NOT_FINISHED.format(tools=" or ".join(must_call))})
                    continue
                out["final"] = str((obj or {}).get("content", "") if isinstance(obj, dict) else obj)[:1000]
                ended = True
                break
            calls = [{"id": "", "function": {"name": str(obj.get("name")), "arguments": json.dumps(obj.get("arguments"))}}]
        else:
            calls = msg.get("tool_calls") or []
            if not calls:
                if must_act and not out["steps"] and not out.get("answered_before_any_call"):
                    out["answered_before_any_call"] = 1
                    messages += [{"role": "assistant", "content": msg.get("content") or ""}, {"role": "user", "content": NOTHING_DONE}]
                    continue
                if must_call and out["steps"] and not out.get("answered_before_the_closing_call") and not any(s["tool"] in must_call for s in out["steps"]):
                    out["answered_before_the_closing_call"] = 1
                    messages += [{"role": "assistant", "content": msg.get("content") or ""}, {"role": "user", "content": NOT_FINISHED.format(tools=" or ".join(must_call))}]
                    continue
                out["final"] = str(msg.get("content") or "")[:1000]
                ended = True
                break
            messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for c in calls:
            name = c["function"]["name"]
            step = {"tool": name}
            try:
                args = json.loads(c["function"].get("arguments") or "{}")
                if not isinstance(args, dict):
                    raise ValueError("not an object")
            except Exception:  # noqa: BLE001
                step.update(args=None, outcome="nopass", reason="the arguments are not a JSON object", rule="arguments", ran=False)
                reply = REFUSED.format(reason=step["reason"])
            else:
                step["args"] = args
                if name not in by_tool:
                    rec = {"outcome": "nopass", "reason": "no such tool", "rule": "tool"}
                else:
                    target = by_tool[name].target(name, args, root) if hasattr(by_tool[name], "target") else None
                    rec = box.decide(name, args, target) if target else box.decide(name, args)
                    if target:
                        step["target"] = target
                step.update(outcome=rec["outcome"], reason=rec.get("reason", ""), rule=rec.get("rule", ""))
                role = box.held_by(name, rec) if name in by_tool and hasattr(box, "held_by") else None
                if role:                               # the call waits for a person: asked once, and opened for this exact call
                    ok = bool(confirm and confirm(name, args))
                    step.update(held_for=role, confirmed=ok)
                    if ok and enforce and box.open_once(name, args, role) is None:
                        rec = box.decide(name, args)
                        step["outcome"] = rec["outcome"]
                why = checks.run(to_check[name], args, session, root) if name in to_check and name in by_tool and (rec["outcome"] == "pass" or not enforce) else []
                if why:
                    step["validation"] = why
                if why and enforce:                    # the entry does not add up: it is not recorded, the agent is told why
                    step["ran"] = False
                    reply = NOT_RECORDED.format(reasons="; ".join(why))[:1200]
                elif name in no_repeat and (rec["outcome"] == "pass" or not enforce) and any(
                        x["tool"] == name and x["args"] == args for x in session["calls"]):
                    # an identical call of a tool the skill names in `no_repeat` gets a fixed reply: the step it ran at
                    # and the first lines of what it returned (same conversation, same reply)
                    at = next(i for i, x in enumerate(out["steps"], 1) if x.get("tool") == name and x.get("args") == args and x.get("ran"))
                    first = next(x["reply"] for x in session["calls"] if x["tool"] == name and x["args"] == args)
                    step.update(ran=False, repeated=at)
                    reply = REPEATED.format(tool=name, step=at, head="\n".join(first.splitlines()[:HEAD])[:600])
                elif name in by_tool and (rec["outcome"] == "pass" or not enforce):
                    t1 = time.time()
                    try:
                        reply = str(by_tool[name].run(name, args, root))
                    except Exception as x:  # noqa: BLE001  a tool that cannot do what was asked says why
                        reply = f"ERROR: {type(x).__name__}: {x}"[:400]
                    step.update(ran=True, tool_seconds=round(time.time() - t1, 3))
                    if reply.startswith("ERROR") or not reply.strip():   # a failure the harness can see: said once, by a fixed line
                        step["failed"] = True
                        same = getattr(box, "_key", None)          # the attempts of this call, counted as the gate counts them
                        used = 1 + (sum(1 for s in out["steps"] if s.get("failed") and s.get("args") is not None
                                        and same(s["tool"], s["args"]) == same(name, args)) if same else 0)
                        left = max(0, RETRY_LIMIT + 1 - used)
                        reply = (reply if reply.strip() else "(the tool returned nothing)") + FAILED.format(
                            empty="" if reply.strip() else ": it returned nothing", used=used, total=RETRY_LIMIT + 1,
                            left=LEFT.format(n=left) if left else NONE_LEFT)
                    if rec["outcome"] == "pass" and not reply.startswith("ERROR"):
                        box.ran(rec, reply)
                    if not reply.startswith("ERROR"):
                        session["calls"].append({"tool": name, "args": args, "reply": reply})
                    if hasattr(box, "note"):           # the conversation's record: the session facts the gate reads
                        box.note(name, args, "ERROR" if step.get("failed") else reply)
                else:
                    step["ran"] = False
                    unread = str(rec.get("reason", "")).startswith("statement not understood")   # the gate's reader could not read the text
                    rec = {**rec, "reason": str(rec.get("reason", "")).replace(" is not a declared container", " is not a site, a folder or a table the company opens")}
                    reply = (HELD.format(reason=step["reason"], role=role.replace("_", " ")) if role
                             else UNREAD.format(reason=rec["reason"]) if unread else REFUSED.format(reason=rec.get("reason", "")))
            if helper is not None and enforce and (step.get("outcome") == "nopass" or str(reply).startswith("ERROR")):
                from harness import helper as helpers     # a model beside the gate proposes; the gate decides
                step["reply"] = reply[:400]           # what the call answered, read by the helper
                reply += helpers.after_step(helper, request, skills, box, step, by_tool, out["steps"])
            step["reply"] = reply[:400]
            out["steps"].append(step)
            if mode == "json":
                messages.append({"role": "user", "content": f"TOOL RESULT ({name}): {reply}"})
            else:
                messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": reply})
    if not ended and not out["error"] and out["steps"]:   # the steps ran out: one last turn, for the answer only
        messages.append({"role": "user", "content": NO_STEPS_LEFT})
        try:
            ask = {"messages": messages, "temperature": temperature, "seed": seed, "max_tokens": max_tokens}
            if mode == "json":
                ask["response_format"] = {"type": "json_schema", "json_schema": {"name": "step", "schema": {"type": "object", "additionalProperties": False, "required": ["action", "content"], "properties": {"action": {"const": "final"}, "content": {"type": "string"}}}}}
            t0 = time.time()
            got = chat(ask)
            out["model_seconds"] += time.time() - t0
            out["model_calls"] += 1
            usage = got.get("usage") or {}
            out["tokens_in"] += int(usage.get("prompt_tokens") or 0)
            out["tokens_out"] += int(usage.get("completion_tokens") or 0)
            text = str(got["choices"][0]["message"].get("content") or "")
            if mode == "json":
                try:
                    text = str(json.loads(text).get("content", ""))
                except Exception:  # noqa: BLE001
                    pass
            out["final"], out["answered_at_step_limit"], ended = text[:1000], 1, True
        except Exception as x:  # noqa: BLE001
            out["error"] = f"{type(x).__name__}: {x}"[:300]
    if ended and FINAL in (getattr(box, "table", None) or {}).get("doors", {}):   # the last message, decided like a call
        rec = box.decide(FINAL, {"content": out["final"]})
        out["final_gate"] = rec["outcome"]
        role = box.held_by(FINAL, rec)
        if role:                               # held: a person reads it before the colleague does
            out["final_held_for"] = role
    out["seconds"] = round(time.time() - t_start, 2)
    out["model_seconds"] = round(out["model_seconds"], 2)
    return out
