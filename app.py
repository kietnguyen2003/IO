"""Ứng dụng mô phỏng n ngành. Chạy bằng python -m streamlit run app.py."""
from pathlib import Path

import pandas as pd
import streamlit as st

from io_model import simulate, ModelError
from io_model.charts import render_charts
from io_model.exporters import excel_bytes,json_bytes
from ui_inputs import source_panel, edit_base
from ui_impacts import plan_changes, leontief_effects
from io_model.pdf_report import pdf_bytes
from io_model.reporting import comparison,conclusion,cost_table,balance_html,labels,unit,context
from io_model.schemas import COST_NAMES,USES

MODES = {"B1":"Nhu cầu mới từng ngành","delta_B":"Mức tăng hoặc giảm",
         "T1":"Tổng theo mục đích, giữ D","F1":"Chi tiết từng mục đích"}
STEPS = ["1. Nhập số liệu","2. Kỳ cơ sở","3. Lập kế hoạch",
         "4. Ảnh hưởng giữa các ngành","5. Báo cáo"]

def display(df: pd.DataFrame) -> None:
    st.dataframe(df.style.format(precision=4,na_rep="—"),width="stretch")

def fail(err: ModelError) -> None:
    st.error(str(err))
    if err.details:
        st.dataframe(pd.DataFrame(err.details),hide_index=True)

def scenario_form(d: dict, saved: dict | None, token: str, r: dict) -> dict:
    ids = labels(r)
    choices = ([saved] if saved else [])+d.get("scenarios",[])
    choices.append(dict(id="base",name="Giữ nguyên nhu cầu kỳ cơ sở",demand_mode="B1",B1=d["B0"]))
    def reset() -> None:
        st.session_state[token+"version"] = st.session_state.get(token+"version",0)+1
    st.button("Đặt lại về kỳ cơ sở",on_click=reset)
    version = st.session_state.get(token+"version",0)
    key = token+str(version)
    idx = st.selectbox("Phương án ban đầu",range(len(choices)),index=len(choices)-1 if version else 0,
            format_func=lambda i:("Đã lưu · " if i==0 and saved else "")+str(choices[i].get("name") or choices[i].get("id","Tùy chọn")),
            key=key+"preset")
    selected = choices[idx]
    key += "_"+str(idx)
    original = selected.get("demand_mode")
    if original not in list(MODES):
        raise ModelError("Phương án thiếu demand_mode hợp lệ.")
    mode = st.radio("Bạn muốn thay đổi nhu cầu cuối cùng như thế nào?",list(MODES),format_func=MODES.get,horizontal=True,
                    index=list(MODES).index(original),key=key+"mode")
    key += mode
    st.caption({
        "B1":"Nhập tổng nhu cầu cuối cùng mới của từng ngành. Đây là B⁽¹⁾ trong mục 3.2.",
        "delta_B":"Nhập phần thay đổi ΔB so với kỳ cơ sở. Ví dụ, nhập −5 để giảm 5 đơn vị hoặc 0 để giữ nguyên.",
        "T1":"Nhập tổng tiêu dùng, tích lũy và xuất khẩu của tất cả các ngành. Mỗi cột D phân bổ tổng đó cho từng ngành.",
        "F1":"Nhập tiêu dùng, tích lũy và xuất khẩu của từng ngành. Chương trình sẽ cộng từng hàng để tính nhu cầu cuối cùng."
    }[mode])
    s = dict(id=selected.get("id","custom"),name=selected.get("name","Tùy chỉnh"),demand_mode=mode)
    base = r["base"]
    if mode=="F1":
        frame = pd.DataFrame(selected.get("F1",base["F0"]),index=ids,columns=USES,dtype=float)
        s["F1"] = st.data_editor(frame,key=key+"f",disabled=["_index"],placeholder="—").values.tolist()
    else:
        if mode=="T1":
            fields = USES
            vals = selected.get("T1",base["T0"])
            if vals is None or not r["matrices"]["D"] or any(None in row for row in r["matrices"]["D"]):
                st.info("Chưa có cơ cấu D. Hãy chọn nhu cầu mới từng ngành hoặc bổ sung ba mục đích sử dụng ở bước 1.")
                return {}
        else:
            fields = [v["id"]+" · "+v["name"] for v in d["sectors"]]
            vals = selected.get(mode,base["B0"] if mode=="B1" else [0.]*len(ids))
        if not isinstance(vals,list) or len(vals)!=len(fields):
            raise ModelError("Sai chiều vector "+mode)
        if len(fields)<=9:
            columns = st.columns(min(3,len(fields)))
            s[mode] = [columns[i%len(columns)].number_input(label,value=float(vals[i]),format="%.6f",
                       key=key+"v"+str(i)) for i,label in enumerate(fields)]
        else:
            s[mode] = st.data_editor(pd.DataFrame({MODES[mode]:vals},index=fields,dtype=float),placeholder="—",
                                     key=key+"table",disabled=["_index"])[MODES[mode]].tolist()
        if mode=="T1" and "B1" in selected:
            if st.checkbox("Đồng thời yêu cầu khớp B1 đã chọn",value=original=="T1",key=key+"both"):
                s["B1"] = selected["B1"]
        if mode in ("B1","delta_B") and (r["matrices"]["D"] or selected.get("keep_D")):
            s["keep_D"] = st.checkbox("Giữ D kỳ cơ sở",help="Giữ tỷ trọng từng ngành trong tiêu dùng, tích lũy và xuất khẩu. Chỉ chọn khi đề bài yêu cầu.",value=selected.get("keep_D",False),key=key+"lock")
            if s["keep_D"] and "T1" in selected and mode==original:
                s["T1"] = selected["T1"]
    if mode!=original or s[mode]!=selected.get(mode) or s.get("keep_D",False)!=selected.get("keep_D",False):
        s.update(id="custom",name="Phương án tùy chỉnh")
    return s

def main() -> None:
    st.set_page_config(page_title="Leontief · Cân bằng liên ngành",layout="wide")
    st.html(Path(__file__).with_name("io_layout.css").read_text(encoding="utf8"))
    st.title("Mô hình Input–Output Leontief")
    st.caption("Tìm mức sản lượng đáp ứng nhu cầu trung gian và nhu cầu cuối cùng của từng ngành.")
    source,manual = source_panel()
    if source is None:
        st.info("Chọn tệp đã điền hoặc tải mẫu Excel tiếng Việt." if st.session_state.get("source")=="Tải tệp" else "Chọn Nhập tay, Ví dụ hoặc Tải tệp để bắt đầu.")
        st.stop()
    saved = source.get("selected_scenario")
    t1,t2,t3,t4,t5 = st.tabs(STEPS,key="steps_"+str(st.session_state["source"]))
    waiting = []
    for tab in (t2,t3,t4,t5):
        slot = tab.empty()
        slot.info("Hoàn thành và kiểm tra số liệu ở bước 1 để tiếp tục.")
        waiting.append(slot)
    with t1:
        st.header("Nhập dữ liệu đầu vào" if manual else "Bảng cân đối liên ngành")
        st.caption("Kỳ cơ sở là kỳ có số liệu ban đầu. Hàng ghi ngành cung cấp, cột ghi ngành sử dụng.")
        try:
            d,token,log = edit_base(source,manual)
            base = simulate(d)
        except ModelError as err:
            fail(err)
            st.stop()
        for slot in waiting[:2]:
            slot.empty()
        if log:
            st.write("**Các giá trị tính từ ô đã nhập**")
            display(pd.DataFrame(log))
            st.caption("Các ô tự tính được ghi riêng để bạn kiểm tra. Mọi số bạn đã nhập đều được giữ nguyên.")
        if manual:
            st.subheader("Bảng cân đối liên ngành kỳ cơ sở")
        ids = labels(base)
        names = [s["name"] for s in d["sectors"]]
        n = len(ids)
        meta = d["meta"]
        info = f"{unit(base)} · {context(meta)}"
        st.success(f"{n} ngành · "+("Đã kiểm tra cân đối hàng và cột." if d["mode"]=="io_table"
                                    else "Sản lượng cân bằng tính từ mô hình."))
        st.caption(info)
        st.html(balance_html(base,0))
        st.caption("Đọc theo hàng để biết sản phẩm được dùng vào đâu. Đọc theo cột để biết ngành đã sử dụng những đầu vào nào.")
        if d["mode"]=="coefficients":
            st.caption("Bảng trên được dựng từ A và B. Các khoản chi phí chỉ hiện khi có dữ liệu.")
        if n<=12:
            k = st.selectbox("Xem cách tính của ngành",range(n),format_func=lambda i:names[i],key=token+"explain")
            p = base["base"]
            st.write(f"**Hàng {names[k]}** · {p['intermediate_demand0'][k]:.4f} dùng trong sản xuất + "
                     f"{p['B0'][k]:.4f} nhu cầu cuối cùng = **{p['X0'][k]:.4f}** tổng giá trị sản lượng.")
            if p["m0"] is not None:
                inputs = sum(row[k] for row in p["Z0"])
                st.write(f"**Cột {names[k]}** · {inputs:.4f} đầu vào trong nước + {p['m0'][k]:.4f} nhập khẩu + "
                         f"{p['v0'][k]:.4f} giá trị tăng thêm = **{p['X0'][k]:.4f}** tổng đầu vào.")
        diag = base["diagnostics"]
        if diag["base_balanced"]:
            with st.expander("Đối chiếu tổng đầu vào và tổng sản lượng"):
                display(pd.DataFrame({"Sai lệch hàng":diag["source_row_check"],"Sai lệch cột":diag["source_col_check"]},index=ids))
        for w in base["warnings"]:
            (st.info if w["severity"]=="info" else st.warning)(w["message"])
        st.download_button("Lưu số liệu ban đầu (JSON)",json_bytes(d),"so_lieu_ban_dau.json")
        st.caption("Chọn bước 2 để tìm hiểu hệ số kỹ thuật hoặc bước 3 để thử thay đổi nhu cầu.")
    ix = list(range(n))
    if n>12:
        with st.sidebar:
            top = st.slider("Số ngành theo X0",1,n,12)
            show = st.multiselect("Tìm và chọn ngành",ix,format_func=lambda i:names[i])
            ix = show or sorted(ix,key=lambda i:-base["base"]["X0"][i])[:top]
            st.caption("Bộ lọc chỉ áp dụng cho biểu đồ. Bảng số giữ đủ ngành.")
    def charts(figs: dict, keys: list) -> None:
        boxes = st.columns(len(keys))
        for box,k in zip(boxes,keys):
            box.plotly_chart(figs[k],width="stretch",key="plot_"+k,theme=None)
            box.caption(info)
    def technical_column(m: dict) -> None:
        i = st.selectbox("Chọn ngành sử dụng",range(n),format_func=lambda j:names[j],key="A"+token)
        st.caption(f"Cột {ids[i]} cho biết đầu vào trực tiếp để {names[i]} sản xuất 1 đơn vị.")
        df = pd.DataFrame(m["A"],index=ids,columns=ids)
        st.dataframe(df.style.format("{:.4f}").set_properties(subset=[ids[i]],background_color="#CDEBE7"),width="stretch")
        j = st.selectbox("Chọn ngành cung cấp",range(n),format_func=lambda t:names[t],index=n-1,key="row"+token)
        st.write(f"Để sản xuất 1 đơn vị giá trị, {names[i]} cần trực tiếp {m['A'][j][i]:.4f} đơn vị từ {names[j]}.")
    with t2:
        m = base["matrices"]
        st.header("Phân tích nền kinh tế kỳ cơ sở")
        st.write("Một đơn vị sản phẩm của mỗi ngành cần bao nhiêu đầu vào? Ma trận A cho biết định mức trực tiếp giữa các ngành.")
        st.latex(r"X = AX+B \quad\Longleftrightarrow\quad (I-A)X=B")
        st.subheader("Ma trận hệ số kỹ thuật A")
        st.caption("Hệ số chi phí trực tiếp aᵢₖ bằng giá trị giao dịch xᵢₖ chia cho sản lượng xₖ của ngành sử dụng.")
        technical_column(m)
        with st.expander("Kiểm tra toán học và ma trận M = I − A"):
            st.write(f"Hạng M và hạng mở rộng cùng bằng {n}. Hệ có nghiệm duy nhất, không âm. "
                     f"cond(M) = {diag['condition_number']:.5g}, ρ(A) = {diag['spectral_radius']:.5g}.")
            if diag["sufficient_column_condition"]:
                st.write("Mọi tổng cột A nhỏ hơn 1. Đây là điều kiện đủ để L và nghiệm với mọi B không âm đều không âm.")
            display(pd.DataFrame(m["M"],index=ids,columns=ids))
            display(pd.DataFrame({"X0 quan sát":base["base"]["X0_observed"],"X0 giải lại":base["base"]["X0"],
                         "Tổng cột A":diag["column_sums_A"],"Sai số":base["base"]["reconstruction_residual"]},index=ids))
        figs = render_charts(base,ix)
        charts(figs,["A","columns"])
        if m["H"]:
            st.write("**Ma trận hệ số đầu vào sơ cấp H**")
            st.caption("Mỗi cột ghi các khoản đầu vào sơ cấp trên một đơn vị sản lượng. Hàng đầu là nhập khẩu, bốn hàng sau tạo nên giá trị tăng thêm.")
            display(pd.DataFrame(m["H"],index=COST_NAMES,columns=ids))
        if m["D"]:
            st.write("**Ma trận cơ cấu nhu cầu cuối cùng D**")
            st.caption("Mỗi cột cho biết tỷ trọng của từng ngành trong một mục đích sử dụng. Nếu tổng bằng 0, tỷ trọng của cột ấy chưa xác định.")
            display(pd.DataFrame(m["D"],index=ids,columns=USES))
            charts(figs,["D"])
    with t3:
        st.header("Lập kế hoạch khi nhu cầu cuối cùng thay đổi")
        st.write("Kỳ kế hoạch là kỳ bạn muốn tính sản lượng. Mỗi phương án mô tả một giả định về nhu cầu cuối cùng trong kỳ đó.")
        with st.expander("Xem số liệu ban đầu để so sánh"):
            display(pd.DataFrame({"Nhu cầu cuối cùng":d["B0"],"Sản lượng":base["base"]["X0"]},index=names))
        st.caption("Giữ nguyên A"+(" và các hệ số chi phí" if m["mu"] else "")+". Đơn vị · "+unit(base))
        for slot in waiting[2:]:
            slot.info("Chọn phương án và nhấn Chạy mô phỏng ở bước 3 để xem kết quả.")
        s = scenario_form(d,saved,token,base)
        if not s:
            st.stop()
        signature = token+repr(s)
        if st.button("Chạy mô phỏng",type="primary"):
            st.session_state["run"] = signature
        if st.session_state.get("run")!=signature:
            st.stop()
        try:
            r = simulate(d,s)
        except ModelError as e:
            fail(e)
            if e.code=="ERR_D_INCOMPATIBLE":
                st.info("Bỏ chọn Giữ D kỳ cơ sở hoặc chọn Tổng theo mục đích, giữ D để phân bổ theo cơ cấu cũ.")
                if meta["dataset_id"]=="report_3_1" and s.get("B1")==[180,150,50]:
                    st.write("Theo cơ cấu ban đầu, nhu cầu của ngành 1 phải gấp 5 lần ngành 3. Nếu ngành 3 cần 50, ngành 1 phải cần 250. Phương án 3.2 chỉ yêu cầu 180.")
            st.stop()
        for slot in waiting[2:]:
            slot.empty()
        a,b = r["base"],r["scenario"]
        st.success("Đã giải cân bằng. Xem tác động ở bước 4 và tải kết quả ở bước 5.")
        st.subheader("Bảng cân đối kỳ kế hoạch")
        st.html(balance_html(r,1))
        st.caption("Mỗi giao dịch mới bằng hệ số kỹ thuật nhân với sản lượng kỳ kế hoạch của ngành sử dụng.")
        with st.expander("Kiểm tra cân đối và tỷ trọng theo mục đích sử dụng"):
            display(pd.DataFrame({"Sai lệch hàng":b["row_check"],"Sai lệch cột":b["col_check"],
                              "Tỷ trọng nhu cầu cuối cùng":b["ratio_final"],"Tỷ trọng nhu cầu trung gian":b["ratio_intermediate"]},index=ids))
        st.caption("Bảng dùng 4 chữ số thập phân. Tổng tính từ số gốc nên có thể khác tổng các ô đã làm tròn.")
    with t4:
        st.header("Phân tích ảnh hưởng giữa các ngành")
        st.write("Khi một ngành tăng sản lượng, các ngành cung cấp đầu vào cũng có thể phải sản xuất thêm. Đây là tác động lan truyền qua chuỗi cung ứng.")
        figures = render_charts(r,ix)
        for box,key,title in zip(st.columns(3),["delta_B","delta_intermediate","delta_X"],
                               ["Δ Nhu cầu cuối cùng","Δ Nhu cầu trung gian","Δ Tổng giá trị sản lượng"]):
            box.metric(title,f"{sum(b[key]):+,.4f}")
        row_index = plan_changes(r,token)
        with st.expander("So sánh hai kỳ qua bảng và biểu đồ"):
            st.write("**Tổng giá trị sản lượng** · So sánh mức ban đầu với mức cần đạt trong kỳ kế hoạch.")
            display(pd.DataFrame({"Kỳ cơ sở":a["X0"],"Kỳ kế hoạch":b["X1"],"Thay đổi":b["delta_X"],
                                  "Tỷ lệ thay đổi (%)":b["pct_delta_X"]},index=names))
            charts(figures,["levels","changes"])
            st.caption("ΔB là thay đổi nhu cầu cuối cùng. ΔX là thay đổi sản lượng. Màu đỏ và cam biểu thị mức giảm.")
            st.write("**Nhu cầu và sản lượng từng ngành** · (0) là kỳ cơ sở, (1) là kỳ kế hoạch.")
            display(comparison(r).rename(columns={"B0":"Cầu cuối cùng (0)","B1":"Cầu cuối cùng (1)",
                "AX0":"Trung gian (0)","AX1":"Trung gian (1)"}))
        st.divider()
        leontief_effects(r,token,row_index)
        with st.expander("So sánh hệ số L và số nhân bằng biểu đồ"):
            st.caption("Ô càng đậm thì hệ số L càng lớn. Mỗi cột trên biểu đồ số nhân cộng tác động lên tất cả các ngành.")
            charts(figures,["L","multipliers"])
        prop = r["propagation"]
        st.divider()
        st.subheader("Ảnh hưởng lan truyền qua các vòng sản xuất")
        if prop["available"]:
            st.write("Vòng 0 là thay đổi nhu cầu cuối cùng (ΔB). Vòng 1 là lượng đầu vào trực tiếp cần thay đổi "
                     "(A × ΔB). Các nhà cung cấp cũng cần đầu vào, tạo ra các vòng tiếp theo.")
            st.caption("Mỗi vòng biểu thị một lớp phụ thuộc trong cùng kỳ. Cộng các vòng theo từng ngành để "
                       "ước tính mức thay đổi sản lượng ở bảng đầu tiên.")
            charts(figures,["rounds"])
            with st.expander("Xem số liệu từng vòng và kiểm tra tổng"):
                st.caption("Đọc dọc từng cột để theo dõi một ngành. Các số là thay đổi riêng của từng vòng.")
                display(pd.DataFrame([v["term"] for v in prop["rounds"]],columns=ids).rename_axis("Vòng"))
                st.caption(f"Sai số lớn nhất giữa tổng các vòng và L × ΔB là {prop['max_abs_error']:.3e}.")
        else:
            st.warning(prop["reason"])
    with t5:
        st.header("Xem kết quả và xuất báo cáo")
        st.write(conclusion(r))
        st.caption(info)
        for box,label,fmt,build in zip(st.columns(3),["Tải bảng Excel","Lưu phương án JSON","Tải báo cáo PDF"],
                                      ["xlsx","json","pdf"],[excel_bytes,json_bytes,pdf_bytes]):
            box.download_button(label,build(r),f"leontief.{fmt}",width="stretch")
        st.subheader("Đầu vào trung gian nhập khẩu và giá trị tăng thêm")
        if m["mu"] is not None:
            display(cost_table(r).rename(columns={"m0":"Nhập khẩu (0)","m1":"Nhập khẩu (1)",
                     "v0":"Giá trị tăng thêm (0)","v1":"Giá trị tăng thêm (1)"}))
            st.caption("(0) là kỳ cơ sở, (1) là kỳ kế hoạch. μ là hệ số nhập khẩu và g là tỷ trọng giá trị tăng thêm.")
            display(pd.DataFrame({"Cơ sở":[a["U0"],a["V0"]],"Kế hoạch":[b["U1"],b["V1"]],
                  "Thay đổi":[b["delta_U"],b["delta_V"]]},index=["Nhập khẩu U","Giá trị tăng thêm V"]))
            if m["H"]:
                display(pd.DataFrame({"H X0":a["HX0"],"H X1":b["HX1"]},index=COST_NAMES))
            charts(figures,["cost","shares"])
        cap = r["capacity"]
        if cap["available"]:
            display(pd.DataFrame({"Công suất":cap["capacity"],"X1":b["X1"],"Dư":cap["capacity_slack"],
                                  "Tỷ lệ sử dụng":cap["utilization"]},index=ids))
        else:
            st.info(cap["reason"])
        for w in r["warnings"]:
            (st.info if w["severity"]=="info" else st.warning)(w["message"])
        st.info("Tổng giá trị sản lượng có thể tính nhiều lần các khâu trung gian nên khác GDP. Nghiệm cân bằng chưa bảo đảm đủ công suất.")

if __name__=="__main__":
    try:
        main()
    except ModelError as exc:
        fail(exc)
    except (ValueError,KeyError,TypeError,IndexError) as exc:
        st.error(f"Kiểm tra tên trường và kích thước dữ liệu. {exc}")
