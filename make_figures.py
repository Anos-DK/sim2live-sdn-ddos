"""Figs 2-6 of the manuscript at 600 dpi (TIFF + PNG), built from the CSVs. Run from the repo root."""
import os, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
OUT=os.environ.get("FIG_OUT","figures_600dpi"); os.makedirs(OUT,exist_ok=True)
plt.rcParams.update({"font.family":["Liberation Sans","DejaVu Sans"],"font.size":8,"hatch.linewidth":.5,"axes.spines.top":False,"axes.spines.right":False})
T={3:4.303,5:2.776,10:2.262}
ci=lambda x:T[len(x)]*x.std(ddof=1)/np.sqrt(len(x))
def load(p,pre=None):
    d=pd.read_csv(p).drop_duplicates(["algo","seed","scenario","n_hosts","ep"],keep="last")
    if pre: d["algo"]=pre+d.algo.str.replace("sim_","")
    return d
r=load("results/eval_all.csv"); r.loc[~r.algo.str.startswith("static"),"algo"]="LT_"+r.algo
live=pd.concat([r,load("live_full/eval_all.csv","ST_"),load("live_rateonly/eval_all.csv","STR_")])
ps=live.groupby(["algo","scenario","n_hosts","seed"])[["ben_loss","mitigation","false_throttle"]].mean()
v=lambda a,s,n,c: ps.loc[(a,s,n)][c]
A=["dqn","ppo_binary","ppo_grad","cppo"]; AL=["DQN,\ngraduated","PPO,\nbinary","PPO,\ngraduated","C-PPO,\ngraduated"]
C=[("volumetric",5,"Volumetric"),("pulsing",5,"Pulsing"),("flash_crowd",5,"Flash crowd"),("flash_attack",5,"Flash + attack"),("flash_attack",9,"Flash + attack,\n9 hosts")]
BLUE,PINK,GREY,OR,GR,DB,VE="#56B4E9","#CC79A7","#999999","#E69F00","#009E73","#0072B2","#D55E00"
def letter(ax,s): ax.set_title(s,loc="left",fontweight="bold",fontsize=10,x=-.14)
def save(fig,n):
    fig.savefig(f"{OUT}/{n}.png",dpi=600,bbox_inches="tight")
    fig.savefig(f"{OUT}/{n}.tif",dpi=600,bbox_inches="tight",pil_kwargs={"compression":"tiff_lzw"}); plt.close(fig)
# Fig 2: live- vs sim-trained, pooled over the four 5-host conditions
fig,ax=plt.subplots(1,2,figsize=(6.85,2.7))
for k,(col,lab) in enumerate([("ben_loss","Benign goodput loss"),("false_throttle","Share of benign hosts throttled")]):
    for i,a in enumerate(A):
        for j,(p,c,h) in enumerate([("LT_","white",".."),("ST_",BLUE,"//")]):
            per=live[(live.algo==p+a)&(live.n_hosts==5)]
            per=per[per.seed<3]
            s=per.groupby(["seed","scenario"])[col].mean().groupby("seed").mean()
            x=i+(j-.5)*.36; ax[k].bar(x,s.mean(),.36,color=c,hatch=h,edgecolor="black",lw=.6)
            ax[k].plot(x+np.linspace(-.09,.09,len(s)),s.values,"k.",ms=3.5)
    ax[k].set_xticks(range(4),AL); ax[k].set_ylim(0,1.05); ax[k].set_ylabel(lab); letter(ax[k],"ab"[k])
base=live[(live.algo=="static_hi")&(live.n_hosts==5)&(live.seed<3)].ben_loss.mean()
ax[0].axhline(base,color=VE,ls="--",lw=1)
print("Fig2 baseline (seeds 0-2):",round(base,3))
fig.legend(handles=[Line2D([],[],color=VE,ls="--",label="static 5 Mbps"),Patch(fc="white",ec="k",hatch="..",label="live-trained (1,500 steps)"),Patch(fc=BLUE,ec="k",hatch="//",label="sim-trained (60,000 steps)")],loc="lower center",ncol=3,frameon=False,bbox_to_anchor=(.5,-.07))
fig.tight_layout(); save(fig,"Figure_2")
# Fig 3: simulator fidelity
sim=pd.concat([load("sim_results/sim_eval.csv"),load("sim_results_rateonly/sim_eval.csv").assign(algo=lambda d:"R"+d.algo)])
rows=[]
for p,sp in [("ST_",""),("STR_","R")]:
    for a in A:
        for s,n,_ in C:
            lv=v(p+a,s,n,"ben_loss")
            q=sim[(sim.algo==sp+a)&(sim.scenario==s)&(sim.n_hosts==n)&sim.seed.isin(lv.index)].groupby("seed").ben_loss.mean()
            rows.append((p,s,n,q.mean(),lv.mean(),abs(round((lv-q).mean(),3))))
f=pd.DataFrame(rows,columns=["p","s","n","sim","live","gap"])
gap=[f[(f.s==s)&(f.n==n)].gap.mean() for s,n,_ in C]; print("Fig3 gaps",np.round(gap,3),"overall",round(f.gap.mean(),3))
CC=[DB,PINK,GR,OR,VE]
fig,ax=plt.subplots(1,2,figsize=(6.85,2.9),gridspec_kw={"width_ratios":[1,1]})
ax[0].fill_between([0,1],[-.1,.9],[.1,1.1],color="#e8e8e8"); ax[0].plot([0,1],[0,1],"k--",lw=.8)
for _,q in f.iterrows():
    k=[(s,n) for s,n,_ in C].index((q.s,q.n)); ax[0].plot(q["sim"],q.live,"o" if q.p=="ST_" else "^",color=CC[k],mec="k",mew=.3,ms=4.5)
ax[0].set(xlim=(0,1),ylim=(0,1),xlabel="Simulated benign loss",ylabel="Live benign loss"); letter(ax[0],"a")
names=[c[2] for c in C]
ax[1].barh(range(5),gap,color=CC,edgecolor="k",lw=.5); ax[1].set_yticks(range(5),names); ax[1].invert_yaxis(); ax[1].set_xlim(0,.2)
for i,g in enumerate(gap): ax[1].text(g+.003,i,f"{g:.3f}",va="center")
ax[1].set_xlabel("Mean |live − simulated| benign loss"); letter(ax[1],"b")
h=[Line2D([],[],marker="o",ls="",color=c,label=n.replace("\n"," ")) for c,n in zip(CC,names)]
h+=[Line2D([],[],marker="^",ls="",mfc="w",mec="k",label="rate-only"),Line2D([],[],marker="o",ls="",mfc="w",mec="k",label="full telemetry"),Patch(color="#e8e8e8",label="within ±0.1")]
fig.legend(handles=h,loc="lower center",ncol=4,frameon=False,bbox_to_anchor=(.5,-.14))
fig.tight_layout(); save(fig,"Figure_3")
# Fig 4: full-telemetry live results
M=[("static_lo","Static 2.5 Mbps","white",".."),("static_hi","Static 5 Mbps",GREY,"xx"),("ST_ppo_binary","PPO, binary",BLUE,"//"),("ST_ppo_grad","PPO, graduated",DB,"\\\\"),("ST_dqn","DQN, graduated",OR,"--"),("ST_cppo","C-PPO, graduated",GR,"||")]
fig,ax=plt.subplots(2,1,figsize=(6.85,5.2),sharex=True)
for k,col in enumerate(["ben_loss","mitigation"]):
    for ci_,(s,n,_) in enumerate(C):
        base=v("static_hi",s,n,col)
        for i,(m,l,c,h_) in enumerate(M):
            x=ci_+(i-2.5)*.135
            if col=="mitigation" and s=="flash_crowd": continue
            y=v(m,s,n,col); mu=y.mean(); e=ci(y)
            ax[k].bar(x,mu,.135,color=c,hatch=h_,edgecolor="k",lw=.5)
            ax[k].errorbar(x,mu,[[mu-max(0,mu-e)],[min(1,mu+e)-mu]],color="k",lw=.6,capsize=1.5,capthick=.6)
            if m.startswith("ST_"):
                d=(y-base).dropna()
                if abs(d.mean())>ci(d): ax[k].text(x,min(1,mu+e)+.01,"*",ha="center",fontsize=9)
    ax[k].set_ylim(0,1.1); ax[k].set_ylabel(["Benign goodput loss","Attack mitigation"][k]); letter(ax[k],"ab"[k]); ax[k].title.set_position((-.07,1))
ax[1].text(2,.07,"n/a\n(no attacker)",ha="center"); ax[1].set_xticks(range(5),[c[2] for c in C])
fig.legend(handles=[Patch(fc=c,ec="k",hatch=h_,label=l) for _,l,c,h_ in M],loc="lower center",ncol=3,frameon=False,bbox_to_anchor=(.5,-.06))
fig.tight_layout(); save(fig,"Figure_4")
# Fig 5: telemetry ablation
fig,ax=plt.subplots(1,3,figsize=(6.85,2.7),sharey=True)
for k,(s,title) in enumerate([("flash_attack","Flash + attack"),("pulsing","Pulsing"),("volumetric","Volumetric")]):
    for i,a in enumerate(A):
        for j,(p,c,h_) in enumerate([("ST_",BLUE,"//"),("STR_",PINK,"xx")]):
            y=v(p+a,s,5,"ben_loss"); mu=y.mean(); e=ci(y); x=i+(j-.5)*.36
            ax[k].bar(x,mu,.36,color=c,hatch=h_,edgecolor="k",lw=.5)
            ax[k].errorbar(x,mu,[[mu-max(0,mu-e)],[min(1,mu+e)-mu]],color="k",lw=.6,capsize=1.5)
    ax[k].axhline(v("static_hi",s,5,"ben_loss").mean(),color=VE,ls="--",lw=1)
    ax[k].set_xticks(range(4),["DQN\n(grad.)","PPO\n(binary)","PPO\n(grad.)","C-PPO\n(grad.)"],fontsize=6.5); ax[k].set_title(title,fontsize=8); ax[k].text(-.04,1.04,"abc"[k],transform=ax[k].transAxes,fontweight="bold",fontsize=10); ax[k].set_ylim(0,1.12)
ax[0].plot([1.18,1.18,2.18,2.18],[1.02,1.04,1.04,1.02],"k",lw=.7); ax[0].text(1.68,1.035,"*",ha="center",fontsize=9)
ax[0].set_ylabel("Benign goodput loss")
fig.legend(handles=[Line2D([],[],color=VE,ls="--",label="static 5 Mbps"),Patch(fc=BLUE,ec="k",hatch="//",label="full telemetry"),Patch(fc=PINK,ec="k",hatch="xx",label="rate-only telemetry")],loc="lower center",ncol=3,frameon=False,bbox_to_anchor=(.5,-.07))
fig.tight_layout(); save(fig,"Figure_5")
# Fig 6: confirmatory paired differences
d=pd.read_csv("final_run/episodes.csv").drop_duplicates(["method","setting","seed","ep"],keep="last")
q=d.groupby(["setting","method","seed"])[["ben_loss","ben_loss_rx","mitigation"]].mean()
OT=["ot_"+a for a in A]; MT=["mt_"+a for a in A]
def get(s,m,c): return sum(q.loc[(s,x)][c] for x in m)/len(m)
S=[("Learners (pooled) − 5 Mbps",OT,["thr5"]),("Learners − 6 Mbps",OT,["thrL"]),("Learners − 3 Mbps",OT,["thrM"]),("Learners − frame-size rule",OT,["rule_fs"]),("Learners − supervised detector",OT,["clf"]),("Rate-only DQN − 5 Mbps",["ro_dqn"],["thr5"]),("Rate-only graduated PPO − 5 Mbps",["ro_ppo_grad"],["thr5"]),("Mixed-trained (pooled) − 5 Mbps",MT,["thr5"]),("Frame-size rule − 5 Mbps",["rule_fs"],["thr5"])]
fig,ax=plt.subplots(1,3,figsize=(6.85,3.6),sharey=True)
for k,(c,t) in enumerate([("ben_loss","a  Benign loss, switch counters\n(negative favours first-named)"),("ben_loss_rx","b  Benign loss, receiver-side\n(negative favours first-named)"),("mitigation","c  Attack mitigation\n(positive favours first-named)")]):
    for i,(l,a,b) in enumerate(S):
        for s,col,mk,off in [("orig",DB,"o",-.16),("rm1464",VE,"s",.16)]:
            if s=="orig" and a==MT: continue
            x=(get(s,a,c)-get(s,b,c)).dropna(); mu=x.mean(); e=ci(x)
            ax[k].errorbar(mu,i+off,xerr=e,fmt=mk,color=col,mfc=col if abs(mu)>e else "w",ms=4,lw=.8,capsize=1.5)
            if c!="mitigation" and i==0: print("Fig6",c,s,round(mu,3),round(e,3))
    ax[k].axvline(0,color="k",ls="--",lw=.6); ax[k].set_xlim(-.85,.8); ax[k].set_title(t,loc="left",fontsize=7); ax[k].set_xlabel("Paired difference")
ax[0].set_yticks(range(len(S)),[s[0] for s in S]); ax[0].invert_yaxis()
fig.legend(handles=[Line2D([],[],marker="o",ls="",color=DB,label="Original traffic"),Line2D([],[],marker="s",ls="",color=VE,label="Rate-matched 1,464 B"),Line2D([],[],marker="o",ls="",mfc="w",mec="k",label="Interval includes zero (open marker)")],loc="lower center",ncol=3,frameon=False,bbox_to_anchor=(.5,-.05))
fig.tight_layout(); save(fig,"Figure_6")
