"""Nhập bảng I/O theo ngành và hướng dẫn đọc các ô của bảng."""
from copy import deepcopy
from pathlib import Path
from hashlib import sha256
import pandas as pd
import streamlit as st
from io_model import ModelError
from io_model.entry import blank, complete_entry
from io_model.exporters import template, json_bytes
from io_model.loaders import load_dataset, read_dataset
from io_model.schemas import AGG, DETAIL, PURPOSE
from io_model.vocabulary import HELP, FIELDS, KINDS, META, display_meta

EXAMPLES = Path(__file__).parent/"examples"
SAMPLES = {"3 ngành · Bảng 3.1 và 3.2":"report_3_1_and_3_2.json",
           "3 ngành · Mục 3.3, đã biết A và B":"report_3_3.json",
           "6 ngành · Việt Nam 1989":"vietnam_1989_6sectors.json"}

def source_panel() -> tuple[dict | None, bool]:
    """Đặt ba cách nhập ở cùng cấp để người mới thấy ngay lựa chọn nhập tay."""
    left,right = st.columns([1,1.35])
    with left:
        method = st.segmented_control("Nguồn số liệu",["Nhập tay","Ví dụ","Tải tệp"],
                    default="Ví dụ",selection_mode="single",key="source")
    source = None
    with right:
        if method=="Ví dụ":
            choice = st.selectbox("Ví dụ trong báo cáo",list(SAMPLES))
            source = load_dataset(EXAMPLES/SAMPLES[choice])
        elif method=="Tải tệp":
            file = st.file_uploader("Chọn tệp Excel hoặc JSON",type=["xlsx","json"])
            if file:
                source = read_dataset(file.getvalue(),file.name)
            st.caption("Dùng mẫu nhập liệu hoặc JSON đã lưu. Báo cáo Excel dành cho việc xem kết quả.")
        elif method=="Nhập tay":
            size,kind_box = st.columns([1,2.8])
            n = size.number_input("Số ngành",1,500,3,key="entry_n")
            kind = kind_box.selectbox("Đề bài cho biết gì?",list(KINDS),format_func=KINDS.get,key="entry_kind")
            source = blank(n,kind)
    with left:
        if method=="Nhập tay":
            st.caption({"detailed":"Nhập khẩu, tiền lương, khấu hao, thuế và lợi nhuận như Bảng 3.1.",
                        "aggregate":"Nhập khẩu và giá trị tăng thêm gộp như Bảng 4.1.",
                        "coefficients":"Nhập A và B như mục 3.3. Chương trình sẽ giải để tìm sản lượng."}[kind])
        if method=="Tải tệp":
            with st.expander("Tải mẫu Excel tiếng Việt",expanded=source is None):
                example = load_dataset(EXAMPLES/next(iter(SAMPLES.values())))
                st.download_button("Mẫu 3 ngành đã điền",template(example),"mau_3_nganh.xlsx")
                count = st.number_input("Số ngành trong tệp",1,500,3,key="template_n")
                variant = st.selectbox("Dạng số liệu trong tệp",list(KINDS),format_func=KINDS.get,key="template_kind")
                by_use = st.checkbox("Thêm tiêu dùng, tích lũy, xuất khẩu")
                if st.checkbox("Tạo mẫu trống"):
                    content = template(n=count,mode="coefficients" if variant=="coefficients" else "io_table",
                                      detailed=variant=="detailed",by_use=by_use)
                    st.download_button("Tải mẫu trống",content,"mau_trong.xlsx")
    return source, method=="Nhập tay"

def edit_numbers(key: str, values: dict, rows: list, labels: dict, hints: dict, axis: str) -> dict:
    """Các cột dùng khóa ổn định. Hiển thị tên và gợi ý riêng cho từng cột."""
    # Khi đổi tên ngành, Streamlit tạo lại bảng có tiêu đề mới. Chuyển số đã nhập
    # sang bảng mới và giữ nguyên bảng nguồn giữa các lần sửa thông thường.
    cache = "_draft_"+key
    previous = st.session_state.get(cache)
    if previous and (previous[0]!=rows or key not in st.session_state):
        values = previous[2]
    elif previous:
        values = previous[1]
    frame = pd.DataFrame(values,index=rows,dtype=float)
    config = {k:st.column_config.NumberColumn(labels[k],help=hints.get(k),min_value=0.,
                                               width=max(92, min(320, 36+len(labels[k])*7)))
              for k in frame}
    config["_index"] = st.column_config.TextColumn(axis,width="medium",pinned=True)
    out = st.data_editor(frame, column_config=config, key=key, width="stretch",
                         disabled=["_index"],placeholder="—",height=min(450,39+35*len(rows)))
    edited = {k:[None if pd.isna(v) else float(v) for v in out[k]] for k in frame}
    st.session_state[cache] = (rows,values,edited)
    return edited

def sector_details(d: dict, key: str) -> None:
    a,b = st.columns([1,1.25])
    with a:
        st.markdown("**Ngành kinh tế**")
        cache = "_draft_"+key+"sectors"
        if key+"names" not in st.session_state and cache in st.session_state:
            st.session_state[cache+"initial"] = st.session_state[cache]
        df = pd.DataFrame(st.session_state.get(cache+"initial",d["sectors"]))[["id","name"]]
        names = st.data_editor(df,key=key+"names",disabled=["id"],hide_index=True,
                    column_config={"id":st.column_config.TextColumn("Mã",width="small"),
                        "name":st.column_config.TextColumn("Tên ngành",required=True,
                                     help="Thay tên mặc định bằng tên trong đề bài, ví dụ Điện hoặc Vận tải.")},
                    width="stretch",height=min(360,39+35*len(df)))
        for i,v in enumerate(names["name"]):
            d["sectors"][i]["name"] = str(v or "").strip()
        st.session_state[cache] = deepcopy(d["sectors"])
    with b:
        st.markdown("**Thông tin chung**")
        boxes = st.columns(2)
        for j,k in enumerate(("dataset_id","period","unit","price_basis")):
            default = display_meta(k,d["meta"].get(k,""))
            value = boxes[j%2].text_input(META[k],value=st.session_state.get("_draft_"+key+k,default),
                help={"dataset_id":"Tên bài toán để nhận biết khi lưu kết quả.",
                      "period":"Kỳ có số liệu gốc, chẳng hạn năm 2025.",
                      "unit":"Dùng cùng một đơn vị, ví dụ tỷ đồng, cho tất cả các ngành.",
                      "price_basis":"Dùng cùng một cơ sở giá ở cả hai kỳ, ví dụ giá cố định năm 2025."}[k],
                key=key+k).strip()
            st.session_state["_draft_"+key+k] = value
            if value!=default:
                d["meta"][k] = value

def edit_tables(d: dict, key: str, manual: bool) -> bool:
    """Trả lựa chọn suy ra giá trị tăng thêm từ số liệu người dùng cung cấp."""
    ids = [s["id"] for s in d["sectors"]]
    names = [s["name"] for s in d["sectors"]]
    n = len(ids)
    row_names = [f"{k} · {name}" for k,name in zip(ids,names)]
    coeff = d["mode"]=="coefficients"
    matrix = "A" if coeff else "Z"
    st.markdown("**Ma trận hệ số kỹ thuật A**" if coeff else "**Giao dịch trung gian trong nước**")
    st.caption("Hàng ghi ngành cung cấp, cột ghi ngành sử dụng. "+HELP[matrix]+
               " Rê chuột lên tiêu đề cột để xem gợi ý.")
    if n>1:
        st.write(f"Ô ở hàng **{names[0]}**, cột **{names[1]}** cho biết "+
                 (f"đầu vào từ {names[0]} để {names[1]} tạo ra một đơn vị giá trị sản phẩm."
                  if coeff else f"giá trị sản phẩm {names[0]} cung cấp cho {names[1]} trong kỳ."))
    cols = {k:[row[j] for row in d[matrix]] for j,k in enumerate(ids)}
    captions = {k:name if len(name)<24 else k for k,name in zip(ids,names)}
    tips = {k:f"{name} là ngành sử dụng. "+HELP[matrix] for k,name in zip(ids,names)}
    values = edit_numbers(key+matrix,cols,row_names,captions,tips,"Ngành cung cấp")
    d[matrix] = [list(row) for row in zip(*values.values())]

    st.markdown("**Nhu cầu cuối cùng và sản lượng**" if not coeff else "**Nhu cầu cuối cùng B**")
    with_detail = st.checkbox("Có số liệu tiêu dùng, tích lũy và xuất khẩu",
                              value="F0" in d,key=key+"with_detail")
    if with_detail:
        st.caption("Nhập từng mục đích theo hàng. Tổng ba khoản là nhu cầu cuối cùng của ngành.")
        F = d.get("F0",[[None]*3 for _ in ids])
        vals = edit_numbers(key+"F0",{k:[r[j] for r in F] for j,k in enumerate(PURPOSE)},
                            row_names,FIELDS,HELP,"Ngành")
        d["F0"] = [list(row) for row in zip(*vals.values())]
    else:
        d.pop("F0",None)
    if manual:
        if with_detail:
            st.caption("Có thể để trống nhu cầu cuối cùng để tính từ ba khoản trên.")
        if not coeff:
            st.caption("Có thể để trống sản lượng để tính từ tổng hàng giao dịch và nhu cầu cuối cùng. "
                       "Nếu đã có sản lượng, có thể để trống nhu cầu cuối cùng để tính ngược.")
    fields = ["B0"] if coeff else ["B0","X0"]
    d.update(edit_numbers(key+"totals",{k:d[k] for k in fields},row_names,FIELDS,HELP,"Ngành"))
    infer = False
    if not coeff:
        costs = d["costs"]
        detailed = costs["kind"]=="detailed"
        fields = DETAIL if detailed else AGG
        st.markdown("**Đầu vào sơ cấp theo ngành sử dụng**" if detailed else "**Nhập khẩu và giá trị tăng thêm**")
        st.caption("Ghi riêng đầu vào trung gian nhập khẩu. Giá trị tăng thêm gồm tiền lương, khấu hao, thuế và lợi nhuận.")
        if manual and not detailed:
            infer = st.checkbox("Tính giá trị tăng thêm còn trống từ sản lượng và đầu vào trung gian",
                                key=key+"infer")
        costs.update(edit_numbers(key+"costs",{k:costs[k] for k in fields},
                                   row_names,FIELDS,HELP,"Ngành sử dụng"))
    elif "mu" in d and "g" in d:
        d.update(edit_numbers(key+"rates",{k:d[k] for k in ["mu","g"]},row_names,FIELDS,HELP,"Ngành"))
    if st.checkbox("Đối chiếu với công suất kỳ kế hoạch",value="capacity" in d,key=key+"cap"):
        d.update(edit_numbers(key+"capacity",{"capacity":d.get("capacity",[None]*n)},
                              row_names,FIELDS,HELP,"Ngành"))
    else:
        d.pop("capacity",None)
    return infer

def edit_base(source: dict, manual: bool) -> tuple[dict,str,list]:
    seed = sha256(json_bytes(source)).hexdigest()[:12]
    d = deepcopy(source.get("input",source))
    if not isinstance(d,dict) or not isinstance(d.get("meta"),dict):
        raise ModelError("Cần có thông tin chung về bộ số liệu.")
    if manual:
        st.caption("Nhập số vào các ô hoặc dán một vùng từ Excel. Nếu không có giao dịch, nhập 0. "
                   "Dấu — là ô chưa nhập.")
        sector_details(d,seed)
        infer = edit_tables(d,seed,True)
    else:
        if not d["meta"].get("price_basis"):
            st.warning("Thiếu cơ sở giá. Hãy xác nhận trước khi mô phỏng.")
            d["meta"]["price_basis"] = st.text_input("Cơ sở giá dùng chung",key=seed+"price")
        with st.expander("Chỉnh số liệu, tên ngành và công suất"):
            if st.checkbox("Bật chỉnh sửa trực tiếp",key=seed+"edit"):
                sector_details(d,seed)
                edit_tables(d,seed,False)
    with st.expander("Tùy chọn kiểm tra số liệu làm tròn"):
        tol = st.number_input("Dung sai tuyệt đối bổ sung cho số liệu nguồn",min_value=0.,
                          value=float(d.get("source_tolerance",0)),format="%.8f",key=seed+"tol")
        if tol or "source_tolerance" in d:
            d["source_tolerance"] = tol
    signature = sha256(json_bytes(d)).hexdigest()[:16]
    if manual:
        signature += str(infer)
    if st.button("Kiểm tra dữ liệu",type="primary" if manual else "secondary",key="verify"):
        st.session_state["verified"] = signature
    log = []
    if manual:
        if st.session_state.get("verified")!=signature:
            st.info("Điền bảng rồi nhấn Kiểm tra dữ liệu để tính các tổng và xem bảng cân đối liên ngành.")
            st.stop()
        d,log = complete_entry(d,infer_value=infer)
    return d,seed+signature,log
