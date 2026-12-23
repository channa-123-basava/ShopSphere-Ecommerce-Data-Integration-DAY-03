"""Starter-specific acceptance checks; run after installation, no external packages."""
import contextlib
import io
import shutil
import tempfile
from collections import Counter
from pathlib import Path
from run_member2 import pipeline, money, date, phone, read, ORDER_ITEM

def main():
    root=Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory() as td:
        temp=Path(td)
        for folder in ("raw","reference"):
            shutil.copytree(root/"data"/folder,temp/"data"/folder)
        with contextlib.redirect_stdout(io.StringIO()): result=pipeline(temp)
        orders={r["order_id"]:r for r in result["orders"]}
        payments={r["payment_id"]:r for r in result["payments"]}
        deliveries={r["delivery_id"]:r for r in result["deliveries"]}
        checks={(r["order_id"],r["issue_code"]):r for r in result["recon"]}
        it=iter(range(1,99))
        def check(label, test):
            assert test,label
            print(f"{next(it):02d} PASS | {label}")
        check("Canonical order IDs; 40 website, 30 mobile", len(orders)==70 and Counter(r["source_system"] for r in orders.values())=={"website":40,"mobile":30})
        check("C026 alias maps to C003; 25 canonical customers",orders["WEB-WEB1026"]["customer_id"]=="C003" and len(result["customers"])==25)
        check("Normalized mobile maps to C012",orders["MOB-MOB2004"]["customer_id"]=="C012")
        check("ITEM501 maps to PROD101",orders["MOB-MOB2007"]["product_id"]=="PROD101")
        check("Unresolved customers not guessed",not orders["WEB-WEB1011"]["customer_id"] and not orders["MOB-MOB2011"]["customer_id"])
        check("Unresolved products not guessed",not orders["WEB-WEB1012"]["product_id"] and not orders["MOB-MOB2012"]["product_id"])
        check("Day-first dates and exact money",date("08/01/2026")=="2026-01-08" and orders["WEB-WEB1001"]["order_amount"]=="5998.00" and money("NaN")=="" and phone("+91 98765 10003")=="9876510003")
        check("Invalid website/mobile prices retained as NULL, not invented",orders["WEB-WEB1022"]["unit_price"]==orders["MOB-MOB2019"]["unit_price"]=="")
        check("Order/payment exact duplicates audited",sum(x["issue_code"]=="EXACT_DUPLICATE" for x in result["issues"])==3)
        check("Payment mismatch WEB1008: INR 500",checks[("WEB-WEB1008","PAYMENT_AMOUNT_MISMATCH")]["difference"]=="500.00")
        check("Payment mismatch MOB2008: INR 200",checks[("MOB-MOB2008","PAYMENT_AMOUNT_MISMATCH")]["difference"]=="200.00")
        check("Missing payment is not a failed payment",("WEB-WEB1010","MISSING_PAYMENT") in checks and ("MOB-MOB2009","MISSING_PAYMENT") not in checks)
        check("Missing payment and delivery MOB2006",("MOB-MOB2006","MISSING_PAYMENT") in checks and ("MOB-MOB2006","MISSING_DELIVERY") in checks)
        check("Paid order missing delivery WEB1016",("WEB-WEB1016","PAID_WITHOUT_DELIVERY") in checks)
        check("Cancelled order with successful payment/delivered",("WEB-WEB1015","CANCELLED_WITH_SUCCESSFUL_PAYMENT") in checks and ("WEB-WEB1017","CANCELLED_WITH_DELIVERED_RECORD") in checks)
        check("Orphan payment/delivery preserved",payments["PAY9999"]["order_id"]==deliveries["DEL9999"]["order_id"]=="")
        check("Invalid delivery chronology audited",deliveries["DEL0056"]["delivery_date"]=="" and any(r["issue_code"]=="INVALID_DELIVERY_CHRONOLOGY" for r in result["issues"]))
        check("Negative failed payment amount not imputed",payments["PAY0053"]["payment_amount"]=="" and payments["PAY0053"]["payment_status"]=="failed")
        check("Every source reconciles to retained plus removed/merged",all(row["difference"]==0 for row in result["counts"]))
        items=result["order_items"]
        check("70 exported order items; unique deterministic item IDs",len(items)==70 and len({r["order_item_id"] for r in items})==70 and all(r["order_item_id"]==r["order_id"]+"-01" for r in items))
        check("Each order item matches original unified order and valid order FK",all(r["order_id"] in orders and all(r[k]==orders[r["order_id"]][k] for k in ("product_id","quantity","unit_price")) and r["line_amount"]==orders[r["order_id"]]["order_amount"] for r in items))
        check("Order-item CSV has exact SQL contract and identical values",read(temp/"data/processed/cleaned_order_items.csv")==items and list(items[0])==ORDER_ITEM)
        check("All 15 nullable cells explained by source audit",len(result["null_audit"])==15 and all(r["issue_code"]!="OPTIONAL_SOURCE_FIELD_BLANK_REVIEW" for r in result["null_audit"]))
        outputs=lambda:{str(p.relative_to(temp)):p.read_bytes() for p in temp.rglob("*.csv") if ("processed" in p.parts or "quarantine" in p.parts or "reports" in p.parts)}
        before=outputs()
        with contextlib.redirect_stdout(io.StringIO()): pipeline(temp)
        check("Two runs produce byte-identical outputs (no duplicate appends)",before==outputs())
        print("\nMEMBER 2 ACCEPTANCE TESTS: 24 PASS, 0 FAIL")
if __name__=="__main__": main()
