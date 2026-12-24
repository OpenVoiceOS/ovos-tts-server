"""Compare the tables in README.md and docs/ with the source files.

Reads the source as an AST and never imports the package.
A table is checked when `<!-- check: KIND ARGS -->` lines stand right above it.
Exits 1 on the first run that finds a difference.
"""
import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "ovos_tts_server"
MARKER = re.compile(r"<!-- check: (.+?) -->")
# every marked table: a page that loses one fails the run
EXPECTED = {
    "cli": 1, "routes": 2, "model": 10, "query": 2, "map": 6, "status": 1,
    "json-answer": 1, "mcp-args": 1, "mcp-result": 1, "utcp-tools": 1,
    "signatures": 1,
}


def tree(relative):
    return ast.parse((PACKAGE / relative).read_text(encoding="utf-8"))


def source_path(name):
    return name if (PACKAGE / name).is_file() else f"routers/{name}"


def functions(node):
    return {n.name: n for n in ast.walk(node)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def text_of(value):
    if value is None:
        return "none"
    return str(value)


def cli_options():
    options = {}
    for node in ast.walk(tree("__main__.py")):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "add_argument":
            keywords = {k.arg: k.value for k in node.keywords}
            if "action" in keywords:
                default = "off"
            elif "default" in keywords:
                default = text_of(ast.literal_eval(keywords["default"]))
            else:
                default = "none"
            options[node.args[0].value] = default
    return options


def decorated_routes(function):
    """(method, path) of each route decorator inside `function`."""
    found = []
    for node in functions(function).values():
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                continue
            kind = decorator.func.attr
            if kind not in ("get", "post", "websocket", "api_route"):
                continue
            path = re.sub(r":path}", "}", decorator.args[0].value)
            if kind == "api_route":
                methods = next(ast.literal_eval(k.value) for k in decorator.keywords
                               if k.arg == "methods")
            else:
                methods = ["WS" if kind == "websocket" else kind.upper()]
            found += [(method, path) for method in methods]
    return found


def prefix_of(factory):
    for node in ast.walk(factory):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "APIRouter":
            return next((k.value.value for k in node.keywords if k.arg == "prefix"), "")
    return ""


def registered_routes():
    create_app = functions(tree("__init__.py"))["create_app"]
    included = {n.args[0].func.id for n in ast.walk(create_app)
                if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "include_router"}
    routes = set(decorated_routes(create_app))
    modules = [tree("utcp.py")] + [ast.parse(p.read_text(encoding="utf-8"))
                                   for p in sorted((PACKAGE / "routers").glob("*.py"))]
    for module in modules:
        known = functions(module)
        for name in included & set(known):
            factory = known[name]
            prefix = prefix_of(factory)
            body = [factory]
            body += [known[n.func.id] for n in ast.walk(factory)
                     if isinstance(n, ast.Call) and getattr(n.func, "id", "").startswith("_register")]
            for function in body:
                routes |= {(m, prefix + p) for m, p in decorated_routes(function)}
    mount = functions(tree("mcp_server.py"))["mount_mcp"]
    routes.add(("ANY", ast.literal_eval(mount.args.defaults[-1])))
    return routes


def model_fields(file, class_name, prefix=""):
    model = next(n for n in ast.walk(tree(source_path(file)))
                 if isinstance(n, ast.ClassDef) and n.name == class_name)
    fields = {}
    for node in model.body:
        if not isinstance(node, ast.AnnAssign):
            continue
        value = node.value
        if value is None:
            default = "required"
        elif isinstance(value, ast.Call):
            keywords = {k.arg: k.value for k in value.keywords}
            if "default_factory" in keywords:
                default = "object"
            else:
                first = keywords.get("default", value.args[0] if value.args else None)
                first = ast.literal_eval(first)
                default = "required" if first is Ellipsis else text_of(first)
        else:
            default = text_of(ast.literal_eval(value))
        fields[prefix + node.target.id] = default
    return fields


def query_parameters(file, function_name):
    function = functions(tree(source_path(file)))[function_name]
    arguments = function.args.args[-len(function.args.defaults):]
    parameters = {}
    for argument, value in zip(arguments, function.args.defaults):
        if isinstance(value, ast.Call) and getattr(value.func, "id", "") == "Query":
            keywords = {k.arg: k.value for k in value.keywords}
            first = ast.literal_eval(keywords.get("default", value.args[0] if value.args else None))
            parameters[argument.arg] = "required" if first is Ellipsis else text_of(first)
    return parameters


def literal_map(file, name):
    for node in ast.walk(tree(source_path(file))):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise LookupError(f"{name} not found in {file}")


def returned_keys(function):
    for node in ast.walk(function):
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Dict):
            return [k.value for k in node.value.keys]
    raise LookupError(f"{function.name} returns no dict")


def json_answer_keys():
    function = functions(tree("__init__.py"))["synth_v2_json"]
    constants = b"".join(n.value for n in ast.walk(function)
                         if isinstance(n, ast.Constant) and isinstance(n.value, bytes))
    return sorted(k.decode() for k in re.findall(rb'"(\w+)":', constants))


def utcp_tools():
    tools = {}
    for node in ast.walk(tree("utcp.py")):
        if not isinstance(node, ast.Dict):
            continue
        entry = {k.value: v for k, v in zip(node.keys, node.values) if isinstance(k, ast.Constant)}
        if "tool_call_template" not in entry:
            continue
        template = {k.value: v for k, v in zip(entry["tool_call_template"].keys,
                                               entry["tool_call_template"].values)}
        inputs = {k.value: v for k, v in zip(entry["inputs"].keys, entry["inputs"].values)}
        names = [k.value for k in inputs["properties"].keys]
        call = f"{template['http_method'].value} {template['url'].values[-1].value}"
        tools[entry["name"].value] = (call, ", ".join(names) or "none")
    return tools


def signature(module, name):
    file = module.removeprefix("ovos_tts_server").lstrip(".") or "__init__"
    node = next(n for n in ast.walk(tree(f"{file}.py"))
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == name)
    if isinstance(node, ast.ClassDef):
        node = functions(node)["__init__"]
    arguments = [a.arg for a in node.args.args if a.arg != "self"]
    defaults = [None] * (len(arguments) - len(node.args.defaults)) + node.args.defaults
    parts = []
    for argument, default in zip(arguments, defaults):
        if default is None:
            parts.append(argument)
        else:
            value = ast.literal_eval(default)
            parts.append(f'{argument}="{value}"' if isinstance(value, str) else f"{argument}={value}")
    return ", ".join(parts)


def marked_tables(page):
    """Yield (markers, rows) for each table with check markers above it."""
    markers, rows = [], []
    for line in page.read_text(encoding="utf-8").splitlines() + [""]:
        found = MARKER.fullmatch(line.strip())
        if found:
            markers.append(found.group(1).split())
        elif markers and line.startswith("|"):
            rows.append([cell.strip().replace("`", "") for cell in line.strip().strip("|").split("|")])
        elif markers and rows:
            yield markers, rows[2:]  # header and separator
            markers, rows = [], []


def main():
    problems = []
    seen = dict.fromkeys(EXPECTED, 0)
    documented_routes = set()
    pages = [ROOT / "README.md"] + sorted((ROOT / "docs").glob("*.md"))

    def compare(label, documented, actual):
        print(f"compared {label}: {len(actual)} entries")
        if documented != actual:
            problems.append(f"{label}\n  page:   {documented}\n  source: {actual}")

    for page in pages:
        name = page.relative_to(ROOT)
        for markers, rows in marked_tables(page):
            kind, *args = markers[0]
            for marker in markers:
                seen[marker[0]] += 1
            label = f"{name} {' '.join(markers[0])}"
            first_two = {row[0]: row[1] for row in rows}
            if kind == "cli":
                compare(label, first_two, cli_options())
            elif kind == "routes":
                documented_routes |= {(row[0], row[1]) for row in rows}
            elif kind == "model":
                fields = {}
                for marker in markers:
                    fields.update(model_fields(*marker[1:]))
                compare(label, first_two, fields)
            elif kind == "query":
                compare(label, first_two, query_parameters(*args))
            elif kind == "map":
                compare(label, first_two, literal_map(*args))
            elif kind == "status":
                actual = returned_keys(functions(tree("__init__.py"))["status"])
                compare(label, sorted(first_two), sorted(actual))
            elif kind == "json-answer":
                compare(label, sorted(first_two), json_answer_keys())
            elif kind == "mcp-args":
                function = functions(tree("mcp_server.py"))["synthesize"]
                required = len(function.args.args) - len(function.args.defaults)
                actual = {a.arg: "yes" if i < required else "no"
                          for i, a in enumerate(function.args.args)}
                compare(label, first_two, actual)
            elif kind == "mcp-result":
                actual = returned_keys(functions(tree("mcp_server.py"))["synthesize"])
                compare(label, sorted(first_two), sorted(actual))
            elif kind == "utcp-tools":
                compare(label, {row[0]: (row[1], row[2]) for row in rows}, utcp_tools())
            elif kind == "signatures":
                compare(label, {row[0]: row[2] for row in rows},
                        {row[0]: signature(row[1], row[0]) for row in rows})

    compare("route tables of all pages", sorted(documented_routes), sorted(registered_routes()))
    compare("marked tables", seen, EXPECTED)

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    extras = set(project["optional-dependencies"])
    used = set()
    for page in pages:
        for group in re.findall(r"ovos-tts-server\[([\w,-]+)\]", page.read_text(encoding="utf-8")):
            used |= set(group.split(","))
    print(f"compared extras named in the pages: {sorted(used)}")
    if used - extras:
        problems.append(f"unknown extras: {sorted(used - extras)}")
    if "ovos-tts-server" not in project["scripts"]:
        problems.append("pyproject.toml has no ovos-tts-server script")

    for problem in problems:
        print(f"DIFF {problem}")
    print(f"pages read: {len(pages)}, differences: {len(problems)}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
