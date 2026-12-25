"""Teste local com clientes WebSocket. Execute python test_cs.py."""
import asyncio
from aiohttp.test_utils import TestClient, TestServer
import server

async def receive(ws,k):
    while True:
        m=await ws.receive_json(timeout=4)
        if m['k']==k or (k=='pong' and m['k']=='R'):return m

async def test(client,n):
    users=[]
    for i in range(2*n+1):
        w=await client.ws_connect('/ws')
        assert (await receive(w,'oi'))['cs']
        if not i:
            await w.send_json(dict(k='criar',op=dict(cs=True,lado=n)))
            code=(await receive(w,'sala'))['cod']
            await w.send_json(dict(k='comecar'))
            assert 'Complete' in (await receive(w,'erro'))['m']
        else:
            await w.send_json(dict(k='entrar',cod=code))
            if i==2*n:
                assert 'cheia' in (await receive(w,'erro'))['m']
                await w.close()
                break
            state=await receive(w,'sala')
        users.append(w)
    assert [p['time'] for p in state['js']]==[0,1]*n
    host=users[0]
    await host.send_json(dict(k='comecar'))
    for w in users:
        await receive(w,'vai')
        await w.send_json(dict(k='pronto'))
    r=server.rooms[code]
    for rd in range(1,5):
        assert (await receive(host,'r'))['n']==rd
        await receive(host,'iv')
        await host.send_json(dict(k='cp',t='gun',v=1))
        assert (await receive(host,'iv'))['g'][0]==1
        r.until=0
        await asyncio.sleep(.09)
        async def hit(target):
            r.players[0].next=0
            await host.send_json(dict(k='i',q=[[0,0,0,0,0,0,0,[['s',0,0,0,0,0,0,0,[[target,1]]]],0,[832,5,0,0,0,0,rd]]]))
            await host.send_json(dict(k='ping',t=0))
            await receive(host,'pong')
        await hit(3)
        assert r.players[2].hp==200
        for i in range(2,n*2+1,2):
            assert r.phase=='fight'
            for j in range(6):await hit(i)
        print(rd,r.phase,[p.hp for p in r.players])
        assert r.phase in ('interval','end')
        assert r.points==[rd,0]
        if rd<4:r.until=0
    assert (await receive(host,'fim'))['venceu']==0
    for w in users:await w.close()
    print(n,'x',n,'OK')
async def main():
    async with TestClient(TestServer(server.app)) as c:
        assert (await (await c.get('/fz')).json())['fz']
        assert b'FINAL' in await (await c.get('/')).read()
        for n in (2,3,4):await test(c,n)
if __name__=='__main__':asyncio.run(main())
