"""Dòng lệnh độc lập Streamlit để kiểm tra và mô phỏng."""
import argparse
from pathlib import Path
import sys
from . import simulate, ModelError
from .loaders import load_dataset
from .exporters import export_excel,export_json,export_pdf
from .reporting import conclusion

def main() -> int:
    p = argparse.ArgumentParser(description="Mô hình Leontief mở")
    p.add_argument("action",choices=["simulate","validate"])
    p.add_argument("file",type=Path)
    p.add_argument("--scenario",help="Mã phương án trong scenarios")
    p.add_argument("--out",type=Path,help="Tệp .json, .xlsx hoặc .pdf")
    args = p.parse_args()
    try:
        d = load_dataset(args.file)
        if args.action=="validate":
            raw = d.get("input",d)
            simulate(raw)
            for scenario in raw.get("scenarios",[]):
                simulate(raw,scenario)
            if "selected_scenario" in d:
                simulate(d)
            print("Dữ liệu và các phương án hợp lệ.")
            return 0
        result = simulate(d,args.scenario)
        print(conclusion(result))
        print("X1 =",result["scenario"]["X1"])
        for w in result["warnings"]:
            print(w["code"],w["message"])
        if args.out:
            exporters = {".json":export_json,".xlsx":export_excel,".pdf":export_pdf}
            if args.out.suffix.lower() not in exporters:
                p.error("Chọn đuôi .json, .xlsx hoặc .pdf.")
            if args.out.resolve()==args.file.resolve():
                p.error("Hãy chọn tệp đầu ra khác tệp nguồn.")
            print(exporters[args.out.suffix.lower()](result,args.out))
        return 0
    except (ModelError,OSError) as e:
        print(e,file=sys.stderr)
        for row in getattr(e,"details",[]):
            print(row,file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
