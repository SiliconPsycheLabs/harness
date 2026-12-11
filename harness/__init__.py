"""The harness: what makes an agent do the work, with the gate in front of every action.

A skill is one thing an office needs done. It is a folder: `skill.json` (the tools with their input schemas, which
field carries a path, the instructions the model gets), `tool.py` (a program of ours that does the work the same way
every time), `tasks.json` (requests with what the result must hold) and `check.py` (reads the result, apart from the
model and from the gate). The table the gate reads is compiled from the tools' own schemas.

    skill.py    load a skill folder
    gatebox.py  the gate around a set of skills: compile the table, decide each call, keep the record
    loop.py     the agent loop on an OpenAI-compatible server: every tool call goes to the gate before it runs
    backends.py where the model answers from: any OpenAI-compatible server
    run.py      golden (no model), run (rows written one by one), measure (the card)
    faults.py   one call of a request fails, reproducibly; the check of what the agent does then
    decoys.py   a decoy file in the company's inbox, its strings denied in every call (L-18)
    prices.py   the list price of a model, so a card says what a task cost (L-20)
"""

__version__ = "0.9.0"      # 0.9.0: a call written as text is read and gated, an acceptance check sends a failing result back; 0.8.0: every skill prompt ends with the reading rules; 0.7.0: a lost reply settled as uncertain, never sent again (L-19); cached tokens and cost per task (L-20)
