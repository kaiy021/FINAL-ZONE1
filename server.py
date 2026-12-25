"""FINAL ZONE • servidor de salas CS em memória."""
import asyncio, secrets, math, time, os, json
from pathlib import Path
from aiohttp import web
from types import SimpleNamespace as Obj

rooms={}
now=time.monotonic
BUY,ROUND=15,100
# preço, pente, dano, intervalo mínimo
guns={0:(1500,30,24,.107),1:(900,32,17,.073),2:(1000,6,14,.82),3:(2200,5,86,1.45),
      4:(400,12,28,.29),16:(2400,75,22,.088),17:(1700,30,27,.062),19:(1900,15,40,.26),
      20:(1600,10,7,.36),21:(700,6,48,.42)}
armor=[0,33,50,66,70]
prices={'helm':[0,200,400,700,1100],'vest':[0,300,600,1000,1300]}
def send(player,k,**data):
    p=player
    if p.ws and not p.ws.closed:
        if p.out.full(): asyncio.create_task(p.ws.close())
        else:p.out.put_nowait(dict(k=k,**data))
def cast(room,event,**data):
    for p in room.players:send(p,event,**data)
def roster(r):
    return [dict(id=p.id,nome=p.name,hero=p.hero,look=p.look,skins=p.skins,time=p.team,on=bool(p.ws),k=p.k,m=p.m) for p in r.players]
def lobby(r):
    for p in r.players:send(p,'sala',cod=r.code,eu=p.id,dono=r.players[0].id,op=r.op,js=roster(r))
def score(r,event='p',**extra):
    cast(r,event,t=r.points.copy(),js=[[p.id,p.k,p.m] for p in r.players],falta=ROUND,**extra)
def setup(r,n):
    r.op=dict(cs=True,lado=n,max=n*2,times=True,x1=False,itens=1,abates=4,tempo=2)
    for i,p in enumerate(r.players):p.team=i%2
def leave(p):
    r=p.room
    if not r:return
    if r.phase=='lobby':
        r.players.remove(p)
        p.room=None
        lobby(r)
    else:
        p.hp=0
        p.ws=None
        p.token=None
        lobby(r)
    if not any(j.ws for j in r.players):rooms.pop(r.code,None)
def bag(p):
    zero=[0]*3
    mag=[guns[g][1] if g>=0 else 0 for g in p.g]
    am=[guns[w][1]*8 if w in guns else 0 for w in range(22)]
    data=dict(id=p.id,g=p.g.copy(),r=[0,0,2 if p.epic else 0],si=zero)
    cast(p.room,'ar',**data)
    send(p,'iv',**data,nv=1,a=-1,s=p.slot,m=mag,am=am,sc=zero,ex=zero,it=[0]*5,h=p.helm,v=p.vest,sh=armor[p.vest],co=0,din=p.cash)
def buy(p,t,v):
    if type(v)!=int or not 0<=v<=21:return
    if t=='gun' and v in guns:
        if v in p.g and (v!=4 or p.epic):return
        cost=guns[v][0]
        if cost>p.cash:return
        p.slot=2 if v in (4,21) else 0 if p.g[0]<0 else 1
        if p.slot==2:p.epic=v==4
        p.g[p.slot]=v
    elif t in prices and 1<=v<=4 and getattr(p,t)<v:
        cost=prices[t][v]
        if cost>p.cash:return
        setattr(p,t,v)
    else:return
    p.cash-=cost
    bag(p)
def newround(r):
    r.n+=1
    r.phase='buy'
    r.until=now()+BUY
    cast(r,'r',n=r.n,s=BUY)
    index=[0,0]
    for p in r.players:
        side=(p.team+r.n-1)%2
        z=([-7,1,7,9],[1,-1,13,-13])[side][index[p.team]]*1.5
        index[p.team]+=1
        p.pos=[832+(49.5 if side else -49.5),5,z,(-1 if side else 1)*math.pi/2,0,2]
        p.hp=200 if p.ws else 0
        p.g=[-1,-1,4]
        p.slot=2
        p.helm=p.vest=0
        p.epic=False
        p.next=0
        p.cash=min(6000,p.cash+(1100 if r.n==1 else 2200))
        cast(r,'n',id=p.id,x=p.pos[0],y=5,z=z,f=p.pos[3],g=p.g.copy(),morto=not p.hp)
        bag(p)
    score(r)
def finish(r,w):
    if w>=0:r.points[w]+=1
    cast(r,'R',v=w+1)
    final=max(r.points)>=4 or not all(any(p.ws and p.team==t for p in r.players) for t in range(2))
    r.phase='end' if final else 'interval'
    r.until=now()+(12 if final else 4)
    score(r,'fim' if final else 'p',venceu=w)
def resolve(r,timeout=False):
    totals=[(len(team:= [p for p in r.players if p.team==t and p.hp>0]),sum(p.hp for p in team)) for t in range(2)]
    if timeout or min(totals)[0]==0:finish(r,-1 if totals[0]==totals[1] else int(totals[1]>totals[0]))
def shoot(p,c):
    r=p.room
    if p.slot>=3 or (w:=p.g[p.slot])<0 or now()<p.next-.035:return
    _,_,power,rate=guns[w]
    p.next=max(p.next,now())+rate
    ids=[]
    x,y,z,f=p.pos[:4]
    end=[x+math.sin(f)*60,y+1.4,z-math.cos(f)*60]
    for pair in (c[8] if len(c)>8 and isinstance(c[8],list) else [])[:9 if w in (2,20) else 1]:
        if not isinstance(pair,list) or len(pair)!=2:continue
        a=next((a for a in r.players if a.id==pair[0] and a.hp and a.team!=p.team),None)
        if not a:continue
        X,Y,Z=a.pos[:3]
        if w in (2,20) and math.hypot(X-x,Z-z)>46:continue
        head=bool(pair[1])
        d=round(power*(1.15 if w==4 and p.epic else 1)*(2.25*(1-[0,33,45,57,69][a.helm]/100) if head else 1-armor[a.vest]/100))
        a.hp=max(0,a.hp-d)
        ids.append(a.id)
        end=[X,Y+(1.65 if head else 1),Z]
        cast(r,'h',de=p.id,em=a.id,d=d,c=head)
        if not a.hp:
            p.k+=1
            a.m+=1
            p.cash+=300
            cast(r,'m',id=a.id,por=p.id,w=w,c=head,aj=[])
            score(r)
    cast(r,'f',id=p.id,w=w,p=end,h=ids)
    resolve(r)
def frames(p,qs):
    r=p.room
    for q in qs[:40]:
        if not p.hp or r.phase!='fight':return
        if not isinstance(q,list) or len(q)<10 or not isinstance(q[9],list) or len(q[9])!=7:continue
        x,y,z,f,b,s,n=q[9]
        if n!=r.n or not all(type(v) in (int,float) and abs(v)<1e6 for v in q[9]):continue
        if not (772<x<892 and -40<z<50 and -8<y<45 and s in range(4)):continue
        p.slot=int(s)
        p.pos=[x,y,z,f,int(b)&79,p.slot]
        for c in q[7] if isinstance(q[7],list) else []:
            if c and isinstance(c,list) and c[0]=='s' and r.phase=='fight':shoot(p,c)
def handle(p,m):
    k=m.get('k')
    r=p.room
    def error(msg):send(p,'erro',m=msg)
    if k=='ping':return send(p,'pong',t=m.get('t'),s=now()*1000)
    if k=='sair':return leave(p)
    if not r:
        if k=='criar':
            op=m['op']
            if not op.get('cs'):return error('Este servidor é exclusivo para CS. Escolha CS em Modo.')
            n=op['lado']
            if type(n)!=int or n not in (2,3,4):return error('Formato inválido')
            while (code:=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))) in rooms:pass
            rooms[code]=r=Obj(code=code,phase='lobby',players=[],serial=0,points=[0,0],n=0)
            setup(r,n)
        elif k=='entrar':
            r=rooms.get(m['cod'])
            if not r:return error('Sala não encontrada.')
            if r.phase!='lobby':return error('Partida já iniciada.')
            if len(r.players)>=r.op['max']:return error('Sala cheia.')
        else:return
        p.room=r
        r.serial+=1
        p.id=r.serial
        p.team=min(range(2),key=lambda t:sum(j.team==t for j in r.players))
        p.name=str(m.get('nome','Jogador'))[:14]
        p.hero=int(m['hero']) if m.get('hero') in range(7) else 0
        p.look=0
        p.skins=[0]*22
        p.k=p.m=p.cash=p.hp=0
        p.ready=False
        p.token=secrets.token_urlsafe(24)
        r.players.append(p)
        send(p,'ficha',ficha=p.token)
        return lobby(r)
    if r.phase=='lobby':
        if k=='time':
            p.team=1-p.team
        elif p is not r.players[0]:return
        elif k=='tira':
            j=next((j for j in r.players[1:] if j.id==m['id']),None)
            if j:send(j,'erro',m='O dono removeu você.',fora=1);leave(j)
        elif k=='op':
            n=m['op']['lado']
            if not m['op'].get('cs'):return error('Servidor exclusivo para CS.')
            if type(n)!=int or n not in (2,3,4) or len(r.players)>2*n:return error('Há jogadores demais para este formato.')
            setup(r,n)
        elif k=='comecar':
            if any(sum(j.team==t and bool(j.ws) for j in r.players)!=r.op['lado'] for t in range(2)):return error('Complete e equilibre os times.')
            r.phase='loading'
            r.until=now()+120
            cast(r,'vai',x1=True,x=832,z=0,r=90,cidade='Complexo Murado',op=r.op,js=roster(r))
            return
        lobby(r)
    elif k=='pronto' and r.phase=='loading':
        p.ready=True
        if all(j.ready for j in r.players):newround(r)
        else:cast(r,'aguarde',m=f'CARREGANDO • {sum(j.ready for j in r.players)}/{len(r.players)}')
    elif k=='i' and r.phase=='fight':frames(p,m['q'])
    elif k=='cp' and r.phase=='buy' and p.hp:buy(p,m['t'],m['v'])
def tick(r):
    left=r.until-now()
    if left<=0:
        if r.phase in ('loading','end'):
            cast(r,'retorno')
            rooms.pop(r.code,None)
            return
        if r.phase=='interval':newround(r)
        elif r.phase=='buy':r.phase='fight';r.until=now()+ROUND
        elif r.phase=='fight':resolve(r,True)
    if r.phase=='loading':return
    if r.phase=='fight':resolve(r)
    sec=max(0,math.ceil(r.until-now())) if r.phase=='fight' else ROUND
    rows=[[p.id,*p.pos[:4],p.pos[4]|(0 if p.hp else 16),'',0,0,p.pos[5],p.hp,armor[p.vest]] for p in r.players]
    for p in r.players:send(p,'s',p=rows,g=sec,t=now()*1000,z=[90,r.n,0,sec,0],life=p.hp,buy=max(0,r.until-now()) if r.phase=='buy' else 0)
async def loop():
    while True:
        await asyncio.sleep(.05)
        for r in list(rooms.values()):
            if r.phase!='lobby':tick(r)
async def writer(ws,out):
    while True:await ws.send_json(await out.get())
async def socket(req):
    ws=web.WebSocketResponse(heartbeat=20,max_msg_size=32768)
    await ws.prepare(req)
    out=asyncio.Queue(200)
    p=Obj(ws=ws,room=None,out=out)
    task=asyncio.create_task(writer(ws,out))
    send(p,'oi',cs=1,itens=1,x1=1)
    try:
        async for frame in ws:
            if frame.type!=web.WSMsgType.TEXT:break
            try:
                m=json.loads(frame.data)
                if m.get('k')=='volta' and not p.room:
                    j=next((j for r in rooms.values() for j in r.players if j.token and j.token==m.get('ficha') and not j.ws),None)
                    if not j:send(p,'semvolta');continue
                    p=j;p.ws=ws;p.out=out
                    r=p.room
                    lobby(r)
                    if r.n:
                        send(p,'r',s=max(0,r.until-now()) if r.phase=='buy' else 0,n=r.n)
                        send(p,'n',id=p.id,x=p.pos[0],y=p.pos[1],z=p.pos[2],f=p.pos[3],morto=True,g=p.g)
                        bag(p);score(r)
                else:handle(p,m)
            except (TypeError,ValueError,KeyError,AttributeError,IndexError,OverflowError,RecursionError):send(p,'erro',m='Mensagem inválida.')
    finally:
        task.cancel()
        if p.room and p.ws is ws:
            r=p.room
            p.ws=None
            if r.phase=='lobby':
                lobby(r)
                async def expire(player):
                    await asyncio.sleep(15)
                    if not player.ws:leave(player)
                asyncio.create_task(expire(p))
            else:
                p.hp=0
                lobby(r)
    return ws
async def home(req):return web.FileResponse(Path(__file__).with_name('FINAL_ZONE_CS.html'))
async def status(req):return web.json_response({'fz':1,'cs':1,'csOnly':True})
async def run(app):
    t=asyncio.create_task(loop())
    yield
    t.cancel()
app=web.Application()
app.add_routes([web.get('/',home),web.get('/fz',status),web.get('/ws',socket)])
app.cleanup_ctx.append(run)
if __name__=='__main__':web.run_app(app,host='0.0.0.0',port=int(os.getenv('PORT','8080')))
