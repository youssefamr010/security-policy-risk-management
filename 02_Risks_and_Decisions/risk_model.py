import json, math, itertools, random
import numpy as np

# ---------------- Scales ----------------
LIK = {1:("Rare",0.05),2:("Unlikely",0.2),3:("Possible",0.5),4:("Likely",1.0),5:("Almost certain",2.0)}  # events / year
IMP_DEF = {1:"< EGP 10k, no personal data",2:"EGP 10-50k or 1-10 records",3:"EGP 50-100k or 10-100 records",
           4:"EGP 100-200k or 100-1,000 records",5:"> EGP 200k, > 1,000 records, or patient harm"}
def level(score):
    return "Low" if score<=5 else "Medium" if score<=11 else "High" if score<=19 else "Critical"

# ---------------- Assets ----------------
assets = [
 dict(id="A1",name="Electronic medical records (EMR) and clinical notes",owner="Medical Director",C="H",I="H",A="H",value=1500000,
      why="Diagnoses, prescriptions, history; wrong or exposed data harms patients (cloud CMS)"),
 dict(id="A2",name="Patient registration, insurance and billing records (NAS + CMS)",owner="Reception Supervisor",C="H",I="H",A="M",value=800000,
      why="National ID scans, phone numbers, insurance cards, invoices"),
 dict(id="A3",name="Lab results and Lab Information System (LIS) server",owner="Lab Manager",C="H",I="H",A="H",value=900000,
      why="Wrong or lost results change treatment; on-premise server at Dokki"),
 dict(id="A4",name="Appointment and scheduling service (cloud CMS)",owner="Operations Manager",C="M",I="M",A="H",value=480000,
      why="Clinics cannot run without the schedule (about 120 visits per day)"),
 dict(id="A5",name="Staff login accounts and credentials",owner="IT Administrator",C="H",I="H",A="H",value=600000,
      why="One stolen account opens EMR, lab and billing"),
 dict(id="A6",name="Backup files (NAS copy, USB disk, weekly cloud copy)",owner="IT Administrator",C="H",I="H",A="H",value=1000000,
      why="Only way to recover after ransomware or deletion"),
 dict(id="A7",name="Patient booking website and WhatsApp Business channel",owner="Marketing / IT",C="M",I="H",A="M",value=400000,
      why="Public entry point; holds names, phones, appointment reasons"),
 dict(id="A8",name="Clinic network (LAN, Wi-Fi, inter-clinic VPN)",owner="IT Administrator",C="M",I="H",A="H",value=400000,
      why="Carries all traffic; flat Wi-Fi shared by staff and guests"),
 dict(id="A9",name="Staff laptops, tablets and reception workstations",owner="IT Administrator",C="M",I="M",A="M",value=450000,
      why="Cache patient data; can be lost, stolen or infected"),
]
AV = {a["id"]:a["value"] for a in assets}

# ---------------- Risks ----------------
risks = [
 dict(id="R1",asset="A1",enab="A5",threat="Phishing / password guessing / reused password",weakness="No multi-factor login; shared front-desk passwords",
      impact_txt="Attacker reads or exports patient records; PDPL breach notice; loss of trust",L=4,I=5,EF=0.08,owner="IT Administrator",
      stmt="Stolen staff credentials may let an attacker open the EMR and export patient records because no second login factor exists."),
 dict(id="R2",asset="A3",enab="A6",threat="Ransomware via email attachment or exposed service",weakness="Flat network; backups on a disk that stays plugged in",
      impact_txt="LIS and NAS encrypted; about 4 days of disruption",L=3,I=5,EF=0.25,owner="IT Administrator",
      stmt="Ransomware may encrypt the LIS server and NAS and the always-connected backup disk, stopping lab work and visits for days."),
 dict(id="R3",asset="A2",enab="A5",threat="Staff share scans through public links or personal WhatsApp",weakness="'Anyone with the link' sharing allowed; no sharing rules",
      impact_txt="ID cards and results visible to unauthorized people",L=4,I=4,EF=0.10,owner="Reception Supervisor",
      stmt="A public file link may expose patient ID scans and lab reports to unauthorized people because sharing settings are unrestricted."),
 dict(id="R4",asset="A3",enab="A5",threat="Insider edit or wrong-patient release of a result",weakness="Technicians and doctors share roles; no second-person validation",
      impact_txt="Wrong treatment decision; patient harm; legal claim",L=2,I=5,EF=0.12,owner="Lab Manager",
      stmt="A lab result may be altered or released to the wrong patient because roles overlap and nobody validates entries."),
 dict(id="R5",asset="A1",enab="A5",threat="Curious or malicious employee browsing records",weakness="No access-log review; stale and over-broad permissions",
      impact_txt="Private records of relatives, VIPs or colleagues viewed",L=4,I=3,EF=0.03,owner="Clinic Manager",
      stmt="Employees may browse records they have no care need to see because permissions are broad and access logs are never reviewed."),
 dict(id="R6",asset="A6",enab="A3",threat="Disk failure, corrupt backup or untested restore",weakness="Restore never tested; single USB disk",
      impact_txt="Long outage and permanent loss of NAS and LIS data",L=3,I=4,EF=0.15,owner="IT Administrator",
      stmt="Backups may fail to restore when needed because they are never tested and rely on one disk."),
 dict(id="R7",asset="A7",enab="A5",threat="Web attack on booking site (access-control flaw, outdated plugin)",weakness="Plugins not patched; weak admin login; no scanning",
      impact_txt="Appointment data leaked or site defaced",L=3,I=4,EF=0.30,owner="Marketing / IT",
      stmt="A flaw in an outdated booking plugin may expose patient appointment data because the site is not patched or scanned."),
 dict(id="R8",asset="A9",enab="A1",threat="Lost or stolen laptop or tablet",weakness="Disks not encrypted; no screen lock or remote wipe",
      impact_txt="Cached patient data readable by finder or thief",L=3,I=3,EF=0.08,owner="IT Administrator",
      stmt="A lost clinician device may expose cached patient data because disks are unencrypted and no remote wipe exists."),
 dict(id="R9",asset="A4",enab="A1",threat="Cloud CMS vendor outage or breach",weakness="No SLA review, no export copy, no exit plan",
      impact_txt="Clinics cannot book or open records for days",L=2,I=4,EF=0.35,owner="Operations Manager",
      stmt="A CMS vendor outage or breach may halt booking and records because the contract has no recovery commitments."),
 dict(id="R10",asset="A8",enab="A9",threat="Rogue device or guest on flat Wi-Fi reaches reception PCs and NAS",weakness="Staff and guest Wi-Fi share one network",
      impact_txt="Eavesdropping, lateral movement, ransomware spread",L=3,I=3,EF=0.20,owner="IT Administrator",
      stmt="A guest or rogue device on the flat Wi-Fi may reach reception PCs and the NAS because the network is not segmented."),
]
for r in risks:
    r["score"]=r["L"]*r["I"]; r["level"]=level(r["score"]); r["AV"]=AV[r["asset"]]
    r["SLE"]=r["AV"]*r["EF"]; r["ARO"]=LIK[r["L"]][1]; r["ALE"]=r["SLE"]*r["ARO"]
    r["P1"]=1-math.exp(-r["ARO"])
RISK = {r["id"]:r for r in risks}

# ---------------- Controls ----------------
# effects: risk -> (frequency reduction, impact reduction)
controls = [
 dict(id="C1",name="Multi-factor login for all staff + password-manager rule",cost=6000,eff={"R1":(0.80,0),"R4":(0.30,0)},
      detail="Authenticator-app MFA for 46 staff, 4 hardware keys for admins, setup and training"),
 dict(id="C2",name="Offline backup rotation + monthly restore test",cost=9000,eff={"R2":(0,0.60),"R6":(0.70,0.30)},
      detail="3 rotated disks, immutable cloud copy for 12 months, test labour"),
 dict(id="C3",name="Role clean-up, monthly access review and log review",cost=3000,eff={"R5":(0.60,0),"R4":(0.50,0),"R1":(0.15,0),"R3":(0.10,0)},
      detail="RBAC set-up in CMS/LIS, 2 hours per month review, leaver checklist"),
 dict(id="C4",name="Secure sharing settings (no public links) + data-sharing rule",cost=2000,eff={"R3":(0.75,0)},
      detail="Disable anyone-with-link, restrict NAS shares, approved sharing channel"),
 dict(id="C5",name="Staff awareness: Arabic poster, training, quiz",cost=2500,eff={"R1":(0.25,0),"R2":(0.25,0),"R3":(0.25,0),"R5":(0.10,0)},
      detail="Printing, 2 short sessions per clinic, quiz, phishing-safe examples"),
 dict(id="C6",name="Booking-site hardening, patching and vulnerability scan",cost=4000,eff={"R7":(0.70,0.20)},
      detail="Update plugins, change admin login, quarterly scan, rate limiting"),
 dict(id="C7",name="Network segmentation (separate guest Wi-Fi / VLANs)",cost=3500,eff={"R10":(0.60,0.30),"R2":(0,0.15)},
      detail="Router/AP configuration, guest SSID, staff VLAN, firewall rules"),
 dict(id="C8",name="Device encryption, screen lock and remote wipe",cost=1500,eff={"R8":(0,0.85)},
      detail="BitLocker/FileVault, auto-lock 5 min, remote wipe for tablets"),
 dict(id="C9",name="Vendor SLA review, data-export copy and exit plan",cost=1500,eff={"R9":(0,0.40)},
      detail="Contract clauses, monthly export, tested downtime procedure"),
 dict(id="C10",name="Endpoint detection (EDR) licences for 30 PCs",cost=10000,eff={"R2":(0.45,0),"R1":(0.10,0),"R10":(0.20,0)},
      detail="Yearly licences for 30 endpoints (option considered)"),
]
CTRL = {c["id"]:c for c in controls}

def residual(selected):
    out={}
    for r in risks:
        f=1.0; i=1.0
        for cid in selected:
            e=CTRL[cid]["eff"].get(r["id"])
            if e: f*=(1-e[0]); i*=(1-e[1])
        aro=r["ARO"]*f; sle=r["SLE"]*i
        out[r["id"]]=dict(ARO=aro,SLE=sle,ALE=aro*sle,fred=1-f,ired=1-i)
    return out
def total_ale(sel): return sum(v["ALE"] for v in residual(sel).values())
BASE_ALE = sum(r["ALE"] for r in risks)

# single-control analysis
single=[]
for c in controls:
    res=residual([c["id"]])
    red=BASE_ALE-sum(v["ALE"] for v in res.values())
    single.append(dict(id=c["id"],cost=c["cost"],reduction=red,rosi=(red-c["cost"])/c["cost"],ratio=red/c["cost"]))

# exhaustive optimisation within budget
BUDGET=30000
best=None; allsets=[]
ids=[c["id"] for c in controls]
for k in range(len(ids)+1):
    for comb in itertools.combinations(ids,k):
        cost=sum(CTRL[c]["cost"] for c in comb)
        if cost<=BUDGET:
            red=BASE_ALE-total_ale(comb)
            allsets.append((red,-cost,comb))
allsets.sort(reverse=True)
best=allsets[0]
SELECTED=list(best[2]); COST=sum(CTRL[c]["cost"] for c in SELECTED)
RES=residual(SELECTED); RES_ALE=sum(v["ALE"] for v in RES.values())
# greedy by ratio for comparison
g=sorted(single,key=lambda s:-s["ratio"]); gsel=[];gc=0
for s in g:
    if gc+s["cost"]<=BUDGET: gsel.append(s["id"]); gc+=s["cost"]
greedy=dict(sel=gsel,cost=gc,reduction=BASE_ALE-total_ale(gsel))
top5=[dict(sel=list(a[2]),cost=-a[1],red=a[0]) for a in allsets[:5]]

# residual L/I
def res_L(aro):
    return 1 if aro<0.1 else 2 if aro<0.35 else 3 if aro<0.75 else 4 if aro<1.5 else 5
for r in risks:
    x=RES[r["id"]]
    r["rL"]=res_L(x["ARO"]); r["rI"]=max(1,r["I"]-(1 if x["ired"]>=0.3 else 0)-(1 if x["ired"]>=0.7 else 0))
    r["rscore"]=r["rL"]*r["rI"]; r["rlevel"]=level(r["rscore"])
    r["rARO"]=x["ARO"]; r["rSLE"]=x["SLE"]; r["rALE"]=x["ALE"]; r["fred"]=x["fred"]; r["ired"]=x["ired"]
    r["controls"]=[c for c in SELECTED if r["id"] in CTRL[c]["eff"]]

# ---------------- decision trees ----------------
INS_PREM=12000; INS_COVER=0.70
def tree_r1():
    r=RISK["R1"]; p0=r["P1"]; L=r["SLE"]
    a=dict(name="Accept the risk",cost=0,p=p0,loss=L,emv=p0*L)
    e=CTRL["C1"]["eff"]["R1"][0]; p1=1-math.exp(-r["ARO"]*(1-e))
    b=dict(name="Buy MFA (C1)",cost=CTRL["C1"]["cost"],p=p1,loss=L,emv=CTRL["C1"]["cost"]+p1*L)
    c=dict(name="Transfer: cyber insurance",cost=INS_PREM,p=p0,loss=L*(1-INS_COVER),emv=INS_PREM+p0*L*(1-INS_COVER))
    return [a,b,c]
def tree_r2():
    r=RISK["R2"]; p0=r["P1"]; L=r["SLE"]
    a=dict(name="Accept the risk",cost=0,p=p0,loss=L,emv=p0*L)
    i=CTRL["C2"]["eff"]["R2"][1]
    b=dict(name="Backup rotation + restore test (C2)",cost=CTRL["C2"]["cost"],p=p0,loss=L*(1-i),emv=CTRL["C2"]["cost"]+p0*L*(1-i))
    f=CTRL["C10"]["eff"]["R2"][0]; p2=1-math.exp(-r["ARO"]*(1-f))
    c=dict(name="Buy EDR (C10)",cost=CTRL["C10"]["cost"],p=p2,loss=L,emv=CTRL["C10"]["cost"]+p2*L)
    return [a,b,c]
T1=tree_r1(); T2=tree_r2()

# ---------------- Monte Carlo ----------------
def mc(selected,n=20000,seed=2026,sigma=0.6):
    rng=np.random.default_rng(seed)
    res=residual(selected)
    tot=np.zeros(n)
    for r in risks:
        aro=res[r["id"]]["ARO"]; sle=res[r["id"]]["SLE"]
        k=rng.poisson(aro,n)
        mu=math.log(sle)-sigma**2/2
        for idx in np.where(k>0)[0]:
            tot[idx]+=rng.lognormal(mu,sigma,k[idx]).sum()
    return tot
mc0=mc([]); mc1=mc(SELECTED)
def stats(a):
    return dict(mean=float(a.mean()),median=float(np.median(a)),p95=float(np.percentile(a,95)),p99=float(np.percentile(a,99)),
                p_gt_250k=float((a>250000).mean()),p_gt_500k=float((a>500000).mean()),p_zero=float((a==0).mean()))
MC=dict(before=stats(mc0),after=stats(mc1))
np.save("mc0.npy",mc0); np.save("mc1.npy",mc1)

# ---------------- maturity (estimated self-assessment) ----------------
maturity=dict(functions=["Govern","Identify","Protect","Detect","Respond","Recover"],
              baseline=[1.0,2.0,1.5,1.0,1.0,1.5],target=[3.0,3.0,3.5,2.0,3.0,3.0])

out=dict(LIK={k:list(v) for k,v in LIK.items()},IMP_DEF=IMP_DEF,assets=assets,risks=risks,controls=controls,single=single,
         BASE_ALE=BASE_ALE,BUDGET=BUDGET,SELECTED=SELECTED,COST=COST,RES_ALE=RES_ALE,greedy=greedy,top5=top5,
         T1=T1,T2=T2,INS_PREM=INS_PREM,INS_COVER=INS_COVER,MC=MC,maturity=maturity)
json.dump(out,open("data.json","w"),indent=1,default=float)
print("BASE_ALE",BASE_ALE)
print("SELECTED",SELECTED,"COST",COST,"RES_ALE",round(RES_ALE),"reduction",round(BASE_ALE-RES_ALE),"ROSI",round((BASE_ALE-RES_ALE-COST)/COST,2))
print("greedy",greedy)
for t in top5: print(t)
for s in single: print(s["id"],s["cost"],round(s["reduction"]),round(s["rosi"],1))
for r in risks: print(r["id"],r["score"],r["level"],"->",r["rscore"],r["rlevel"],round(r["ALE"]),"->",round(r["rALE"]),r["controls"])
print("T1",[(t["name"],round(t["p"],3),round(t["emv"])) for t in T1])
print("T2",[(t["name"],round(t["p"],3),round(t["emv"])) for t in T2])
print(MC)
