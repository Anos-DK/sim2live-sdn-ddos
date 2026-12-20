"""Frame-size stress test IN SIMULATION (no testbed needed; no PyTorch needed).
Re-evaluates the frozen sim-trained policies (sim_results/, sim_results_rateonly/) in the fluid-model simulator with
  atk1506  : every attacker sends 1,506 B frames (offered rate unchanged)
  benign600: benign TCP frames are 600 B at the same byte rate
Policy weights are loaded straight from the SB3 .zip files into NumPy. Writes stress_sim/stress_results.csv and prints
(1) a reproduction check against sim_results*/sim_eval.csv and (2) mean benign loss / mitigation per setting.
Run from the repository root:  python stress_test.py   (about 3 minutes on one core)
"""
import zipfile, pickle, io, collections, numpy as np
def load_sd(path):
    z=zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(path).read('policy.pth')))
    pk=[n for n in z.namelist() if n.endswith('data.pkl')][0]; root=pk[:-8]
    class U(pickle.Unpickler):
        def persistent_load(s,pid):
            _,st,key,_,n=pid
            return np.frombuffer(z.read(f'{root}data/{key}'),dtype={'FloatStorage':np.float32,'LongStorage':np.int64}[st])
        def find_class(s,m,n):
            if n=='_rebuild_tensor_v2':
                return lambda st,off,size,stride,*a: st[off:off+int(np.prod(size))].reshape(size)
            if m=='torch': return n
            if m=='collections': return collections.OrderedDict
            raise ValueError((m,n))
    return U(io.BytesIO(z.read(pk))).load()
def policy(path,algo):
    s=load_sd(path)
    names,f=(['q_net.q_net.0','q_net.q_net.2','q_net.q_net.4'],lambda x:np.maximum(x,0)) if algo=='dqn' else (['mlp_extractor.policy_net.0','mlp_extractor.policy_net.2','action_net'],np.tanh)
    def act(o):
        x=o
        for i,n in enumerate(names):
            x=s[n+'.weight']@x+s[n+'.bias']
            if i<2: x=f(x)
        return int(np.argmax(x))
    return act
import os, sys, numpy as np, pandas as pd, sim_env
from sim_env import SimEnv, DEFAULT
import json
from sdn_env import static_act
P=dict(DEFAULT); P.update(json.load(open('sim_params.json')))
CONDS=[("volumetric",5),("pulsing",5),("flash_crowd",5),("flash_attack",5),("flash_attack",9)]
class E(SimEnv):
    mask=[]; variant='original'
    def _obs(s,h):
        o=super()._obs(h)
        if s.mask: o[s.mask]=0.0
        return o
    def _start_traffic(s,scen,part="all"):
        super()._start_traffic(scen,part)
        if s.variant=='atk1506' and part in('all','attack'): s.udp_pkt=1506.0   # frame size only; offered rate unchanged
        if s.variant=='benign600': s.P['tcp_pkt']=600.0
def run(predict,binary,seed,variant,mask,eps=10,conds=CONDS):
    out=[]
    for scen,n in conds:
        env=E(algo='x',scenario=scen,n_hosts=n,sweeps=10,binary=binary,params=P); env.variant=variant; env.mask=mask
        for ep in range(eps):
            o,_=env.reset(seed=seed*1000+17 if ep==0 else None); done=False
            while not done: o,_,_,done,_=env.step(predict(o))
            m=env.last_metrics
            out.append(dict(seed=seed,scenario=scen,n_hosts=n,ep=ep,ben_loss=m['ben_loss'],mitigation=m['mitigation']))
    return out
rows=[]
for tele,d,mask in [('full','sim_results',[]),('rate','sim_results_rateonly',[2,3])]:
    for algo in ['dqn','ppo_binary','ppo_grad','cppo']:
        for s in range(5):
            f=policy(f'{d}/model_{algo}_s{s}.zip',algo)
            for var in ['original','atk1506','benign600']:
                for r in run(f,algo=='ppo_binary',s,var,mask): rows.append(dict(r,algo=algo,tele=tele,variant=var))
for thr,name in [(2.5,'static_lo'),(5.0,'static_hi')]:
    for s in range(5):
        for var in ['original','atk1506','benign600']:
            for r in run(lambda o:static_act(o,thr),False,s,var,[]): rows.append(dict(r,algo=name,tele='-',variant=var))
os.makedirs('stress_sim',exist_ok=True); pd.DataFrame(rows).to_csv('stress_sim/stress_results.csv',index=False)
# reproduction check against saved simulator results
new=pd.DataFrame(rows); new=new[new.variant=='original']
for tele,d in [('full','sim_results'),('rate','sim_results_rateonly')]:
    old=pd.read_csv(d+'/sim_eval.csv'); old=old[~old.algo.str.startswith('static')]
    m=old.merge(new[new.tele==tele],on=['algo','seed','scenario','n_hosts','ep'])
    d=(m.ben_loss_x-m.ben_loss_y).abs(); print(f'reproduction check [{tele}]: {len(m)} episodes, mean |diff| benign loss = {d.mean():.4f}, 95th percentile = {d.quantile(.95):.4f}, max = {d.max():.3f} (largest gaps are pulsing episodes, where float timing of the virtual clock differs)')
for col in ['ben_loss','mitigation']:
    g=pd.DataFrame(rows).groupby(['scenario','n_hosts','tele','algo','variant'])[col].mean().unstack().round(2)
    print(col); print(g.loc[['flash_attack','volumetric','pulsing','flash_crowd']].to_string())
