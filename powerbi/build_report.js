// Builds the Power BI project (PBIP) report pages and semantic-model measures for Q1-Q12.
// Run: node powerbi/build_report.js   (safe to re-run: it rewrites the generated pages)
// Then open powerbi/powerbiProj.pbip in Power BI Desktop, Refresh (MySQL localhost / coffee_dw),
// and File > Save As > Bean_Box_Coffee_Report.pbix.
const fs = require('fs');
const path = require('path');

const base = __dirname;
const pagesDir = path.join(base, 'powerbiProj.Report', 'definition', 'pages');
const tablesDir = path.join(base, 'powerbiProj.SemanticModel', 'definition', 'tables');

const FACT = 'coffee_dw fact_sales', DATE = 'coffee_dw dim_date', PRODUCT = 'coffee_dw dim_product',
  STORE = 'coffee_dw dim_store', CUSTOMER = 'coffee_dw dim_customer', EMPLOYEE = 'coffee_dw dim_employee',
  PAYMENT = 'coffee_dw dim_payment';

const VC_SCHEMA = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json';
const PAGE_SCHEMA = 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json';

// ---------------------------------------------------------------- semantic model
const MEASURES = [
  ['Net Sales', `SUM('${FACT}'[net_amount])`, '#,0.00'],
  ['Profit', `SUM('${FACT}'[profit_amount])`, '#,0.00'],
  ['Cost', `SUM('${FACT}'[cost_amount])`, '#,0.00'],
  ['Units Sold', `SUM('${FACT}'[quantity])`, '#,0'],
  ['Orders', `DISTINCTCOUNT('${FACT}'[order_id])`, '#,0'],
  ['Average Ticket', 'DIVIDE([Net Sales], [Orders])', '#,0.00'],
  ['Profit Margin', 'DIVIDE([Profit], [Net Sales])', '0.00%'],
  ['Sales per Active Day', `DIVIDE([Net Sales], CALCULATE(DISTINCTCOUNT('${FACT}'[date_key])))`, '#,0.00'],
  ['Net Sales LY', `VAR y = MAX('${DATE}'[year_no]) RETURN CALCULATE([Net Sales], '${DATE}'[year_no] = y - 1)`, '#,0.00'],
  ['Profit LY', `VAR y = MAX('${DATE}'[year_no]) RETURN CALCULATE([Profit], '${DATE}'[year_no] = y - 1)`, '#,0.00'],
  ['Sales YoY %', 'DIVIDE([Net Sales] - [Net Sales LY], [Net Sales LY])', '0.00%'],
  ['Profit YoY %', 'DIVIDE([Profit] - [Profit LY], [Profit LY])', '0.00%'],
  ['Payment Share %', `DIVIDE([Net Sales], CALCULATE([Net Sales], ALLSELECTED('${PAYMENT}')))`, '0.00%'],
  ['Channel Share %', `DIVIDE([Net Sales], CALCULATE([Net Sales], ALLSELECTED('${FACT}'[channel])))`, '0.00%'],
];

function updateModel() {
  // fact_sales: replace all measures with the list above
  const factFile = path.join(tablesDir, `${FACT}.tmdl`);
  let t = fs.readFileSync(factFile, 'utf8');
  t = t.replace(/\tmeasure [\s\S]*?(?=\n\tcolumn )/, '');
  const block = MEASURES.map(([n, e, f]) => `\tmeasure '${n}' = ${e}\n\t\tformatString: ${f}\n`).join('\n');
  t = t.replace('\n\tcolumn sales_key', '\n' + block + '\n\tcolumn sales_key').replace(/\n{3,}/g, '\n\n');
  fs.writeFileSync(factFile, t);

  // sort month / day names by their number; add calculated columns
  const addSort = (file, col, by) => {
    let s = fs.readFileSync(file, 'utf8');
    const re = new RegExp(`(\\tcolumn ${col}\\n\\t\\tdataType: string\\n)(?!\\t\\tsortByColumn)`);
    s = s.replace(re, `$1\t\tsortByColumn: ${by}\n`);
    fs.writeFileSync(file, s);
  };
  const addCalc = (file, name, expr, tag, type = 'string') => {
    let s = fs.readFileSync(file, 'utf8');
    if (s.includes(`column '${name}'`)) return;
    const col = `\tcolumn '${name}' = ${expr}\n\t\tdataType: ${type}\n\t\tlineageTag: ${tag}\n\t\tsummarizeBy: none\n\n\t\tannotation SummarizationSetBy = Automatic\n\n`;
    s = s.replace(/\tpartition /, col + '\tpartition ');
    fs.writeFileSync(file, s);
  };
  const dateFile = path.join(tablesDir, `${DATE}.tmdl`);
  addSort(dateFile, 'month_name', 'month_no');
  addSort(dateFile, 'day_name', 'day_of_week');
  addCalc(dateFile, 'Day Type', `IF('${DATE}'[is_weekend] = "Y", "Weekend", "Weekday")`, '5b0c1d2e-0001-4a00-9000-00000000d001');
  addCalc(dateFile, 'Year Quarter', `'${DATE}'[year_no] & " Q" & '${DATE}'[quarter_no]`, '5b0c1d2e-0002-4a00-9000-00000000d002');
  // fact: order_hour is an attribute (never summed); text hour label for the Q5 axis
  const factTmdl = path.join(tablesDir, `${FACT}.tmdl`);
  let ft = fs.readFileSync(factTmdl, 'utf8');
  ft = ft.replace(/(\tcolumn order_hour\n[\s\S]*?\t\tsummarizeBy: )sum/, '$1none');
  fs.writeFileSync(factTmdl, ft);
  addCalc(factTmdl, 'Order Hour', `FORMAT('${FACT}'[order_hour], "00") & ":00"`, '5b0c1d2e-0006-4a00-9000-00000000d006');
  const productFile = path.join(tablesDir, `${PRODUCT}.tmdl`);
  // rank products by units sold (1 = best); used for the Q3 Top 10 page filter
  addCalc(productFile, 'Units Rank', `RANKX(ALL('${PRODUCT}'), CALCULATE(SUM('${FACT}'[quantity])), , DESC, Dense)`, '5b0c1d2e-0004-4a00-9000-00000000d004', 'int64');
  addCalc(productFile, 'Top 10 Product', `IF('${PRODUCT}'[Units Rank] <= 10, "Yes", "No")`, '5b0c1d2e-0005-4a00-9000-00000000d005');
  addCalc(productFile, 'Product Label', `'${PRODUCT}'[product_name] & " (" & '${PRODUCT}'[temperature] & ")"`, '5b0c1d2e-0003-4a00-9000-00000000d003');
}

// ---------------------------------------------------------------- report helpers
const lit = v => ({ expr: { Literal: { Value: v } } });
const str = s => lit(`'${String(s).replace(/'/g, "''")}'`);
const colField = (table, col) => ({ Column: { Expression: { SourceRef: { Entity: table } }, Property: col } });
const C = (table, col, display) => {
  const p = { field: colField(table, col), queryRef: `${table}.${col}`, nativeQueryRef: col };
  if (display) p.displayName = display;
  return p;
};
const M = name => ({ field: { Measure: { Expression: { SourceRef: { Entity: FACT } }, Property: name } }, queryRef: `${FACT}.${name}`, nativeQueryRef: name });

function container(name, pos, visual, extra = {}) {
  return { $schema: VC_SCHEMA, name, position: { ...pos, z: pos.z || 0, tabOrder: pos.tabOrder || 0 }, visual, ...extra };
}

function chart(type, title, roles, sortBy, desc = true) {
  const queryState = {};
  for (const [role, projections] of Object.entries(roles)) queryState[role] = { projections };
  const v = {
    visualType: type,
    query: { queryState },
    visualContainerObjects: { title: [{ properties: { show: lit('true'), text: str(title) } }] },
    drillFilterOtherVisuals: true,
  };
  if (sortBy) v.query.sortDefinition = { sort: [{ field: sortBy.field, direction: desc ? 'Descending' : 'Ascending' }], isDefaultSort: true };
  return v;
}

function textbox(lines) {
  // lines: [{text, bold, size}]
  return {
    visualType: 'textbox',
    objects: {
      general: [{
        properties: {
          paragraphs: lines.map(l => ({
            textRuns: [{ value: l.text, textStyle: { fontWeight: l.bold ? 'bold' : 'normal', fontSize: `${l.size || 11}pt` } }],
          })),
        },
      }],
    },
  };
}

// simple filter: column = text value (e.g. 'Top 10 Product' = "Yes")
function equals(table, col, value) {
  return {
    filters: [{
      name: `f${col.replace(/\W/g, '')}`,
      field: { Column: { Expression: { SourceRef: { Entity: table } }, Property: col } },
      type: 'Categorical',
      filter: {
        Version: 2,
        From: [{ Name: 'd', Entity: table, Type: 0 }],
        Where: [{
          Condition: {
            In: {
              Expressions: [{ Column: { Expression: { SourceRef: { Source: 'd' } }, Property: col } }],
              Values: [[{ Literal: { Value: `'${value}'` } }]],
            },
          },
        }],
      },
    }],
  };
}

// standard layout: title (top), two visuals, answer text (bottom)
const POS = {
  title: { x: 20, y: 8, width: 1240, height: 56 },
  left: { x: 20, y: 72, width: 615, height: 470, tabOrder: 1 },
  right: { x: 645, y: 72, width: 615, height: 470, tabOrder: 2 },
  answer: { x: 20, y: 552, width: 1240, height: 160, tabOrder: 3 },
};

// ---------------------------------------------------------------- pages
// answer text = results of sql/04_analytics_queries.sql on the loaded coffee_dw
const PAGES = [
  {
    id: 'bbq01analysis', label: 'Q1 Monthly sales & YoY',
    q: 'Q1: ยอดขายและกำไรรายเดือนเป็นอย่างไร ปี 2025 โตจาก 2024 กี่ %',
    a: 'ยอดขายสุทธิ 2024 = 7.09 ล้าน → 2025 = 8.28 ล้านบาท (+16.69%) กำไร +15.95% การเติบโตรายเดือนสูงราว 27% ช่วง ม.ค.-พ.ค. 2025 แล้วชะลอเหลือราว 10% ช่วงปลายปี ธ.ค. เป็นเดือนขายดีที่สุดทั้งสองปี',
    left: chart('lineChart', 'Net Sales by month (2024 vs 2025)', { Category: [C(DATE, 'month_name')], Series: [C(DATE, 'year_no')], Y: [M('Net Sales')] }),
    right: chart('tableEx', 'Annual sales, profit and YoY growth', { Values: [C(DATE, 'year_no'), M('Net Sales'), M('Profit'), M('Sales YoY %'), M('Profit YoY %')] }),
  },
  {
    id: 'bbq02analysis', label: 'Q2 Store performance',
    q: 'Q2: สาขาไหนทำยอดขายและกำไรสูงสุด / ต่ำสุด',
    a: 'Siam สูงสุด 4.43 ล้านบาท (กำไร 2.97 ล้าน) ตามด้วย Silom 3.69 ล้าน Bang Na ต่ำสุด 1.55 ล้าน (เปิด มิ.ย. 2024) margin ทุกสาขาราว 67% จึงต่างกันที่ปริมาณขาย ไม่ใช่ราคา/ต้นทุน',
    left: chart('clusteredBarChart', 'Net Sales and Profit by store', { Category: [C(STORE, 'store_name')], Y: [M('Net Sales'), M('Profit')] }, M('Net Sales')),
    right: chart('tableEx', 'Store summary', { Values: [C(STORE, 'store_name'), M('Orders'), M('Net Sales'), M('Profit'), M('Profit Margin')] }, M('Net Sales')),
  },
  {
    id: 'bbq03analysis', label: 'Q3 Top 10 products',
    q: 'Q3: สินค้า Top 10 ที่ขายดีที่สุด (จำนวนแก้ว และยอดเงิน)',
    a: 'Latte (Iced) ขายดีที่สุด 29,992 แก้ว / 2.18 ล้านบาท ตามด้วย Americano (Iced) 25,553 แก้ว และ Thai Tea (Iced) 20,793 แก้ว เมนูเย็นครอง Top 6 ควรเตรียมวัตถุดิบและโปรโมชันเน้นกลุ่มนี้',
    left: chart('clusteredBarChart', 'Top 10 products by units sold', { Category: [C(PRODUCT, 'Product Label')], Y: [M('Units Sold')] }, M('Units Sold')),
    leftExtra: { filterConfig: equals(PRODUCT, 'Top 10 Product', 'Yes') },
    right: chart('tableEx', 'Top 10 products: units and net sales', { Values: [C(PRODUCT, 'Product Label'), C(PRODUCT, 'category_name'), M('Units Sold'), M('Net Sales')] }, M('Units Sold')),
    rightExtra: { filterConfig: equals(PRODUCT, 'Top 10 Product', 'Yes') },
  },
  {
    id: 'bbq04analysis', label: 'Q4 Category margin',
    q: 'Q4: หมวดสินค้าไหนมีอัตรากำไร (margin %) สูงสุด',
    a: 'Tea มี margin สูงสุด 69.47% ใกล้เคียง Non-Coffee 69.31% Coffee 68.54% แต่ทำยอดเงินมากที่สุด 8.50 ล้านบาท Snack ต่ำสุด 54.43% ควรใช้ Tea/Non-Coffee ทำ bundle เพิ่มกำไร',
    left: chart('clusteredColumnChart', 'Profit margin by category', { Category: [C(PRODUCT, 'category_name')], Y: [M('Profit Margin')] }, M('Profit Margin')),
    right: chart('tableEx', 'Category sales, cost and profit', { Values: [C(PRODUCT, 'category_name'), M('Units Sold'), M('Net Sales'), M('Cost'), M('Profit'), M('Profit Margin')] }, M('Profit Margin')),
  },
  {
    id: 'bbq05analysis', label: 'Q5 Busy hours & days',
    q: 'Q5: ช่วงเวลาไหนของวัน และวันไหนของสัปดาห์ขายดีที่สุด (ใช้จัดกะพนักงาน)',
    a: '08:00 เป็นชั่วโมงขายดีที่สุดทุกวัน (จันทร์ 08:00 สูงสุด 300,474 บาท) มี peak รอง 12:00-13:00 หลัง 18:00 ยอดลดลงชัด ควรจัดพนักงานเต็มกะช่วง 07:00-09:00 และ 12:00-13:00',
    left: chart('clusteredColumnChart', 'Orders by hour of day', { Category: [C(FACT, 'Order Hour')], Y: [M('Orders')] }, C(FACT, 'Order Hour'), false),
    right: chart('pivotTable', 'Net Sales by day of week x hour', { Rows: [C(DATE, 'day_name')], Columns: [C(FACT, 'order_hour')], Values: [M('Net Sales')] }),
  },
  {
    id: 'bbq06analysis', label: 'Q6 Member tier ticket',
    q: 'Q6: ลูกค้าสมาชิกแต่ละระดับ vs ลูกค้าทั่วไป ใช้จ่ายต่อบิลเฉลี่ยต่างกันเท่าไร',
    a: 'ยอดเฉลี่ยต่อบิล: Platinum 187.00 บาท สูงสุด, Non-member 138.47, Silver 131.85, Gold 124.17 Gold ต่ำกว่า Non-member จึงควรออกแบบสิทธิประโยชน์ที่กระตุ้นการซื้อเพิ่มต่อบิลสำหรับ Silver/Gold',
    left: chart('clusteredColumnChart', 'Average ticket by member tier', { Category: [C(CUSTOMER, 'member_tier')], Y: [M('Average Ticket')] }, M('Average Ticket')),
    right: chart('tableEx', 'Orders, sales and average ticket by tier', { Values: [C(CUSTOMER, 'member_tier'), M('Orders'), M('Net Sales'), M('Average Ticket')] }, M('Average Ticket')),
  },
  {
    id: 'bbq07analysis', label: 'Q7 Payment methods',
    q: 'Q7: ลูกค้าจ่ายเงินช่องทางไหนมากที่สุด และสัดส่วนเปลี่ยนไปอย่างไรตามเวลา',
    a: 'PromptPay QR มียอดสูงสุด 5.01 ล้านบาท และส่วนแบ่งเพิ่มจาก 26.0% (Q1 2024) เป็น 40.1% (Q4 2025) ขณะที่เงินสดลดจาก 27.2% เหลือ 13.0% ลูกค้าย้ายไปจ่ายแบบดิจิทัลชัดเจน',
    left: chart('hundredPercentStackedColumnChart', 'Payment share by quarter', { Category: [C(DATE, 'Year Quarter')], Series: [C(PAYMENT, 'method_name')], Y: [M('Net Sales')] }, C(DATE, 'Year Quarter'), false),
    right: chart('clusteredBarChart', 'Net Sales by payment method', { Category: [C(PAYMENT, 'method_name')], Y: [M('Net Sales')] }, M('Net Sales')),
  },
  {
    id: 'bbq08analysis', label: 'Q8 Top employee per store',
    q: 'Q8: พนักงานคนไหนขายได้มากที่สุดในแต่ละสาขา',
    a: 'ผู้ขายสูงสุดแต่ละสาขา: Siam – Pim Chaiyo 1.48 ล้าน, Silom – Tanawat Saelim 1.23 ล้าน, Ladprao – Nattapong Kaewmanee 0.89 ล้าน, Ari – Anan Suksawat 0.86 ล้าน, Bang Na – Boon Boonma 0.52 ล้านบาท',
    left: chart('pivotTable', 'Net Sales by store and employee', { Rows: [C(EMPLOYEE, 'store_name'), C(EMPLOYEE, 'full_name')], Values: [M('Net Sales'), M('Orders')] }, M('Net Sales')),
    right: chart('clusteredBarChart', 'Employee net sales (all stores)', { Category: [C(EMPLOYEE, 'full_name')], Y: [M('Net Sales')] }, M('Net Sales')),
  },
  {
    id: 'bbq09analysis', label: 'Q9 Weekday vs weekend',
    q: 'Q9: วันธรรมดา vs วันหยุดสุดสัปดาห์ แต่ละสาขาขายต่างกันอย่างไร',
    a: 'ยอดขายเฉลี่ยต่อวัน (weekday → weekend): Ari 3,539 → 5,749 และ Siam 5,823 → 6,653 ขายดีวันหยุด, Silom 5,969 → 2,750 ตกครึ่งในวันหยุด (ย่านสำนักงาน), Ladprao และ Bang Na ใกล้เคียงกัน',
    left: chart('clusteredColumnChart', 'Average daily sales: weekday vs weekend', { Category: [C(STORE, 'store_name')], Series: [C(DATE, 'Day Type')], Y: [M('Sales per Active Day')] }),
    right: chart('pivotTable', 'Store x day type', { Rows: [C(STORE, 'store_name')], Columns: [C(DATE, 'Day Type')], Values: [M('Sales per Active Day'), M('Orders')] }),
  },
  {
    id: 'bbq10analysis', label: 'Q10 Iced vs hot',
    q: 'Q10: เครื่องดื่มเย็น vs ร้อน ขายต่างกันตามเดือน/ฤดูอย่างไร',
    a: 'เครื่องดื่มเย็นขายมากกว่าร้อนทุกเดือน สูงสุดช่วงหน้าร้อน (เม.ย. 2025: 8,551 แก้ว) เครื่องดื่มร้อนเพิ่มขึ้นช่วงหน้าหนาว (ธ.ค. 2025: 3,456 แก้ว) ควรปรับสต็อกน้ำแข็ง/เมนูร้อนตามฤดู',
    left: chart('lineChart', 'Units sold by month: hot vs iced', { Category: [C(DATE, 'month_name')], Series: [C(PRODUCT, 'temperature')], Y: [M('Units Sold')] }),
    right: chart('clusteredColumnChart', 'Units sold by season', { Category: [C(DATE, 'season')], Series: [C(PRODUCT, 'temperature')], Y: [M('Units Sold')] }),
  },
  {
    id: 'bbq11analysis', label: 'Q11 Customer preference',
    q: 'Q11: กลุ่มอายุ/เพศของสมาชิก ชอบหมวดสินค้าไหน',
    a: 'ทุกกลุ่มอายุและเพศ (8 กลุ่ม) เลือก Coffee เป็นอันดับ 1 และ Tea เป็นอันดับ 2 ควรใช้ Coffee เป็นสินค้าหลักของแคมเปญสมาชิก และใช้ Tea เป็นสินค้า cross-sell (กลุ่ม Unknown = ลูกค้าทั่วไปที่ไม่ใช่สมาชิก)',
    left: chart('pivotTable', 'Units sold: age group / gender x category', { Rows: [C(CUSTOMER, 'age_group'), C(CUSTOMER, 'gender')], Columns: [C(PRODUCT, 'category_name')], Values: [M('Units Sold')] }),
    right: chart('clusteredBarChart', 'Units sold by age group and category', { Category: [C(CUSTOMER, 'age_group')], Series: [C(PRODUCT, 'category_name')], Y: [M('Units Sold')] }),
  },
  {
    id: 'bbq12analysis', label: 'Q12 Delivery vs walk-in',
    q: 'Q12: ยอดขายเดลิเวอรีเทียบหน้าร้าน แต่ละสาขาเป็นเท่าไร',
    a: 'หน้าร้านเป็นยอดหลัก 65-90% สัดส่วน Delivery สูงสุดที่ Bang Na 35.1% และ Ladprao 29.7% ต่ำสุดที่ Silom 10.4% ควรวางแผน packaging และคนรับออเดอร์ delivery แยกตามสาขา',
    left: chart('hundredPercentStackedBarChart', 'Channel share by store', { Category: [C(STORE, 'store_name')], Series: [C(FACT, 'channel')], Y: [M('Net Sales')] }),
    right: chart('pivotTable', 'Net Sales and share by store x channel', { Rows: [C(STORE, 'store_name')], Columns: [C(FACT, 'channel')], Values: [M('Net Sales'), M('Channel Share %')] }),
  },
];

function writeJson(file, obj) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(obj, null, 2) + '\n');
}

function writePage(id, label, visuals) {
  const dir = path.join(pagesDir, id);
  fs.rmSync(path.join(dir, 'visuals'), { recursive: true, force: true });
  writeJson(path.join(dir, 'page.json'), { $schema: PAGE_SCHEMA, name: id, displayName: label, displayOption: 'FitToPage', width: 1280, height: 720 });
  for (const v of visuals) writeJson(path.join(dir, 'visuals', v.name, 'visual.json'), v);
}

function buildPages() {
  // Overview page (re-uses the original blank page id)
  const ov = '74aa74be17bcf72b9a7e';
  const kpis = ['Net Sales', 'Profit', 'Orders', 'Average Ticket', 'Profit Margin'];
  const visuals = [
    container('ovtitle', POS.title, textbox([
      { text: 'Bean Box Coffee – Sales Overview 2024-2025', bold: true, size: 20 },
      { text: 'Source: MySQL coffee_dw (star schema loaded by Apache Hop)', size: 10 },
    ])),
    ...kpis.map((k, i) => container(`ovkpi${i + 1}`, { x: 20 + i * 250, y: 72, width: 240, height: 110, tabOrder: i + 1 },
      chart('card', k, { Values: [M(k)] }))),
    container('ovyear', { x: 20, y: 192, width: 200, height: 330, tabOrder: 6 },
      { ...chart('slicer', 'Year', { Values: [C(DATE, 'year_no')] }), objects: { data: [{ properties: { mode: str('Basic') } }] } }),
    container('ovmonth', { x: 230, y: 192, width: 620, height: 330, tabOrder: 7 },
      chart('lineChart', 'Net Sales and Profit by month', { Category: [C(DATE, 'month_name')], Y: [M('Net Sales'), M('Profit')] })),
    container('ovstore', { x: 860, y: 192, width: 400, height: 330, tabOrder: 8 },
      chart('clusteredBarChart', 'Net Sales by store', { Category: [C(STORE, 'store_name')], Y: [M('Net Sales')] }, M('Net Sales'))),
    container('ovnote', { x: 20, y: 532, width: 1240, height: 180, tabOrder: 9 }, textbox([
      { text: 'สรุปภาพรวม', bold: true, size: 13 },
      { text: 'ยอดขายรวม 2 ปี 15.37 ล้านบาท จาก 112,398 บิล (188,921 รายการ) กำไร 10.31 ล้านบาท (margin 67%) ปี 2025 โต 16.69% จากปี 2024', size: 11 },
      { text: 'หน้า Q1-Q12 ตอบคำถามธุรกิจแต่ละข้อ พร้อมกราฟและข้อสรุปจากผล SQL (sql/04_analytics_queries.sql)', size: 11 },
    ])),
  ];
  writePage(ov, 'Overview', visuals);

  for (const p of PAGES) {
    writePage(p.id, p.label, [
      container('title', POS.title, textbox([{ text: p.q, bold: true, size: 16 }])),
      container('left', POS.left, p.left, p.leftExtra || {}),
      container('right', POS.right, p.right, p.rightExtra || {}),
      container('answer', POS.answer, textbox([{ text: 'คำตอบ / Insight', bold: true, size: 12 }, { text: p.a, size: 11 }])),
    ]);
  }

  const pagesFile = path.join(pagesDir, 'pages.json');
  const meta = JSON.parse(fs.readFileSync(pagesFile, 'utf8'));
  meta.pageOrder = [ov, ...PAGES.map(p => p.id)];
  meta.activePageName = ov;
  writeJson(pagesFile, meta);
}

updateModel();
buildPages();
console.log(`Built Overview + ${PAGES.length} question pages and ${MEASURES.length} measures.`);
