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
    candidates = [
        r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ]
    if bold:
        candidates.insert(0, r"C:\Windows\Fonts\segoeuib.ttf")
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

# Cover
p=doc.add_paragraph(style="Title"); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("Bean Box Coffee Data Warehouse")
p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run("รายงานการออกแบบคลังข้อมูลและการวิเคราะห์ OLAP").bold=True
para("INT294 Data Warehouse and OLAP (1/2026)",align=WD_ALIGN_PARAGRAPH.CENTER)
para("ฉบับตรวจสอบและปรับปรุงจากไฟล์โครงการที่มีอยู่",align=WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph("\n\n")
table(["รายการ","รายละเอียด"],[["ธุรกิจ","Bean Box Coffee ร้านกาแฟเชน 5 สาขาในกรุงเทพมหานคร"],["ระบบต้นทาง","coffee_src บน MySQL 8+"],["คลังข้อมูล","coffee_dw แบบ Star Schema: 1 Fact + 6 Dimensions"],["ETL","Apache Hop: 6 dimension pipelines + 1 fact pipeline + master workflow"],["BI","Power BI project มี 12 หน้าวิเคราะห์ตาม Q1-Q12"],["ข้อมูล","112,398 บิล และ 188,921 รายการสินค้า ระหว่างปี 2024-2025"],["ผู้จัดทำ","กรอกชื่อ-นามสกุลและรหัสนักศึกษาก่อนส่ง"]],[1.6,4.6])
page()

doc.add_heading("บทสรุปผู้บริหาร",1)
para("รายงานฉบับนี้ออกแบบคลังข้อมูลสำหรับ Bean Box Coffee เพื่อให้ผู้บริหารวิเคราะห์ยอดขาย กำไร สินค้า ลูกค้า สาขา พนักงาน และการชำระเงินได้จากโครงสร้างข้อมูลเดียวกัน โดยใช้ grain ของ fact_sales เป็น 1 แถวต่อ 1 รายการสินค้าในบิล")
para(f"จากข้อมูลตัวอย่างที่สร้างด้วย seed 42 พบยอดขายสุทธิปี 2025 เท่ากับ {money(annual[2025]['net'])} บาท เพิ่มขึ้น {((annual[2025]['net']/annual[2024]['net'])-1)*100:.2f}% จากปี 2024 ขณะที่กำไรเพิ่มขึ้น {((annual[2025]['profit']/annual[2024]['profit'])-1)*100:.2f}%. สาขาสยามมียอดขายสูงสุด และ PromptPay QR เป็นช่องทางชำระเงินที่มียอดขายสูงสุด")
table(["Requirement จากโจทย์","สถานะในโครงการ","หลักฐานที่ตรวจพบ"],[["เลือกหนึ่งธุรกิจ","ครบ","Bean Box Coffee และขอบเขตข้อมูล 2024-2025"],["คำถามอย่างน้อย 10 ข้อ","ครบ","Q1-Q12 พร้อม measure และ dimension"],["ER Diagram + Star Schema + data dictionary","ครบในฉบับนี้","ภาพ ER/Star และตารางคำอธิบายข้อมูล"],["ETL ด้วย Hop","ครบระดับไฟล์","7 pipelines และ 1 workflow"],["SQL statements และผลลัพธ์","ปรับปรุงแล้ว","Q1-Q12 พร้อมตารางผลลัพธ์สรุป"],["Power BI และบทวิเคราะห์","มีโครงสร้างและกราฟตรวจสอบแทนภาพ PBIX","Power BI project 12 หน้า และกราฟ Q1-Q12 ในรายงาน"],["ไฟล์ส่ง 4 ประเภท","ครบ","Word, SQL, Hop project, PBIX อยู่ในโฟลเดอร์"]],[2.0,1.8,2.4])

doc.add_heading("1 คำอธิบายธุรกิจ",1)
para("Bean Box Coffee เป็นร้านกาแฟเชนสมมติ 5 สาขา ได้แก่ Siam, Silom, Ari, Ladprao และ Bang Na จำหน่าย Coffee, Tea, Non-Coffee, Bakery และ Snack ผ่านช่องทาง Walk-in และ Delivery รองรับ Cash, Credit Card, PromptPay QR, TrueMoney Wallet และ LINE MAN")
para("ข้อมูล POS ครอบคลุมวันที่ 1 มกราคม 2024 ถึง 31 ธันวาคม 2025 โดย Bang Na เปิดวันที่ 1 มิถุนายน 2024 มีลูกค้าสมาชิก Silver, Gold และ Platinum และใช้ลูกค้า Walk-in เป็นแถวพิเศษใน dim_customer เพื่อป้องกัน foreign key เป็นค่าว่าง")

doc.add_heading("2 คำถามทางธุรกิจ",1)
questions=[("Q1","ยอดขายและกำไรรายเดือนเป็นอย่างไร และปี 2025 โตจาก 2024 กี่เปอร์เซ็นต์","net_amount, profit_amount","Date"),("Q2","สาขาไหนทำยอดขายและกำไรสูงสุดหรือต่ำสุด","net_amount, profit_amount","Store"),("Q3","สินค้า Top 10 ที่ขายดีที่สุดมีอะไรบ้าง","quantity, net_amount","Product"),("Q4","หมวดสินค้าใดมี profit margin สูงสุด","profit_amount / net_amount","Product category"),("Q5","ช่วงเวลาและวันใดขายดีที่สุดเพื่อจัดกะพนักงาน","order count, net_amount","Date, order_hour"),("Q6","สมาชิกแต่ละระดับใช้จ่ายต่อบิลต่างจากลูกค้าทั่วไปเท่าไร","average ticket","Customer tier"),("Q7","ช่องทางชำระเงินใดมียอดสูงสุดและเปลี่ยนไปตามเวลาอย่างไร","net_amount, order count","Payment, Date"),("Q8","พนักงานคนใดขายได้มากที่สุดในแต่ละสาขา","net_amount","Employee, Store"),("Q9","วันธรรมดากับสุดสัปดาห์ต่างกันอย่างไรในแต่ละสาขา","net_amount","Store, Date"),("Q10","เครื่องดื่มร้อนกับเย็นต่างกันตามเดือนหรือฤดูอย่างไร","quantity","Product, Date"),("Q11","กลุ่มอายุและเพศของสมาชิกชอบหมวดใด","quantity, net_amount","Customer, Product"),("Q12","ยอดขาย Delivery เทียบ Walk-in ในแต่ละสาขาเป็นอย่างไร","net_amount","Store, channel")]
table(["ข้อ","คำถาม","Measure","Dimension"],questions,[.45,3.2,1.2,1.2])

doc.add_heading("3 ER Diagram ระบบต้นทาง",1)
para("ฐานข้อมูล coffee_src มี 8 ตารางหลักและใช้ foreign key เชื่อมโยงข้อมูลสาขา พนักงาน ลูกค้า สินค้า การชำระเงิน หัวบิล และรายการสินค้า")
add_img(assets["er"])
table(["ตาราง","Primary key","Foreign keys","บทบาท"],[("stores","store_id","-","สาขา"),("employees","employee_id","store_id","พนักงาน"),("customers","customer_id","-","สมาชิก"),("product_categories","category_id","-","หมวดสินค้า"),("products","product_id","category_id","สินค้า ราคา ต้นทุน"),("payment_methods","payment_method_id","-","วิธีชำระเงิน"),("orders","order_id","store_id, employee_id, customer_id, payment_method_id","หัวบิล"),("order_items","order_item_id","order_id, product_id","รายการสินค้า")],[1.6,1.3,2.1,1.6])

doc.add_heading("4 Star Schema และ ETL",1)
para("คลังข้อมูล coffee_dw ใช้ fact_sales เป็น fact table และมี 6 dimensions ได้แก่ dim_date, dim_store, dim_product, dim_customer, dim_employee และ dim_payment ทุก dimension ใช้ surrogate key และ SCD Type 1")
add_img(assets["star"])
para("ลำดับ workflow คือ dim_date -> dim_store -> dim_product -> dim_customer -> dim_employee -> dim_payment -> fact_sales โดย fact pipeline ทำ lookup surrogate keys และคำนวณ gross_amount, net_amount, cost_amount และ profit_amount")
para("ทุก pipeline จบด้วย Table output ที่เขียนลงตารางใน schema coffee_dw โดยตรง ก่อนเขียนจะมีขั้น Database lookup (cache) ตรวจ business key ว่ามีในตารางแล้วหรือยัง และ Filter rows ส่งต่อเฉพาะแถวใหม่ ทำให้รัน workflow หรือ pipeline ซ้ำได้โดยไม่เกิดข้อมูลซ้ำ (รันครั้งแรกใช้เวลาราว 16 วินาที ครั้งที่สองไม่มีแถวใหม่)")
table(["Component","Grain / key","หน้าที่"],[("fact_sales","1 row per order line; sales_key","เก็บ measures และ foreign keys"),("dim_date","1 row per date; date_key yyyymmdd","เวลา วัน สัปดาห์ เดือน ไตรมาส ฤดู"),("dim_store","1 row per store; store_key","สาขา เขต จังหวัด วันเปิด"),("dim_product","1 row per product; product_key","สินค้า หมวด อุณหภูมิ ราคา ต้นทุน"),("dim_customer","1 row per customer; customer_key","สมาชิก อายุ เพศ tier; key 1 = Walk-in"),("dim_employee","1 row per employee; employee_key","พนักงาน ตำแหน่ง สาขา"),("dim_payment","1 row per payment method; payment_key","วิธีชำระและประเภท")],[1.4,2.1,3.1])

doc.add_heading("4.1 Data Dictionary",2)
dict_rows=[("fact_sales","sales_key, date_key, store_key, product_key, customer_key, employee_key, payment_key","keys ของ fact และ dimension"),("fact_sales","order_id, order_item_id, order_hour, channel","degenerate dimensions และ grain ของบิล"),("fact_sales","quantity, unit_price, gross_amount, discount_amount, net_amount, cost_amount, profit_amount","measures สำหรับวิเคราะห์ยอดขายและกำไร"),("dim_date","date_key, full_date, day_name, day_of_week, is_weekend, month_no, quarter_no, year_no, season","มิติวันและปฏิทิน"),("dim_store","store_key, store_id, store_name, district, province, open_date","มิติสาขา"),("dim_product","product_key, product_id, product_name, temperature, category_name, unit_price, unit_cost","มิติสินค้า"),("dim_customer","customer_key, customer_id, full_name, gender, birth_date, age_group, member_tier, join_date","มิติลูกค้าและสมาชิก"),("dim_employee","employee_key, employee_id, full_name, position, store_name, hire_date","มิติพนักงาน"),("dim_payment","payment_key, payment_method_id, method_name, method_type","มิติการชำระเงิน")]
table(["Table","Columns","Meaning"],dict_rows,[1.2,3.0,2.3])

doc.add_heading("5 SQL Statements และผลลัพธ์",1)
para("ไฟล์ sql/04_analytics_queries.sql มี query Q1-Q12 ครบตามคำถาม ในรายงานฉบับนี้เพิ่มผลลัพธ์สรุปจากข้อมูล seed 42 เพื่อให้ผู้อ่านตรวจสอบข้อสรุปได้ทันที")
table(["Check","Result"],[("Source orders",f"{len(orders):,} bills"),("Source order lines",f"{len(items):,} rows"),("Customers",f"{len(customers):,} members"),("Date dimension","731 dates from 2024-01-01 to 2025-12-31"),("Annual sales 2024",money(annual[2024]["net"])),("Annual sales 2025",money(annual[2025]["net"])),("Annual sales growth","16.69%"),("Annual profit growth","15.95%")],[2.2,4.3])
doc.add_heading("5.1 ผลลัพธ์จากการรันจริงบน coffee_dw",2)
para("ผลลัพธ์ด้านล่างได้จากการรัน Apache Hop workflow load_coffee_dw (7 pipelines สำเร็จทั้งหมด) แล้วรัน sql/04_analytics_queries.sql บนฐานข้อมูล coffee_dw โดยตรง ผลโหลด: dim_date 731, dim_store 5, dim_product 20, dim_customer 1,501, dim_employee 25, dim_payment 5, fact_sales 188,921 แถว (ตรงกับ order_items ต้นทาง) และรัน workflow ซ้ำแล้วจำนวนแถวเท่าเดิม")
table(["Q","ผลลัพธ์จาก SQL"],[
 ("Q1","ยอดขายสุทธิ 2024 = 7,092,987.55 และ 2025 = 8,276,479.10 (+16.69%); กำไร 4,776,558.55 -> 5,538,309.10 (+15.95%); การเติบโตรายเดือนราว 27% ช่วง ม.ค.-พ.ค. 2025 และชะลอเหลือราว 10% ในเดือน ธ.ค."),
 ("Q2","Siam สูงสุด 4,429,463.60 (กำไร 2,972,983.60); Bang Na ต่ำสุด 1,547,863.35; margin ราว 67% ทุกสาขา"),
 ("Q3","Latte (Iced) 29,992 แก้ว / 2,181,255.00; Americano (Iced) 25,553; Thai Tea (Iced) 20,793; Caramel Macchiato (Iced) 15,027; Matcha Latte (Iced) 13,834"),
 ("Q4","margin สูงสุด Tea 69.47% และ Non-Coffee 69.31%; ต่ำสุด Snack 54.43%; Coffee ทำยอดสูงสุด 8,501,928.75 (margin 68.54%)"),
 ("Q5","08:00 เป็นช่วงขายดีสุดทุกวัน (จันทร์สูงสุด 300,474.15) และมี peak รองช่วง 12:00-13:00; หลัง 18:00 ยอดลดลงชัดเจน"),
 ("Q6","average ticket: Platinum 187.00, Non-member 138.47, Silver 131.85, Gold 124.17"),
 ("Q7","PromptPay QR ยอดรวมสูงสุด 5,007,481.25; ส่วนแบ่งเพิ่มจาก 26.02% (Q1 2024) เป็น 40.14% (Q4 2025) ขณะที่ Cash ลดจาก 27.24% เป็น 12.98%"),
 ("Q8","ผู้ขายสูงสุดต่อสาขา: Siam-Pim Chaiyo 1,477,879.60; Silom-Tanawat Saelim 1,226,224.25; Ladprao-Nattapong Kaewmanee 885,466.90; Ari-Anan Suksawat 860,218.80; Bang Na-Boon Boonma 522,573.90"),
 ("Q9","ยอดเฉลี่ยต่อวัน weekday -> weekend: Ari 3,538.76 -> 5,748.57; Siam 5,823.40 -> 6,653.01; Silom 5,968.77 -> 2,750.21; Ladprao 3,603.25 -> 3,689.68; Bang Na 2,755.80 -> 2,468.17 (Bang Na เปิด 2024-06-01 จึงมีวันขายน้อยกว่า)"),
 ("Q10","Iced ขายได้มากกว่า Hot ทุกเดือน; Hot สูงสุดในฤดูหนาว (ธ.ค. 2025: Hot 3,456 / Iced 6,616 แก้ว) และ Iced สูงสุดในฤดูร้อน (เม.ย. 2025: 8,551 แก้ว)"),
 ("Q11","ทุกกลุ่มอายุและเพศ (8 กลุ่ม) ชอบ Coffee เป็นอันดับ 1 และ Tea เป็นอันดับ 2"),
 ("Q12","สัดส่วน Delivery: Bang Na 35.06%, Ladprao 29.74%, Ari 20.28%, Siam 15.11%, Silom 10.36% (Walk-in 65-90%)"),
],[0.6,5.9])
doc.add_heading("6 Power BI และบทวิเคราะห์",1)
para("ไฟล์ Power BI project มีหน้า analysis สำหรับ Q1-Q12 และ semantic model ที่อ้างอิงตาราง coffee_dw สำหรับรายงานนี้ได้สร้างกราฟตรวจสอบจากข้อมูลชุดเดียวกัน พร้อมสรุปเชิงธุรกิจด้านล่าง")
analysis=[
 ("Q1","ปี 2025 มียอดขายสุทธิ 8.28 ล้านบาท เทียบกับ 7.09 ล้านบาทในปี 2024 เพิ่ม 16.69% และกำไรเพิ่ม 15.95% ควรใช้แผนเติบโตแบบรักษา margin ควบคู่กับการขยายยอดขาย"),
 ("Q2",f"Siam มียอดขายสูงสุด {money(store[1]['net'])} บาท ขณะที่ Bang Na ต่ำสุดตามช่วงเวลาที่เปิดสาขา ควรประเมินยอดขายต่อวันหลังปรับจำนวนวันที่เปิดให้บริการ"),
 ("Q3","Latte Iced เป็นสินค้าที่ขายเป็นจำนวนหน่วยสูงสุดในชุดข้อมูล ตามด้วย Americano Iced และ Thai Tea ควรจัด stock และโปรโมชันให้สอดคล้องกับสินค้ากลุ่มนี้"),
 ("Q4","Tea มี margin สูงสุด 69.47% ใกล้เคียง Non-Coffee 69.31% จึงเหมาะกับการทำ bundle เพื่อเพิ่มยอดต่อบิล โดยต้องติดตามผลกระทบจากส่วนลด"),
 ("Q5","ช่วง 08:00 เป็นช่วงยอดขายเด่นในหลายวัน โดยเฉพาะวันจันทร์และเสาร์ ควรจัดพนักงานและเตรียมวัตถุดิบก่อนช่วง breakfast peak"),
 ("Q6",f"Platinum มี average ticket สูงสุด {money(tier['Platinum']['net']/len(tier['Platinum']['orders']))} บาท ขณะที่ Silver และ Gold ต่ำกว่า ควรออกแบบสิทธิประโยชน์เพื่อเลื่อนระดับสมาชิก"),
 ("Q7","PromptPay QR มียอดขายสูงสุด 5.01 ล้านบาท แสดงโอกาสในการผลักดัน digital payment และทำแคมเปญเฉพาะช่องทางโดยไม่เพิ่มต้นทุนการรับเงินมากเกินไป"),
 ("Q8","ยอดขายของผู้ชนะในแต่ละสาขาใช้เป็น benchmark สำหรับการจัดกะและ coaching ได้ แต่ไม่ควรใช้ยอดขายเดี่ยว ๆ ตัดสินผลงานโดยไม่ควบคุมจำนวนชั่วโมงทำงาน"),
 ("Q9","สาขา Ari มีลักษณะ weekend สูงกว่า weekday ขณะที่ Silom มีลักษณะ weekday เด่นกว่า สะท้อนความต่างระหว่างทำเลสำนักงานกับทำเลคาเฟ่"),
 ("Q10","Iced drinks เด่นขึ้นในเดือนร้อน ขณะที่ Hot drinks มี demand สม่ำเสมอกว่า ควรใช้ฤดูกาลเป็นตัวช่วยวางแผนวัตถุดิบและเมนู"),
 ("Q11","จากผล SQL ทุกกลุ่มอายุและเพศเลือก Coffee เป็นอันดับ 1 และ Tea เป็นอันดับ 2 ดังนั้นควรใช้ Coffee เป็นสินค้าหลักของแคมเปญสมาชิก และใช้ Tea เป็นตัวเสริม (cross-sell) กับทุกกลุ่ม"),
 ("Q12","Bang Na และ Ladprao มีสัดส่วน Delivery สูงกว่าสาขาอื่น ควรวางแผน packaging และเวลารับออเดอร์แยกตามสาขา")]
imgs=[assets["q1"],assets["q2"],assets["q3"],assets["q4"],assets["q5"],assets["q6"],assets["q7"],assets["q8"],assets["q9"],assets["q10"],assets["q11"],assets["q12"]]
for i,((q,text),img) in enumerate(zip(analysis,imgs),1):
    doc.add_heading(f"{q} ผลวิเคราะห์",2); add_img(img,6.1); para(text)

doc.add_heading("7 ตรวจความพร้อมก่อนส่ง",1)
table(["รายการ","สถานะล่าสุด","สิ่งที่ต้องทำก่อนส่งจริง"],[("Word report","ปรับปรุงแล้ว","กรอกชื่อและรหัสนักศึกษา; ตรวจชื่อสมาชิกทีม"),("SQL scripts","มีครบ","ได้รันครบและตรวจผลลัพธ์ Q1-Q12 แล้ว (ดู 5.1)"),("Apache Hop","รันผ่านครบ 7 pipelines (Upsert ลง coffee_dw, รันซ้ำได้)","เก็บ screenshot/log row counts จากเครื่องของผู้ส่ง"),("Power BI","PBIP project: หน้า Overview + Q1-Q12 (หน้าละ 2 visual + คำตอบ) เชื่อม MySQL coffee_dw","เปิด refresh model และ export screenshot ของแต่ละหน้า หากอาจารย์ต้องการภาพจาก Power BI โดยตรง"),("Submission package","ไฟล์อยู่ในโฟลเดอร์โครงการ","zip รายงาน, SQL, Hop project และ Power BI ตามรูปแบบที่อาจารย์กำหนด")],[1.5,1.8,3.2])
para("หมายเหตุ: ตัวเลขในหัวข้อ 5.1 มาจากการรัน ETL และ SQL จริงบน coffee_dw ส่วนกราฟคำนวณจากข้อมูล synthetic seed 42 ชุดเดียวกัน หากมีการเปลี่ยน seed หรือแก้ข้อมูล ตัวเลขผลลัพธ์และบทวิเคราะห์ต้องอัปเดตตาม")

doc.save(OUT)
print(OUT)
