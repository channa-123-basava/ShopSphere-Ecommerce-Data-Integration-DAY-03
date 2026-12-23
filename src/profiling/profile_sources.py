"""Run from any directory. Read-only discovery for ShopSphere v1."""
from pathlib import Path
from datetime import datetime
import hashlib, json, re
from check_keys import repeated_keys
import pandas as pd
import yaml
from openpyxl.styles import PatternFill, Font
from openpyxl.utils import get_column_letter

root = Path(__file__).resolve().parents[2]
out = root/'reports/profiling'
out.mkdir(parents=True, exist_ok=True)
cfg = yaml.safe_load((root/'config/project_contract.yaml').read_text(encoding='utf8'))
manifest = json.loads((root/'data/MANIFEST.json').read_text())
tables = {}
def read(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding='utf-8-sig')
def report(name, headers, rows):
    tables[name] = pd.DataFrame(rows, columns=headers.split())
def date_format(value):
    if not value.strip():
        return 'Blank'
    for fmt in ['%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%d-%b-%Y']:
        try:
            datetime.strptime(value.strip(), fmt)
            return fmt
        except ValueError:
            pass
    return 'Invalid'

checks = []
for entry in manifest['files']:
    path = root/entry['file']
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256'] or len(read(path))!=entry['rows']:
        raise ValueError(f'Input differs from supplied manifest: {path.name}')
    checks.append([path.name,entry['rows'],'PASS'])
raw = root/cfg['paths']['raw_data']
ref = root/cfg['paths']['reference_data']
keys = dict(website_orders='website_order_id',mobile_orders='mobile_order_id',
            customers='customer_id',products='product_id',payments='payment_id',deliveries='delivery_id')
sources = {n:read(raw/cfg['source_files'][n]) for n in keys}
summary,fields,dates,status,issues = [],[],[],[],[]
for n,df in sources.items():
    key = keys[n]
    blanks = df.apply(lambda s:s.str.strip().eq(''))
    summary.append([n,len(df),len(df.columns),int(blanks.sum().sum()),key,df[key].nunique(),
                    int(df[key].duplicated().sum()),int(df.duplicated().sum())])
    def flag(mask,column,reason):
        for i in df.index[mask]:
            issues.append([n,i+2,df.at[i,key],column,reason])
    flag(df.duplicated(),key,'Exact repeat after first')
    flag(df[key].duplicated() & ~df.duplicated(),key,'Repeated ID with changed fields')
    for col,s in df.items():
        kind='Text'
        flag(blanks[col],col,'Blank')
        if col.endswith('date'):
            kind='Date'
            formats=s.map(date_format)
            dates.extend([n,col,f,int(c)] for f,c in formats.value_counts().items())
            flag(formats.eq('Invalid'),col,'Invalid date')
        if col.endswith('status'):
            status.extend([n,col,repr(v),int(c)] for v,c in s.value_counts().items())
        if col.endswith(('price','amount','quantity')):
            kind='Integer' if col.endswith('quantity') else 'Decimal'
            num=pd.to_numeric(s,errors='coerce')
            flag(num.isna() & ~blanks[col],col,'Non-numeric value')
            flag(num.lt(0),col,'Negative value')
            if kind=='Integer':
                flag(num.notna() & num.mod(1).ne(0),col,'Fractional quantity')
                if col!='stock_quantity':
                    flag(num.eq(0),col,'Zero quantity')
        valid=s[~blanks[col]]
        inferred=pd.api.types.infer_dtype(pd.to_numeric(valid,errors='coerce').dropna()) if kind in ('Integer','Decimal') else pd.api.types.infer_dtype(valid)
        sample=next(iter(valid),'')
        pattern=re.sub('[a-zA-Z]','A',re.sub('[0-9]','9',sample))
        fields.append([n,col,len(s),kind,inferred,int(blanks[col].sum()),round(100*blanks[col].mean(),2),
                       int(valid.nunique()),pattern])
report('Duplicate keys','Source Key ID Classification Occurrences CSV_rows',
       [r for n,df in sources.items() for r in repeated_keys(n,df,keys[n])])
report('Overview','Source Rows Columns Blanks Business_key Unique_IDs Extra_IDs Exact_repeats',summary)
report('Dictionary','Source Column Rows Expected Parsed_type Blanks Null_pct Distinct_nonblank Sample_pattern',fields)
report('Flags','Source CSV_row ID Field Finding',issues)
report('Dates','Source Column Python_format Rows',dates)
report('Statuses','Source Column Raw_value_quoted Rows',status)
w,m,c,p,pay,delivery=sources.values()
products=read(ref/cfg['source_files']['product_crosswalk'])
customers=read(ref/cfg['source_files']['customer_crosswalk'])
def phones(s):
    return s.str.replace(r'\D','',regex=True).str[-10:]
lookup=c.merge(customers,on='customer_id',how='left')
counts=lookup.groupby(phones(lookup.mobile_number)).canonical_customer_id.nunique()
orders=set(w.website_order_id)|set(m.mobile_order_id)
joins=[]
def check(label,values,targets):
    missing=sorted(set(values)-set(targets))
    joins.append([label,len(missing),', '.join(missing) or 'None'])
check('Website customer to master',w.customer_id,c.customer_id)
check('Website product to crosswalk',w.product_id,products.website_product_id)
check('Mobile item to crosswalk',m.item_code,products.mobile_item_code)
check('Mobile customer to unique canonical ID (order IDs shown)',m.loc[phones(m.customer_mobile).map(counts).ne(1),'mobile_order_id'],[])
check('Payment reference to raw order',pay.order_reference,orders)
check('Delivery reference to raw order',delivery.order_reference,orders)
check('Raw order to payment',orders,pay.order_reference)
check('Raw order to delivery',orders,delivery.order_reference)
report('Coverage','Relationship Distinct_gaps References',joins)
report('Order mapping','Website Mobile Interpretation',zip(w.columns,m.columns,[
    'Prefix raw IDs with WEB- or MOB-','Customer master and identity crosswalk',
    'Approved product crosswalk','Day-first unless ISO','Integer units','INR per unit','Use contract aliases']))
report('Verification','File Rows SHA256_and_rows',checks)
tables['Dictionary'].to_csv(out/'source_profile.csv',index=False)
tables['Duplicate keys'].to_csv(out/'duplicate_key_report.csv',index=False)
(out/'source_data_profile.md').write_bytes((root/'docs/source_data_profile.md').read_bytes())
with pd.ExcelWriter(out/'Source_Profile.xlsx',engine='openpyxl') as writer:
    for title,table in tables.items():
        table.to_excel(writer,sheet_name=title,index=False)
        sheet=writer.sheets[title]
        sheet.freeze_panes='B2'
        sheet.auto_filter.ref=sheet.dimensions
        for j,column in enumerate(sheet.columns,1):
            sheet.column_dimensions[get_column_letter(j)].width=max(len(str(x.value)) for x in column)+5
            for cell in column:
                cell.fill=PatternFill('solid',fgColor='124559' if cell.row==1 else 'E6F5F3' if cell.row%2==0 else 'FFFFFF')
                cell.font=Font(name='Calibri',color='FFFFFF' if cell.row==1 else '153749',bold=cell.row==1)
page="""<!doctype html><meta charset=utf-8><title>ShopSphere | Source discovery</title>
<style>body{font:16px Arial;color:#12364b;margin:4%}h1{font-size:36px}h2{color:#08776e}
table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:10px;border:0}
th{background:#124559;color:white}tr:nth-child(even){background:#e6f5f3}</style>
<b>SHOPSPHERE &nbsp; / &nbsp; DAY 03 &nbsp; / &nbsp; MEMBER 1</b><h1>Source discovery</h1>"""
page+=f'<p>{len(checks)} input files verified against the manifest · {sum(len(d) for d in sources.values())} raw rows · {len(orders)} distinct order references</p>'
for name in ['Overview','Coverage','Duplicate keys','Flags','Order mapping','Dates','Statuses','Dictionary','Verification']:
    page+='<h2>'+name+'</h2>'+tables[name].to_html(index=False)
(out/'profile.html').write_text(page,encoding='utf8')
for name in ['Overview','Coverage','Flags']:
    print(tables[name].to_string(index=False))
print('PASS - verified',len(checks),'files. Reports written to reports/profiling')
