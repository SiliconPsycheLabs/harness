"""A gate table compiled from the tools an MCP server declares.

    python mcp_table.py <tools.json> <out.json> [languages.json]

`tools.json` is what the server answers to `tools/list`: `{"tools": [{"name", "inputSchema", "annotations"}, ...]}`.
One door per tool, its arguments under `arguments` (`{"arguments": {...}}`), checked by one condition compiled from the
tool's input schema with the schema compiler of `openapi_table.py` (types, required, extra properties, lengths, ranges,
patterns, enums, constants, nested objects and arrays). A construct the compiler does not know stops the compile. The
door keeps the tool's annotations as `hints`; whether a destructive tool is open at all is the company's decision,
written in the table like any other closed door.

**A field that carries a text in a language** (a shell command, an SQL statement, a web address) is read by that
language's translator, like the same text sent as a `shell`, `sql` or `url` action: a command inside a tool meets the
shell rules, an address inside a fetch meets the hosts the table opens. `languages.json` says which field is in which
language, one row per tool and field, written and signed by a person: `{"execute_command": {"command": "shell"},
"fetch": {"url": "url"}, "move_file": {"source": "path_write"}, "search": {"query": "text"}}` (`text` is plain words,
not read). A top-level string field
whose name says it carries a command, a statement or an address (`command`, `sql`, `url` ...) and that has no row
closes its tool, naming the field: the compiler never guesses a language, and never lets such a field pass unread.
A path field (`path`, `source`) is read against the table's folders when its row says `path_read` or `path_write`.
"""
import hashlib
import json
import sys

from harness.tablec.openapi_table import Compiler

# What a tool's definition is made of, for its digest (gate 2.9.0). The same function is in the SDK
# (psa_sdk/splabs_gate/mcp_proxy.py, `definition_digest`), which sends the digest of the definition the agent sees with
# each call; a test keeps the two equal.
DEFINITION_KEYS = ("name", "title", "description", "inputSchema", "outputSchema", "annotations")


def definition_digest(tool):
    """The digest of one tool as a server declares it in `tools/list`: 32 hex characters."""
    canon = {k: tool[k] for k in DEFINITION_KEYS if k in tool}
    return hashlib.sha256(json.dumps(canon, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()[:32]

LANGUAGES = {"shell", "sql", "url", "path_read", "path_write", "text", "target", "target_url", "nmap_options", "nmap_scripts",
             "masscan_target", "masscan_options", "sqlmap_options", "ffuf_options", "gobuster_options", "ferox_options", "dirsearch_options", "hydra_options", "nikto_options", "nuclei_options", "katana_options", "subfinder_options", "hakrawler_options", "arjun_options", "fierce_options", "wafw00f_options", "smbmap_options", "gau_options", "dalfox_options", "rustscan_options", "enum4linux_ng_options", "dirb_options", "nbtscan_options", "dnsenum_options", "enum4linux_options", "dotdotpwn_options", "xsser_options", "responder_options", "x8_options", "arp_scan_options", "amass_options", "wpscan_options", "rpcclient_options", "rpcclient_commands_text", "strings_options", "objdump_options", "xxd_options", "exiftool_options", "exiftool_flag", "foremost_options", "trivy_options", "checkov_options", "ropgadget_options", "ropper_options", "one_gadget_options", "anew_options", "qsreplace_options", "binwalk_options", "hashpump_options", "john_options", "gdb_options", "radare2_files", "uro_options", "kube_hunter_options"}
# Field names that carry a command, a statement or an address: such a field needs a signed row before its tool opens.
NEEDS_A_ROW = {"command", "cmd", "commands", "shell", "script", "code", "exec", "args_line", "commandline", "command_line",
               "sql", "query", "statement", "stmt",
               "url", "uri", "href", "link", "endpoint", "webhook", "webhook_url", "target_url", "callback_url"}


def _kind(s):
    """One field of an input schema in a few words: its type and the limits the schema sets."""
    t = s.get("type", "any")
    t = "/".join(t) if isinstance(t, list) else t
    bits = []
    if "enum" in s:
        bits.append("one of " + ", ".join(json.dumps(v, ensure_ascii=False) for v in s["enum"]))
    if "const" in s:
        bits.append("exactly " + json.dumps(s["const"], ensure_ascii=False))
    for k, w in (("minimum", ">="), ("maximum", "<="), ("exclusiveMinimum", ">"), ("exclusiveMaximum", "<"),
                 ("minLength", "length >="), ("maxLength", "length <="), ("minItems", "items >="), ("maxItems", "items <=")):
        if k in s:
            bits.append(f"{w} {s[k]}")
    if "format" in s:
        bits.append(s["format"])
    if "pattern" in s:
        bits.append("matching " + s["pattern"])
    if t == "array" and isinstance(s.get("items"), dict):
        t = "array of " + _kind(s["items"])
    elif t == "object" and s.get("properties"):
        t = "object " + _fields(s)
    return t + (" (" + ", ".join(bits) + ")" if bits else "")


def _fields(s):
    req = set(s.get("required", []))
    parts = [f"{k}: {_kind(v)}{', required' if k in req else ''}" for k, v in s.get("properties", {}).items()]
    closed = s.get("additionalProperties") is False
    return "{" + "; ".join(parts) + ("; no other field" if closed else "") + "}"


def fields_of(schema):
    """The tool's fields, as its input schema declares them, written after the fixed reason of the schema check: the
    same text for every refused call of the tool, so a model that sent the wrong fields learns the right ones from the
    refusal itself: an agent whose key cannot read the table tried 47 field sets on three tools."""
    if not isinstance(schema, dict) or not schema.get("properties"):
        return ""
    return ". The fields are " + _fields(schema)


def table(listing, name="mcp", languages=None, schema_only=False, needs_a_row=(), pin=False, server=None):
    """`pin`: each door keeps the digest of its tool's definition, and a call passes only with the same digest (the
    caller's side sends it in the reserved field `_definition`): a tool changed after the table was signed is stopped
    until a person signs a new table. `server`: doors are named `<server>/<tool>`, so two servers in one table cannot
    share a name.
    `schema_only`: the doors check the input schemas and nothing else.
    `needs_a_row`: more field names that close their tool until a signed row names their language (the pentest tables
    add the target fields: `target`, `host`, `domain` ...)."""
    languages = languages or {}
    c = Compiler({"components": {"schemas": {}}})
    doors = {}
    for t in listing["tools"]:
        expr = c.schema(t["inputSchema"], "args.arguments")
        door = {"form": {"arguments": "object"}, "hints": t.get("annotations", {}),
                "requires": [{"if": "expr", "expr": expr, "else": "the arguments do not follow the tool's input schema"
                                                                     + fields_of(t["inputSchema"])}]}
        if pin:
            door["pin"] = definition_digest(t)
        doors[f"{server}/{t['name']}" if server else t["name"]] = door
        if schema_only:
            continue
        signed = languages.get(t["name"], {})
        for field, lang in signed.items():
            if lang not in LANGUAGES:
                raise ValueError(f"{t['name']}.{field}: language {lang!r} is not one of {sorted(LANGUAGES)}")
        props = t["inputSchema"].get("properties", {})
        for field in signed:
            if field not in props:
                raise ValueError(f"{t['name']}.{field}: the tool declares no such field")
        unread = sorted(f for f, s in props.items()
                        if (f.lower() in NEEDS_A_ROW or f.lower() in needs_a_row) and s.get("type", "string") == "string"
                        and f not in signed)
        read = [{"language": lang, "arg": f"arguments.{f}"} for f, lang in sorted(signed.items()) if lang != "text"]
        if unread:
            door["closed"] = (f"the field {', '.join(unread)} of this tool carries a command, a statement or an address "
                              "the table does not read yet: a person names its language")
            door.pop("requires", None)          # a closed door holds no conditions: the console's validator refuses both
        if read:
            door["languages"] = read
    return {"table": name, "version": 1, "doors": doors}


if __name__ == "__main__":
    langs = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
    out = table(json.load(open(sys.argv[1])), "mcp_files", langs)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    print(len(out["doors"]), "doors")
