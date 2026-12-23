"""ShopSphere tasks 6-18: deterministic integration and data quality handover."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

ORDER = "order_id source_system source_order_id customer_id product_id order_date quantity unit_price order_amount order_status".split()
ORDER_ITEM = "order_item_id order_id product_id quantity unit_price line_amount".split()
CUSTOMER = "customer_id customer_name email mobile_number city registration_date".split()
PRODUCT = "product_id product_name category brand unit_price stock_quantity".split()
PAYMENT = "payment_id order_id order_reference_raw payment_date payment_method payment_amount payment_status".split()
DELIVERY = "delivery_id order_id order_reference_raw courier_partner dispatch_date delivery_date delivery_status".split()
ISSUE = "source_file source_row business_key issue_code action raw_record".split()
RECON = "order_id source_system order_amount successful_payment_amount difference payment_present delivery_present issue_code".split()
CENT = Decimal("0.01")
FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y")

def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def write(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def date(value):
    for fmt in FORMATS:
        try: return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError: pass
    return ""

def phone(value):
    digits = re.sub(r"\D", "", value)
    return digits[-10:] if len(digits) >= 10 else ""

def money(value, limit=Decimal("9999999999.99")):
    try:
        d = Decimal(value.strip())
        if not d.is_finite() or d < 0 or d > limit or d != d.quantize(CENT): return ""
        return f"{d:.2f}"
    except (InvalidOperation, ValueError): return ""

def integer(value, positive=True):
    try:
        n = Decimal(value.strip())
        if not n.is_finite() or n != n.to_integral_value() or n < int(positive) or n > 2147483647: return ""
        return str(int(n))
    except (InvalidOperation, ValueError, OverflowError): return ""

def status(value, kind):
    val = " ".join(value.lower().split())
    aliases = {"order": {"canceled": "cancelled", "in transit": "shipped"},
               "payment": {"success": "successful"},
               "delivery": {"in transit": "in_transit"}}
    allowed = {"order": "placed confirmed processing shipped delivered cancelled returned pending",
               "payment": "successful failed pending refunded",
               "delivery": "pending dispatched in_transit delivered returned failed"}
    val = aliases[kind].get(val, val)
    return val if val in allowed[kind].split() else ""

def pipeline(root: Path):
    raw_path = root/"data/raw"
    ref_path = root/"data/reference"
    out = root/"data/processed"
    reports = root/"reports/data_quality"
    filenames = ["website_orders", "mobile_orders", "customers", "products", "payments", "deliveries"]
    raw = {name:read(raw_path/(name+".csv")) for name in filenames}
    hashes = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in raw_path.glob("*.csv")}
    issues, mapping, recon, master_matches = [], [], [], []
    drops = Counter()
    def issue(src, rownum, key, row, code, action):
        issues.append(dict(zip(ISSUE,[src+".csv", rownum, key, code, action, json.dumps(row, ensure_ascii=False, sort_keys=True)])))
    def dedup(src, key):
        groups=defaultdict(list)
        for n,r in enumerate(raw[src],2):
            groups[r[key].strip()].append((n,r))
        for k,group in groups.items():
            if not k or len({tuple(sorted(r.items())) for _,r in group})>1:
                code="MISSING_BUSINESS_KEY" if not k else "CONFLICTING_DUPLICATE"
                for n,r in group:
                    drops[src]+=1; issue(src,n,k,r,code,"quarantined")
                continue
            yield group[0]
            for n,r in group[1:]:
                drops[src]+=1; issue(src,n,k,r,"EXACT_DUPLICATE","removed_duplicate")
    def crosswalk(data,key,target):
        choices=defaultdict(set)
        for r in data:
            if r[key].strip() and r[target].strip(): choices[r[key].strip()].add(r[target].strip())
        return {k:next(iter(v)) for k,v in choices.items() if len(v)==1}
    customer_x = crosswalk(read(ref_path/"customer_identity_crosswalk.csv"),"customer_id","canonical_customer_id")
    px=read(ref_path/"product_id_crosswalk.csv")
    product_x=crosswalk(px,"mobile_item_code","product_id")
    website_x=crosswalk(px,"website_product_id","product_id")
    city_x=crosswalk([{"raw":r["raw_city"].strip().casefold(),"canonical":r["canonical_city"]} for r in read(ref_path/"city_standardization.csv")],"raw","canonical")
    cust_rows=list(dedup("customers","customer_id"))
    canonical_ids={r["customer_id"].strip() for _,r in cust_rows if customer_x.get(r["customer_id"].strip())==r["customer_id"].strip() and r["customer_name"].strip()}
    cust_clean=[]; mobile_candidates=defaultdict(set)
    for n,r in cust_rows:
        key=r["customer_id"].strip(); canonical=customer_x.get(key,"")
        if canonical not in canonical_ids:
            issue("customers",n,key,r,"UNRESOLVED_CUSTOMER_MASTER","quarantined"); drops["customers"]+=1; continue
        normalized=phone(r["mobile_number"])
        if normalized: mobile_candidates[normalized].add(canonical)
        master_matches.append({"source_customer_id":key,"canonical_customer_id":canonical,"normalized_mobile":normalized})
        if key!=canonical:
            issue("customers",n,key,r,"APPROVED_CUSTOMER_ALIAS","merged_into_"+canonical); drops["customers"]+=1; continue
        cleaned={k:r[k].strip() for k in CUSTOMER}; cleaned.update(customer_id=canonical,email=r["email"].strip().lower(),mobile_number=normalized,city=city_x.get(r["city"].strip().casefold(),r["city"].strip()),registration_date=date(r["registration_date"]))
        for k in ["email","mobile_number","city","registration_date"]:
            if not cleaned[k]: issue("customers",n,key,r,"MISSING_OR_INVALID_"+k.upper(),"retained_null")
        if r["city"].strip() and r["city"].strip().casefold() not in city_x: issue("customers",n,key,r,"UNMAPPED_CITY","retained_for_review")
        cust_clean.append(cleaned)
    products=[]
    for n,r in dedup("products","product_id"):
        key=r["product_id"].strip()
        if not r["product_name"].strip():
            issue("products",n,key,r,"MISSING_PRODUCT_NAME","quarantined"); drops["products"]+=1; continue
        clean={k:r[k].strip() for k in PRODUCT}; clean.update(unit_price=money(r["unit_price"]),stock_quantity=integer(r["stock_quantity"],False))
        for k in ["unit_price","stock_quantity"]:
            if not clean[k]: issue("products",n,key,r,"INVALID_"+k.upper(),"retained_null")
        products.append(clean)
    product_ids={r["product_id"] for r in products}
    orders=[]
    for source, cfg in [("website",("website_order_id","customer_id","product_id","order_date","quantity","unit_price","order_status","WEB-")),("mobile",("mobile_order_id","customer_mobile","item_code","purchase_date","item_quantity","selling_price","status","MOB-"))]:
        src=source+"_orders"
        idf,cf,pf,df,qf,uf,sf,prefix=cfg
        for n,r in dedup(src,idf):
            key=r[idf].strip(); oid=prefix+key
            if source=="website":
                c=customer_x.get(r[cf].strip(),"")
                if c not in canonical_ids: c=""
                pr=website_x.get(r[pf].strip(),"")
            else:
                candidates=mobile_candidates.get(phone(r[cf]),set())
                c=next(iter(candidates)) if len(candidates)==1 else ""
                pr=product_x.get(r[pf].strip(),"")
            if pr not in product_ids: pr=""
            dt=date(r[df]); q=integer(r[qf]); u=money(r[uf]); st=status(r[sf],"order")
            amount=money(str(Decimal(q)*Decimal(u)),Decimal("999999999999.99")) if q and u else ""
            for value,code in [(c,"UNMATCHED_CUSTOMER"),(pr,"UNMATCHED_PRODUCT"),(q,"INVALID_QUANTITY"),(u,"INVALID_UNIT_PRICE")]:
                if not value: issue(src,n,key,r,code,"retained_order_null_field")
            if q and u and not amount: issue(src,n,key,r,"ORDER_AMOUNT_OVERFLOW","retained_order_null_field")
            if not dt or not st:
                issue(src,n,key,r,"INVALID_ORDER_DATE_OR_STATUS","quarantined"); drops[src]+=1; continue
            o=dict(zip(ORDER,[oid,source,key,c,pr,dt,q,u,amount,st])); orders.append(o)
            mapping.append({"order_id":oid,"source_system":source,"source_order_id":key,"customer_reference_raw":r[cf],"customer_id":c,"product_reference_raw":r[pf],"product_id":pr,"raw_status":r[sf],"raw_order_date":r[df]})
    orderids={r["order_id"] for r in orders}
    def order_ref(ref):
        ref=ref.strip()
        oid=("WEB-"+ref if ref.startswith("WEB") else "MOB-"+ref if ref.startswith("MOB") else "")
        return oid if oid in orderids else ""
    payments=[]; deliveries=[]
    for src,fields,keyfield in [("payments",PAYMENT,"payment_id"),("deliveries",DELIVERY,"delivery_id")]:
        for n,r in dedup(src,keyfield):
            key=r[keyfield].strip(); oid=order_ref(r["order_reference"])
            if not oid: issue(src,n,key,r,"ORPHAN_ORDER_REFERENCE","retained_null_order_fk")
            if src=="payments":
                dt=date(r["payment_date"]); amt=money(r["payment_amount"],Decimal("999999999999.99")); st=status(r["payment_status"],"payment")
                if not dt: issue(src,n,key,r,"INVALID_PAYMENT_DATE","retained_null")
                if not amt: issue(src,n,key,r,"INVALID_PAYMENT_AMOUNT","retained_null")
                if not st: issue(src,n,key,r,"INVALID_PAYMENT_STATUS","quarantined"); drops[src]+=1; continue
                payment=dict(zip(fields,[key,oid,r["order_reference"].strip(),dt,r["payment_method"].strip(),amt,st])); payments.append(payment)
            else:
                dispatch=date(r["dispatch_date"]); delivery=date(r["delivery_date"]); st=status(r["delivery_status"],"delivery")
                if r["dispatch_date"].strip() and not dispatch: issue(src,n,key,r,"INVALID_DISPATCH_DATE","retained_null")
                if r["delivery_date"].strip() and not delivery: issue(src,n,key,r,"INVALID_DELIVERY_DATE","retained_null")
                if dispatch and delivery and delivery<dispatch:
                    issue(src,n,key,r,"INVALID_DELIVERY_CHRONOLOGY","retained_null_delivery_date"); delivery=""
                if not st: issue(src,n,key,r,"INVALID_DELIVERY_STATUS","quarantined"); drops[src]+=1; continue
                deliveries.append(dict(zip(fields,[key,oid,r["order_reference"].strip(),r["courier_partner"].strip(),dispatch,delivery,st])))
    pay_by=defaultdict(list); del_by=defaultdict(list)
    for row in payments:
        if row["order_id"]: pay_by[row["order_id"]].append(row)
    for row in deliveries:
        if row["order_id"]: del_by[row["order_id"]].append(row)
    for row in orders:
        oid=row["order_id"]; ps=pay_by[oid]; ds=del_by[oid]; successes=[p for p in ps if p["payment_status"]=="successful"]
        total= sum((Decimal(p["payment_amount"]) for p in successes),Decimal("0.00")) if successes and all(p["payment_amount"]!="" for p in successes) else None
        diff= Decimal(row["order_amount"])-total if row["order_amount"]!="" and total is not None else None
        codes=[]
        if not ps: codes.append("MISSING_PAYMENT")
        if not ds: codes.append("MISSING_DELIVERY")
        if diff is not None and abs(diff)>CENT: codes.append("PAYMENT_AMOUNT_MISMATCH")
        if successes and total is None: codes.append("UNVERIFIABLE_SUCCESSFUL_PAYMENT")
        if not row["order_amount"]: codes.append("UNVERIFIABLE_ORDER_AMOUNT")
        if ps and not successes: codes.append("NO_SUCCESSFUL_PAYMENT")
        if row["order_status"]=="cancelled" and successes: codes.append("CANCELLED_WITH_SUCCESSFUL_PAYMENT")
        if successes and not ds: codes.append("PAID_WITHOUT_DELIVERY")
        if row["order_status"]=="cancelled" and any(d["delivery_status"]=="delivered" for d in ds): codes.append("CANCELLED_WITH_DELIVERED_RECORD")
        for code in codes:
            recon.append(dict(zip(RECON,[oid,row["source_system"],row["order_amount"],f"{total:.2f}" if total is not None else "",f"{diff:.2f}" if diff is not None else "",str(bool(ps)).lower(),str(bool(ds)).lower(),code])))
    for p in payments:
        if not p["order_id"]: recon.append(dict(zip(RECON,["","","","","","true","","ORPHAN_PAYMENT:"+p["payment_id"]])))
    for d in deliveries:
        if not d["order_id"]: recon.append(dict(zip(RECON,["","","","","","","true","ORPHAN_DELIVERY:"+d["delivery_id"]])))
    # The supplied source contract is one item per order.
    order_items=[dict(zip(ORDER_ITEM,[r["order_id"]+"-01",r["order_id"],r["product_id"],r["quantity"],r["unit_price"],r["order_amount"]])) for r in orders]
    assert len({r["order_item_id"] for r in order_items})==len(orders)
    assert all(r["order_id"] in orderids for r in order_items)
    # Audit missing values at the relational-table grain, not the duplicated unified export.
    null_audit=[]
    issue_index=defaultdict(list)
    for i in issues:
        issue_index[(i["source_file"],i["business_key"])].append(i["issue_code"])
    null_codes={"customer_id":["UNMATCHED_CUSTOMER"],"product_id":["UNMATCHED_PRODUCT"],"quantity":["INVALID_QUANTITY"],"unit_price":["INVALID_UNIT_PRICE"],"line_amount":["INVALID_UNIT_PRICE","INVALID_QUANTITY","ORDER_AMOUNT_OVERFLOW"],"order_id":["ORPHAN_ORDER_REFERENCE"],"email":["MISSING_OR_INVALID_EMAIL"],"city":["MISSING_OR_INVALID_CITY"],"mobile_number":["MISSING_OR_INVALID_MOBILE_NUMBER"],"registration_date":["MISSING_OR_INVALID_REGISTRATION_DATE"],"stock_quantity":["INVALID_STOCK_QUANTITY"],"payment_amount":["INVALID_PAYMENT_AMOUNT"],"payment_date":["INVALID_PAYMENT_DATE"],"dispatch_date":["INVALID_DISPATCH_DATE"],"delivery_date":["INVALID_DELIVERY_DATE","INVALID_DELIVERY_CHRONOLOGY"]}
    orders_by_id={r["order_id"]:r for r in orders}
    order_headers="order_id source_system source_order_id customer_id order_date order_status".split()
    table_rows=[("Customers",CUSTOMER,cust_clean,"customer_id","customers.csv"),("Products",PRODUCT,products,"product_id","products.csv"),("Orders",order_headers,orders,"order_id",None),("Order_Items",ORDER_ITEM,order_items,"order_item_id",None),("Payments",PAYMENT,payments,"payment_id","payments.csv"),("Deliveries",DELIVERY,deliveries,"delivery_id","deliveries.csv")]
    for table,fields,rows,key_field,src in table_rows:
        for r in rows:
            source_order=orders_by_id.get(r.get("order_id")) if table in ("Orders","Order_Items") else None
            src_file=(source_order["source_system"]+"_orders.csv") if source_order else src
            key=source_order["source_order_id"] if source_order else r[key_field]
            for field in fields:
                if r[field]!="": continue
                causes=[c for c in issue_index[(src_file,key)] if c in null_codes.get(field,[])]
                if table=="Products" and field=="unit_price":
                    causes=[c for c in issue_index[(src_file,key)] if c=="INVALID_UNIT_PRICE"]
                null_audit.append({"table":table,"record_id":r[key_field],"column":field,"source_file":src_file,"source_key":key,"issue_code":";".join(causes) or "OPTIONAL_SOURCE_FIELD_BLANK_REVIEW","load_value":"SQL NULL"})
    write(reports/"member2_null_audit.csv",["table","record_id","column","source_file","source_key","issue_code","load_value"],null_audit)
    datasets=[("cleaned_order_items",ORDER_ITEM,order_items),("unified_orders",ORDER,orders),("cleaned_orders",ORDER,orders),("cleaned_customers",CUSTOMER,cust_clean),("cleaned_products",PRODUCT,products),("cleaned_payments",PAYMENT,payments),("cleaned_deliveries",DELIVERY,deliveries)]
    for name,fields,rows in datasets: write(out/(name+".csv"),fields,rows)
    write(root/"data/quarantine/member2_source_issues.csv",ISSUE,issues)
    write(reports/"member2_order_mapping.csv",list(mapping[0]) if mapping else ["order_id","source_system","source_order_id","customer_reference_raw","customer_id","product_reference_raw","product_id","raw_status","raw_order_date"],mapping)
    write(reports/"member2_customer_mapping.csv",["source_customer_id","canonical_customer_id","normalized_mobile"],master_matches)
    write(reports/"member2_order_checks.csv",RECON,recon)
    retained={"website_orders":sum(r["source_system"]=="website" for r in orders),"mobile_orders":sum(r["source_system"]=="mobile" for r in orders),"customers":len(cust_clean),"products":len(products),"payments":len(payments),"deliveries":len(deliveries)}
    counts=[{"source":name,"input_rows":len(raw[name]),"output_rows":retained[name],"removed_or_merged_rows":drops[name],"difference":len(raw[name])-retained[name]-drops[name]} for name in filenames]
    write(reports/"member2_record_counts.csv",["source","input_rows","output_rows","removed_or_merged_rows","difference"],counts)
    issue_counts=Counter(x["issue_code"] for x in issues); rec_counts=Counter(x["issue_code"].split(":")[0] for x in recon)
    summary=[{"group":group,"metric":key,"count":value} for group,entries in [("source_quality",issue_counts),("order_checks",rec_counts)] for key,value in sorted(entries.items())]
    write(reports/"member2_data_quality_summary.csv",["group","metric","count"],summary)
    assert all(x["difference"]==0 for x in counts),counts
    assert len(orderids)==len(orders)
    assert all(not r["customer_id"] or r["customer_id"] in canonical_ids for r in orders)
    assert all(not r["product_id"] or r["product_id"] in product_ids for r in orders)
    assert all(hashlib.sha256((raw_path/name).read_bytes()).hexdigest()==digest for name,digest in hashes.items())
    print("\nSHOPSPHERE MEMBER 2 | DATA MAPPING & CLEANING")
    for x in counts: print(f"{x['source']:18} raw={x['input_rows']:3} retained={x['output_rows']:3} removed/merged={x['removed_or_merged_rows']:2} variance={x['difference']}")
    print(f"Order items: {len(order_items)} | audited nullable fields: {len(null_audit)}")
    print(f"\nUnified orders: {len(orders)} | website={retained['website_orders']} mobile={retained['mobile_orders']}")
    for k,v in sorted(issue_counts.items()): print(f"{k}: {v}")
    print("\nORDER CHECKS (flags can overlap)")
    for k,v in sorted(rec_counts.items()): print(f"{k}: {v}")
    print("\nPASS: row count reconciliation, unique order IDs, valid non-null references, unchanged raw hashes.")
    return {"orders":orders,"order_items":order_items,"null_audit":null_audit,"customers":cust_clean,"products":products,"payments":payments,"deliveries":deliveries,"issues":issues,"mapping":mapping,"recon":recon,"counts":counts}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    args=parser.parse_args(); pipeline(args.root.resolve())
