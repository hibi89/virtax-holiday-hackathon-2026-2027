from engine import *
with control() as vx:
 s=Steward(vx)
 for op in ['state','seed','plan','hold','apply','plan','apply','state']:
    s.act(op,s.guard)
    print(op,s.stage,len(s.rows),len(s.plan or {}),len(s.removed))
    if s.stage=='held':old=s.guard
    if s.stage=='stale':assert len(s.rows)==3 and not s.removed
    if s.stage=='planned' and len(s.plan)==1:
        try:s.apply(old);raise AssertionError
        except ValueError:pass
 assert s.removed==[list(s.owned)[0]] and [r['status'] for r in s.view()['rows']]==['live','hold']
 assert len(vx('network','list')['networks'])==2
 assert rule({'id':'other','labels':{}},0,set())=='external'
 assert rule({'id':'x','labels':{'managed':'lowtide'},'tags':[]},0,{'x'})=='unknown'
 print('Verified guard, survivor IDs, unknown labels and scope.')
