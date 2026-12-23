"""Regression checks for the supplied ShopSphere v1 data."""
from pathlib import Path
import pandas as pd
book=Path(__file__).resolve().parents[2]/'reports/profiling/Source_Profile.xlsx'
tabs=pd.read_excel(book,sheet_name=None)
summary=tabs['Overview']
assert summary.Rows.tolist()==[41,31,26,12,70,69]
assert summary.Unique_IDs.tolist()==[40,30,26,12,69,69]
assert summary.Blanks.sum()==2
assert len(tabs['Dictionary'])==38
flags=tabs['Flags']
assert set(flags[flags.Finding.str.startswith('Exact')].ID)=={'WEB1005','MOB2005','PAY0005'}
assert set(flags[flags.Finding=='Non-numeric value'].ID)=={'WEB1022','PROD112'}
assert tabs['Coverage'].Distinct_gaps.tolist()==[1,1,1,1,1,1,2,2]
assert tabs['Dates'].Rows.sum()==306
assert tabs['Statuses'].Rows.sum()==211
assert tabs['Verification'].SHA256_and_rows.tolist()==['PASS']*10
print('PASS - 10 source profile regression checks')
from check_keys import repeated_keys
out=book.parent
assert len(pd.read_csv(out/'source_profile.csv'))==38
assert pd.read_csv(out/'duplicate_key_report.csv').CSV_rows.tolist()==['6, 42','6, 32','6, 71']
sample=pd.DataFrame({'id':['A','A'],'amount':[10,20]})
assert next(repeated_keys('example',sample,'id'))[3]=='Conflicting key'
print('PASS - both CSV reports and conflict detection')
