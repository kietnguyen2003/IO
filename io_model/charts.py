"""Biểu đồ tương tác. Lọc ngành chỉ thay đổi hình, mọi phép tính vẫn dùng n ngành."""
import numpy as np
import plotly.graph_objects as go
from .reporting import unit
from .schemas import USES

PALETTE = ["#52799D","#008273","#DA973B","#764E8F","#608944","#AE5850"]

def render_charts(r: dict, indices: list[int] | None = None) -> dict:
    a,b,m = r["base"],r["scenario"],r["matrices"]
    sec = r["input"]["sectors"]
    ix = list(range(len(sec))) if indices is None else indices
    ids = [sec[i]["id"] for i in ix]
    names = [sec[i]["name"] for i in ix]
    figures = {}
    def pick(vals: list) -> list:
        return [vals[i] for i in ix]
    def bars(key: str, title: str, series: dict, ylabel: str,
             stack: bool=False, cats: list | None=None) -> go.Figure:
        fig = go.Figure()
        for j,(label,vals) in enumerate(series.items()):
            y = vals if cats else pick(vals)
            color = PALETTE[j%len(PALETTE)]
            if key=="changes":
                color = [color if val>=0 else ["#B7424A","#D87933"][j] for val in y]
            fig.add_bar(name=label, x=cats or ids, y=y, marker_color=color,
                        customdata=[[n,str(v)] for n,v in zip(cats or names,y)],
                        hovertemplate="%{customdata[0]}<br>%{y:.4f}<br>Gốc · %{customdata[1]}<extra>%{fullData.name}</extra>")
        fig.update_layout(title=title,barmode="stack" if stack else "group",yaxis_title=ylabel,
                          xaxis_type="category",showlegend=len(series)>1,legend=dict(orientation="h",y=-.18))
        fig.update_yaxes(zeroline=True,zerolinecolor="#586775",rangemode="tozero")
        figures[key] = fig
        return fig
    bars("levels","Tổng giá trị sản lượng",{"Cơ sở":a["X0"],"Kế hoạch":b["X1"]},unit(r))
    bars("changes","Thay đổi nhu cầu và sản lượng",{"ΔB":b["delta_B"],"ΔX":b["delta_X"]},unit(r))
    bars("columns","Tổng cột A",{"Tỷ phần nội địa":r["diagnostics"]["column_sums_A"]},
         "Tỷ phần").add_hline(y=1,line_dash="dot",line_color="#BC4C44")
    bars("multipliers","Số nhân sản lượng",{"Số nhân":b["output_multiplier"]},"Đơn vị sản lượng / đơn vị cầu")
    for k, title, xlab, ylab in [("A","Ma trận hệ số kỹ thuật A","Ngành sử dụng","Ngành cung cấp"),
                                  ("L","Ma trận nghịch đảo Leontief L","Ngành thay đổi nhu cầu cuối cùng","Ngành thay đổi sản lượng")]:
        z = np.array(m[k])[np.ix_(ix,ix)]
        text = [[f"{names[j]} → {names[i]}<br>Gốc · {v}" for j,v in enumerate(row)] for i,row in enumerate(z)]
        if k=="A":
            text = [[f"{names[i]} → {names[j]}<br>Gốc · {v}" for j,v in enumerate(row)] for i,row in enumerate(z)]
        fig = go.Figure(go.Heatmap(x=ids,y=ids,z=z.tolist(),customdata=text,
                   texttemplate="%{z:.4f}" if len(ix)<=6 else None,
                   hovertemplate="%{customdata}<br>%{z:.4f}<extra></extra>",
                   colorscale=[[0,"#EBF6F1"],[.5,"#58ACAD"],[1,"#114760"]]))
        fig.update_layout(title=title,xaxis_title=xlab,yaxis_title=ylab,yaxis_autorange="reversed")
        figures[k] = fig
    if m["mu"] is not None:
        bars("cost","Nhập khẩu và giá trị tăng thêm",{"Cơ sở":[a["U0"],a["V0"]],
             "Kế hoạch":[b["U1"],b["V1"]]},unit(r),cats=["Nhập khẩu","Giá trị tăng thêm"])
        bars("shares","Cơ cấu đầu vào",{"Nội địa":r["diagnostics"]["column_sums_A"],
             "Nhập khẩu":m["mu"],"Giá trị tăng thêm":m["g"]},"Tỷ phần",True)
    if m["D"] is not None:
        series = {sec[i]["id"]:m["D"][i] for i in ix}
        if len(ix)<len(sec):
            others = np.array([row for i,row in enumerate(m["D"]) if i not in ix],float).sum(0)
            series["Còn lại"] = [float(x) if np.isfinite(x) else None for x in others]
        bars("D","Cơ cấu nhu cầu cuối cùng D",series,"Tỷ phần",True,USES)
    if r["propagation"]["available"]:
        trace = r["propagation"]["rounds"]
        fig = go.Figure()
        for i in ix:
            vals = [v["term"][i] for v in trace]
            fig.add_scatter(x=list(range(len(trace))),y=vals,name=sec[i]["id"],
                 mode="lines+markers",customdata=[str(v) for v in vals],
                 hovertemplate="%{y:.4f}<br>Gốc · %{customdata}<extra>%{fullData.name}</extra>")
        fig.update_layout(title="Tác động ròng theo vòng",xaxis_title="Vòng",yaxis_title=unit(r))
        figures["rounds"] = fig
    for fig in figures.values():
        fig.update_layout(template="plotly_white",height=365,margin=dict(l=15,r=20,t=55,b=35),
                          font=dict(color="#173D50"),title_font_size=17)
    return figures
