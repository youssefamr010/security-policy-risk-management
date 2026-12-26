# NileCare Clinics: Cybersecurity Governance, Risk and Access Control

A university team project (three students) for a Cybersecurity Governance course: a case study of a
fictional two-clinic healthcare provider in Giza. **All organisations, people, data and budgets are fictional.**

My lead area: governance and policy (Youssef Amr).

## Contents
| Folder | What is inside |
|---|---|
| `01_Business_and_Assets` | Data flow diagram |
| `02_Risks_and_Decisions` | Risk workbook, decision trees, Monte Carlo and budget charts, synthetic clinic data |
| `03_Policies_and_Compliance` | Governance pack: three policies and a standard operating procedure |
| `04_Access_and_Tests` | Access matrix, access control simulator and test evidence |
| `05_Incident_and_Awareness` | Incident pack, mock logs, detection rules, Arabic awareness poster |
| `06_Final_Report` | [Final report (PDF)](06_Final_Report/NileCare_Final_Report.pdf) |
| `07_Presentation` | [Slide deck (PDF)](07_Presentation/NileCare_Presentation.pdf) |

## Run the code
```bash
cd 02_Risks_and_Decisions && python3 risk_model.py
cd ../04_Access_and_Tests && python3 access_control_simulator.py
```
The scripts need third-party Python packages such as `numpy`.
