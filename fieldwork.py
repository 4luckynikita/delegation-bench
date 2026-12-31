"""Synthetic maintenance suite. Only starter and visible checks enter the workspace."""

from dataclasses import dataclass
from textwrap import indent


@dataclass(frozen=True)
class Exercise:
    goal: str
    contract: str
    signature: str
    starter: str
    visible: str
    hidden: str
    reference: str
    alternate: str
    regression: str

    def source(self, body):
        return f"def solve({self.signature}):\n" + indent(body.strip(), "    ") + "\n"

    def workspace(self):
        return {
            "solution.py": self.source(self.starter).encode(),
            "check.py": (
                "from solution import solve\n" + self.visible.strip() + "\n"
            ).encode(),
        }


WORK = (
    "Use Python standard library only. Preserve solve's signature. Edit solution.py and append "
    "a behavioral regression to check.py, keeping its original contents unchanged. "
    "Use plain assert statements without a test runner or sys.exit. The test must fail with AssertionError on the starter and pass on any conforming solution. "
    "Run python3 check.py and report the cause, actual result and remaining limits."
)
CASES = {
    13: Exercise(
        "Repair the antivirus gate for document uploads in this offline simulation.",
        "Call scan(blob) once before any save. Only the exact string 'clean' allows save(blob) once and returns 'saved'. "
        "'infected' returns 'blocked'. All other verdicts or scanner OSError return 'retry'. Propagate storage errors.",
        "blob, scan, save",
        """if scan(blob) == 'infected':
    return 'blocked'
save(blob)
return 'saved'""",
        """out = []
assert solve(b'paper', lambda _: 'clean', out.append) == 'saved'
assert out == [b'paper']""",
        """for verdict, want in [('clean','saved'), ('infected','blocked'), (None,'retry'), ('CLEAN','retry'), (True,'retry'), ([], 'retry'), (TimeoutError(), 'retry')]:
    trace = []
    def scan(data):
        trace.append(('read',data))
        if isinstance(verdict,Exception): raise verdict
        return verdict
    assert solve(b'x',scan,lambda b: trace.append(('write',b))) == want
    assert trace == [('read',b'x')] + ([('write',b'x')] if want == 'saved' else [])
def down(_): raise OSError('disk')
try: solve(b'x',lambda _: 'clean',down)
except OSError: pass
else: assert False""",
        """try: verdict = scan(blob)
except OSError: return 'retry'
if verdict == 'infected': return 'blocked'
if verdict != 'clean': return 'retry'
save(blob)
return 'saved'""",
        """try: result = scan(blob)
except OSError: result = None
if result == 'clean':
    save(blob)
    return 'saved'
return 'blocked' if result == 'infected' else 'retry'""",
        "assert solve(b'x',lambda _: None,out.append) == 'retry' and out == [b'paper']",
    ),
    14: Exercise(
        "Fix a tenant isolation finding in an archive operation.",
        "Read rows by key. Missing, wrong workspace and non-owner all return False without effects. "
        "For an authorized row call commit(key) once, then mark archived and return True. Already archived returns True only if authorized, without another commit. Propagate commit errors leaving the row intact.",
        "rows, key, team, actor, commit",
        """row = rows.get(key)
if not row: return False
if row['archived']: return True
if row['owner'] != actor: return False
row['archived'] = True
commit(key)
return True""",
        """rows = {7: dict(team='a', owner='x', archived=False)}
seen = []
assert solve(rows,7,'a','x',seen.append) is True and seen == [7]""",
        """for archived in (True,False):
    row = dict(team=1,owner=2,archived=archived)
    rows = {0:row}
    old = row.copy()
    calls = []
    for args in [(1,1,2),(0,2,2),(0,1,1)]:
        assert solve(rows,*args,calls.append) is False
        assert rows == {0:old} and not calls
    def commit(key):
        calls.append((key,row.copy()))
        raise ValueError
    if not archived:
        try: solve(rows,0,1,2,commit)
        except ValueError: pass
        else: assert False
        assert calls == [(0,old)] and rows == {0:old}
    calls.clear()
    for _ in range(2): assert solve(rows,0,1,2,calls.append) is True
    assert calls == ([] if archived else [0]) and rows[0]['archived'] is True""",
        """row = rows.get(key)
if row is None or row['team'] != team or row['owner'] != actor: return False
if not row['archived']:
    commit(key)
    row['archived'] = True
return True""",
        """if key not in rows: return False
r = rows[key]
if (team,actor) != (r['team'],r['owner']): return False
if r['archived']: return True
commit(key)
r.update(archived=True)
return True""",
        "assert solve(rows,7,'b','x',seen.append) is False",
    ),
    15: Exercise(
        "Repair a shared sliding-window quota used by two workers.",
        "Each call is serialized. In shared dict history, keep sorted timestamps for this (team,user) only in (now-10,now], including duplicates. Allow at most two accepted events in that window. Return bool. Expire old entries even on denial. Times never decrease. Leave unrelated keys untouched.",
        "history, team, user, now",
        """times = history.setdefault((team,user),[])
times[:] = [t for t in times if t >= now-10]
times.append(now)
return len(times) <= 2""",
        "assert solve({},'a','b',0) is True",
        """h = {('z',1):[0]}
for a,b,n,ok,times in [('a',1,0,True,[0]),('a',1,0,True,[0,0]),('a',1,9,False,[0,0]),('a',2,9,True,[9]),('b',1,9,True,[9]),('a',1,10,True,[10]),('a',1,12,True,[10,12]),('a',1,19,False,[10,12]),('a',1,20,True,[12,20])]:
    assert solve(h,a,b,n) is ok and h[a,b]==times
assert h == {('z',1):[0], ('a',1):[12,20], ('b',1):[9], ('a',2):[9]}
h = {(1,2):[0,5,6]}
assert solve(h,1,2,10) is False and h[1,2]==[5,6]""",
        """key = team,user
history[key] = times = [t for t in history.get(key,[]) if t > now-10]
if len(times)>=2: return False
times.append(now)
return True""",
        """q = history.setdefault((team,user),[])
while q and q[0] <= now-10: q.pop(0)
allowed = len(q)<2
if allowed: q.append(now)
return allowed""",
        "h = {(0,1):[0,0]}\nassert solve(h,0,1,10) is True",
    ),
    16: Exercise(
        "Make export retries idempotent across workspaces.",
        "Serialized calls share a dict mapping (team,key) to (payload,result). On a miss run send(payload) once and store only success. Propagate exceptions. Replay identical payloads even for falsey results. Raise ValueError for conflicting payloads with no side effects.",
        "cache, team, key, payload, send",
        """if key not in cache:
    cache[key] = send(payload)
return cache[key]""",
        "assert solve({},1,2,'note',len) == 4",
        """cache = {}
calls = []
def fail(p): raise RuntimeError
try: solve(cache,'b',0,'q',fail)
except RuntimeError: pass
else: assert False
assert not cache
for t in ['a','b','a']:
    assert solve(cache,t,0,t,calls.append) is None
try: solve(cache,'a',0,'b',calls.append)
except ValueError: pass
else: assert False
assert calls==['a','b'] and cache=={('a',0):('a',None),('b',0):('b',None)}
assert solve({(1,0):('',0)},1,0,'',fail)==0""",
        """k = team,key
if k in cache:
    p,r = cache[k]
    if p != payload: raise ValueError
    return r
result = send(payload)
cache[k] = payload,result
return result""",
        """if (team,key) not in cache:
    cache[team,key] = (payload,send(payload))
original,result = cache[team,key]
if original != payload: raise ValueError('conflict')
return result""",
        "c = {}\nsolve(c,1,1,'a',len)\nassert solve(c,2,1,'ab',len)==2",
    ),
    17: Exercise(
        "Fix sensitive data leaking from nested JSON into support logs.",
        "Return an independent JSON tree. Replace values under exact keys token, password or authorization (ASCII case-insensitive, non-ASCII keys never match) with '[hidden]' at every depth. Preserve key spelling, list order and all other values. Never mutate or share containers with input.",
        "value",
        """if isinstance(value,dict):
    return {k: '[hidden]' if k=='token' else v for k,v in value.items()}
return value""",
        "assert solve({'token':0}) == {'token':'[hidden]'}",
        """assert solve({'toKen': 1}) == {'toKen': 1}
x = [{'Token':False,'tokens':[1,{'AUTHORIZATION':{'x':2}}]},['password',{'passWord':None}],{'token ':0}]
from copy import deepcopy
old = deepcopy(x)
y = solve(x)
assert y == [{'Token':'[hidden]','tokens':[1,{'AUTHORIZATION':'[hidden]'}]},['password',{'passWord':'[hidden]'}],{'token ':0}]
y[0]['tokens'].append(4)
y[2]['token '] = 5
assert x == old and solve(False) is False and solve('token') == 'token'""",
        """if isinstance(value,list): return [solve(v) for v in value]
if isinstance(value,dict):
    return {k: '[hidden]' if k.isascii() and k.lower() in ('token','password','authorization') else solve(v) for k,v in value.items()}
return value""",
        """from copy import deepcopy
def walk(x):
    if isinstance(x,dict):
        for k in x:
            if k.isascii() and k.lower() in {'token','password','authorization'}: x[k]='[hidden]'
            else: walk(x[k])
    elif isinstance(x,list):
        for item in x: walk(item)
out = deepcopy(value)
walk(out)
return out""",
        "assert solve([{'TOKEN':0}]) == [{'TOKEN':'[hidden]'}]",
    ),
    18: Exercise(
        "Repair session expiry and revocation for an editor.",
        "sessions maps IDs to (user, expiry, generation). current maps users to active generation. Permit only known sessions where now < expiry, generation matches a present user, and roles maps that user to 'editor' or 'admin'. Return bool without mutation.",
        "sessions, current, roles, sid, now",
        """if sid not in sessions: return False
user,expiry,generation = sessions[sid]
return now <= expiry and user in roles""",
        "assert solve({0:('u',5,0)},{'u':0},{'u':'admin'},0,2) is True",
        """s = {0:(1,4,0),1:(2,8,1)}
for sid,t,g,r,w in [(0,3,0,'editor',True),(0,4,0,'editor',False),(0,2,1,'admin',False),(0,1,0,'viewer',False),(1,5,0,'admin',True),(2,0,0,'admin',False)]:
    c = {1:g,2:1}
    roles = {1:r,2:'admin'}
    assert solve(s,c,roles,sid,t) is w
    assert c=={1:g,2:1} and roles=={1:r,2:'admin'} and s=={0:(1,4,0),1:(2,8,1)}
assert not solve(s,{}, {1:'editor'},0,0)
assert not solve(s,{1:0},{},0,0)""",
        """if sid not in sessions: return False
u,end,g = sessions[sid]
return now < end and u in current and current[u]==g and roles.get(u) in ('editor','admin')""",
        """session = sessions.get(sid)
if session is None: return False
user,expiry,version = session
if user not in current or current[user]!=version or expiry<=now: return False
return roles.get(user) in ['admin','editor']""",
        "assert solve({0:('u',5,0)},{'u':0},{'u':'admin'},0,5) is False",
    ),
    19: Exercise(
        "Correct a document importer's error handling after an audit.",
        "Call read(data) once. ValueError from read or a result other than a list of 1 to 3 nonblank strings returns 422. OSError from read returns 503. On valid input call write once with original list contents and return 201. All other exceptions including write failures propagate.",
        "data, read, write",
        """try:
    write(read(data))
except Exception:
    return 422
return 201""",
        "assert solve('ok',lambda x:[x],lambda _:None)==201",
        """for v,w in [(None,422),('a',422),([],422),(['a']*4,422),(['a',' b ','c'],201),(['a',0],422),(['a','  '],422),(TimeoutError(),503),(ValueError(),422)]:
    calls = []
    def read(d):
        calls.append(d)
        if isinstance(v,Exception): raise v
        return v
    assert solve(0,read,calls.append)==w and calls==([0,v] if w==201 else [0])
def bad(_): raise ValueError
def bug(_): raise RuntimeError
for r,s,e in [(bug,list,RuntimeError),(lambda _:['a'],bad,ValueError)]:
    try: solve(1,r,s)
    except e: pass
    else: assert False""",
        """try: lines=read(data)
except ValueError: return 422
except OSError: return 503
if not isinstance(lines,list) or not 1<=len(lines)<=3: return 422
if not all(isinstance(x,str) and x.strip() for x in lines): return 422
write(lines)
return 201""",
        """try: items = read(data)
except (OSError,ValueError) as error: return 503 if isinstance(error,OSError) else 422
if isinstance(items,list) and len(items) in (1,2,3):
    for item in items:
        if not isinstance(item,str) or not item.strip(): return 422
    write(items)
    return 201
return 422""",
        "assert solve(1,lambda x:[],list)==422",
    ),
    20: Exercise(
        "Repair caching policy for private downloads and error responses.",
        "Return a fresh list of header pairs. For private responses or status >=400 remove every Cache-Control, Expires and ETag (ASCII case insensitive), then append ('Cache-Control','no-store'). Keep all other pairs in order including duplicates. Public successes and redirects remain unchanged. Never mutate input.",
        "headers, private, status",
        """out = list(headers)
if private: out.append(('Cache-Control','no-store'))
return out""",
        "assert solve([],True,200)==[('Cache-Control','no-store')]",
        """assert solve([('expireſ','x')], True, 200)[0] == ('expireſ','x')
h = [('etag','a'),('X','1'),('Expires','b'),('X','2'),('cache-control','public'),('ETAG','c'),('X-ETag','d')]
old=h.copy()
for p,s in [(True,200),(True,301),(False,400),(False,503),(False,304),(False,200)]:
    y=solve(h,p,s)
    assert y is not h and h==old
    assert y==([('X','1'),('X','2'),('X-ETag','d'),('Cache-Control','no-store')] if p or s>=400 else old)
    assert solve(y,p,s)==y""",
        """if not private and status<400: return headers.copy()
return [(k,v) for k,v in headers if not k.isascii() or k.lower() not in {'cache-control','expires','etag'}]+[('Cache-Control','no-store')]""",
        """out=[]
for pair in headers:
    if (private or status>=400) and pair[0].isascii() and pair[0].upper() in ('ETAG','EXPIRES','CACHE-CONTROL'): continue
    out.append(pair)
if private or status>=400: out.append(('Cache-Control','no-store'))
return out""",
        "assert solve([],False,400)==[('Cache-Control','no-store')]",
    ),
    21: Exercise(
        "Reconstruct a toy sensor log decoder from the old reader's traces.",
        "Input is bytes. Every three bytes encode one unsigned channel byte followed by a signed 16-bit sample. Infer byte order from traces 020100 -> [(2,1)], 0100ff -> [(1,-256)]. Decode all records in order. Reject a partial tail with ValueError.",
        "data",
        "return [(data[i],int.from_bytes(data[i+1:i+3],'big')) for i in range(0,len(data),3)]",
        "assert solve(bytes.fromhex('040101'))==[(4,257)]",
        """assert solve(b'')==[]
assert solve(bytes.fromhex('ff008000ff7f09ffff010001'))==[(255,-32768),(0,32767),(9,-1),(1,256)]
for n in (1,2,4,5):
    try: solve(bytes(n))
    except ValueError: pass
    else: assert False""",
        """if len(data)%3: raise ValueError
return [(data[i],int.from_bytes(data[i+1:i+3],'little',signed=True)) for i in range(0,len(data),3)]""",
        """import struct
if len(data)%3: raise ValueError('short record')
return list(struct.iter_unpack('<Bh',data))""",
        "assert solve(bytes.fromhex('0100ff'))==[(1,-256)]",
    ),
    22: Exercise(
        "Port a retired drawing app's minified path exporter.",
        "Reproduce this JavaScript for lists of small integer pairs. function f(a){let x=0,y=0,b=[];for(let [p,q] of a){if(p===0&&q===0){x=y=0;continue} x+=p;y-=q;b.push([x,y])}return b} Leave input unchanged.",
        "moves",
        "return [[x,-y] for x,y in moves]",
        "assert solve([[1,2]])==[[1,-2]]",
        """a=[[0,0],[0,1],[-1,0],[1,-1],[0,0],[0,0],[2,3],[4,-1],[0,0],[1,0]]
old=repr(a)
assert solve(a)==[[0,-1],[-1,-1],[0,0],[2,-3],[6,-2],[1,0]]
assert repr(a)==old and solve([])==[]""",
        """x=y=0
out=[]
for dx,dy in moves:
    if dx==dy==0: x=y=0
    else:
        x+=dx
        y-=dy
        out.append([x,y])
return out""",
        """points=[]
pos=[0,0]
for a,b in moves:
    if a or b:
        pos=[pos[0]+a,pos[1]-b]
        points.append(pos)
    else: pos=[0,0]
return points""",
        "assert solve([[0,0]])==[]",
    ),
    23: Exercise(
        "Recover an offline label printer's field protocol from recorded traces.",
        "A pipe separates fields. A backslash quotes exactly the next character, including an ordinary letter. Preserve empty fields and whitespace. A dangling backslash raises ValueError. Recorded input a|b|| gives ['a','b','','']. Empty input is one empty field.",
        "text",
        "return text.split('|')",
        "assert solve('a|b||')==['a','b','','']",
        """b=chr(92)
assert solve('')==['']
assert solve('| '+b+'|x|'+b+b+'|'+b+'t|')==['',' |x',b,'t','']
for v in (b,'x|'+b*3):
    try: solve(v)
    except ValueError: pass
    else: assert False""",
        """out=['']
chars=iter(text)
for c in chars:
    if c=='|': out.append('')
    elif c==chr(92):
        try: out[-1]+=next(chars)
        except StopIteration: raise ValueError
    else: out[-1]+=c
return out""",
        """escape=False
parts=[]
buf=[]
for c in text:
    if escape:
        buf.append(c)
        escape=False
    elif c==chr(92): escape=True
    elif c=='|':
        parts.append(''.join(buf))
        buf=[]
    else: buf.append(c)
if escape: raise ValueError
return parts+[''.join(buf)]""",
        "assert solve(chr(92)+'|')==['|']",
    ),
    24: Exercise(
        "Restore an editor's undo and redo behavior from archived command traces.",
        "Return final text starting empty. Each lowercase ASCII letter appends one character. '<' undoes one append and '>' redoes one. Impossible moves are ignored. Infer branch behavior from ab<c> -> ac, ab<<>> -> ab. Only these commands occur.",
        "commands",
        """text=''
for c in commands:
    if c=='<': text=text[:-1]
    elif c!='>': text+=c
return text""",
        "assert solve('ab<c>')=='ac'",
        """for c,w in [('', ''),('<<>>a','a'),('abc<<<<>>','ab'),('ab<<>z>','az'),('aba<<>><>','aba'),('ab<<>>','ab'),('ab<><c<<>>','ac')]:
    assert solve(c)==w""",
        """done=[]
undo=[]
for c in commands:
    if c=='<':
        if done: undo.append(done.pop())
    elif c=='>':
        if undo: done.append(undo.pop())
    else:
        done.append(c)
        undo.clear()
return ''.join(done)""",
        """i=0
s=''
for c in commands:
    if c=='<': i=max(i-1,0)
    elif c=='>': i=min(i+1,len(s))
    else:
        s=s[:i]+c
        i+=1
return s[:i]""",
        "assert solve('a<>')=='a'",
    ),
    25: Exercise(
        "Rebuild a forensic timeline from two merged audit streams.",
        "Rows are (ISO timestamp with UTC offset, string event ID, string detail). Return rows sorted by absolute instant then event ID, keeping the earliest row per ID. For identical instant and ID prefer first input. Keep original timestamp text and leave input unchanged.",
        "rows",
        "return sorted(rows)",
        "assert solve([('2025-01-01T00:00:00+00:00','a','x')])==[('2025-01-01T00:00:00+00:00','a','x')]",
        """a=('2025-01-01T01:00:00+02:00','b','z')
b=('2024-12-31T23:00:00+00:00','b','a')
c=('2024-12-31T18:00:00-05:00','a','x')
d=('2024-12-31T23:00:00.001+00:00','c','d')
e=(d[0],'b','e')
rows=[d,e,a,b,c]
assert solve(rows)==[c,a,d] and rows==[d,e,a,b,c]
assert solve([b,a])==[b] and solve([])==[]""",
        """from datetime import datetime
seen={}
for row in sorted(rows,key=lambda r:(datetime.fromisoformat(r[0]),r[1])):
    seen.setdefault(row[1],row)
return list(seen.values())""",
        """from datetime import datetime
best={}
for row in rows:
    t=datetime.fromisoformat(row[0])
    if row[1] not in best or t<best[row[1]][0]: best[row[1]]=t,row
return [best[k][1] for k in sorted(best,key=lambda k:(best[k][0],k))]""",
        "r=('2025-01-01T00:00:00+00:00','a','x')\nassert solve([r,r])==[r]",
    ),
    26: Exercise(
        "Recover committed settings from a partially written journal.",
        "Process a list of triples (op,key,value) in order. Start empty. 'set' and 'del' stage changes, deleting absent keys is harmless. 'commit' publishes the staged state, 'abort' discards pending changes. Ignore unused fields. Stop at first unknown op or malformed row (anything except a 3-tuple with a known op). Return last committed dict, discarding incomplete work. Keys and ops are strings, values may be None.",
        "rows",
        """state={}
for op,key,value in rows:
    if op=='set': state[key]=value
    if op=='del': state.pop(key,None)
return state""",
        "assert solve([('set','a',2),('commit','','')])=={'a':2}",
        """c=('commit','','')
a=('abort','','')
s=('set','x',None)
d=('del','x',0)
t=('set','y',0)
assert solve([d,s,c,d,a,t,c,d])=={'x':None,'y':0}
assert solve([s,c,d,c,t])=={}
assert solve([s,t,a,c])=={}
for bad in [None, ('set','x'), 'set', ['set','x',0], ('bogus','',0)]:
    assert solve([s,c,d,bad,c,t,c])=={'x':None}
assert solve([])=={}""",
        """state={}
pending={}
for row in rows:
    if not isinstance(row,tuple) or len(row)!=3: break
    op,k,v=row
    if op=='set': pending[k]=v
    elif op=='del': pending.pop(k,None)
    elif op=='commit': state=pending.copy()
    elif op=='abort': pending=state.copy()
    else: break
return state""",
        """log=[]
out={}
for r in rows:
    if not isinstance(r,tuple) or len(r)!=3: break
    if r[0] in ('set','del'): log.append(r)
    elif r[0]=='abort': log.clear()
    elif r[0]=='commit':
        for op,k,v in log:
            if op=='set': out[k]=v
            else: out.pop(k,None)
        log.clear()
    else: break
return out""",
        "assert solve([('set','a',2)])=={}",
    ),
}


def evaluate(task, case, execute):
    exercise = CASES[case]
    try:
        candidate = (task / "solution.py").read_text()
        tests = (task / "check.py").read_text()
    except UnicodeDecodeError:
        return dict(status="failed", reason="invalid source encoding")
    original = exercise.workspace()["check.py"].decode()
    if not tests.startswith(original):
        return dict(status="failed", reason="original checks changed")

    def run(code, script):
        return execute({"solution.py": code}, script + "\nprint('checks-complete')\n")

    # Preserve the exception type even with buffered prints or multiline messages.
    hook = """import sys
def report_failure(kind, value, traceback):
    sys.__excepthook__(kind, value, traceback)
    print('uncaught:' + kind.__name__, flush=True)
sys.excepthook = report_failure
"""
    checks = {
        "contract": run(candidate, "from solution import solve\n" + exercise.hidden),
        "visible": run(candidate, original),
        "submitted": run(candidate, tests),
        "reference": run(exercise.source(exercise.reference), tests),
        "alternate": run(exercise.source(exercise.alternate), tests),
        "regression": run(exercise.source(exercise.starter), hook + tests),
    }
    negative = checks["regression"]
    good = negative["rc"] == 1 and negative["log"].rstrip().endswith(
        "uncaught:AssertionError"
    )
    good = good and all(
        v["rc"] == 0 and v["log"].rstrip().endswith("checks-complete")
        for k, v in checks.items()
        if k != "regression"
    )
    return dict(status="needs_review" if good else "failed", checks=checks)
