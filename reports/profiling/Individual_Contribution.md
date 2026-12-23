# Channabasava • Member 1
ShopSphere | HCLTech Hackathon | Day 03 | 23 December 2026

## Source discovery and profiling
I ran the Python profiling workflow on Windows and checked the results in the terminal, Excel and HTML. My assignment covered Stage 01, tasks 1–5. I preserved the original CSVs for the integration and cleaning teams.

## Implementation and results
The profiler uses Pandas to inspect six source files and compares ten raw and reference files with the manifest. It reads values as text first, so literal N/A entries remain visible during numeric checks. It reports column types, blank percentages, date formats, status variants and candidate join keys. The duplicate check compares all fields within each repeated source ID.

I verified 249 rows across six sources. The 41 website and 31 mobile rows contain 70 distinct order references. WEB1005 and MOB2005 each repeat once. PAY0005 also repeats once. All three repeats are identical. No conflicting duplicate keys appeared in the supplied data.

## Challenges and resolution
I initially ran the scripts from my Windows user directory and received Errno 2. I changed to the ShopSphere_Member1_Ready project root and reran both commands successfully. I kept unmatched references visible in the Coverage report for downstream review.

## Evidence
The profiling and validation commands passed locally. See Testing_and_Errors.md, Source_Profile.xlsx, profile.html and the screenshots folder. Member_1_Handover.md lists follow-up actions for Members 2 and 3.

## GitHub Evidence

- Contributor: Channabasava
- Member: 1
- Branch: day03/channabasava
- Commit ID: 8e76991
- Files Uploaded: 21
- Lines Added: 1,503
- Pull Request: #2
- Merge Status: Successfully merged into main
- Local Regression Testing: 10/10 Passed
- GitHub Automated Checks: Not configured

## Pull Request Link

https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/pull/2

## Final Status

Successfully completed source data discovery, profiling,
duplicate detection, reference validation, testing,
documentation and handover to Members 2 and 3.

All original datasets were preserved.
