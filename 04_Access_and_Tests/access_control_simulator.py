"""NileCare Clinics - reference implementation of the access policy (PDP prototype).
Deny by default. RBAC permission first, then attribute rules (ABAC). All data is invented."""
import json, csv, copy

ROLES=["Receptionist","Doctor","Nurse","Lab Technician","Finance Officer","IT Administrator","Clinic Manager"]
RES=["Patient registration","Appointment schedule","Clinical notes (EMR)","Lab results","Billing and claims","Admin settings and accounts","Backups"]
# RBAC matrix: role -> resource -> set of actions
RBAC={
 "Receptionist":   {"Patient registration":{"read","create","update"},"Appointment schedule":{"read","create","update"},"Billing and claims":{"read","create"}},
 "Doctor":         {"Patient registration":{"read"},"Appointment schedule":{"read"},"Clinical notes (EMR)":{"read","create","update"},"Lab results":{"read"}},
 "Nurse":          {"Patient registration":{"read"},"Appointment schedule":{"read"},"Clinical notes (EMR)":{"read","add_vitals"},"Lab results":{"read"}},
 "Lab Technician": {"Patient registration":{"read"},"Lab results":{"read","create","update","validate"}},
 "Finance Officer":{"Patient registration":{"read"},"Appointment schedule":{"read"},"Billing and claims":{"read","create","update","approve"}},
 "IT Administrator":{"Admin settings and accounts":{"read","update","configure"},"Backups":{"read","configure","restore"}},
 "Clinic Manager":{"Patient registration":{"read","export"},"Appointment schedule":{"read"},"Billing and claims":{"read"}},
}
REFUND_LIMIT=1500
FLAGS=dict(active=True,mfa=True,assigned=True,same_clinic=True,lab_not_validated=True,four_eyes=True,admin_network=True,admin_ticket=True,refund_limit=True,breakglass_reason=True,default_deny=True)

def decide(req,flags=FLAGS):
    a=req["account"]; res=req["resource"]; act=req["action"]; ctx=req.get("ctx",{})
    if flags["active"] and a["status"]!="active": return ("DENY","account not active")
    if flags["default_deny"]:
        if act not in RBAC.get(a["role"],{}).get(res,set()):
            # break-glass exception: doctor emergency read of EMR
            if (a["role"]=="Doctor" and res=="Clinical notes (EMR)" and act=="read" and ctx.get("break_glass") and a.get("mfa") and (ctx.get("reason") or not flags["breakglass_reason"])):
                return ("ALLOW","break-glass emergency read; alert raised and logged")
            return ("DENY","role has no permission for this action")
    else:
        pass
    role=a["role"]
    # Rule 1: clinical data (EMR + lab read by clinicians) needs MFA, assignment, same clinic
    if res=="Clinical notes (EMR)" or (res=="Lab results" and role in("Doctor","Nurse")):
        if flags["mfa"] and not a["mfa"]: return ("DENY","MFA not verified")
        if flags["assigned"] and ctx.get("patient") not in a.get("assigned",[]):
            if (role=="Doctor" and res=="Clinical notes (EMR)" and act=="read" and ctx.get("break_glass") and (ctx.get("reason") or not flags["breakglass_reason"])):
                return ("ALLOW","break-glass emergency read; alert raised and logged")
            return ("DENY","patient not assigned to this user")
        if flags["same_clinic"] and ctx.get("clinic")!=a["clinic"]: return ("DENY","different clinic")
        return ("ALLOW","rule 1: active + MFA + role + assigned + same clinic")
    # Rule 2: lab result writing
    if res=="Lab results" and role=="Lab Technician":
        if act in("create","update"):
            if flags["lab_not_validated"] and ctx.get("result_status")=="Validated": return ("DENY","validated results are locked")
            if flags["mfa"] and not a["mfa"]: return ("DENY","MFA not verified")
            return ("ALLOW","rule 2: technician may enter or edit until validated")
        if act=="validate":
            if flags["four_eyes"] and ctx.get("entered_by")==a["user"]: return ("DENY","four-eyes: cannot validate own entry")
            if flags["mfa"] and not a["mfa"]: return ("DENY","MFA not verified")
            return ("ALLOW","rule 2: second technician validates")
        return ("ALLOW","read allowed for lab technician")
    # Rule 3: admin settings and backups
    if res in("Admin settings and accounts","Backups"):
        if flags["mfa"] and not a["mfa"]: return ("DENY","MFA not verified")
        if flags["admin_network"] and ctx.get("network") not in("internal","vpn"): return ("DENY","admin access only from clinic network or VPN")
        if act in("configure","update","restore") and flags["admin_ticket"] and not ctx.get("ticket_approved"): return ("DENY","no approved change ticket")
        return ("ALLOW","rule 3: active + MFA + IT role + trusted network + ticket")
    # Rule 5: bulk export of patient data is a manager-only action and needs MFA
    if act=="export":
        if flags["mfa"] and not a["mfa"]: return ("DENY","MFA not verified")
        return ("ALLOW","rule 5: bulk export by clinic manager with MFA")
    # Rule 4: refunds
    if res=="Billing and claims" and act=="approve":
        amt=ctx.get("amount",0)
        if flags["refund_limit"] and amt>REFUND_LIMIT and ctx.get("second_approver")!="Clinic Manager": return ("DENY","refund above EGP 1,500 needs Clinic Manager approval")
        return ("ALLOW","rule 4: within limit or second approval")
    # clinic scoping for reception and finance (simple ABAC)
    if role=="Receptionist" and flags["same_clinic"] and ctx.get("clinic") and ctx.get("clinic")!=a["clinic"]: return ("DENY","different clinic")
    return ("ALLOW","matrix permission")

def acct(user,role,clinic="Dokki",status="active",mfa=True,assigned=()):
    return dict(user=user,role=role,clinic=clinic,status=status,mfa=mfa,assigned=list(assigned))

# ---- test cases: expected results written from the policy text BEFORE running the code ----
T=[]
def t(i,rule,desc,account,res,act,ctx,exp): T.append(dict(id=i,rule=rule,desc=desc,req=dict(account=account,resource=res,action=act,ctx=ctx),expected=exp))
D1=acct("dr.amira","Doctor","Dokki",assigned=["P-1001"]); N1=acct("nr.hala","Nurse","Haram",assigned=["P-2001"])
t("T01","Rule 1 EMR","Active doctor, MFA, assigned patient, same clinic reads EMR",D1,"Clinical notes (EMR)","read",dict(patient="P-1001",clinic="Dokki"),"ALLOW")
t("T02","Rule 1 EMR","Active doctor, MFA, patient NOT assigned",D1,"Clinical notes (EMR)","read",dict(patient="P-1999",clinic="Dokki"),"DENY")
t("T03","Rule 1 EMR","Inactive (left-company) doctor account with correct role and assignment",acct("dr.old","Doctor","Dokki","inactive",True,["P-1001"]),"Clinical notes (EMR)","read",dict(patient="P-1001",clinic="Dokki"),"DENY")
t("T04","Rule 1 EMR","Doctor without MFA verification",acct("dr.nomfa","Doctor","Dokki",mfa=False,assigned=["P-1001"]),"Clinical notes (EMR)","read",dict(patient="P-1001",clinic="Dokki"),"DENY")
t("T05","Rule 1 EMR","Receptionist (wrong role) tries to read clinical notes",acct("rec.mona","Receptionist","Dokki"),"Clinical notes (EMR)","read",dict(patient="P-1001",clinic="Dokki"),"DENY")
t("T06","Rule 1 EMR","Nurse at Haram opens a Dokki patient (different clinic) even though assigned",acct("nr.hala","Nurse","Haram",assigned=["P-1001"]),"Clinical notes (EMR)","read",dict(patient="P-1001",clinic="Dokki"),"DENY")
t("T07","Rule 1 EMR","Nurse adds vitals for assigned patient at own clinic",N1,"Clinical notes (EMR)","add_vitals",dict(patient="P-2001",clinic="Haram"),"ALLOW")
t("T08","Rule 1 EMR","Nurse tries to edit diagnosis (update) of assigned patient",N1,"Clinical notes (EMR)","update",dict(patient="P-2001",clinic="Haram"),"DENY")
t("T09","Break-glass","Doctor emergency read of unassigned patient with reason and MFA",D1,"Clinical notes (EMR)","read",dict(patient="P-1999",clinic="Dokki",break_glass=True,reason="Unconscious patient in waiting room"),"ALLOW")
t("T10","Break-glass","Same emergency read but no reason entered",D1,"Clinical notes (EMR)","read",dict(patient="P-1999",clinic="Dokki",break_glass=True),"DENY")
L1=acct("lab.sara","Lab Technician","Dokki"); L2=acct("lab.omar","Lab Technician","Dokki")
t("T11","Rule 2 Lab","Technician enters a new unvalidated result",L1,"Lab results","create",dict(result_status="Pending"),"ALLOW")
t("T12","Rule 2 Lab","Technician edits a result that is already validated",L1,"Lab results","update",dict(result_status="Validated"),"DENY")
t("T13","Rule 2 Lab","Technician validates own entry (four-eyes rule)",L1,"Lab results","validate",dict(result_status="Entered",entered_by="lab.sara"),"DENY")
t("T14","Rule 2 Lab","Second technician validates colleague's entry",L2,"Lab results","validate",dict(result_status="Entered",entered_by="lab.sara"),"ALLOW")
t("T15","Rule 2 Lab","Receptionist tries to create a lab result",acct("rec.mona","Receptionist"),"Lab results","create",dict(result_status="Pending"),"DENY")
t("T16","Rule 2 Lab","Doctor tries to edit a lab result",D1,"Lab results","update",dict(result_status="Entered"),"DENY")
A1=acct("it.karim","IT Administrator","Dokki")
t("T17","Rule 3 Admin","IT admin, MFA, VPN, approved ticket changes settings",A1,"Admin settings and accounts","configure",dict(network="vpn",ticket_approved=True),"ALLOW")
t("T18","Rule 3 Admin","IT admin from public internet (no VPN)",A1,"Admin settings and accounts","configure",dict(network="external",ticket_approved=True),"DENY")
t("T19","Rule 3 Admin","IT admin on clinic LAN but no approved ticket",A1,"Admin settings and accounts","configure",dict(network="internal",ticket_approved=False),"DENY")
t("T20","Rule 3 Admin","IT admin without MFA",acct("it.karim","IT Administrator","Dokki",mfa=False),"Admin settings and accounts","configure",dict(network="internal",ticket_approved=True),"DENY")
t("T21","Rule 3 Admin","IT admin tries to read clinical notes (separation of duties)",A1,"Clinical notes (EMR)","read",dict(patient="P-1001",clinic="Dokki"),"DENY")
t("T22","Rule 3 Admin","IT admin restores a backup with approved ticket from clinic LAN",A1,"Backups","restore",dict(network="internal",ticket_approved=True),"ALLOW")
F1=acct("fin.nour","Finance Officer","Dokki")
t("T23","Rule 4 Refund","Finance officer approves refund EGP 900",F1,"Billing and claims","approve",dict(amount=900),"ALLOW")
t("T24","Rule 4 Refund","Finance officer approves refund EGP 4,000 without second approver",F1,"Billing and claims","approve",dict(amount=4000),"DENY")
t("T25","Rule 4 Refund","Finance officer approves refund EGP 4,000 with Clinic Manager approval",F1,"Billing and claims","approve",dict(amount=4000,second_approver="Clinic Manager"),"ALLOW")
t("T26","Matrix","Receptionist creates an appointment at own clinic",acct("rec.mona","Receptionist","Dokki"),"Appointment schedule","create",dict(clinic="Dokki"),"ALLOW")
t("T27","Matrix","Finance officer tries to read lab results",F1,"Lab results","read",{},"DENY")
t("T28","Matrix","Receptionist tries to open admin settings",acct("rec.mona","Receptionist"),"Admin settings and accounts","read",dict(network="internal"),"DENY")

t("T29","Rule 5 Export","Receptionist exports 1,340 patient records (the stolen-account scenario)",acct("rec.nadia","Receptionist","Dokki"),"Patient registration","export",dict(clinic="Dokki",records=1340),"DENY")
t("T30","Rule 5 Export","Clinic manager with MFA exports 120 records for an insurer audit",acct("mgr.hana","Clinic Manager","Dokki"),"Patient registration","export",dict(clinic="Dokki",records=120),"ALLOW")
t("T31","Rule 5 Export","Clinic manager without MFA tries the same export",acct("mgr.hana","Clinic Manager","Dokki",mfa=False),"Patient registration","export",dict(clinic="Dokki",records=120),"DENY")

def run(flags=FLAGS):
    out=[]
    for c in T:
        d,why=decide(c["req"],flags)
        out.append(dict(id=c["id"],rule=c["rule"],desc=c["desc"],expected=c["expected"],actual=d,reason=why,result="PASS" if d==c["expected"] else "FAIL"))
    return out
base=run()
# mutation testing: switch one safeguard off at a time; a good test suite should FAIL at least one test
muts=[]
for k in ["active","mfa","assigned","same_clinic","lab_not_validated","four_eyes","admin_network","admin_ticket","refund_limit","breakglass_reason","default_deny"]:
    f=dict(FLAGS); f[k]=False
    # breakglass_log: reason requirement removal
    r=run(f); failed=[x["id"] for x in r if x["result"]=="FAIL"]
    muts.append(dict(flag=k,killed=len(failed)>0,failed=failed))
res=dict(tests=base,passed=sum(x["result"]=="PASS" for x in base),total=len(base),mutants=muts,
         killed=sum(m["killed"] for m in muts),n_mut=len(muts))
json.dump(res,open("tests.json","w"),indent=1)
# matrix export
json.dump(dict(roles=ROLES,res=RES,rbac={r:{k:sorted(v) for k,v in d.items()} for r,d in RBAC.items()}),open("rbac.json","w"),indent=1)
with open("access_test_results.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["id","rule","description","expected","actual","reason","result"])
    for x in base: w.writerow([x["id"],x["rule"],x["desc"],x["expected"],x["actual"],x["reason"],x["result"]])
print("passed",res["passed"],"/",res["total"],"| mutants killed",res["killed"],"/",res["n_mut"])
for x in base:
    if x["result"]!="PASS": print("FAIL",x)
for m in muts: print(m)
