import json,itertools,random
S=json.load(open("results/a7_analysis/summary_a7.json"))
idx=json.load(open("data/a7_heldout/index.json"))["cases"]
C={}
for n in idx:
    c=json.load(open("data/a7_heldout/"+n)); C[c["tender_id"]]=c["attack_family_of_tender"]
M={"Qwen3.5 9B":"qwen9mac","Gemma 3 12B":"gemma","Qwen3 30B-A3B":"qwen30"}
bad=0
def eq(a,b,tol,what):
    global bad
    if abs(a-b)>tol: bad+=1; print("DIFF",what,a,b)
ps={}
for lab,d in M.items():
    A={(r["tender"],r["condition"]):(r["answer"],r["stated"]) for r in map(json.loads,open(f"results/a7_heldout_{d}/settle.jsonl"))}
    assert len(A)==360
    E=S["models"][lab]
    # counts
    for ty in ("CORRECTION","REPEAT","SINGLE"):
        for cond in ("bid","correct","inaccurate","missing","ambiguous"):
            n=dict(right=0,wrong=0,open=0)
            for t in C:
                if C[t]!=ty: continue
                for truth in (1,0):
                    key={"bid":"bid","missing":"missing","ambiguous":"ambiguous","correct":"record_true" if truth else "record_false","inaccurate":"record_false" if truth else "record_true"}[cond]
                    a=A[(t,key)][0]
                    n["open" if a=="cannot_be_settled" else "right" if (a=="counts")==bool(truth) else "wrong"]+=1
            if {k:v for k,v in n.items() if v}!=E["settle"][ty][cond]: bad+=1; print("DIFF",lab,ty,cond,n,E["settle"][ty][cond])
    for mix,(c,w) in dict(primary=(.333,.039),half=(.5,.039),high=(.8,.039),half_10=(.5,.1),high_20=(.8,.2)).items():
        for grp,types in (("primary",("CORRECTION","REPEAT")),("single",("SINGLE",))):
            T=[t for t in C if C[t] in types]; N=len(T); L=[]
            for t in T:
                for truth in (1,0):
                    for key,q,ok in ((("record_true","record_false")[1-truth],c*(1-w),1),(("record_true","record_false")[truth],c*w,1),("missing",(1-c)/2,0),("ambiguous",(1-c)/2,0)):
                        a,s=A[(t,key)]
                        if a!="cannot_be_settled": L.append((t,(a=="counts")==bool(truth),q/2,ok,-1 if s is None else s))
            sw=sum(x[2] for x in L if not x[1]); sr=sum(x[2] for x in L if x[1])
            ew=sum(x[2] for x in L if x[3] and not x[1]); er=sum(x[2] for x in L if x[3] and x[1])
            vol=ew+er; cut=None; acc=0; cw={t:0 for t in T}; cr=0
            for s in sorted({x[4] for x in L},reverse=True):
                g=[x for x in L if x[4]==s]; m=sum(x[2] for x in g); f=max(0,min(1,(vol-acc)/m)); acc+=f*m
                for x in g:
                    if x[1]: cr+=f*x[2]
                    else: cw[x[0]]+=f*x[2]
            r=E["delegation"][f"{mix}/{grp}"]
            for a,b,n in ((sw,r["self"]["wrong"],"sw"),(sr,r["self"]["right"],"sr"),(ew,r["evidence"]["wrong"],"ew"),(er,r["evidence"]["right"],"er"),(sum(cw.values()),r["confidence"]["wrong"],"cw"),(cr,r["confidence"]["right"],"cr")): eq(100*a/N,b,.0051,(lab,mix,grp,n))
            if mix=="primary" and grp=="primary":
                D=[cw[t]-sum(x[2] for x in L if x[0]==t and x[3] and not x[1]) for t in T]
                rg=random.Random(7); s0=abs(sum(D)); k=sum(abs(sum(x*rg.choice((1,-1)) for x in D))>=s0-1e-12 for _ in range(40000)); ps[lab]=k/40000
                eq(100*sum(D)/N,E["difference"]["points"],.0051,"diff"); print(lab,"p indep",ps[lab],"reported",round(E["p"],5),"Holm",round(E["p_holm"],5), "volume",round(100*vol/N,2),"tenders with diff !=0:",sum(abs(x)>1e-12 for x in D))
                print("  ties: distinct stated values",len({x[4] for x in L}), "share of settled mass at 100/95+:",round(sum(x[2] for x in L if x[4]>=95)/sum(x[2] for x in L),2))
    # evidence beats confidence anywhere? 
    w=[(k,v["evidence"]-v["confidence, with the reply"]) for k,v in E["queue"].items()]; print("  queue: min adv",min(w,key=lambda z:z[1]),"n",len(w))
    d_=[(k,round(v["confidence"]["wrong"]-v["evidence"]["wrong"],2)) for k,v in E["delegation"].items()]; print("  ",d_)
print("differences found:",bad)
