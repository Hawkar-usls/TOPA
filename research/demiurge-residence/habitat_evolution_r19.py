"""Resident habitat optimization pilot: existing TOPA agent, bounded candidate policy.
Frozen PF3 proof lane unchanged. Only finite computational cost measured."""
import json,math,os,pathlib,sys
from residence import CACHE,ROOT,costs,choose,wake_strict,verify,genome,capture,canonical,sha
from akinator_pf3_syntactic_shannon_probe import DAG
PARENT="d487aa18945bcfd386499643747d9eabf4e3b50729d2e132f1c4c344181233fc"
EXPECTED="9c773307f3de16e4fdaf4a28b4b2549f1a002eddf7bc630a6a249e64cc238fb6"
OUT=ROOT/"habitat-evolution-report.json"
def balanced(n):
    d=DAG()
    xs=[d.var(i+1) for i in range(n)]
    ys=[d.var(n+i+1) for i in range(n)]
    nodes=[d.equality(x,y) for x,y in zip(xs,ys)]
    while len(nodes)>1:
        nodes=[d.AND(nodes[i],nodes[i+1]) if i+1<len(nodes) else nodes[i] for i in range(0,len(nodes),2)]
    root=nodes[0]
    for i in range(1,n+1):
        root=d.exists(root,i);root=d.exists(root,n+i)
    assert root==1
    return len(d.keys)
def observe(n,w):
    cs=costs(n)
    return [cs[choose(w,n)],balanced(n)]
def main():
    raw=CACHE.read_bytes();assert sha(raw)==PARENT
    b=json.loads(raw);g=b["child"];verify(g)
    assert sha(canonical(g))==EXPECTED
    a=wake_strict(g);assert canonical(capture(a))==canonical(g["native"])
    old=b["policy_weights"]
    # Learn a separate binary selector; original policy stays frozen.
    w=[0.,0.]
    training=[]
    for n in (2,3,4,5):
        c=observe(n,old);training.append((n,c))
    for epoch in range(8):
        for n,c in training:
            label=int(c[1]<c[0]);z=w[0]+w[1]*n/10
            grad=1/(1+math.exp(-z))-label
            w[0]-=.2*grad;w[1]-=.2*grad*n/10
            action=int(w[0]+w[1]*n/10>=0)
            a.train_reward(min(c)/c[action])
    rows=[]
    for n in (6,7,8,9,10):
        c=observe(n,old);act=int(w[0]+w[1]*n/10>=0)
        rows.append({"n":n,"baseline_nodes":c[0],"balanced_nodes":c[1],"selected_nodes":c[act],"selected":act})
    old_total=sum(r["baseline_nodes"] for r in rows);new_total=sum(r["selected_nodes"] for r in rows)
    accepted=new_total<old_total and all(r["selected_nodes"]<=r["baseline_nodes"] for r in rows)
    child=genome(capture(a),g["generation"]+1,sha(canonical(g)))
    verify(child);assert child["agent_id"]==g["agent_id"]
    candidate={"parent":g,"candidate":child,"original_policy":old,"candidate_policy":w,"accepted_reference":accepted}
    p=ROOT/"habitat-candidate.json";p.write_bytes(canonical(candidate))
    assert CACHE.read_bytes()==raw
    report={"status":"REFERENCE_GAIN" if accepted else "HOLD_NO_GAIN_OR_RETENTION",
        "agent_id":g["agent_id"],"parent_generation":g["generation"],"candidate_generation":child["generation"],
        "constructor_calls_on_wake":0,"candidate_updates":32,"policy_parameters":2,
        "baseline_nodes":old_total,"selected_nodes":new_total,"holdout_rows":rows,
        "old_policy_preserved":True,"parent_sha256":EXPECTED,"candidate_sha256":sha(p.read_bytes()),
        "accepted_reference":accepted,"production_changed":False,"gs_delta":0,"p_vs_np":"OPEN"}
    OUT.write_bytes(canonical(report));print("HABITAT_TOPA_RESULT",json.dumps(report))
if __name__=="__main__":main()
