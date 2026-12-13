"""Generates the sample corpus (fictional company "Meridian Labs") and data/access.yaml."""
from pathlib import Path
import yaml, docx
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

HERE = Path(__file__).parent
ALL = ["intern","employee","engineer","hr_manager","finance_manager","legal_counsel","executive"]
STAFF = ALL[1:]
ENG = ["engineer","executive"]
HR = ["hr_manager","executive"]
FIN = ["finance_manager","executive"]
LEGAL = ["legal_counsel","executive"]
EXEC = ["executive"]

# (doc_id, format, title, sensitivity, roles, [(heading, paragraph | table-rows)])
D = []
def doc(i, fmt, title, sens, roles, *secs): D.append((i, fmt, title, sens, roles, secs))

# HR
doc("hr_travel_policy","docx","Travel and Expense Policy","internal",ALL,
 ("Meals","Employees can claim up to $75 per day for meals while travelling. Alcohol is not reimbursable."),
 ("Lodging",[["City tier","Nightly hotel limit"],["Tier 1","$250"],["Tier 2","$180"]]),
 ("Claims","Expense claims must be submitted within 30 days of the trip. Receipts are required for any expense above $25."))
doc("hr_leave_policy","pdf","Leave Policy","internal",ALL,
 ("Annual Leave","Full-time employees receive 24 days of paid annual leave each year. Up to 8 unused days can be carried forward."),
 ("Sick Leave","Employees receive 12 days of paid sick leave each year. A medical certificate is required after 3 consecutive days."),
 ("Parental Leave",[["Leave type","Duration"],["Maternity leave","26 weeks"],["Paternity leave","4 weeks"]]))
doc("hr_remote_work","md","Remote Work Policy","internal",ALL,
 ("Eligibility","Employees may work remotely up to 3 days per week after completing probation."),
 ("Equipment","The company provides a one-time home office allowance of $400."))
doc("hr_code_of_conduct","pdf","Code of Conduct","public",ALL,
 ("Gifts","Gifts from vendors worth more than $50 must be declined or reported to Legal."),
 ("Reporting Concerns","Concerns can be reported anonymously through the ethics hotline. Retaliation against reporters is prohibited."))
doc("hr_onboarding","md","New Joiner Onboarding Guide","public",ALL,
 ("First Week","New joiners collect their laptop from the IT desk on the first day. Security awareness training must be completed within 7 days."),
 ("Probation","The probation period lasts 6 months."))
doc("hr_learning_budget","txt","Learning and Development Budget","internal",STAFF,
 ("Allowance","Each employee has an annual learning budget of $1,200 for courses, books and conferences."))
doc("hr_salary_bands","docx","Salary Bands 2026","restricted",HR,
 ("Engineering Bands",[["Level","Base salary range"],["L3","$70,000 to $90,000"],["L4","$90,000 to $120,000"],["L5","$120,000 to $155,000"]]),
 ("Increment Guidance","The merit increment pool for 2026 is 6 percent of base payroll."))
doc("hr_disciplinary","pdf","Disciplinary Procedure","confidential",HR,
 ("Stages","The disciplinary process has three stages: verbal warning, written warning and final warning."),
 ("Records","Written warnings remain on an employee file for 12 months."))

# Finance
doc("fin_q3_report","pdf","Q3 2026 Financial Report","restricted",FIN,
 ("Revenue","Q3 2026 revenue was $14.2 million, an increase of 11 percent over Q2."),
 ("Segment Revenue",[["Segment","Q3 revenue"],["Subscriptions","$10.1 million"],["Services","$4.1 million"]]),
 ("Profitability","Gross margin was 68 percent and operating loss was $0.9 million."))
doc("fin_q2_report","docx","Q2 2026 Financial Report","restricted",FIN,
 ("Revenue","Q2 2026 revenue was $12.8 million."),
 ("Cash","Cash on hand at the end of Q2 was $31 million."))
doc("fin_budget_fy27","md","FY27 Budget Plan","restricted",FIN,
 ("Headcount Budget","The FY27 plan funds 45 new hires, most of them in engineering."),
 ("Marketing Budget","The FY27 marketing budget is $3.6 million."))
doc("fin_board_forecast","pdf","Board Forecast and Runway","restricted",EXEC,
 ("Runway","The current cash runway is 22 months."),
 ("Fundraising","The board plans to open a Series C round in April 2027."))
doc("fin_procurement","md","Procurement Policy","internal",STAFF,
 ("Approval Limits",[["Purchase amount","Approver"],["Up to $5,000","Team manager"],["$5,001 to $50,000","Department head"],["Above $50,000","Chief Financial Officer"]]),
 ("Vendor Quotes","Purchases above $10,000 require three vendor quotes."))
doc("fin_invoicing","txt","Invoice and Payment Guide","internal",STAFF,
 ("Payment Terms","Vendor invoices are paid on net 45 day terms. Invoices must quote a purchase order number."))
doc("fin_corporate_card","docx","Corporate Card Rules","internal",STAFF,
 ("Limits","The standard corporate card has a monthly limit of $3,000."),
 ("Lost Cards","A lost card must be reported to the card issuer and Finance within 24 hours."))
doc("fin_audit_findings","docx","Internal Audit Findings","restricted",FIN,
 ("Findings","The audit found 7 duplicate vendor payments totalling $48,000."))

# Engineering
doc("eng_oncall","md","On-Call Handbook","internal",ENG,
 ("Rotation","The on-call rotation changes every Monday. The primary responder must acknowledge a page within 10 minutes."),
 ("Compensation","On-call engineers receive a stipend of $300 per week."))
doc("eng_incidents","docx","Incident Response Runbook","internal",ENG,
 ("Severity Levels",[["Severity","Response target"],["SEV1","15 minutes"],["SEV2","1 hour"],["SEV3","1 business day"]]),
 ("Postmortems","A blameless postmortem is due within 5 business days of a SEV1 incident."))
doc("eng_code_review","md","Code Review Standards","internal",ENG,
 ("Approvals","Every pull request needs at least 2 approvals before merging."),
 ("Size","Pull requests should stay under 400 changed lines."))
doc("eng_deployments","txt","Deployment Guide","internal",ENG,
 ("Schedule","Production deployments are frozen on Fridays after 2 pm."),
 ("Rollback","A failed release is rolled back using the previous container image."))
doc("eng_security","pdf","Information Security Standard","internal",ALL,
 ("Passwords","Passwords must be at least 14 characters long. Multi-factor authentication is mandatory for all accounts."),
 ("Devices","A lost or stolen laptop must be reported to IT Security within 1 hour."))
doc("eng_architecture","md","Platform Architecture Overview","confidential",ENG,
 ("Data Stores","The primary database is PostgreSQL with a read replica in a second region."),
 ("Recovery","The recovery point objective is 5 minutes and the recovery time objective is 2 hours."))
doc("eng_api_guidelines","docx","API Design Guidelines","internal",ENG,
 ("Versioning","Public APIs are versioned in the URL path. Deprecated versions are supported for 12 months."),
 ("Rate Limits","The default rate limit is 600 requests per minute per client."))

# Legal
doc("legal_data_retention","pdf","Data Retention Policy","internal",STAFF,
 ("Retention Periods",[["Record type","Retention period"],["Email","3 years"],["Financial records","8 years"],["Job applications","1 year"]]),
 ("Deletion","Data past its retention period is deleted each quarter."))
doc("legal_privacy","md","Customer Privacy Notice","public",ALL,
 ("Requests","Customer data access requests must be answered within 30 days."))
doc("legal_contracts","docx","Contract Signing Authority","confidential",LEGAL+["finance_manager"],
 ("Authority","Only the Chief Executive Officer and Chief Financial Officer can sign contracts worth more than $100,000."))
doc("legal_litigation","pdf","Active Litigation Summary","restricted",LEGAL,
 ("Orion Dispute","Orion Systems has filed a claim of $2.3 million alleging breach of contract."))
doc("legal_nda","txt","NDA Guidance","internal",STAFF,
 ("Term","The standard mutual non-disclosure agreement lasts 3 years."))
doc("legal_ip","md","Intellectual Property Policy","internal",STAFF,
 ("Ownership","Inventions created during employment belong to the company."),
 ("Open Source","Contributing to open source projects requires written approval from your manager and Legal."))

# Sales / executive
doc("sales_discounts","md","Discount Approval Policy","confidential",["employee","finance_manager","executive"],
 ("Thresholds","Account executives may discount up to 15 percent. Larger discounts need approval from the sales director."))
doc("sales_support_tiers","docx","Customer Support Tiers","public",ALL,
 ("Response Times",[["Plan","First response time"],["Standard","24 hours"],["Premium","4 hours"],["Enterprise","1 hour"]]))
doc("exec_acquisition","docx","Project Falcon Acquisition Memo","restricted",EXEC,
 ("Proposal","Meridian is evaluating the acquisition of Kestrel Analytics for $18 million."))
# Deliberately left out of access.yaml, so it must default to executive only.
doc("legal_draft_reorg","txt","Draft Reorganisation Note","UNDECLARED",None,
 ("Plan","The draft proposes merging the support and success teams in March 2027."))

def write(path, fmt, title, secs):
    if fmt in ("md","txt"):
        out=[f"# {title}",""]
        for h,b in secs:
            out += [f"## {h}",""]
            if isinstance(b,list):
                out += ["| "+" | ".join(b[0])+" |","|"+"---|"*len(b[0])] + ["| "+" | ".join(r)+" |" for r in b[1:]]
            else: out.append(b)
            out.append("")
        path.write_text("\n".join(out))
    elif fmt=="docx":
        d=docx.Document(); d.add_heading(title,0)
        for h,b in secs:
            d.add_heading(h,1)
            if isinstance(b,list):
                t=d.add_table(rows=len(b),cols=len(b[0])); t.style="Table Grid"
                for i,r in enumerate(b):
                    for j,v in enumerate(r): t.cell(i,j).text=v
            else: d.add_paragraph(b)
        d.save(path)
    else:
        s=getSampleStyleSheet(); story=[Paragraph(title,s["Title"])]
        for h,b in secs:
            story.append(Paragraph(h,s["Heading2"]))
            if isinstance(b,list):
                story.append(Table(b,style=TableStyle([("GRID",(0,0),(-1,-1),0.5,colors.black)])))
            else: story.append(Paragraph(b,s["BodyText"]))
        SimpleDocTemplate(str(path),invariant=1).build(story)

if __name__=="__main__":
    access={}
    for i,fmt,title,sens,roles,secs in D:
        dept=i.split("_")[0]; dept={"fin":"finance","eng":"engineering","exec":"executive"}.get(dept,dept)
        folder=HERE/"docs"/dept; folder.mkdir(parents=True,exist_ok=True)
        write(folder/f"{i}.{fmt}",fmt,title,secs)
        if roles: access[i]={"department":dept,"sensitivity":sens,"allowed_roles":roles}
    (HERE/"access.yaml").write_text(yaml.safe_dump(access,sort_keys=False,default_flow_style=None))
    print(len(D),"documents,",len(access),"with declared access rules")
