"""Báo cáo A4 với phông Unicode nhúng và biểu đồ vector cho tối đa 8 ngành."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
from matplotlib import get_data_path
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from .reporting import conclusion, unit, context

NAVY, TEAL, BLUE = "#15384B","#00796D","#A4BCCF"

def _chart(r: dict) -> Drawing:
    a,b = r["base"],r["scenario"]
    order = sorted(range(len(a["X0"])),key=lambda i:-b["X1"][i])[:8]
    h = 24*len(order)+25
    g = Drawing(495,h)
    for x,col,s in [(0,BLUE,"Cơ sở"),(80,TEAL,"Kế hoạch")]:
        g.add(Rect(x,h-12,11,8,fillColor=colors.HexColor(col),strokeColor=None))
        g.add(String(x+16,h-12,s,fontName="IO",fontSize=9))
    scale = 315/(max(*a["X0"],*b["X1"]) or 1.)
    for j,i in enumerate(order):
        y = h-36-24*j
        label = r["input"]["sectors"][i]["id"]
        g.add(String(0,y+3,label[:10],fontName="IOBold",fontSize=9))
        for v,dy,col in [(a["X0"][i],8,BLUE),(b["X1"][i],0,TEAL)]:
            g.add(Rect(82,y+dy,v*scale,6,fillColor=colors.HexColor(col),strokeColor=None))
        g.add(String(490,y+3,f"{b['X1'][i]:,.4f}",fontName="IO",fontSize=9,textAnchor="end"))
    return g

def pdf_bytes(r: dict) -> bytes:
    fonts = Path(get_data_path())/"fonts"/"ttf"
    for name,file in [("IO","DejaVuSans.ttf"),("IOBold","DejaVuSans-Bold.ttf")]:
        pdfmetrics.registerFont(TTFont(name,str(fonts/file)))
    buf = BytesIO()
    doc = SimpleDocTemplate(buf,pagesize=A4,leftMargin=42,rightMargin=42,topMargin=53,bottomMargin=49,
                            title="Cân bằng liên ngành | Leontief")
    def page(canvas, doc) -> None:
        canvas.setFillColor(colors.HexColor(TEAL))
        canvas.setFont("IOBold",9)
        canvas.drawString(48,806,"INPUT–OUTPUT     /     LEONTIEF")
        canvas.drawRightString(547,806,"KỲ CƠ SỞ VÀ KỲ KẾ HOẠCH")
        canvas.setStrokeColor(colors.HexColor("#D2DFE3"))
        canvas.line(48,797,547,797)
        canvas.line(48,41,547,41)
        canvas.setFont("IO",8)
        canvas.drawString(48,26,"Mô hình mở, tĩnh    •    Tổng giá trị sản lượng khác GDP")
        canvas.drawRightString(547,26,f"Trang {doc.page}")
    def para(s: str, size: float=9, bold: bool=False, color: str=NAVY) -> Paragraph:
        return Paragraph(escape(str(s)),ParagraphStyle("line",fontName="IOBold" if bold else "IO",
                fontSize=size,leading=size*1.43,textColor=colors.HexColor(color),
                spaceAfter=5,keepWithNext=bool(bold)))
    a,b,meta,diag = r["base"],r["scenario"],r["metadata"],r["diagnostics"]
    s = r["selected_scenario"]
    story = [para("Cân bằng sản lượng liên ngành",20,True),
             para(f"{meta['dataset_id']}   /   {s.get('name') or meta['scenario_id']}   /   {unit(r)}",10,True,TEAL),
             para(context(meta),8),
             para("Giải (I − A)X = B với nhu cầu cuối cùng B cho trước. Giữ nguyên hệ số kỹ thuật và các hệ số đầu vào sơ cấp đã biết. X là tổng giá trị sản lượng theo ngành."),
             Spacer(1,5),para("Kết quả theo ngành",12,True),para("Chỉ số 0 là kỳ cơ sở, 1 là kỳ kế hoạch. ΔX là mức thay đổi sản lượng.",8)]
    keys = [a["B0"],b["B1"],a["X0"],b["X1"],b["delta_X"]]
    data = [["Ngành","B0","B1","X0","X1","ΔX"]]
    for i,sec in enumerate(r["input"]["sectors"]):
        data.append([para(sec["id"]+" · "+sec["name"],8),*[f"{v[i]:,.4f}" for v in keys]])
    data.append(["Tổng",*[f"{sum(v):,.4f}" for v in keys]])
    table = Table(data,colWidths=[139]+[72]*5,repeatRows=1)
    table.setStyle(TableStyle([("FONTNAME",(0,0),(-1,-1),"IO"),("FONTSIZE",(0,0),(-1,-1),8),
                ("BACKGROUND",(0,0),(-1,0),colors.HexColor(NAVY)),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                ("ROWBACKGROUNDS",(0,1),(-1,-2),[colors.white,colors.HexColor("#F1F6F9")]),
                ("BACKGROUND",(0,-1),(-1,-1),colors.HexColor("#D6EFEB")),
                ("FONTNAME",(0,-1),(-1,-1),"IOBold"),("ALIGN",(1,0),(-1,-1),"RIGHT"),
                ("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
    story.extend([table,Spacer(1,8),para(conclusion(r)),Spacer(1,4),
                  para("So sánh sản lượng giữa hai kỳ"+(" · 8 ngành có X1 lớn nhất" if len(data)>10 else ""),12,True),
                  _chart(r),para(f"Đơn vị · {unit(r)}. Số bên phải biểu thị X1. Bảng trên dùng số gốc để tính tổng.",8),
                  Spacer(1,4),para("Đối chiếu và giới hạn",12,True)])
    if b["U1"] is not None:
        story.append(para(f"Đầu vào trung gian nhập khẩu U1 = {b['U1']:.4f}. Giá trị tăng thêm V1 = {b['V1']:.4f}. "
                          f"Tổng U1 + V1 = {b['U1']+b['V1']:.4f}, khớp tổng nhu cầu cuối cùng trong dung sai."))
    check = "hàng và cột" if b["col_check"] is not None else "hàng"
    story.append(para(f"Hệ có nghiệm duy nhất, không âm. Hạng I − A bằng {diag['rank_M']}. "
                      f"Sai số cân bằng lớn nhất {diag['max_abs_residual']:.2e}. Đã đối chiếu {check} của bảng kế hoạch."))
    if a["X0_observed"] is None:
        story.append(para("X0 là sản lượng cân bằng tính từ mô hình."))
    if not r["capacity"]["available"]:
        story.append(para(r["capacity"]["reason"]))
    else:
        story.append(para(f"Số ngành vượt công suất đã khai báo · {sum(r['capacity']['exceeded'])}."))
    for w in r["warnings"]:
        story.append(para(w["message"],9,False,"#99501D"))
    doc.build(story,onFirstPage=page,onLaterPages=page)
    return buf.getvalue()
