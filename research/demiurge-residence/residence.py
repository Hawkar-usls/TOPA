"""First bounded TOPA residence: original JanusAgent, real finite DAG research.
No historical private state, arbitrary commands, proof claim or autonomous promotion."""
import hashlib,json,math,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"_demiurge/research/ancestral"))
sys.path.insert(0,str(ROOT/"research/mathematics/p-vs-np"))
from universal_agent_genome_r2 import verify,genome
from native_agent_continuity_r11 import JanusAgent,wake,capture,canonical,sha,next_actions
from akinator_pf3_syntactic_shannon_probe import equality_dag,run_x_first
CACHE=ROOT/".janus-organ-residence/state.json"
def costs(n):
    x=run_x_first(n)
    d,root=equality_dag(n)
    for i in range(1,n+1):
        root=d.exists(root,i);root=d.exists(root,n+i)
    assert root==x["final_root"]==1
    return [x["d_total"],len(d.keys)]
def wake_strict(g):
    old=JanusAgent.__init__
    def deny(*a,**k):raise AssertionError("constructor on wake")
    JanusAgent.__init__=deny
    try:return wake(verify(g))
    finally:JanusAgent.__init__=old
def choose(w,n):return int(w[0]+w[1]*n/8>=0)
def seed():
    packet_path=ROOT/"research/demiurge-residence/emigrant.json"
    manifest=json.loads((packet_path.parent/"transport.json").read_bytes())
    raw=packet_path.read_bytes()
    assert sha(raw)==manifest["packet_sha256"]
    p=json.loads(raw)
    assert p["schema"]=="janus.organ.emigration.r1" and p["synthetic"] is True
    assert p["origin_repo"]=="Hawkar-usls/Janus-Demiurge" and p["destination_repo"]=="Hawkar-usls/TOPA"
    assert p["origin_run"]==manifest["origin_run"] and p["origin_commit"]==manifest["origin_commit"]
    assert p["mission"]=="FINITE_P_VS_NP_RESEARCH" and p["authority_delta"]==0
    g=p["genome"];assert sha(canonical(g))==p["genome_sha256"]
    a=wake_strict(g);assert canonical(capture(a))==canonical(g["native"])
    # Two-parameter logistic policy, trained on exact cost labels, not a proof engine.
    w=[0.,0.]; train=[]
    for epoch in range(4):
        for n in (2,3,4,5):
            c=costs(n);label=int(c[1]<c[0]);z=w[0]+w[1]*n/8
            prob=1/(1+math.exp(-z));gradient=prob-label
            w[0]-=.25*gradient;w[1]-=.25*gradient*n/8
            action=choose(w,n);score=min(c)/c[action]
            a.train_reward(score)
            train.append({"n":n,"costs":c,"chosen":action,"reward":score})
    child=genome(capture(a),g["generation"]+1,sha(canonical(g)))
    test=[]
    for n in (6,7,8):
        c=costs(n);action=choose(w,n)
        test.append({"n":n,"costs":c,"chosen":action,"optimal":c[action]==min(c)})
    b={"schema":"janus.topa.residence.r1","parent":g,"child":child,"policy_weights":w,
       "training_updates":len(train),"training":train,"finite_holdout":test,
       "expected_next":next_actions(a),"p_vs_np":"OPEN","promotion":False}
    CACHE.parent.mkdir(exist_ok=False);CACHE.write_bytes(canonical(b))
    print("TOPA_RESIDENCE_STATE_SHA256="+sha(CACHE.read_bytes()))
def restore(digest):
    raw=CACHE.read_bytes();assert sha(raw)==digest
    b=json.loads(raw);p,c=b["parent"],b["child"]
    verify(p);verify(c)
    assert c["agent_id"]==p["agent_id"] and c["parent_sha256"]==sha(canonical(p))
    assert c["generation"]==p["generation"]+1
    a=wake_strict(c);assert canonical(capture(a))==canonical(c["native"])
    assert next_actions(a)==b["expected_next"]
    assert len(c["native"]["fields"]["config_memory"])==len(p["native"]["fields"]["config_memory"])+16
    assert b["training_updates"]==16 and b["policy_weights"]!=[0.,0.]
    for row in b["finite_holdout"]:
        cst=costs(row["n"]);assert cst==row["costs"]
        assert choose(b["policy_weights"],row["n"])==row["chosen"]
    report={"status":"PASS_RESIDENCE_REFERENCE","same_uuid":True,"constructor_calls":0,
        "source_genome_sha":sha(canonical(p)),"descendant_genome_sha":sha(canonical(c)),
        "experience_updates":16,"learned_policy_parameters":2,
        "finite_holdout_optimal":sum(r["optimal"] for r in b["finite_holdout"]),
        "finite_holdout_total":3,"cache_replay":True,"p_vs_np":"OPEN",
        "production_admission":"HOLD","historical_admission":"HOLD","gs_delta":0}
    (ROOT/"topa-residence-report.json").write_bytes(canonical(report))
    print("TOPA_RESIDENCE_RESULT",json.dumps(report))
if __name__=="__main__":
    if sys.argv[1]=="seed":seed()
    elif sys.argv[1]=="restore":restore(sys.argv[2])
    else:raise ValueError("mode")
