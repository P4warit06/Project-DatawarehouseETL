const fs = require('fs'), path = require('path');
const base = __dirname, report = path.join(base,'powerbiProj.Report','definition','pages');
const fact = 'coffee_dw fact_sales', date = 'coffee_dw dim_date', product = 'coffee_dw dim_product', store = 'coffee_dw dim_store', customer = 'coffee_dw dim_customer', employee = 'coffee_dw dim_employee', payment = 'coffee_dw dim_payment';
const model = path.join(base,'powerbiProj.SemanticModel','definition','tables',`${fact}.tmdl`);
const measures = {
 'Net Sales': `SUM('${fact}'[net_amount])`,
 'Profit': `SUM('${fact}'[profit_amount])`,
 'Units Sold': `SUM('${fact}'[quantity])`,
 'Orders': `DISTINCTCOUNT('${fact}'[order_id])`,
 'Average Ticket': `DIVIDE([Net Sales], [Orders])`,
 'Profit Margin': `DIVIDE([Profit], [Net Sales])`,
 'Sales per Active Day': `DIVIDE([Net Sales], DISTINCTCOUNT('${date}'[date_key]))`
};
let t = fs.readFileSync(model,'utf8');
let insert = Object.entries(measures).map(([n,e])=>`\tmeasure '${n}' = ${e}\n\t\tformatString: ${n==='Profit Margin'?'0.00%':'#,0.00'}\n`).join('\n');
if (!t.includes("measure 'Net Sales'")) { t=t.replace('\n\tcolumn sales_key', '\n'+insert+'\n\tcolumn sales_key'); fs.writeFileSync(model,t); }
const C=(table,col)=>({field:{Column:{Expression:{SourceRef:{Entity:table}},Property:col}},queryRef:`${table}.${col}`,nativeQueryRef:col});
const M=n=>({field:{Measure:{Expression:{SourceRef:{Entity:fact}},Property:n}},queryRef:`${fact}.${n}`,nativeQueryRef:n});
const specs=[
 ['Q1 Monthly performance',date,'full_date',['Net Sales','Profit'],'lineChart'],
 ['Q2 Store performance',store,'store_name',['Net Sales','Profit'],'clusteredBarChart'],
 ['Q3 Product sales',product,'product_name',['Units Sold','Net Sales'],'clusteredBarChart'],
 ['Q4 Category margin',product,'category_name',['Profit Margin'],'clusteredBarChart'],
 ['Q5 Sales by hour',fact,'order_hour',['Net Sales','Orders'],'clusteredColumnChart'],
 ['Q6 Member ticket',customer,'member_tier',['Average Ticket'],'clusteredColumnChart'],
 ['Q7 Payment methods',payment,'method_name',['Net Sales','Orders'],'clusteredBarChart'],
 ['Q8 Employee sales',employee,'full_name',['Net Sales'],'clusteredBarChart'],
 ['Q9 Weekday and weekend',date,'is_weekend',['Sales per Active Day'],'clusteredColumnChart'],
 ['Q10 Hot and iced',product,'temperature',['Units Sold'],'clusteredColumnChart'],
 ['Q11 Customer preferences',product,'category_name',['Units Sold','Net Sales'],'clusteredBarChart'],
 ['Q12 Sales channels',fact,'channel',['Net Sales','Orders'],'clusteredColumnChart']
];
const pages=JSON.parse(fs.readFileSync(path.join(report,'pages.json'),'utf8'));
for(let i=0;i<specs.length;i++){
 const [label,table,col,ms,type]=specs[i], name=`bbq${String(i+1).padStart(2,'0')}analysis`, dir=path.join(report,name), vid=`bbvisual${String(i+1).padStart(2,'0')}`;
 fs.mkdirSync(path.join(dir,'visuals',vid),{recursive:true});
 const page={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json',name,displayName:label,displayOption:'FitToPage',width:1280,height:720};
 const visual={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.0.0/schema.json',name:vid,position:{x:50,y:50,z:0,width:1180,height:620,tabOrder:0},visual:{visualType:type,query:{queryState:{Category:{projections:[C(table,col)]},Y:{projections:ms.map(M)}}},drillFilterOtherVisuals:true}};
 fs.writeFileSync(path.join(dir,'page.json'),JSON.stringify(page,null,2)); fs.writeFileSync(path.join(dir,'visuals',vid,'visual.json'),JSON.stringify(visual,null,2));
 if(!pages.pageOrder.includes(name)) pages.pageOrder.push(name);
}
pages.activePageName='bbq01analysis'; fs.writeFileSync(path.join(report,'pages.json'),JSON.stringify(pages,null,2));
console.log('Created 12 draft report pages and 7 measures.');
