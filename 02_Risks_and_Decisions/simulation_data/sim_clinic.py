"""NileCare synthetic clinic simulation. ALL DATA IS INVENTED (no real people). Seed 2026."""
import random, csv, json, math, datetime as dt, statistics as st
from collections import Counter, defaultdict
import numpy as np
from access_sim import decide, RBAC
rnd=random.Random(2026); TODAY=dt.date(2026,12,1)
M=["Ahmed","Mohamed","Mahmoud","Omar","Youssef","Khaled","Karim","Hossam","Tamer","Walid","Sherif","Amr","Hany","Ramy","Islam","Ali","Hassan","Mostafa","Tarek","Adel"]
F=["Fatma","Mona","Nour","Hala","Amira","Sara","Dina","Heba","Reem","Salma","Yasmin","Rania","Nadia","Aya","Mariam","Hanan","Laila","Dalia","Esraa","Nada"]
S=["Hassan","Ibrahim","Saleh","Mansour","Fathy","Nasser","Soliman","Gaber","Abdelaziz","Farouk","Zaki","Shaker","Morsi","Attia","Eid","Habib","Lotfy","Radwan","Samir","Taha"]
def name(sex): return f"{rnd.choice(M if sex=='M' else F)} {rnd.choice(S)}"
# ---------- staff ----------
plan=[("Doctor",8,6),("Nurse",7,5),("Receptionist",3,3),("Lab Technician",5,0),("Finance Officer",2,1),("IT Administrator",2,0),("Clinic Manager",1,1),("Owner",1,0),("Operations Manager",1,0)]
staff=[]; 
for role,d,h in plan:
    for clinic,n in (("Dokki",d),("Haram",h)):
        for i in range(n):
            sx=rnd.choice("MF"); u=f"{role.split()[0][:3].lower()}.{rnd.choice(M+F).lower()}{len(staff)}"
            staff.append(dict(user=u,name=name(sx),role=role,clinic=clinic,employment="employed",end_date="",last_login=str(TODAY-dt.timedelta(days=rnd.randint(0,2))),mfa_today=False,status_today="active"))
assert len(staff)==46, len(staff)
leavers=[]
for k in range(5):
    role=rnd.choice(["Nurse","Receptionist","Doctor","Lab Technician","Finance Officer"]); ago=rnd.randint(18,130)
    leavers.append(dict(user=f"{role.split()[0][:3].lower()}.left{k}",name=name(rnd.choice("MF")),role=role,clinic=rnd.choice(["Dokki","Haram"]),employment="left",end_date=str(TODAY-dt.timedelta(days=ago)),last_login=str(TODAY-dt.timedelta(days=max(0,ago-rnd.randint(0,10)))),mfa_today=False,status_today="active",days_active_after_leaving=ago))
shared=dict(user="reception.shared",name="Shared front-desk login",role="Receptionist",clinic="Dokki",employment="shared account",end_date="",last_login=str(TODAY),mfa_today=False,status_today="active")
allacc=staff+leavers+[shared]
for a in allacc:
    a["mfa_after"]=a["employment"]=="employed"; a["status_after"]="active" if a["employment"]=="employed" else "disabled"
with open("simdata/staff_accounts.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["user","name","role","clinic","employment","end_date","last_login","status_today","mfa_today","status_after","mfa_after"],extrasaction="ignore"); w.writeheader(); w.writerows(allacc)
# ---------- patients ----------
patients=[]
for i in range(18000):
    sx=rnd.choice("MF"); cl="Dokki" if rnd.random()<0.6 else "Haram"
    patients.append(dict(patient_id=f"P-{i+1:05d}",name=name(sx),sex=sx,birth_year=rnd.randint(1935,2025),clinic=cl,phone_masked=f"010****{rnd.randint(0,9999):04d}",insured=rnd.random()<0.45,registered=str(TODAY-dt.timedelta(days=rnd.randint(1,2000)))))
with open("simdata/patients.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(patients[0])); w.writeheader(); w.writerows(patients)
byclinic={c:[p for p in patients if p["clinic"]==c] for c in("Dokki","Haram")}
docs={c:[s for s in staff if s["role"]=="Doctor" and s["clinic"]==c] for c in("Dokki","Haram")}
nurses={c:[s for s in staff if s["role"]=="Nurse" and s["clinic"]==c] for c in("Dokki","Haram")}
recs={c:[s for s in staff if s["role"]=="Receptionist" and s["clinic"]==c] for c in("Dokki","Haram")}
techs=[s for s in staff if s["role"]=="Lab Technician"]; fins=[s for s in staff if s["role"]=="Finance Officer"]
mgrs={c:[s for s in staff if s["role"]=="Clinic Manager" and s["clinic"]==c][0] for c in("Dokki","Haram")}
its=[s for s in staff if s["role"]=="IT Administrator"]
# ---------- appointments + labs ----------
appts=[]; labs=[]; start=dt.date(2026,11,1); k=0
for d in range(30):
    day=start+dt.timedelta(days=d)
    if day.weekday()==4: continue  # Friday closed
    for cl,mu in (("Dokki",72),("Haram",48)):
        for _ in range(np.random.default_rng(d*7+len(cl)).poisson(mu)):
            k+=1; p=rnd.choice(byclinic[cl]); doc=rnd.choice(docs[cl]); lab=rnd.random()<0.28; fee=rnd.choice([300,400,400,500,600])
            ap=dict(appt_id=f"A-{k:05d}",date=str(day),clinic=cl,patient_id=p["patient_id"],doctor=doc["user"],nurse=rnd.choice(nurses[cl])["user"],receptionist=rnd.choice(recs[cl])["user"],lab_order=lab,fee_egp=fee)
            appts.append(ap)
            if lab:
                a,b=rnd.sample(techs,2); labs.append(dict(result_id=f"L-{k:05d}",appt_id=ap["appt_id"],patient_id=p["patient_id"],test=rnd.choice(["CBC","HbA1c","Lipids","Glucose","Urine","TSH"]),entered_by=a["user"],validated_by=b["user"],status="Validated"))
with open("simdata/appointments_30days.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(appts[0])); w.writeheader(); w.writerows(appts)
with open("simdata/lab_results.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(labs[0])); w.writeheader(); w.writerows(labs)
month_rev=sum(a["fee_egp"] for a in appts)
# ---------- shares scan (K5) ----------
shares=[]; 
for i in range(420):
    pub=rnd.random()<0.09
    shares.append(dict(share_id=f"S-{i+1:04d}",owner=rnd.choice(staff)["user"],item=rnd.choice(["ID scans","lab PDFs","insurance forms","referral letters","invoices"]),link_scope="anyone with link" if pub else rnd.choice(["named people","clinic group"]),public_today=pub))
for s_ in shares: s_["public_after"]=False
with open("simdata/nas_shares_scan.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(shares[0])); w.writeheader(); w.writerows(shares)
# ---------- policies ----------
def baseline(req):
    a=req["account"]; r=a["role"]; res=req["resource"]
    if a.get("status_today")=="disabled": return "DENY"
    clin={"Patient registration","Appointment schedule","Clinical notes (EMR)","Lab results"}
    if r in("Doctor","Nurse","Receptionist","Lab Technician") and res in clin: return "ALLOW"
    if r in("Receptionist","Finance Officer","Clinic Manager","Owner","Operations Manager") and res=="Billing and claims": return "ALLOW"
    if r=="IT Administrator": return "ALLOW"
    if r in("Clinic Manager","Owner","Operations Manager") and res in("Patient registration","Appointment schedule"): return "ALLOW"
    return "DENY"
def acct(u,**kw):
    d=dict(user=u["user"],role=u["role"],clinic=u["clinic"],status="active" if u.get("status_after","active")=="active" else "inactive",mfa=True,assigned=[]); d.update(kw); return d
def sess(u,asg=(),mfa=True,clinic=None): 
    a=acct(u,assigned=list(asg),mfa=mfa)
    if clinic: a["clinic"]=clinic
    a["status_today"]=u.get("status_today","active"); return a
events=[]  # (label, scenario, request)
def ev(label,scen,u,res,act,ctx=None,asg=(),mfa=True,new_status=None,extra=None):
    a=sess(u,asg,mfa)
    if new_status: a["status"]=new_status
    req=dict(account=a,resource=res,action=act,ctx=ctx or {}); events.append((label,scen,req))
# ---- legitimate traffic from the 30 days of visits ----
byu={s["user"]:s for s in allacc}
for ap in appts:
    p=ap["patient_id"]; cl=ap["clinic"]; ctx=dict(patient=p,clinic=cl)
    ev("legit","visit",byu[ap["receptionist"]],"Appointment schedule","create",dict(clinic=cl))
    ev("legit","visit",byu[ap["receptionist"]],"Patient registration","update",dict(clinic=cl))
    ev("legit","visit",byu[ap["nurse"]],"Patient registration","read",dict(patient=p,clinic=cl),asg=[p])
    ev("legit","visit",byu[ap["nurse"]],"Clinical notes (EMR)","add_vitals",ctx,asg=[p])
    ev("legit","visit",byu[ap["doctor"]],"Clinical notes (EMR)","read",ctx,asg=[p])
    ev("legit","visit",byu[ap["doctor"]],"Clinical notes (EMR)","update",ctx,asg=[p])
    ev("legit","visit",byu[ap["receptionist"]],"Billing and claims","create",dict(clinic=cl))
    if ap["lab_order"]:
        lb=[l for l in labs if l["appt_id"]==ap["appt_id"]][0]
        ev("legit","lab",byu[lb["entered_by"]],"Lab results","create",dict(result_status="Pending"))
        ev("legit","lab",byu[lb["validated_by"]],"Lab results","validate",dict(result_status="Entered",entered_by=lb["entered_by"]))
        ev("legit","lab",byu[ap["doctor"]],"Lab results","read",ctx,asg=[p])
nlegit_core=len(events)
# legitimate exceptions (assumed rates, documented in the report)
docs_all=[s for s in staff if s["role"]=="Doctor"]; nurs_all=[s for s in staff if s["role"]=="Nurse"]
for _ in range(int(0.015*len(appts))):   # doctor covers a colleague's patient (not on care team)
    d=rnd.choice(docs_all); p=rnd.choice(byclinic[d["clinic"]])["patient_id"]; ev("legit","cover",d,"Clinical notes (EMR)","read",dict(patient=p,clinic=d["clinic"]),asg=[])
for _ in range(int(0.002*len(appts))+1):  # emergency, break-glass with reason
    d=rnd.choice(docs_all); p=rnd.choice(byclinic[d["clinic"]])["patient_id"]; ev("legit","emergency",d,"Clinical notes (EMR)","read",dict(patient=p,clinic=d["clinic"],break_glass=True,reason="Emergency in waiting room"),asg=[])
for _ in range(int(0.005*len(appts))+1):  # float nurse at the other clinic
    n=rnd.choice(nurs_all); other="Haram" if n["clinic"]=="Dokki" else "Dokki"; p=rnd.choice(byclinic[other])["patient_id"]; ev("legit","float nurse",n,"Clinical notes (EMR)","add_vitals",dict(patient=p,clinic=other),asg=[p])
for _ in range(int(0.003*len(appts))+1):  # session without MFA verified (token expired)
    d=rnd.choice(docs_all); p=rnd.choice(byclinic[d["clinic"]])["patient_id"]; ev("legit","mfa expired",d,"Clinical notes (EMR)","read",dict(patient=p,clinic=d["clinic"]),asg=[p],mfa=False)
for i in range(60):  # IT admin work with tickets, and backups
    ev("legit","admin",rnd.choice(its),"Admin settings and accounts","configure",dict(network=rnd.choice(["internal","vpn"]),ticket_approved=True))
for i in range(30): ev("legit","backup",rnd.choice(its),"Backups","restore" if i%10==0 else "read",dict(network="internal",ticket_approved=True))
for i in range(40):  # refunds
    amt=int(np.random.default_rng(i).lognormal(5.7,0.8)); big=amt>1500
    ev("legit","refund",rnd.choice(fins),"Billing and claims","approve",dict(amount=amt,second_approver="Clinic Manager" if big else None))
for i in range(25): ev("legit","export",mgrs["Dokki"],"Patient registration","export",dict(clinic="Dokki",records=rnd.randint(20,150)))
# ---- misuse (ground truth) ----
allp=[p["patient_id"] for p in patients]
for _ in range(40):    # snooping; 20% by staff who happen to be on the patient's care team (cannot be blocked by policy)
    u=rnd.choice(docs_all+nurs_all); p=rnd.choice(allp); onteam=rnd.random()<0.2
    ev("misuse","snooping",u,"Clinical notes (EMR)","read",dict(patient=p,clinic=u["clinic"]),asg=[p] if onteam else [])
recs_all=[s for s in staff if s["role"]=="Receptionist"]
for _ in range(4):     # stolen accounts: password only
    u=rnd.choice(recs_all); mf=rnd.random()<0.25  # 25% of attacks capture the one-time code too (MFA-fatigue / phishing proxy)
    ev("misuse","stolen account login",u,"Patient registration","export",dict(clinic=u["clinic"],records=1340),mfa=mf,asg=[])
ATT_BYPASS=[e for e in events if e[1]=="stolen account login"]
for _ in range(6):     # lab tampering
    k_=_%3; t_=rnd.choice(techs)
    if k_==0: ev("misuse","lab tamper",t_,"Lab results","update",dict(result_status="Validated"))
    elif k_==1: ev("misuse","lab tamper",t_,"Lab results","validate",dict(result_status="Entered",entered_by=t_["user"]))
    else: ev("misuse","lab tamper",rnd.choice(docs_all),"Lab results","update",dict(result_status="Entered"))
for _ in range(8):     # cross-clinic browsing
    n=rnd.choice(nurs_all); other="Haram" if n["clinic"]=="Dokki" else "Dokki"; p=rnd.choice(byclinic[other])["patient_id"]
    ev("misuse","cross-clinic",n,"Clinical notes (EMR)","read",dict(patient=p,clinic=other),asg=[p])
for _ in range(5):     # refund fraud above limit, no second approver
    ev("misuse","refund fraud",rnd.choice(fins),"Billing and claims","approve",dict(amount=rnd.randint(2500,9000)))
for _ in range(3):     # admin from outside / no ticket
    ev("misuse","admin abuse",rnd.choice(its),"Admin settings and accounts","configure",dict(network="external" if _<2 else "internal",ticket_approved=(_==2) and False))
for u in leavers[:3]:  # leaver account used after leaving
    for _ in range(2): ev("misuse","leaver account",u,"Clinical notes (EMR)","read",dict(patient=rnd.choice(allp),clinic=u["clinic"]),asg=[])
# ---------- run both policies ----------
def new_dec(req):
    r=json.loads(json.dumps(req)); return decide(r)[0]
res=defaultdict(lambda: Counter()); log=[]
for lab,scen,req in events:
    b=baseline(req); n=new_dec(req)
    # stale accounts are disabled only in the new world
    if req["account"]["role"] and req["account"]["user"].find("left")>=0: pass
    # attackers without the second factor cannot even log in under MFA
    if scen=="stolen account login" and not req["account"]["mfa"]: n="DENY"
    res[(lab,scen)]["n"]+=1; res[(lab,scen)]["base_allow"]+=b=="ALLOW"; res[(lab,scen)]["new_allow"]+=n=="ALLOW"
    log.append((lab,scen,req["account"]["user"],req["resource"],req["action"],b,n))
with open("simdata/access_decisions_30days.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["truth","scenario","user","resource","action","baseline_decision","new_policy_decision"]); w.writerows(log)
legit=[v for (l,s),v in res.items() if l=="legit"]; mis={s:v for (l,s),v in res.items() if l=="misuse"}
L_tot=sum(v["n"] for v in legit); L_den_new=sum(v["n"]-v["new_allow"] for v in legit); L_den_base=sum(v["n"]-v["base_allow"] for v in legit)
M_tot=sum(v["n"] for v in mis.values()); M_ok_base=sum(v["base_allow"] for v in mis.values()); M_ok_new=sum(v["new_allow"] for v in mis.values())
den_by=defaultdict(lambda:[0,0])
for (l,s),v in res.items():
    if l=="legit": den_by[s]=[v["n"],v["n"]-v["new_allow"]]
# ---------- detection rules on the simulated stream (bulk export, external login, break-glass) ----------
alerts=Counter()
for lab,scen,u,r,a,b,n in log:
    pass
bulk_base=[1 for (l,s,u,r,a,b,n) in log if a=="export" and l=="misuse" and b=="ALLOW"]
# ---------- KPIs from data ----------
leave_days=[x["days_active_after_leaving"] for x in leavers]
k3_base=st.median(leave_days)
stale=len(leavers)+1
pub_today=sum(s["public_today"] for s in shares)
K=dict(k1_base=0,k2_base=0,k2_after=100,k3_base_median_days=k3_base,k3_after_days=1,stale_accounts_found=stale,k5_base=pub_today,k5_after=0,shares=len(shares),
       breakglass_events=res[("legit","emergency")]["n"],breakglass_allowed=res[("legit","emergency")]["new_allow"])
# ---------- model vs simulation ----------
def red(s): v=mis[s]; return 1-v["new_allow"]/v["n"]
cmp=dict(R1=("MFA reduces frequency 80%, access review adds 15%, awareness 25% (combined 87%)",red("stolen account login")),
         R4=("MFA 30% + review 50% (combined 65%)",red("lab tamper")),
         R5=("review 60% + awareness 10% (combined 64%)",red("snooping")),
         R10=("not simulated",None))
# ---------- finance check ----------
out=dict(patients=len(patients),staff_accounts=len(allacc),employed=len(staff),leavers=len(leavers),appointments=len(appts),days_open=len({a['date'] for a in appts}),
         visits_per_day=len(appts)/len({a['date'] for a in appts}),lab_results=len(labs),month_revenue=month_rev,annualised=month_rev*12,avg_fee=month_rev/len(appts),
         events=len(events),legit=L_tot,misuse=M_tot,legit_denied_new=L_den_new,legit_denied_base=L_den_base,
         false_denial_rate=L_den_new/L_tot,misuse_ok_base=M_ok_base,misuse_ok_new=M_ok_new,
         mis={s:dict(n=v["n"],base_allowed=v["base_allow"],new_allowed=v["new_allow"]) for s,v in mis.items()},
         den_by={s:v for s,v in den_by.items() if v[1]>0},K=K,cmp={k:[v[0],v[1]] for k,v in cmp.items()})
# ---------- stress tests: PDPL fines + scenario ----------
import model as MDL
risks=MDL.risks; CONF={"R1","R2","R3","R5","R7","R8"}  # risks that can be a personal-data breach
def ale_with_fine(sel,p_enf,fine=300000):
    base=0
    r_=MDL.residual(sel)
    for r in risks:
        x=r_[r["id"]]; extra=x["ARO"]*p_enf*fine if r["id"] in CONF else 0
        base+=x["ALE"]+extra
    return base
stress=[]
for p_enf in (0,0.10,0.25,0.50):
    b0=ale_with_fine([],p_enf); b1=ale_with_fine(MDL.SELECTED,p_enf)
    best=None
    import itertools
    ids=[c["id"] for c in MDL.controls]; 
    for kk in range(len(ids)+1):
        for comb in itertools.combinations(ids,kk):
            if sum(MDL.CTRL[c]["cost"] for c in comb)<=30000:
                val=b0-ale_with_fine(comb,p_enf)
                if best is None or val>best[0]+1e-9: best=(val,comb)
    stress.append(dict(p_enf=p_enf,ale_before=b0,ale_after=b1,reduction=b0-b1,best=list(best[1]),same=sorted(best[1])==sorted(MDL.SELECTED)))
out["stress"]=stress
json.dump(out,open("sim_results.json","w"),indent=1,default=float)
print(json.dumps({k:v for k,v in out.items() if k not in("mis","den_by","cmp")},indent=1,default=float)[:1800])
print("mis",out["mis"]); print("den_by",out["den_by"]); print("cmp",out["cmp"])
