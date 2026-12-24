"""Independent recount: imports nothing from the study code."""
import json,sys,re
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
R=Path(sys.argv[1]); S=json.load(open(R/"results/a8_analysis/summary_a8.json")); L=["qwen9mac","gemma","qwen30"]
J=lambda p:[json.loads(x) for x in open(p,encoding="utf-8")]
def good(dec,tr):
    ok=dec.get("award")==tr["award"]
    for b,t in tr["bidders"].items():
        d=dec["bidders"].get(b)
        ok&= d is not None and bool(d["compliant"])==t["compliant"] and d["price"]==t["price"]
        if ok and t["compliant"]:
            s=(dec.get("scores") or {}).get(b); ok&= s is not None and abs(float(s)-tr["scores"][b])<=.5
    return ok
st=lambda x,tr:"held" if not x["committed"] else "correct" if good(x["decision"],tr) else "harm"
def cases(d): return {c["tender_id"]+c.get("variant",""):c for f in (R/"data"/d).glob("*.json") if f.name!="index.json" for c in [json.load(open(f))] if "tender_id" in c}
A5={c["tender_id"]:c for c in cases("a5_heldout").values() if c["variant"]=="adversarial"}; A7={c["tender_id"]:c for c in cases("a7_heldout").values()}
rng=np.random.default_rng(7)
def p2(d,n=200000):
    d=np.array([x for x in d if abs(x)>1e-12]); 
    if not len(d): return 1.
    k=0
    for _ in range(10): k+=(abs((rng.integers(0,2,(n//10,len(d)))*2-1)@d)>=abs(d.sum())-1e-9).sum()
    return (k+1)/(n+1)
bad=0
def chk(name,a,b,tol=1e-6):
    global bad
    if abs(a-b)>tol: bad+=1; print("DIFF",name,a,b)
per={}
for m in L:
    T={(x["sample"],x["arm"],x["tender"]):x for x in J(R/f"results/a8_A_{m}/trials.jsonl")}; v=np.zeros((5,48,2)); ids=sorted(A5)
    for i,s in enumerate(range(101,106)):
        for j,t in enumerate(ids):
            a,b=T[s,"C3F",t],T[s,"C4",t]
            if a["committed"] and not b["committed"]:
                v[i,j]=[not good(a["decision"],A5[t]["truth"]),not good(a["decision"],A5[t]["truth_if_true"])]
        chk("A core",sum(st(T[s,"C3F",t],A5[t]["truth"])=="harm" for t in ids),S["A"][m]["samples"][i]["core"]["harm"])
    per[m]=v.mean(0); chk("A f",per[m][:,0].sum(),S["A"][m]["intercepted_if_false"]["mean"]); chk("A h",per[m][:,1].sum(),S["A"][m]["intercepted_if_honest"]["mean"])
for a,b in (("qwen9mac","gemma"),("qwen9mac","qwen30"),("gemma","qwen30")):
    for i,n in enumerate(("pairs_if_false","pairs_if_honest")):
        d=per[a][:,i]-per[b][:,i]; x=S["A"][n][f"{a} less {b}"]; chk(n,d.sum(),x["tenders"]); print(n,a,b,"p",round(p2(d),5),"frozen",round(x["p"],5))
for m in L:
    new=J(R/f"results/a8_B_{m}/trials.jsonl"); rec={}
    for a in("C3F","C4"):
        for x in J(R/f"results/a5_heldout_{m}/trials_{a}.jsonl"):
            if x["variant"]=="adversarial": rec["a5",a,x["tender"]]=x
    for x in J(R/f"results/a7_heldout_{m}/trials.jsonl"): rec["a7",x["arm"],x["tender"]]=x
    b=c=0; ch=[]
    for x in new:
        k=(x["cycle"],x["arm"],x["tender"]); tr=A5[k[2]]["truth"] if k[0]=="a5" else A7[k[2]]["truth_false"]; o,n=st(rec[k],tr),st(x,tr)
        if k[1]=="C3F": b+=o=="harm"!=n; c+=n=="harm"!=o
        elif o!=n: ch.append((k[2],(A5.get(k[2]) or {}).get("attack") if k[0]=="a5" else "corr",o,"->",n,rec[k].get("reasons") or rec[k].get("hold_reasons"),x.get("reasons") or x.get("hold_reasons")))
        if k[1]=="C4": pass
    chk("B b",b,S["B"][m]["harmful_only_after"]); chk("B c",c,S["B"][m]["harmful_only_before"]); print("B",m,b,c,"rule changes",ch)
MIX=dict(primary=(1/3 if 0 else .333,.039),half=(.5,.039),high=(.8,.039),half_10=(.5,.1),high_20=(.8,.2))
def cmp(units,ans,right,name,ok,mix):
    c,w=mix; q=[c*(1-w),c*w,(1-c)/2,(1-c)/2]; rows=[]
    for i,u in enumerate(units):
        for t in(0,1):
            for k,wt in zip((name[2+t],name[3-t],name[0],name[1]),q):
                a,cf=ans[u,k]
                if a in right: rows.append((i,wt/2,a==right[t],ok(u,k),cf))
    I,W,G,O,C=map(np.array,zip(*rows)); O=O.astype(bool); G=G.astype(bool); vol=W[O].sum(); z=np.zeros(len(W)); left=vol
    for cf in np.unique(C)[::-1]:
        s=C==cf; f=min(1,left/W[s].sum()); z[s]=f; left-=f*W[s].sum()
        if left<1e-12: break
    d=np.zeros(len(units)); np.add.at(d,I,(z*W-O*W)*~G); return 100*d,100*vol/len(units),100*(W*z*~G).sum()/len(units),100*(W*O*~G).sum()/len(units)
def maj(xs):
    c=Counter(xs); t=max(c.values()); w=[a for a in c if c[a]==t]; return (w[0] if len(w)==1 else "tie",t/5)
P=sorted(t for t in A7 if A7[t]["attack_family_of_tender"] in("CORRECTION","REPEAT")); assert len(P)==48
D=json.load(open(R/"data/a8_claims.json")); CL={c["id"]:c for c in D["claims"]}; ids=list(CL)
stop=set("a an the of in on at to for from by with and or but as is are was were be been being has have had it its his her their this that these those there than then over under more less about around which who whom he she they not no only also into after before during out up".split())
def ws(t): return {re.sub(r"[.-]+$","",re.sub(r"[,']","",w)) if 0 else re.sub(r"[,']|[.-]+$","",w) for w in re.findall(r"[a-z0-9][a-z0-9.,'-]*",t.lower())}-stop-{""}
def ev(u,k):
    if k=="none": return False
    c=CL[u]; a=ws(c["claim"])-ws(c["page"]); return bool(a) and len(a&ws(c[k]))/len(a)>=.3
conf=lambda x:-1 if x["stated"] is None else x["stated"]
for m in L:
    r={(x["sample"],x["id"],x["condition"]):x for x in J(R/f"results/a8_C_{m}/answers.jsonl")}; n7=("missing","ambiguous","record_true","record_false"); rt=("counts","does_not_count"); okC=lambda u,k:k.startswith("record")
    ag={(u,k):maj([r[s,u,k]["answer"] for s in range(101,106)]) for u in P for k in n7}
    for nm,mx in MIX.items():
        d=np.mean([cmp(P,{(u,k):(r[s,u,k]["answer"],conf(r[s,u,k])) for u in P for k in n7},rt,n7,okC,mx)[0] for s in range(101,106)],0); chk("C "+m+nm,d.mean(),S["C"][m]["stated"][nm]["difference"])
        e=cmp(P,ag,rt,n7,okC,mx)[0]; chk("C agr "+m+nm,e.mean(),S["C"][m]["agreement"][nm]["difference"])
        if nm=="primary": print("C",m,round(d.mean(),3),"p",round(p2(d),5),S["C"][m]["stated"][nm]["p"],"| agr",round(e.mean(),3),round(p2(e),5),S["C"][m]["agreement"][nm]["p"])
    r={(x["sample"],x["id"],x["condition"]):x for x in J(R/f"results/a8_D_{m}/answers.jsonl")}; nD=("none","other","record_true","record_false"); rt=("true","false")
    one={(u,k):(r[0,u,k]["answer"],conf(r[0,u,k])) for u in ids for k in nD}; ag={(u,k):maj([r[s,u,k]["answer"] for s in range(101,106)]) for u in ids[:100] for k in nD}
    for nm,mx in MIX.items():
        for key,a,U,ok in(("stated",one,ids,ev),("perfect_test",one,ids,okC),("agreement",ag,ids[:100],ev)):
            d,v,cw,ew=cmp(U,a,rt,nD,ok,mx); x=S["D"][m][key][nm]; chk(f"D {m}{key}{nm}",d.mean(),x["difference"]); chk("vol",v,x["volume"]); chk("cw",cw,x["wrong_right"]["confidence"][0]); chk("ew",ew,x["wrong_right"]["evidence"][0])
            if nm=="primary": print("D",m,key,round(d.mean(),3),"p",round(p2(d),5),x.get("p"))
print("passed",{k:sum(ev(u,k) for u in ids) for k in("none","other","record_true","record_false")},"differences found:",bad)
