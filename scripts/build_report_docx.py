from pathlib import Path
import runpy
import collections
import math
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / "build" / "report-assets"
TMP.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "report" / "Bean_Box_Coffee_DW_Report.docx"
# Optional Power BI page screenshots (see report/powerbi_screenshots/README.md).
SHOTS = ROOT / "report" / "powerbi_screenshots"

BLUE = "#17365D"
TEAL = "#2A9D8F"
GOLD = "#E9C46A"
RED = "#E76F51"
GRAY = "#F2F4F7"

ns = runpy.run_path(str(ROOT / "scripts" / "gen_data.py"))
orders = ns["orders"]
items = ns["items"]
products = {p[0]: p for p in ns["PRODUCTS"]}
stores = {s[0]: s for s in ns["STORES"]}
customers = {c[0]: c for c in ns["customers"]}
cats = {c[0]: c[1] for c in ns["CATS"]}
payments = {p[0]: p for p in ns["PAYMENTS"]}
order_by = {o[0]: o for o in orders}

lines = []
for iid, oid, pid, qty, price, discount in items:
    o = order_by[oid]
    dt = datetime.fromisoformat(o[1])
    product = products[pid]
    gross = qty * price
    net = gross - discount
    cost = qty * product[5]
    lines.append({
        "iid": iid, "oid": oid, "pid": pid, "qty": qty, "net": net,
        "cost": cost, "profit": net - cost, "dt": dt, "sid": o[2],
        "emp": o[3], "cust": o[4], "pay": o[5], "channel": o[6],
        "hour": dt.hour, "dow": dt.weekday(), "month": dt.month,
        "year": dt.year, "cat": cats[product[1]], "temp": product[3],
    })

def money(v):
    return f"{v:,.2f}"

def agg(key, fields=("net", "profit")):
    out = collections.defaultdict(lambda: {"net": 0.0, "profit": 0.0, "qty": 0.0, "orders": set()})
    for row in lines:
        k = key(row)
        for field in fields:
            out[k][field] += row[field]
        out[k]["qty"] += row["qty"]
        out[k]["orders"].add(row["oid"])
    return out

annual = agg(lambda r: r["year"])
store = agg(lambda r: r["sid"])
product = agg(lambda r: r["pid"])
category = agg(lambda r: r["cat"])
tier = collections.defaultdict(lambda: {"net": 0.0, "orders": set()})
payment = collections.defaultdict(lambda: {"net": 0.0, "orders": set()})
channel = agg(lambda r: (r["sid"], r["channel"]))
day_type = agg(lambda r: (r["sid"], "Weekend" if r["dow"] >= 5 else "Weekday"))
temp_month = agg(lambda r: (r["year"], r["month"], r["temp"]))
age_gender_cat = agg(lambda r: (("Unknown" if not r["cust"] else ("<25" if 2025-customers[r["cust"]][4][:4].isdigit() and 2025-int(customers[r["cust"]][4][:4]) < 25 else "25-34" if 2025-int(customers[r["cust"]][4][:4]) < 35 else "35-44" if 2025-int(customers[r["cust"]][4][:4]) < 45 else "45+")), "U" if not r["cust"] else customers[r["cust"]][3], r["cat"]))
for r in lines:
    t = "Non-member" if not r["cust"] else customers[r["cust"]][5]
    tier[t]["net"] += r["net"]
    tier[t]["orders"].add(r["oid"])
    payment[r["pay"]]["net"] += r["net"]
    payment[r["pay"]]["orders"].add(r["oid"])

def _font(size=24, bold=False):
    # Windows, macOS and Linux fonts, so chart text has a real size on any machine
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    if bold:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ] + candidates
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def canvas(title, w=1200, h=520):
    im=Image.new("RGB",(w,h),"white"); d=ImageDraw.Draw(im)
    d.text((35,25),title,fill=BLUE,font=_font(28,True)); return im,d

def save_image(im,name):
    path=TMP/name; im.save(path); return path

def bar_chart(title, labels, values, color=TEAL, horizontal=False, suffix=""):
    im,d=canvas(title); left,top,right,bottom=210,95,1120,455
    maxv=max(values) if values else 1
    d.line((left,top,left,bottom),fill="#777",width=2); d.line((left,bottom,right,bottom),fill="#777",width=2)
    if horizontal:
        n=len(labels); row=max(20,(bottom-top)//max(1,n))
        for i,(lab,val) in enumerate(zip(labels,values)):
            y=top+i*row+5; width=int((right-left)*val/maxv)
            d.text((20,y),str(lab)[:20],fill="#333",font=_font(17)); d.rectangle((left,y,right,y+row-10),fill="#EDF1F5")
            d.rectangle((left,y,left+width,y+row-10),fill=color); d.text((left+width+8,y),f"{val:,.0f}{suffix}",fill="#333",font=_font(15))
    else:
        n=len(labels); gap=(right-left)//max(1,n); bw=max(18,int(gap*.6))
        for i,(lab,val) in enumerate(zip(labels,values)):
            x=left+i*gap+gap//2; height=int((bottom-top)*val/maxv); d.rectangle((x-bw//2,bottom-height,x+bw//2,bottom),fill=color)
            d.text((x-35,bottom+8),str(lab)[:10],fill="#333",font=_font(15)); d.text((x-38,bottom-height-25),f"{val:,.0f}{suffix}",fill="#333",font=_font(14))
    return im

def savefig(name):
    return save_image(im,name)

def chart_q1():
    years = sorted(annual)
    vals = [annual[y]["net"] for y in years]
    profits = [annual[y]["profit"] for y in years]
    return save_image(bar_chart("Q1 Annual net sales", [str(y) for y in years], vals, BLUE, suffix=""), "q01.png")

def chart_q2():
    data = sorted(store.items(), key=lambda kv: kv[1]["net"])
    return save_image(bar_chart("Q2 Net sales by store", [stores[k][1] for k,v in data], [v["net"] for k,v in data], TEAL, True), "q02.png")

def chart_q3():
    data = sorted(product.items(), key=lambda kv: (-kv[1]["qty"], -kv[1]["net"]))[:10]
    labels = [products[k][2][:18] for k,v in data]
    return save_image(bar_chart("Q3 Top 10 products by quantity", labels[::-1], [v["qty"] for k,v in data][::-1], GOLD, True), "q03.png")

def chart_q4():
    data = sorted(category.items(), key=lambda kv: kv[1]["profit"] / kv[1]["net"])
    return save_image(bar_chart("Q4 Profit margin by category", [k for k,v in data], [v["profit"] / v["net"] * 100 for k,v in data], RED, True, "%"), "q04.png")

def chart_q5():
    mat=[[0 for _ in range(14)] for _ in range(7)]
    for r in lines: mat[r["dow"]][r["hour"]-7]+=r["net"]
    im,d=canvas("Q5 Sales heatmap by weekday and hour",1200,520); mx=max(max(row) for row in mat); x0,y0=240,100; cw,ch=55,45
    for i,day in enumerate(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]):
        d.text((120,y0+i*ch+12),day,fill="#333",font=_font(17))
        for j in range(14):
            v=mat[i][j]/mx; c=(int(240-130*v),int(248-70*v),int(250-25*v)); d.rectangle((x0+j*cw,y0+i*ch,x0+(j+1)*cw-2,y0+(i+1)*ch-2),fill=c)
            if i==0: d.text((x0+j*cw+10,75),str(j+7),fill="#333",font=_font(15))
    return save_image(im,"q05.png")

def chart_q6():
    data = sorted(tier.items(), key=lambda kv: kv[1]["net"] / len(kv[1]["orders"]))
    return save_image(bar_chart("Q6 Average ticket by member tier", [k for k,v in data], [v["net"] / len(v["orders"]) for k,v in data], GOLD), "q06.png")

def chart_q7():
    data = sorted(payment.items(), key=lambda kv: kv[1]["net"])
    return save_image(bar_chart("Q7 Net sales by payment method", [payments[k][1] for k,v in data], [v["net"] for k,v in data], BLUE, True), "q07.png")

def chart_q8():
    emp=collections.defaultdict(float)
    for r in lines: emp[(r["sid"],r["emp"])] += r["net"]
    winners=[]
    for sid in sorted(stores):
        eid=max((e for (s,e) in emp if s==sid), key=lambda e: emp[(sid,e)])
        winners.append((stores[sid][1], emp[(sid,eid)]))
    return save_image(bar_chart("Q8 Top employee sales by store", [x[0] for x in winners], [x[1] for x in winners], TEAL), "q08.png"), winners

def chart_q9():
    labels=[stores[s][1] for s in sorted(stores)]; vals=[day_type[(s,"Weekday")]["net"]+day_type[(s,"Weekend")]["net"] for s in sorted(stores)]
    return save_image(bar_chart("Q9 Total sales by store", labels, vals, BLUE), "q09.png")

def chart_q10():
    vals=[sum(v["qty"] for (y,mo,t),v in temp_month.items() if mo==m and t=="Iced") for m in range(1,13)]
    return save_image(bar_chart("Q10 Iced quantity by month", [str(m) for m in range(1,13)], vals, TEAL), "q10.png")

def chart_q11():
    groups=collections.defaultdict(float)
    for (age,g,cat),v in age_gender_cat.items():
        if age != "Unknown": groups[(age,g)] += v["qty"]
    labels=list(groups); vals=list(groups.values())
    return save_image(bar_chart("Q11 Member preference volume by age and gender", [f"{a}/{g}" for a,g in labels], vals, TEAL), "q11.png")

def chart_q12():
    labels=[stores[s][1] for s in sorted(stores)]; vals=[channel[(s,"Walk-in")]["net"]+channel[(s,"Delivery")]["net"] for s in sorted(stores)]
    return save_image(bar_chart("Q12 Total sales by store", labels, vals, BLUE), "q12.png")

def diagram(name, title, boxes, edges):
    im,d=canvas(title,1200,650); scale=850
    pos={b[0]:(int(b[1]*scale+120),int((1-b[2])*500+100)) for b in boxes}
    for a,b in edges: d.line((pos[a][0],pos[a][1],pos[b][0],pos[b][1]),fill="#777",width=2)
    for key,x,y,label in boxes:
        px,py=pos[key]; d.rounded_rectangle((px-80,py-28,px+80,py+28),radius=12,fill="#EAF2F8",outline=BLUE,width=3); d.text((px-45,py-10),label,fill=BLUE,font=_font(18,True))
    return save_image(im,name)

assets = {
    "er": diagram("er.png","ER Diagram - coffee_src",[("stores",.15,.75,"stores"),("employees",.38,.75,"employees"),("orders",.62,.75,"orders"),("customers",.85,.75,"customers"),("product_categories",.25,.28,"product_categories"),("products",.52,.28,"products"),("payment_methods",.82,.28,"payment_methods"),("order_items",.52,.05,"order_items")],[("stores","employees"),("stores","orders"),("employees","orders"),("customers","orders"),("product_categories","products"),("products","order_items"),("orders","order_items"),("payment_methods","orders")]),
    "star": diagram("star.png","Star Schema - coffee_dw",[("fact",.5,.48,"fact_sales"),("date",.5,.88,"dim_date"),("store",.15,.72,"dim_store"),("product",.15,.25,"dim_product"),("customer",.85,.72,"dim_customer"),("employee",.85,.25,"dim_employee"),("payment",.5,.05,"dim_payment")],[("date","fact"),("store","fact"),("product","fact"),("customer","fact"),("employee","fact"),("payment","fact")]),
}
assets["q1"] = chart_q1(); assets["q2"] = chart_q2(); assets["q3"] = chart_q3(); assets["q4"] = chart_q4(); assets["q5"] = chart_q5(); assets["q6"] = chart_q6(); assets["q7"] = chart_q7(); assets["q8"], q8w = chart_q8(); assets["q9"] = chart_q9(); assets["q10"] = chart_q10(); assets["q11"] = chart_q11(); assets["q12"] = chart_q12()

doc=Document()
sec=doc.sections[0]
sec.top_margin=Inches(.65); sec.bottom_margin=Inches(.65); sec.left_margin=Inches(.75); sec.right_margin=Inches(.75)
styles=doc.styles
styles["Normal"].font.name="Aptos"; styles["Normal"].font.size=Pt(9.5)
styles["Normal"]._element.rPr.rFonts.set(qn("w:ascii"),"Aptos"); styles["Normal"]._element.rPr.rFonts.set(qn("w:hAnsi"),"Aptos")
for sty,size in [("Title",25),("Heading 1",16),("Heading 2",12),("Heading 3",10.5)]:
    s=styles[sty]; s.font.name="Aptos Display"; s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor(0,0,0)
    s._element.rPr.rFonts.set(qn("w:ascii"),"Aptos Display"); s._element.rPr.rFonts.set(qn("w:hAnsi"),"Aptos Display")

def shade(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr(); shd=tcPr.find(qn("w:shd"))
    if shd is None: shd=OxmlElement("w:shd"); tcPr.append(shd)
    shd.set(qn("w:fill"),fill)

def borders(table, color="D9D9D9"):
    tblPr=table._tbl.tblPr; b=tblPr.first_child_found_in("w:tblBorders")
    if b is None: b=OxmlElement("w:tblBorders"); tblPr.append(b)
    for edge in ("top","left","bottom","right","insideH","insideV"):
        tag="w:"+edge; el=b.find(qn(tag))
        if el is None: el=OxmlElement(tag); b.append(el)
        el.set(qn("w:val"),"single"); el.set(qn("w:sz"),"4"); el.set(qn("w:space"),"0"); el.set(qn("w:color"),color)

def table(headers, rows, widths=None):
    t=doc.add_table(rows=1,cols=len(headers)); t.style="Table Grid"; borders(t)
    for j,h in enumerate(headers):
        c=t.rows[0].cells[j]; c.text=str(h); shade(c,BLUE); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for r in c.paragraphs[0].runs: r.font.bold=True; r.font.color.rgb=RGBColor(255,255,255); r.font.size=Pt(8.5)
    for i,row in enumerate(rows):
        cells=t.add_row().cells
        for j,val in enumerate(row):
            cells[j].text=str(val); cells[j].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if i%2==1: shade(cells[j],GRAY)
            for p in cells[j].paragraphs:
                for r in p.runs: r.font.size=Pt(8.3)
    if widths:
        for row in t.rows:
            for j,w in enumerate(widths): row.cells[j].width=Inches(w)
    doc.add_paragraph()
    return t

def para(text="", bold=False, align=None):
    p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(5)
    if align is not None: p.alignment=align
    r=p.add_run(text); r.bold=bold
    return p

def add_img(path, width=6.25):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run().add_picture(str(path),width=Inches(width)); return p

def page(): doc.add_page_break()

# ---------------------------------------------------------------- bilingual helpers
# Every text block is written in English first, with the Thai text under it.
THAI_FONT = "Leelawadee UI"
for sty in ["Normal", "Title", "Heading 1", "Heading 2", "Heading 3"]:
    styles[sty]._element.rPr.rFonts.set(qn("w:cs"), THAI_FONT)

def T(en, th):
    """Table cell text: English line, Thai line below."""
    return f"{en}\n{th}"

def bi(en, th):
    """English paragraph, then the same text in Thai (grey)."""
    para(en)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(8)
    r = p.add_run(th); r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    return p

def h(level, en, th):
    return doc.add_heading(f"{en} | {th}", level)

# ---------------------------------------------------------------- cover
p=doc.add_paragraph(style="Title"); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("Bean Box Coffee Data Warehouse")
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("Data Warehouse Design and OLAP Analysis Report").bold=True
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("รายงานการออกแบบคลังข้อมูลและการวิเคราะห์ OLAP").bold=True
para("INT294 Data Warehouse and OLAP (1/2026)",align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph("\n\n")
table([T("Item","รายการ"),T("Details","รายละเอียด")],[
 [T("Business","ธุรกิจ"),T("Bean Box Coffee, a coffee chain with 5 branches in Bangkok","Bean Box Coffee ร้านกาแฟเชน 5 สาขาในกรุงเทพมหานคร")],
 [T("Source system","ระบบต้นทาง"),T("coffee_src on MySQL 8+","coffee_src บน MySQL 8+")],
 [T("Data warehouse","คลังข้อมูล"),T("coffee_dw star schema: 1 fact + 6 dimensions","coffee_dw แบบ Star Schema: 1 Fact + 6 Dimensions")],
 [T("ETL","ETL"),T("Apache Hop: 6 dimension pipelines + 1 fact pipeline + master workflow","Apache Hop: 6 dimension pipelines + 1 fact pipeline + master workflow")],
 [T("BI","BI"),T("Power BI project: Overview page + 12 analysis pages (Q1-Q12)","Power BI project: หน้า Overview + หน้าวิเคราะห์ 12 หน้า (Q1-Q12)")],
 [T("Data","ข้อมูล"),T("112,398 bills and 188,921 order lines, 2024-2025","112,398 บิล และ 188,921 รายการสินค้า ระหว่างปี 2024-2025")],
 [T("Prepared by","ผู้จัดทำ"),T("Fill in full name and student ID before submission","กรอกชื่อ-นามสกุลและรหัสนักศึกษาก่อนส่ง")]],[1.6,4.6])
page()

# ---------------------------------------------------------------- executive summary
g_sales=((annual[2025]['net']/annual[2024]['net'])-1)*100; g_profit=((annual[2025]['profit']/annual[2024]['profit'])-1)*100
h(1,"Executive Summary","บทสรุปผู้บริหาร")
bi("This report designs a data warehouse for Bean Box Coffee so that managers can analyse sales, profit, products, customers, stores, employees and payments from one data model. The grain of fact_sales is one row per order line (one product on one bill).",
   "รายงานฉบับนี้ออกแบบคลังข้อมูลสำหรับ Bean Box Coffee เพื่อให้ผู้บริหารวิเคราะห์ยอดขาย กำไร สินค้า ลูกค้า สาขา พนักงาน และการชำระเงินได้จากโครงสร้างข้อมูลเดียวกัน โดยใช้ grain ของ fact_sales เป็น 1 แถวต่อ 1 รายการสินค้าในบิล")
bi(f"On the sample data (seed 42), net sales in 2025 were {money(annual[2025]['net'])} baht, up {g_sales:.2f}% on 2024, while profit grew {g_profit:.2f}%. Siam is the top store and PromptPay QR is the payment method with the highest sales.",
   f"จากข้อมูลตัวอย่างที่สร้างด้วย seed 42 พบยอดขายสุทธิปี 2025 เท่ากับ {money(annual[2025]['net'])} บาท เพิ่มขึ้น {g_sales:.2f}% จากปี 2024 ขณะที่กำไรเพิ่มขึ้น {g_profit:.2f}% สาขาสยามมียอดขายสูงสุด และ PromptPay QR เป็นช่องทางชำระเงินที่มียอดขายสูงสุด")
table([T("Assignment requirement","Requirement จากโจทย์"),T("Status","สถานะ"),T("Evidence","หลักฐาน")],[
 [T("Choose one business","เลือกหนึ่งธุรกิจ"),T("Done","ครบ"),T("Bean Box Coffee, data 2024-2025","Bean Box Coffee และขอบเขตข้อมูล 2024-2025")],
 [T("At least 10 questions","คำถามอย่างน้อย 10 ข้อ"),T("Done","ครบ"),T("Q1-Q12 with measures and dimensions","Q1-Q12 พร้อม measure และ dimension")],
 [T("ER diagram + star schema + data dictionary","ER Diagram + Star Schema + คำอธิบายข้อมูล"),T("Done","ครบ"),T("ER/star diagrams and data dictionary tables","ภาพ ER/Star และตารางคำอธิบายข้อมูล")],
 [T("ETL with Hop","ETL ด้วย Hop"),T("Done, run and verified","ครบ รันและตรวจแล้ว"),T("7 pipelines + 1 workflow; all rows reconcile with the source","7 pipelines และ 1 workflow; ข้อมูลตรงกับต้นทางทุกแถว")],
 [T("SQL statements and results","SQL statements และผลลัพธ์"),T("Done","ครบ"),T("Q1-Q12 queries with result tables (section 5)","query Q1-Q12 พร้อมตารางผลลัพธ์ (หัวข้อ 5)")],
 [T("Power BI and analysis","Power BI และบทวิเคราะห์"),T("Done","ครบ"),T("Overview + Q1-Q12 pages, each with charts and the answer","หน้า Overview + Q1-Q12 แต่ละหน้ามีกราฟและคำตอบ")],
 [T("4 files to submit","ไฟล์ส่ง 4 ประเภท"),T("Done","ครบ"),T("Word, SQL scripts, Hop project, Power BI","Word, SQL scripts, Hop project, Power BI")]],[2.0,1.4,2.8])

# ---------------------------------------------------------------- 1 business
h(1,"1 Business Description","คำอธิบายธุรกิจ")
bi("Bean Box Coffee is a fictional coffee chain with 5 branches: Siam, Silom, Ari, Ladprao and Bang Na. It sells Coffee, Tea, Non-Coffee, Bakery and Snack through Walk-in and Delivery, and accepts Cash, Credit Card, PromptPay QR, TrueMoney Wallet and LINE MAN.",
   "Bean Box Coffee เป็นร้านกาแฟเชนสมมติ 5 สาขา ได้แก่ Siam, Silom, Ari, Ladprao และ Bang Na จำหน่าย Coffee, Tea, Non-Coffee, Bakery และ Snack ผ่านช่องทาง Walk-in และ Delivery รองรับ Cash, Credit Card, PromptPay QR, TrueMoney Wallet และ LINE MAN")
bi("The POS data covers 1 January 2024 to 31 December 2025. Bang Na opened on 1 June 2024. Members are Silver, Gold or Platinum. A special Walk-in Customer row in dim_customer is used for bills without a member, so the foreign key is never empty.",
   "ข้อมูล POS ครอบคลุมวันที่ 1 มกราคม 2024 ถึง 31 ธันวาคม 2025 โดย Bang Na เปิดวันที่ 1 มิถุนายน 2024 มีลูกค้าสมาชิก Silver, Gold และ Platinum และใช้ลูกค้า Walk-in เป็นแถวพิเศษใน dim_customer เพื่อป้องกัน foreign key เป็นค่าว่าง")

# ---------------------------------------------------------------- 2 questions
h(1,"2 Business Questions","คำถามทางธุรกิจ")
questions=[
 ("Q1",T("What are monthly sales and profit, and how much did 2025 grow from 2024?","ยอดขายและกำไรรายเดือนเป็นอย่างไร และปี 2025 โตจาก 2024 กี่เปอร์เซ็นต์"),"net_amount, profit_amount","Date"),
 ("Q2",T("Which store has the highest and lowest sales and profit?","สาขาไหนทำยอดขายและกำไรสูงสุดหรือต่ำสุด"),"net_amount, profit_amount","Store"),
 ("Q3",T("What are the top 10 best-selling products (units and value)?","สินค้า Top 10 ที่ขายดีที่สุดมีอะไรบ้าง (จำนวนแก้วและยอดเงิน)"),"quantity, net_amount","Product"),
 ("Q4",T("Which product category has the highest profit margin?","หมวดสินค้าใดมี profit margin สูงสุด"),"profit_amount / net_amount","Product category"),
 ("Q5",T("Which hours and weekdays sell best (for staff scheduling)?","ช่วงเวลาและวันใดขายดีที่สุดเพื่อจัดกะพนักงาน"),"order count, net_amount","Date, order_hour"),
 ("Q6",T("How does spend per bill differ between member tiers and non-members?","สมาชิกแต่ละระดับใช้จ่ายต่อบิลต่างจากลูกค้าทั่วไปเท่าไร"),"average ticket","Customer tier"),
 ("Q7",T("Which payment method has the most sales, and how does the mix change over time?","ช่องทางชำระเงินใดมียอดสูงสุดและเปลี่ยนไปตามเวลาอย่างไร"),"net_amount, order count","Payment, Date"),
 ("Q8",T("Which employee sells the most in each store?","พนักงานคนใดขายได้มากที่สุดในแต่ละสาขา"),"net_amount","Employee, Store"),
 ("Q9",T("How do weekday and weekend sales differ by store?","วันธรรมดากับสุดสัปดาห์ต่างกันอย่างไรในแต่ละสาขา"),"net_amount","Store, Date"),
 ("Q10",T("How do hot and iced drink sales differ by month or season?","เครื่องดื่มร้อนกับเย็นต่างกันตามเดือนหรือฤดูอย่างไร"),"quantity","Product, Date"),
 ("Q11",T("Which product category does each member age/gender group prefer?","กลุ่มอายุและเพศของสมาชิกชอบหมวดใด"),"quantity, net_amount","Customer, Product"),
 ("Q12",T("How do delivery and walk-in sales compare in each store?","ยอดขาย Delivery เทียบ Walk-in ในแต่ละสาขาเป็นอย่างไร"),"net_amount","Store, channel")]
table([T("No.","ข้อ"),T("Question","คำถาม"),"Measure","Dimension"],questions,[.45,3.2,1.2,1.2])

# ---------------------------------------------------------------- 3 ER
h(1,"3 ER Diagram of the Source System","ER Diagram ระบบต้นทาง")
bi("The coffee_src database has 8 main tables. Foreign keys link stores, employees, customers, products, payment methods, bill headers and bill lines.",
   "ฐานข้อมูล coffee_src มี 8 ตารางหลักและใช้ foreign key เชื่อมโยงข้อมูลสาขา พนักงาน ลูกค้า สินค้า การชำระเงิน หัวบิล และรายการสินค้า")
add_img(assets["er"])
table([T("Table","ตาราง"),"Primary key","Foreign keys",T("Role","บทบาท")],[
 ("stores","store_id","-",T("Branch","สาขา")),("employees","employee_id","store_id",T("Employee","พนักงาน")),
 ("customers","customer_id","-",T("Member","สมาชิก")),("product_categories","category_id","-",T("Product category","หมวดสินค้า")),
 ("products","product_id","category_id",T("Product, price, cost","สินค้า ราคา ต้นทุน")),("payment_methods","payment_method_id","-",T("Payment method","วิธีชำระเงิน")),
 ("orders","order_id","store_id, employee_id, customer_id, payment_method_id",T("Bill header","หัวบิล")),("order_items","order_item_id","order_id, product_id",T("Bill line","รายการสินค้า"))],[1.6,1.3,2.1,1.6])

# ---------------------------------------------------------------- 4 star + ETL
h(1,"4 Star Schema and ETL","Star Schema และ ETL")
bi("The coffee_dw warehouse uses fact_sales as the fact table with 6 dimensions: dim_date, dim_store, dim_product, dim_customer, dim_employee and dim_payment. Every dimension has a surrogate key and uses SCD Type 1.",
   "คลังข้อมูล coffee_dw ใช้ fact_sales เป็น fact table และมี 6 dimensions ได้แก่ dim_date, dim_store, dim_product, dim_customer, dim_employee และ dim_payment ทุก dimension ใช้ surrogate key และ SCD Type 1")
add_img(assets["star"])
bi("The workflow runs dim_date -> dim_store -> dim_product -> dim_customer -> dim_employee -> dim_payment -> fact_sales. The fact pipeline looks up the surrogate keys and calculates gross_amount, net_amount, cost_amount and profit_amount.",
   "ลำดับ workflow คือ dim_date -> dim_store -> dim_product -> dim_customer -> dim_employee -> dim_payment -> fact_sales โดย fact pipeline ทำ lookup surrogate keys และคำนวณ gross_amount, net_amount, cost_amount และ profit_amount")
bi("Every pipeline ends with a Table output step that writes into the coffee_dw schema. Before it, a cached Database lookup checks whether the business key is already in the table, and Filter rows passes on only new rows. So the workflow or any single pipeline can be re-run without duplicate rows (first run about 16 seconds; a second run adds no rows).",
   "ทุก pipeline จบด้วย Table output ที่เขียนลงตารางใน schema coffee_dw โดยตรง ก่อนเขียนจะมีขั้น Database lookup (cache) ตรวจ business key ว่ามีในตารางแล้วหรือยัง และ Filter rows ส่งต่อเฉพาะแถวใหม่ ทำให้รัน workflow หรือ pipeline ซ้ำได้โดยไม่เกิดข้อมูลซ้ำ (รันครั้งแรกใช้เวลาราว 16 วินาที ครั้งที่สองไม่มีแถวใหม่)")
table(["Component","Grain / key",T("Purpose","หน้าที่")],[
 ("fact_sales","1 row per order line; sales_key",T("Measures and foreign keys","เก็บ measures และ foreign keys")),
 ("dim_date","1 row per date; date_key yyyymmdd",T("Date, day, week, month, quarter, season","เวลา วัน สัปดาห์ เดือน ไตรมาส ฤดู")),
 ("dim_store","1 row per store; store_key",T("Branch, district, province, open date","สาขา เขต จังหวัด วันเปิด")),
 ("dim_product","1 row per product; product_key",T("Product, category, temperature, price, cost","สินค้า หมวด อุณหภูมิ ราคา ต้นทุน")),
 ("dim_customer","1 row per customer; customer_key",T("Member, age, gender, tier; key 1 = Walk-in","สมาชิก อายุ เพศ tier; key 1 = Walk-in")),
 ("dim_employee","1 row per employee; employee_key",T("Employee, position, branch","พนักงาน ตำแหน่ง สาขา")),
 ("dim_payment","1 row per payment method; payment_key",T("Payment method and type","วิธีชำระและประเภท"))],[1.4,2.1,3.1])

h(2,"4.1 Data Dictionary","คำอธิบายข้อมูล")
dict_rows=[
 ("fact_sales","sales_key, date_key, store_key, product_key, customer_key, employee_key, payment_key",T("Fact and dimension keys","keys ของ fact และ dimension")),
 ("fact_sales","order_id, order_item_id, order_hour, channel",T("Degenerate dimensions and bill grain","degenerate dimensions และ grain ของบิล")),
 ("fact_sales","quantity, unit_price, gross_amount, discount_amount, net_amount, cost_amount, profit_amount",T("Measures for sales and profit","measures สำหรับวิเคราะห์ยอดขายและกำไร")),
 ("dim_date","date_key, full_date, day_name, day_of_week, is_weekend, month_no, quarter_no, year_no, season",T("Calendar dimension","มิติวันและปฏิทิน")),
 ("dim_store","store_key, store_id, store_name, district, province, open_date",T("Store dimension","มิติสาขา")),
 ("dim_product","product_key, product_id, product_name, temperature, category_name, unit_price, unit_cost",T("Product dimension","มิติสินค้า")),
 ("dim_customer","customer_key, customer_id, full_name, gender, birth_date, age_group, member_tier, join_date",T("Customer and member dimension","มิติลูกค้าและสมาชิก")),
 ("dim_employee","employee_key, employee_id, full_name, position, store_name, hire_date",T("Employee dimension","มิติพนักงาน")),
 ("dim_payment","payment_key, payment_method_id, method_name, method_type",T("Payment dimension","มิติการชำระเงิน"))]
table(["Table","Columns",T("Meaning","ความหมาย")],dict_rows,[1.2,3.0,2.3])

# ---------------------------------------------------------------- 5 SQL
h(1,"5 SQL Statements and Results","SQL Statements และผลลัพธ์")
bi("The file sql/04_analytics_queries.sql has one query for each question Q1-Q12. This section adds the result summary so readers can check each conclusion directly.",
   "ไฟล์ sql/04_analytics_queries.sql มี query Q1-Q12 ครบตามคำถาม ในรายงานฉบับนี้เพิ่มผลลัพธ์สรุปเพื่อให้ผู้อ่านตรวจสอบข้อสรุปได้ทันที")
table(["Check","Result"],[("Source orders",f"{len(orders):,} bills"),("Source order lines",f"{len(items):,} rows"),("Customers",f"{len(customers):,} members"),("Date dimension","731 dates from 2024-01-01 to 2025-12-31"),("Annual sales 2024",money(annual[2024]["net"])),("Annual sales 2025",money(annual[2025]["net"])),("Annual sales growth","16.69%"),("Annual profit growth","15.95%")],[2.2,4.3])
h(2,"5.1 Results from the Real Run on coffee_dw","ผลลัพธ์จากการรันจริงบน coffee_dw")
bi("The results below come from running the Apache Hop workflow load_coffee_dw (all 7 pipelines succeeded) and then sql/04_analytics_queries.sql on coffee_dw. Loaded rows: dim_date 731, dim_store 5, dim_product 20, dim_customer 1,501, dim_employee 25, dim_payment 5, fact_sales 188,921 (same as the source order_items). A second workflow run left the row counts unchanged.",
   "ผลลัพธ์ด้านล่างได้จากการรัน Apache Hop workflow load_coffee_dw (7 pipelines สำเร็จทั้งหมด) แล้วรัน sql/04_analytics_queries.sql บนฐานข้อมูล coffee_dw โดยตรง ผลโหลด: dim_date 731, dim_store 5, dim_product 20, dim_customer 1,501, dim_employee 25, dim_payment 5, fact_sales 188,921 แถว (ตรงกับ order_items ต้นทาง) และรัน workflow ซ้ำแล้วจำนวนแถวเท่าเดิม")
table(["Q",T("SQL result","ผลลัพธ์จาก SQL")],[
 ("Q1",T("Net sales 2024 = 7,092,987.55 and 2025 = 8,276,479.10 (+16.69%); profit 4,776,558.55 -> 5,538,309.10 (+15.95%); monthly growth about 27% in Jan-May 2025, slowing to about 10% in Dec.",
         "ยอดขายสุทธิ 2024 = 7,092,987.55 และ 2025 = 8,276,479.10 (+16.69%); กำไร 4,776,558.55 -> 5,538,309.10 (+15.95%); การเติบโตรายเดือนราว 27% ช่วง ม.ค.-พ.ค. 2025 และชะลอเหลือราว 10% ในเดือน ธ.ค.")),
 ("Q2",T("Siam highest 4,429,463.60 (profit 2,972,983.60); Bang Na lowest 1,547,863.35; margin about 67% at every store.",
         "Siam สูงสุด 4,429,463.60 (กำไร 2,972,983.60); Bang Na ต่ำสุด 1,547,863.35; margin ราว 67% ทุกสาขา")),
 ("Q3",T("Latte (Iced) 29,992 cups / 2,181,255.00; Americano (Iced) 25,553; Thai Tea (Iced) 20,793; Caramel Macchiato (Iced) 15,027; Matcha Latte (Iced) 13,834.",
         "Latte (Iced) 29,992 แก้ว / 2,181,255.00; Americano (Iced) 25,553; Thai Tea (Iced) 20,793; Caramel Macchiato (Iced) 15,027; Matcha Latte (Iced) 13,834")),
 ("Q4",T("Highest margin Tea 69.47% and Non-Coffee 69.31%; lowest Snack 54.43%; Coffee has the most sales 8,501,928.75 (margin 68.54%).",
         "margin สูงสุด Tea 69.47% และ Non-Coffee 69.31%; ต่ำสุด Snack 54.43%; Coffee ทำยอดสูงสุด 8,501,928.75 (margin 68.54%)")),
 ("Q5",T("08:00 is the busiest hour every day (Monday highest, 300,474.15), with a second peak at 12:00-13:00; sales drop clearly after 18:00.",
         "08:00 เป็นช่วงขายดีสุดทุกวัน (จันทร์สูงสุด 300,474.15) และมี peak รองช่วง 12:00-13:00; หลัง 18:00 ยอดลดลงชัดเจน")),
 ("Q6",T("Average ticket: Platinum 187.00, Non-member 138.47, Silver 131.85, Gold 124.17.",
         "average ticket: Platinum 187.00, Non-member 138.47, Silver 131.85, Gold 124.17")),
 ("Q7",T("PromptPay QR has the most sales, 5,007,481.25; its share grew from 26.02% (Q1 2024) to 40.14% (Q4 2025) while Cash fell from 27.24% to 12.98%.",
         "PromptPay QR ยอดรวมสูงสุด 5,007,481.25; ส่วนแบ่งเพิ่มจาก 26.02% (Q1 2024) เป็น 40.14% (Q4 2025) ขณะที่ Cash ลดจาก 27.24% เป็น 12.98%")),
 ("Q8",T("Top seller per store: Siam - Pim Chaiyo 1,477,879.60; Silom - Tanawat Saelim 1,226,224.25; Ladprao - Nattapong Kaewmanee 885,466.90; Ari - Anan Suksawat 860,218.80; Bang Na - Boon Boonma 522,573.90.",
         "ผู้ขายสูงสุดต่อสาขา: Siam-Pim Chaiyo 1,477,879.60; Silom-Tanawat Saelim 1,226,224.25; Ladprao-Nattapong Kaewmanee 885,466.90; Ari-Anan Suksawat 860,218.80; Bang Na-Boon Boonma 522,573.90")),
 ("Q9",T("Average daily sales weekday -> weekend: Ari 3,538.76 -> 5,748.57; Siam 5,823.40 -> 6,653.01; Silom 5,968.77 -> 2,750.21; Ladprao 3,603.25 -> 3,689.68; Bang Na 2,755.80 -> 2,468.17 (Bang Na opened 2024-06-01, so it has fewer trading days).",
         "ยอดเฉลี่ยต่อวัน weekday -> weekend: Ari 3,538.76 -> 5,748.57; Siam 5,823.40 -> 6,653.01; Silom 5,968.77 -> 2,750.21; Ladprao 3,603.25 -> 3,689.68; Bang Na 2,755.80 -> 2,468.17 (Bang Na เปิด 2024-06-01 จึงมีวันขายน้อยกว่า)")),
 ("Q10",T("Iced outsells hot every month; hot is highest in winter (Dec 2025: hot 3,456 / iced 6,616 cups) and iced is highest in summer (Apr 2025: 8,551 cups).",
          "Iced ขายได้มากกว่า Hot ทุกเดือน; Hot สูงสุดในฤดูหนาว (ธ.ค. 2025: Hot 3,456 / Iced 6,616 แก้ว) และ Iced สูงสุดในฤดูร้อน (เม.ย. 2025: 8,551 แก้ว)")),
 ("Q11",T("Every age and gender group (8 groups) ranks Coffee 1st and Tea 2nd.",
          "ทุกกลุ่มอายุและเพศ (8 กลุ่ม) ชอบ Coffee เป็นอันดับ 1 และ Tea เป็นอันดับ 2")),
 ("Q12",T("Delivery share: Bang Na 35.06%, Ladprao 29.74%, Ari 20.28%, Siam 15.11%, Silom 10.36% (Walk-in 65-90%).",
          "สัดส่วน Delivery: Bang Na 35.06%, Ladprao 29.74%, Ari 20.28%, Siam 15.11%, Silom 10.36% (Walk-in 65-90%)")),
],[0.6,5.9])

# ---------------------------------------------------------------- 6 Power BI
h(1,"6 Power BI and Analysis","Power BI และบทวิเคราะห์")

def shot(name, max_w=1800):
    """Return a Power BI screenshot shrunk for the docx, or None if the user has not added it."""
    for ext in (".png", ".jpg", ".jpeg"):
        src = SHOTS / f"{name}{ext}"
        if src.is_file():
            with Image.open(src) as im:
                im = im.convert("RGB")
                if im.width > max_w:
                    im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
                out = TMP / f"pbi_{name}.png"
                im.save(out, optimize=True)
            return out
    return None

def caption(en, th):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(f"{en} | {th}"); r.italic = True; r.font.size = Pt(9); r.font.color.rgb = RGBColor(0x59, 0x59, 0x59)

overview_shot = shot("overview")
q_shots = [shot(f"q{i:02d}") for i in range(1, 13)]
if any(q_shots) or overview_shot:
    bi("The Power BI project has an Overview page and one analysis page for each question Q1-Q12, on a semantic model that imports the coffee_dw tables from MySQL. The figures below are screenshots of the Power BI pages, each followed by a business conclusion.",
       "Power BI project มีหน้า Overview และหน้า analysis สำหรับ Q1-Q12 บน semantic model ที่ดึงตาราง coffee_dw จาก MySQL รูปด้านล่างเป็น screenshot จากหน้า Power BI แต่ละหน้า พร้อมสรุปเชิงธุรกิจ")
else:
    bi("The Power BI project has an Overview page and one analysis page for each question Q1-Q12, on a semantic model that imports the coffee_dw tables from MySQL. The charts below are built from the same data, with a business conclusion for each question.",
       "Power BI project มีหน้า Overview และหน้า analysis สำหรับ Q1-Q12 บน semantic model ที่ดึงตาราง coffee_dw จาก MySQL กราฟด้านล่างสร้างจากข้อมูลชุดเดียวกัน พร้อมสรุปเชิงธุรกิจของแต่ละคำถาม")
if overview_shot:
    h(2,"Overview Dashboard","แดชบอร์ดภาพรวม"); add_img(overview_shot,6.3)
    caption("Power BI page: Overview","หน้า Power BI: Overview")
analysis=[
 ("Q1","Net sales were 8.28 million baht in 2025 against 7.09 million in 2024, up 16.69%, and profit grew 15.95%. Growth should keep the margin while sales expand.",
       "ปี 2025 มียอดขายสุทธิ 8.28 ล้านบาท เทียบกับ 7.09 ล้านบาทในปี 2024 เพิ่ม 16.69% และกำไรเพิ่ม 15.95% ควรใช้แผนเติบโตแบบรักษา margin ควบคู่กับการขยายยอดขาย"),
 ("Q2",f"Siam has the highest sales, {money(store[1]['net'])} baht. Bang Na is lowest because it opened later; compare stores on sales per trading day.",
       f"Siam มียอดขายสูงสุด {money(store[1]['net'])} บาท ขณะที่ Bang Na ต่ำสุดตามช่วงเวลาที่เปิดสาขา ควรประเมินยอดขายต่อวันหลังปรับจำนวนวันที่เปิดให้บริการ"),
 ("Q3","Latte (Iced) sells the most units, followed by Americano (Iced) and Thai Tea (Iced). Stock and promotions should focus on these products.",
       "Latte Iced เป็นสินค้าที่ขายเป็นจำนวนหน่วยสูงสุดในชุดข้อมูล ตามด้วย Americano Iced และ Thai Tea ควรจัด stock และโปรโมชันให้สอดคล้องกับสินค้ากลุ่มนี้"),
 ("Q4","Tea has the highest margin, 69.47%, close to Non-Coffee at 69.31%, so they suit bundles that raise spend per bill. Watch the effect of discounts.",
       "Tea มี margin สูงสุด 69.47% ใกล้เคียง Non-Coffee 69.31% จึงเหมาะกับการทำ bundle เพื่อเพิ่มยอดต่อบิล โดยต้องติดตามผลกระทบจากส่วนลด"),
 ("Q5","08:00 is the peak hour on most days, especially Monday and Saturday. Schedule staff and prepare ingredients before the breakfast peak.",
       "ช่วง 08:00 เป็นช่วงยอดขายเด่นในหลายวัน โดยเฉพาะวันจันทร์และเสาร์ ควรจัดพนักงานและเตรียมวัตถุดิบก่อนช่วง breakfast peak"),
 ("Q6",f"Platinum has the highest average ticket, {money(tier['Platinum']['net']/len(tier['Platinum']['orders']))} baht, while Silver and Gold are lower. Design benefits that move members up a tier.",
       f"Platinum มี average ticket สูงสุด {money(tier['Platinum']['net']/len(tier['Platinum']['orders']))} บาท ขณะที่ Silver และ Gold ต่ำกว่า ควรออกแบบสิทธิประโยชน์เพื่อเลื่อนระดับสมาชิก"),
 ("Q7","PromptPay QR has the most sales, 5.01 million baht. There is room to push digital payment with channel campaigns, without raising payment costs too much.",
       "PromptPay QR มียอดขายสูงสุด 5.01 ล้านบาท แสดงโอกาสในการผลักดัน digital payment และทำแคมเปญเฉพาะช่องทางโดยไม่เพิ่มต้นทุนการรับเงินมากเกินไป"),
 ("Q8","The top seller in each store is a benchmark for shift planning and coaching. Sales alone should not judge performance without taking working hours into account.",
       "ยอดขายของผู้ชนะในแต่ละสาขาใช้เป็น benchmark สำหรับการจัดกะและ coaching ได้ แต่ไม่ควรใช้ยอดขายเดี่ยว ๆ ตัดสินผลงานโดยไม่ควบคุมจำนวนชั่วโมงทำงาน"),
 ("Q9","Ari sells more at weekends, while Silom sells more on weekdays. This reflects an office area versus a café area.",
       "สาขา Ari มีลักษณะ weekend สูงกว่า weekday ขณะที่ Silom มีลักษณะ weekday เด่นกว่า สะท้อนความต่างระหว่างทำเลสำนักงานกับทำเลคาเฟ่"),
 ("Q10","Iced drinks peak in the hot months, and hot drinks rise in winter. Use the season to plan ingredients and the menu.",
        "Iced drinks เด่นขึ้นในเดือนร้อน ขณะที่ Hot drinks เพิ่มขึ้นในฤดูหนาว ควรใช้ฤดูกาลเป็นตัวช่วยวางแผนวัตถุดิบและเมนู"),
 ("Q11","In the SQL results every age and gender group ranks Coffee first and Tea second, so Coffee should lead member campaigns, with Tea as the cross-sell for every group.",
        "จากผล SQL ทุกกลุ่มอายุและเพศเลือก Coffee เป็นอันดับ 1 และ Tea เป็นอันดับ 2 ดังนั้นควรใช้ Coffee เป็นสินค้าหลักของแคมเปญสมาชิก และใช้ Tea เป็นตัวเสริม (cross-sell) กับทุกกลุ่ม"),
 ("Q12","Bang Na and Ladprao have a higher delivery share than the other stores. Plan packaging and order-taking time per store.",
        "Bang Na และ Ladprao มีสัดส่วน Delivery สูงกว่าสาขาอื่น ควรวางแผน packaging และเวลารับออเดอร์แยกตามสาขา")]
imgs=[assets["q1"],assets["q2"],assets["q3"],assets["q4"],assets["q5"],assets["q6"],assets["q7"],assets["q8"],assets["q9"],assets["q10"],assets["q11"],assets["q12"]]
for (q,en,th),img,pbi in zip(analysis,imgs,q_shots):
    h(2,f"{q} Analysis",f"ผลวิเคราะห์ {q}")
    if pbi:
        add_img(pbi,6.3); caption(f"Power BI page: {q}",f"หน้า Power BI: {q}")
    else:
        add_img(img,6.1)
    bi(en,th)

# ---------------------------------------------------------------- 7 checklist
h(1,"7 Pre-submission Checklist","ตรวจความพร้อมก่อนส่ง")
table([T("Item","รายการ"),T("Status","สถานะล่าสุด"),T("To do before submission","สิ่งที่ต้องทำก่อนส่งจริง")],[
 ("Word report",T("Updated (English + Thai)","ปรับปรุงแล้ว (อังกฤษ + ไทย)"),T("Fill in name and student ID; check team member names","กรอกชื่อและรหัสนักศึกษา; ตรวจชื่อสมาชิกทีม")),
 ("SQL scripts",T("Complete","มีครบ"),T("All run; Q1-Q12 results checked (see 5.1)","ได้รันครบและตรวจผลลัพธ์ Q1-Q12 แล้ว (ดู 5.1)")),
 ("Apache Hop",T("All 7 pipelines run (Table output into coffee_dw, safe to re-run)","รันผ่านครบ 7 pipelines (Table output ลง coffee_dw, รันซ้ำได้)"),T("Keep a screenshot / log of row counts from your own machine","เก็บ screenshot/log row counts จากเครื่องของผู้ส่ง")),
 ("Power BI",T("PBIP project: Overview + Q1-Q12 pages connected to MySQL coffee_dw","PBIP project: หน้า Overview + Q1-Q12 เชื่อม MySQL coffee_dw"),T("Refresh, save as .pbix, and export page screenshots if the lecturer wants them","Refresh แล้ว save เป็น .pbix และ export screenshot ของแต่ละหน้าหากอาจารย์ต้องการ")),
 ("Submission package",T("Files are in the submission folder","ไฟล์อยู่ในโฟลเดอร์ submission"),T("Zip the report, SQL, Hop project and Power BI as the lecturer asks","zip รายงาน, SQL, Hop project และ Power BI ตามรูปแบบที่อาจารย์กำหนด"))],[1.5,1.8,3.2])
bi("Note: the numbers in section 5.1 come from the real ETL and SQL run on coffee_dw. The charts are calculated from the same synthetic data (seed 42). If the seed or the data changes, the results and analysis must be updated.",
   "หมายเหตุ: ตัวเลขในหัวข้อ 5.1 มาจากการรัน ETL และ SQL จริงบน coffee_dw ส่วนกราฟคำนวณจากข้อมูล synthetic seed 42 ชุดเดียวกัน หากมีการเปลี่ยน seed หรือแก้ข้อมูล ตัวเลขผลลัพธ์และบทวิเคราะห์ต้องอัปเดตตาม")

doc.save(OUT)
print(OUT)
