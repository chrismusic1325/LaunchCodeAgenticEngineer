"""Apply documentation-only changes and verify AST equality excluding docstrings."""
import ast
from pathlib import Path
p=Path("module_y.py")
source=p.read_text()
descriptions={
"format_currency":"Format a signed monetary amount in US-dollar notation.",
"build_report_title":"Normalize a project name and version, supplying defaults for blank inputs.",
"mask_email":"Mask the local part of an email address while retaining the normalized domain.",
"generate_summary_line":"Format a normalized name, status and score as a single report line.",
"create_markdown_table":"Render rows in column order as a Markdown table; require columns.",
"truncate_text":"Collapse whitespace and shorten text to max_length with an ellipsis."
}
def strip_docs(tree):
    for node in ast.walk(tree):
        if isinstance(node,(ast.Module,ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and node.body:
            first=node.body[0]
            if isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant) and isinstance(first.value.value,str):
                node.body.pop(0)
    return ast.dump(tree,include_attributes=False)
before=strip_docs(ast.parse(source))
lines=source.splitlines(keepends=True)
for node in sorted((x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name in descriptions and not ast.get_docstring(x)),key=lambda x:x.body[0].lineno,reverse=True):
    lines.insert(node.body[0].lineno-1,"    "+repr(descriptions[node.name])+"\n")
updated="".join(lines)
assert before==strip_docs(ast.parse(updated))
p.write_text(updated)
readme=Path("README.md")
readme.write_text(readme.read_text()+"\n## Reporting utilities\n\nModule Y formats currencies, titles, masked emails, summaries, Markdown tables and truncated text. These helpers do not alter application state.\n")
print("PASS: documentation-only AST equivalence; module_y.py and README.md updated")
