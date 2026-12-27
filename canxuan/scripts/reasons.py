"""The reason shown after a quoted line. Written per line, and marked where none can be given."""
import json
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / 'references' / 'reasons.json'
TABLE = json.loads(FILE.read_text(encoding='utf-8'))
# 书: starts from what the book says about the star, which is not the book explaining this line.
LABEL = dict(书='为什么（用书里的星性推）', 推='为什么（按概念推断）', 结='为什么：原书只给结论')


def why(quote, where=None):
    """'' when nothing was written for this line, so a caller can always append it."""
    row = TABLE.get(f'{where}|{quote}') or TABLE.get(quote)
    if not row:
        return ''
    kind, text = row
    return f'　{LABEL[kind]}{"。" if kind == "结" else "："}{text}'
