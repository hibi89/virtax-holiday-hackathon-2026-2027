"""Lowtide | one isolated controller, one local operator."""
import json, sys, hashlib, time, re, secrets
from lab import control

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def rule(row,now,owned):
    if row['id'] not in owned or row['labels'].get('managed')!='lowtide': return 'external'
    if row['tags']:return 'hold'
    expiry=row['labels'].get('until','')
    if not re.fullmatch('[0-9]{10}',expiry):return 'unknown'
    return 'expired' if int(expiry)<=now else 'live'

class Steward:
    def __init__(self,vx):
        self.vx=vx
        self.owned={}
        self.events=[]
        self.stage='empty'
        self.plan=None
        self.removed=[]
        self.proof={}
        self.guard=''
        self.run=secrets.token_hex(4)
    def log(self,op,detail):
        self.events.append(dict(op=op,detail=detail,t=time.strftime('%H:%M:%S',time.gmtime())))
    def create(self,name,ttl,team):
        made=self.vx('network','create','--name',name,'--label','managed=lowtide','--label','team='+team,'--label','until='+str(int(time.time())+ttl))
        self.owned[made['id']]=made
        self.log('CREATE',name+' / '+made['id'][-6:])
    def inventory(self):
        self.rows=self.vx('network','list')['networks']
        self.rows.sort(key=lambda row:row['made'])
        return self.rows
    def review(self):
        rows=self.inventory()
        now=int(time.time())
        self.plan={r['id']:fingerprint(r) for r in rows if rule(r,now,self.owned)=='expired'}
        self.guard=secrets.token_hex(12)
        self.log('PLAN',str(len(self.plan))+' eligible / '+str(len(rows))+' total')
        self.stage='planned'
    def apply(self,token):
        if not self.plan or not secrets.compare_digest(token,self.guard):
            raise ValueError('Review required')
        plan=self.plan
        self.plan=None
        self.guard=''
        self.stage='uncertain'
        def valid(uid):
            r=self.vx('network','get',uid)
            return r['id']==uid and rule(r,int(time.time()),self.owned)=='expired' and fingerprint(r)==plan[uid]
        def stale(uid):
            self.stage='stale' if not self.removed else 'partial'
            self.log('BLOCK',uid[-6:]+' changed / '+str(len(self.removed))+' removed')
            self.inventory()
        for uid in plan:
            if not valid(uid):return stale(uid)
        self.log('CHECK','All candidates unchanged')
        for uid in plan:
            if not valid(uid):return stale(uid)
            result=self.vx('network','remove',uid)
            if result.get('removed')!=uid:raise RuntimeError('unconfirmed')
            self.removed.append(uid)
            self.log('REMOVE','Exact ID / '+uid[-6:])
        rows=self.inventory()
        actual={r['id'] for r in rows}
        if actual!=set(self.owned)-set(self.removed):raise RuntimeError('inventory changed')
        self.stage='verified'
        self.log('VERIFY',f'{len(self.removed)} removed / {len(actual)} retained')
        self.proof=dict(run=self.run,source='virtax-control + vx',created=list(self.owned.values()),removed=self.removed,retained=rows,events=self.events)
    def act(self,action,token='',name='',minutes=0):
        if action=='create' and self.stage in ('empty','ready','stale') and re.fullmatch('[a-z][a-z0-9-]{0,23}',name) and type(minutes)==int and 1<=minutes<=1440 and len(self.owned)<24:
            self.create(name,minutes*60,'Studio')
            self.inventory()
            self.stage='ready'
        elif action=='seed' and self.stage=='empty':
            self.stage='uncertain'
            self.create('preview-42',-3600,'Atlas')
            self.create('preview-42',7200,'Orbit')
            self.create('preview-17',-1200,'Lima')
            self.inventory()
            self.stage='ready'
        elif action=='plan' and self.stage in ('ready','stale','planned','held'):self.review()
        elif action=='hold' and self.stage=='planned' and len(self.plan)>1:
            key=list(self.plan)[-1]
            self.vx('network','update',key,'--tag','hold')
            self.log('UPDATE',key[-6:]+' / hold added')
            self.inventory()
            self.stage='held'
        elif action=='apply' and self.stage in ('held','planned'):self.apply(token)
        elif action=='state':self.inventory()
        else:raise ValueError('Invalid action')
    def view(self):
        return dict(stage=self.stage,events=self.events,token=self.guard,plan=list(self.plan or {}),rows=[dict(**r,status=rule(r,int(time.time()),self.owned)) for r in self.rows],proof=self.proof,removed=self.removed)

def run():
    with control() as vx:
        obj=Steward(vx)
        for line in sys.stdin:
            try:
                msg=json.loads(line)
                if msg['action']=='reset':
                    obj=Steward(vx)
                obj.act(msg['action'],msg.get('token',''),msg.get('name',''),msg.get('minutes',0))
                answer=obj.view()
            except ValueError:answer={'error':'Invalid or consumed plan. Refresh the inventory.'}
            except Exception:
                obj.stage='uncertain'
                answer={'error':'Controller did not confirm. Stop and inspect the cluster.'}
            print(json.dumps(answer),flush=True)
if __name__=='__main__':run()
