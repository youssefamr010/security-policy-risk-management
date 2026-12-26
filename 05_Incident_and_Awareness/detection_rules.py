import csv, json, datetime as dt, random
random.seed(7)
rows=[]; D0=dt.datetime(2026,12,10,0,0)  # fictional incident date
def add(h,m,s,src,user,ip,event,detail,result): rows.append((D0+dt.timedelta(hours=h,minutes=m,seconds=s),src,user,ip,event,detail,result))
# normal evening activity
add(18,41,5,"CMS","rec.nadia","10.20.1.14","LOGIN","Dokki reception PC-03","SUCCESS")
add(19,2,44,"CMS","rec.nadia","10.20.1.14","LOGOUT","","SUCCESS")
add(19,15,9,"CMS","dr.amira","10.20.1.31","LOGIN","Dokki doctor room 2","SUCCESS")
add(19,48,20,"CMS","dr.amira","10.20.1.31","LOGOUT","","SUCCESS")
# attack: password guessing then login (IPs from documentation ranges, invented)
for i in range(14): add(2,9,10+i*17,"CMS","rec.nadia","198.51.100.77","LOGIN","password guessing","FAILED")
# note: day shift: incident occurs on D0+1 at 02:14
base=24
rows=[(t+dt.timedelta(hours=0),*r) for (t,*r) in rows]
rows=[r if r[0].hour>=18 else (r[0]+dt.timedelta(days=1),)+r[1:] for r in rows]
A=lambda h,m,s,*a: add(base+h,m,s,*a)
A(2,14,3,"CMS","rec.nadia","203.0.113.45","LOGIN","new device, new country","SUCCESS")
A(2,15,40,"CMS","rec.nadia","203.0.113.45","VIEW","patient list screen","SUCCESS")
A(2,19,12,"CMS","rec.nadia","203.0.113.45","EXPORT","patients.csv 1340 records","SUCCESS")
for i in range(8): A(2,31+i,5+i*7,"CMS","rec.nadia","203.0.113.45","DOWNLOAD",f"lab result PDF batch {i+1} (about 26 files)","SUCCESS")
A(2,42,18,"CMS","rec.nadia","203.0.113.45","PASSWORD_CHANGE","password changed by session","SUCCESS")
A(2,45,2,"CMS","rec.nadia","203.0.113.45","LOGOUT","","SUCCESS")
A(8,5,12,"CMS","rec.nadia","10.20.1.14","LOGIN","legitimate user, old password","FAILED")
A(8,6,40,"CMS","rec.nadia","10.20.1.14","LOGIN","legitimate user, old password","FAILED")
A(8,20,0,"HELPDESK","rec.nadia","-","PHONE_CALL","Nadia reports she cannot log in","LOGGED")
A(8,30,0,"CMS","it.karim","10.20.1.5","LOG_REVIEW","IT sees export + new-country login","INCIDENT DECLARED")
A(8,38,25,"CMS","it.karim","10.20.1.5","ACCOUNT_DISABLE","rec.nadia disabled, sessions revoked","SUCCESS")
A(8,41,10,"FIREWALL","it.karim","10.20.1.1","BLOCK_IP","203.0.113.45 and 198.51.100.77 blocked","SUCCESS")
A(9,10,0,"CMS","it.karim","10.20.1.5","PASSWORD_RESET","front-desk accounts reset, MFA enforced","SUCCESS")
rows.sort(key=lambda r:r[0])
with open("incident_mock_logs.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["timestamp","source","user","source_ip","event","detail","result"])
    for r in rows: w.writerow([r[0].strftime("%Y-%m-%d %H:%M:%S"),*r[1:]])
# --- detection rules ("SIEM-lite") run over the log ---
alerts=[]; fails={}
for t,src,user,ip,ev,det,res in rows:
    if ev=="LOGIN" and res=="FAILED": fails.setdefault((user,ip),[]).append(t)
    if ev=="LOGIN" and res=="SUCCESS":
        recent=[x for x in fails.get((user,ip),[]) if (t-x).total_seconds()<=900]
        # success from a different IP than the failures counts as the same burst for the account
        recent_any=[x for (u,i),xs in fails.items() if u==user for x in xs if 0<(t-x).total_seconds()<=900]
        if len(recent_any)>=10: alerts.append((t,"RULE-1 brute force then success",f"{len(recent_any)} failed logins in 15 min before success for {user}"))
        if not ip.startswith("10."): alerts.append((t,"RULE-2 login from outside clinic network",f"{user} from {ip}"))
    if ev=="EXPORT":
        n=int(det.split()[1]) if det.split()[1].isdigit() else 0
        if n>=100: alerts.append((t,"RULE-3 bulk export",f"{user} exported {n} records"))
    if ev=="PASSWORD_CHANGE" and not ip.startswith("10."): alerts.append((t,"RULE-4 password change from external IP",f"{user} from {ip}"))
alerts=sorted(set(alerts))
first=alerts[0][0]; attack=dt.datetime(2026,12,11,2,14,3); human=dt.datetime(2026,12,11,8,30,0)
res=dict(alerts=[(a[0].strftime("%H:%M:%S"),a[1],a[2]) for a in alerts],n_rows=len(rows),
   mttd_baseline_min=(human-attack).total_seconds()/60, mttd_rules_min=(first-attack).total_seconds()/60,
   contain_min=(dt.datetime(2026,12,11,8,38,25)-human).total_seconds()/60)
json.dump(res,open("incident.json","w"),indent=1); print(json.dumps(res,indent=1))
