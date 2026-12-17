"""Chạy tuần tự các ô Python thuần của bài thực hành và lưu đầu ra văn bản."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
path = root/"Bai_thuc_hanh_IO.ipynb"
book = json.loads(path.read_text(encoding="utf8"))
scope = {}
i = 0
for cell in book["cells"]:
    if cell["cell_type"]=="code":
        i += 1
        out = StringIO()
        with redirect_stdout(out):
            exec(compile("".join(cell["source"]),cell["id"],"exec"),scope)
        print(out.getvalue(),end="")
        cell.update(execution_count=i,outputs=[dict(output_type="stream",name="stdout",
                      text=out.getvalue().splitlines(keepends=True))])
path.write_text(json.dumps(book,indent=1,ensure_ascii=False)+"\n",encoding="utf8")
