"""Chú giải bước 4. Mọi ví dụ dùng kết quả hiện tại, không đổi phương án ở bước 3."""
from html import escape
from math import fsum

import pandas as pd
import streamlit as st

from io_model.reporting import labels, unit


def number(x: float, signed: bool = False) -> str:
    if abs(x) < 1e-10:
        return "0"
    if abs(x) < 0.0001:
        return format(x, "+.2e" if signed else ".2e")
    return format(x, "+,.4f" if signed else ",.4f").rstrip("0").rstrip(".")


def change(x: float, suffix: str = "") -> str:
    if abs(x) < 1e-10:
        return "không đổi"
    return ("tăng " if x > 0 else "giảm ") + number(abs(x)) + suffix


def sector_choice(container, question, options, key, default=0):
    # Khi bước 3 thay đổi, Streamlit tạm ẩn bước 4 và xóa trạng thái widget.
    # Lưu riêng lựa chọn theo bộ số liệu để so sánh cùng ngành giữa các phương án.
    saved = "_last_" + key
    selection = container.selectbox(question, range(len(options)),
                                    index=st.session_state.get(saved, default),
                                    format_func=options.__getitem__, key=key)
    st.session_state[saved] = selection
    return selection


def impact_table(title, row_header, headings, rows, values, *, signed=False,
                 total=False, focus_row=None, focus_col=None):
    """Bảng có tiêu đề hai dòng, chú thích và ô giao giữa hàng, cột đang chọn."""
    out = [f'<div class="io-scroll" tabindex="0"><table class="io-grid impact-grid" aria-label="{escape(title)}">',
           f'<thead><tr><th scope="col">{escape(row_header)}</th>']
    for j, (name, note) in enumerate(headings):
        cls = ' class="picked"' if j == focus_col else ''
        out.append(f'<th scope="col"{cls}>{escape(name)}<small>{escape(note)}</small></th>')
    out.append('</tr></thead><tbody>')
    if total:
        values = [*values, [fsum(col) for col in zip(*values)]]
        rows = [*rows, "Tổng"]
    for i, (label, row) in enumerate(zip(rows, values)):
        cls = "sum" if total and i == len(rows)-1 else "marked" if i == focus_row else ""
        out.append(f'<tr class="{cls}"><th scope="row">{escape(label)}</th>')
        for j, v in enumerate(row):
            cls = "picked" if j == focus_col else ""
            hint = f"{label} · {headings[j][0]} · {v:.10g}"
            out.append(f'<td class="{cls}" title="{escape(hint)}">{number(v,signed)}</td>')
        out.append('</tr>')
    out.append('</tbody></table></div>')
    st.html("".join(out))


def plan_changes(r, token):
    a, b = r["base"], r["scenario"]
    ids = labels(r)
    names = [s["name"] for s in r["input"]["sectors"]]
    rows = [f"{code} · {name}" for code, name in zip(ids, names)]
    st.subheader("Sản lượng thay đổi vì đâu?")
    st.write("Đọc từng hàng từ trái sang phải. **Nhu cầu cuối cùng** gồm tiêu dùng, tích lũy và xuất khẩu. "
             "**Nhu cầu trung gian** là sản phẩm của ngành đó được dùng làm đầu vào sản xuất, kể cả trong chính ngành đó.")
    st.caption(f"Phương án ở bước 3 · Đơn vị tính là {unit(r)}. Δ là giá trị kỳ kế hoạch trừ kỳ cơ sở. "
               "Dấu + chỉ mức tăng, dấu − chỉ mức giảm.")
    i = sector_choice(st, "Chọn ngành để xem cách tính sản lượng", rows, "impact_row_"+token)
    impact_table("Mức thay đổi theo ngành", "Ngành sản xuất",
                 [("Nhu cầu cuối cùng", "ΔB"), ("+ Nhu cầu trung gian", "ΔX − ΔB"),
                  ("= Tổng sản lượng", "ΔX = L × ΔB")], rows,
                 list(zip(b["delta_B"], b["delta_intermediate"], b["delta_X"])),
                 signed=True, total=True, focus_row=i)
    db, di, dx = (b[k][i] for k in ("delta_B","delta_intermediate","delta_X"))
    st.html(f'<div class="impact-note"><strong>{escape(names[i])}</strong> · Nhu cầu cuối cùng {change(db)}, '
            f'nhu cầu trung gian {change(di)}. Tổng sản lượng <strong>{change(dx)}</strong> '
            f'({number(a["X0"][i])} → {number(b["X1"][i])}).</div>')
    with st.expander("Xem cách tính ΔX từ nhu cầu của từng ngành"):
        st.write("Mỗi ngành có thể làm thay đổi sản lượng của ngành đang xét. "
                 "Nhân từng hệ số trên **hàng đã chọn của L** với mức thay đổi nhu cầu cuối cùng tương ứng, "
                 "rồi cộng các kết quả ở cột cuối.")
        coeff = r["matrices"]["L"][i]
        parts = [v*d for v, d in zip(coeff, b["delta_B"])]
        impact_table("Đóng góp vào thay đổi sản lượng", "Nhu cầu của",
                     [("Hệ số L", "Hàng "+ids[i]), ("× Thay đổi nhu cầu", "ΔB"),
                      ("= Đóng góp", "Vào ΔX của "+ids[i])], rows, list(zip(coeff,b["delta_B"],parts)))
        st.write(f"**Tổng đóng góp vào ΔX của {ids[i]}** ≈ {number(b['delta_X_via_L'][i],True)}. "
                 "Chương trình tính bằng số gốc trước khi làm tròn.")
    return i


def leontief_effects(r, token, i):
    ids = labels(r)
    n = len(ids)
    names = [s["name"] for s in r["input"]["sectors"]]
    rows = [f"{code} · {name}" for code, name in zip(ids, names)]
    L = r["matrices"]["L"]
    mult = r["scenario"]["output_multiplier"]
    st.subheader("Nếu nhu cầu cuối cùng của một ngành tăng 1 đơn vị")
    st.write("**Ma trận nghịch đảo Leontief L** cho biết mỗi ngành cần sản xuất thêm bao nhiêu khi "
             "nhu cầu cuối cùng của một ngành tăng 1 đơn vị và nhu cầu cuối cùng của các ngành khác giữ nguyên.")
    st.caption("A ở bước 2 đo đầu vào trực tiếp cho một đơn vị sản lượng. L tính cả sản phẩm đáp ứng "
               "nhu cầu cuối cùng và đầu vào trực tiếp, gián tiếp qua chuỗi cung ứng.")
    left, right = st.columns(2)
    j = sector_choice(left, "Cột · Ngành có nhu cầu tăng", rows, "L"+token)
    k = sector_choice(right, "Hàng · Ngành chịu ảnh hưởng", rows, "Lrow"+token, i)
    st.caption("Hai lựa chọn này chỉ giúp đọc bảng. Phương án ở bước 3 vẫn được giữ nguyên.")
    if n <= 12:
        impact_table("Ma trận nghịch đảo Leontief L", "Sản lượng ↓", [(code, "") for code in ids],
                     ids, L, focus_row=k, focus_col=j)
    else:
        # Giữ khả năng cuộn và tải ma trận lớn, đưa cột đang xem lên đầu.
        order = [j] + [h for h in range(n) if h != j]
        df = pd.DataFrame(L,index=ids,columns=ids).iloc[:,order]
        st.dataframe(df.style.format("{:.4f}").set_properties(subset=[ids[j]],background_color="#CDEBE7"),
                     width="stretch")
    v = L[k][j]
    extra = ""
    if k == j and v >= 1:
        extra = f" Trong đó, 1 đơn vị đáp ứng nhu cầu cuối cùng và {number(v-1)} đơn vị phục vụ sản xuất."
    st.html(f'<div class="impact-note"><strong>Hàng {escape(ids[k])} · Cột {escape(ids[j])}</strong> '
            f'&nbsp; Khi nhu cầu cuối cùng của {escape(names[j])} tăng 1 đơn vị, sản lượng của '
            f'{escape(names[k])} <strong>{change(v, " đơn vị")}</strong>.{extra}</div>')
    st.caption("Đọc dọc một cột để xem tác động đến từng ngành. Đọc ngang một hàng để so sánh "
               "tác động của từng nguồn nhu cầu lên cùng một ngành. L = (I − A)⁻¹.")
    st.subheader("Số nhân sản lượng của từng ngành")
    st.write("Cộng các số trong **một cột của L** để biết tổng sản lượng của **toàn nền kinh tế** "
             "thay đổi bao nhiêu khi nhu cầu cuối cùng của ngành ở cột đó tăng 1 đơn vị.")
    impact_table("Số nhân sản lượng", "Ngành có nhu cầu tăng",
                 [("Số nhân sản lượng", "Tổng cột L"), ("Nếu nhu cầu tăng 100", "Thay đổi tổng sản lượng")],
                 rows, [(v,100*v) for v in mult], focus_row=j)
    example = " + ".join(number(row[j]) for row in L) + " ≈ " if 1<n<=5 else ""
    st.html(f'<div class="impact-note"><strong>Cột {escape(ids[j])}</strong> · {example}{number(mult[j])}. '
            f'Nếu nhu cầu cuối cùng của {escape(names[j])} tăng 100 đơn vị, tổng sản lượng toàn nền kinh tế '
            f'<strong>{change(100*mult[j], " đơn vị")}</strong>.</div>')
    st.caption("Tổng được tính trước khi làm tròn. Số nhân lớn cho biết tác động mạnh lên tổng sản lượng. "
               "Chỉ số này không đo lợi nhuận hoặc mức tăng GDP.")
