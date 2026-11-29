"""Account isolation, timed catch, single-use token and economy regression."""
from test_flows import logged_admin, register_user, clean_database
from fastapi.testclient import TestClient
from app import app, db
import fishing_game as game

def test_fishing_game_round_trip(monkeypatch):
    admin=logged_admin()
    a=register_user(admin,'fishing_alice')
    b=register_user(admin,'fishing_bob')
    assert TestClient(app).get('/api/fishing').status_code in (401,403)
    assert admin.get('/api/fishing').status_code==403
    now=[1800000000000]
    monkeypatch.setattr(game,'clock_ms',lambda:now[0])
    monkeypatch.setattr(game,'weighted_fish',lambda level,lake,bait,weather:game.FISH[0])
    s=a.get('/api/fishing').json()
    assert s['level']==1 and s['coins']==0 and len(s['rods'])==10
    assert len(s['fish'])==40 and not s['bag']
    assert len(s['lakes'])==5 and s['lake']=='quiet'
    assert len(s['bosses'])==4 and len(s['mastery'])==5
    assert a.post('/api/fishing/boss',json={'boss':'crystal'}).status_code==409
    assert a.post('/api/fishing/mastery',json={'lake':'quiet'}).status_code==409
    assert a.post('/api/fishing/lake',json={'lake':'ocean'}).status_code==409
    assert abs(sum(f['chance'] for f in s['fish'])-100)<0.1
    assert a.post('/api/fishing/upgrade',json={'level':2}).status_code==409
    assert a.post('/api/fishing/sell',json={'fish_id':'minnow','quantity':1}).status_code==409
    cast=a.post('/api/fishing/cast').json()['cast']
    assert a.post('/api/fishing/cast').json()['cast']['token']==cast['token']
    assert b.post('/api/fishing/reel',json={'token':cast['token']}).status_code==409
    early=a.post('/api/fishing/reel',json={'token':cast['token']}).json()
    assert early['result']=={'caught':False,'reason':'early'}
    cast=a.post('/api/fishing/cast').json()['cast']
    now[0]=cast['expires_at']+1
    late=a.post('/api/fishing/reel',json={'token':cast['token']}).json()
    assert late['result']=={'caught':False,'reason':'late'}
    cast=a.post('/api/fishing/cast').json()['cast']
    now[0]=cast['bite_at']
    fight=a.post('/api/fishing/reel',json={'token':cast['token']}).json()['cast']
    assert fight['stage']=='fight' and fight['progress']==0
    assert a.post('/api/fishing/reel',json={'token':cast['token']}).status_code==409
    fight=a.post('/api/fishing/reel',json={'token':fight['token']}).json()['cast']
    assert fight['tension']==60
    assert a.post('/api/fishing/reel',json={'token':fight['token']}).json()['result']['reason']=='broken'
    for _ in range(10):
        cast=a.post('/api/fishing/cast').json()['cast']
        now[0]=cast['bite_at']
        response=a.post('/api/fishing/reel',json={'token':cast['token']})
        assert response.status_code==200,response.text
        fight=response.json()['cast']
        for step in range(fight['target']):
            now[0]=fight['bite_at']
            previous=fight['token']
            response=a.post('/api/fishing/reel',json={'token':previous})
            assert response.status_code==200,response.text
            assert a.post('/api/fishing/reel',json={'token':previous}).status_code==409
            fight=response.json()['cast']
        assert response.json()['result']['caught']
    s=a.get('/api/fishing').json()
    assert s['bag']=={'minnow':10} and s['caught']==10 and s['daily']['caught']==10
    assert s['streak']==10 and s['best_streak']==10
    assert b.get('/api/fishing').json()['bag']=={}
    s=a.post('/api/fishing/sell-all').json()
    assert s['earned']==80
    assert a.post('/api/fishing/sell-all').status_code==409
    assert s['coins']==80 and not s['bag'] and s['collection']=={'minnow':10}
    assert a.post('/api/fishing/upgrade',json={'level':3}).status_code==409
    s=a.post('/api/fishing/upgrade',json={'level':2}).json()
    assert s['level']==2 and s['coins']==20
    s=a.post('/api/fishing/daily').json()
    assert s['coins']==120 and s['daily']['claimed']
    assert s['perfect_count']==10 and s['records']['minnow']>0
    assert len(s['journal'])==10 and s['journal'][0]['fish_id']=='minnow'
    assert s['aquarium']['capacity']==3 and s['aquarium']['fish']==[]
    display={'fish_id':'minnow','displayed':True}
    assert b.post('/api/fishing/aquarium/fish',json=display).status_code==409
    s=a.post('/api/fishing/aquarium/fish',json=display).json()
    assert s['aquarium']['fish']==['minnow'] and s['collection']=={'minnow':10} and s['bag']=={}
    assert a.post('/api/fishing/aquarium/fish',json=display).json()['aquarium']['fish']==['minnow']
    assert a.post('/api/fishing/aquarium/theme',json={'theme':'stellar'}).status_code==409
    assert a.post('/api/fishing/aquarium/fish',json={'fish_id':'minnow','displayed':False}).json()['aquarium']['fish']==[]
    assert a.post('/api/fishing/aquarium/fish',json=display).status_code==200
    weekly={m['id']:m for m in s['weekly']}
    assert weekly['perfect']['ready'] and weekly['perfect']['progress']==10
    assert not weekly['catch']['ready']
    assert a.post('/api/fishing/daily').status_code==409
    s=a.post('/api/fishing/achievement',json={'achievement':'first'}).json()
    assert s['earned']==20 and s['coins']==140
    assert a.post('/api/fishing/achievement',json={'achievement':'first'}).status_code==409
    s=a.post('/api/fishing/bait',json={'bait':'herbal'}).json()
    assert s['coins']==60 and s['bait']=='herbal'
    assert a.post('/api/fishing/bait',json={'bait':'herbal'}).json()['coins']==60
    assert a.post('/api/fishing/bait',json={'bait':'glow'}).status_code==409
    cast=a.post('/api/fishing/cast').json()['cast']
    assert a.post('/api/fishing/bait',json={'bait':'classic'}).status_code==409
    assert a.post('/api/fishing/cancel').json()['cast'] is None
    assert a.post('/api/fishing/reel',json={'token':cast['token']}).status_code==409
    assert a.get('/api/fishing/ranking').json()['ranking'][0]['name']=='Bạn'
    mission={'mission':'perfect','period':weekly['perfect']['period']}
    s=a.post('/api/fishing/weekly',json=mission).json()
    assert s['earned']==75 and s['coins']==135
    assert a.post('/api/fishing/weekly',json=mission).status_code==409
    s=a.post('/api/fishing/gear',json={'gear':'float'}).json()
    assert s['coins']==35 and s['gear']=='float'
    assert a.post('/api/fishing/gear',json={'gear':'float'}).json()['coins']==35
    assert a.post('/api/fishing/gear',json={'gear':'deep'}).status_code==409
    assert a.post('/api/fishing/relaxed',json={'enabled':True}).json()['relaxed']
    cast=a.post('/api/fishing/cast').json()['cast']
    assert cast['expires_at']-cast['bite_at']==1650+120+450+900
    assert a.post('/api/fishing/relaxed',json={'enabled':False}).status_code==409
    assert a.post('/api/fishing/gear',json={'gear':'basic'}).status_code==409
    a.post('/api/fishing/cancel')
    now[0]+=7*86400000
    s=a.get('/api/fishing').json()
    assert s['daily']['caught']==0 and all(m['progress']==0 and not m['claimed'] for m in s['weekly'])
    assert a.post('/api/fishing/weekly',json=mission).status_code==409
    assert len(s['journal'])==10

def test_fishing_weighted_pool_unlocks_by_rod():
    for lake in game.LAKES:
        for level in range(lake['unlock'],11):
            for _ in range(50):
                fish=game.weighted_fish(level,lake['id'])
                assert fish[4]<=level and fish[0] in game.HABITATS[lake['id']]

def test_fishing_catalog_full_coverage_and_weather():
    assert len({f[0] for f in game.FISH})==40
    assert set.union(*game.HABITATS.values())=={f[0] for f in game.FISH}
    for lake in game.LAKES:
        for level in range(lake['unlock'],11):
            for bait in game.BAITS:
                for weather in game.WEATHERS:
                    pool=game.weighted_pool(level,lake['id'],bait['id'],weather['id'])
                    assert pool and all(w>0 and f[4]<=level for f,w in pool)
    assert game.fight_target('quiet','minnow')<game.fight_target('quiet','gold')
    assert game.weather_for(0,'quiet')!=game.weather_for(7200000,'quiet')

def test_aquarium_capacity_progression():
    assert [game.tank_capacity(level) for level in (1,4,7,10)]==[3,4,5,6]
    assert len({theme['id'] for theme in game.TANK_THEMES})==4

def test_boss_and_mastery_rules():
    row={'level':10,'boss_wins':'[]','mastery_claimed':'[]','lake':'abyss','hooked_fish':'leviathan','boss_active':'leviathan'}
    collection={f[0]:1 for f in game.FISH}
    assert all(b['ready'] for b in game.boss_data(row,collection))
    assert all(m['ready'] for m in game.mastery_data(row,collection))
    assert game.cast_target(row)==game.fight_target('abyss','leviathan')+2
    row['boss_wins']='["leviathan"]'
    assert not next(b for b in game.boss_data(row,collection) if b['id']=='leviathan')['ready']
    assert not any(m['ready'] for m in game.mastery_data(row,{}))

def test_boss_reward_atomic_and_mastery_claim(monkeypatch):
    import json
    admin=logged_admin()
    a=register_user(admin,'fishing_boss_tester')
    uid=a.get('/api/me').json()['user']['id']
    now=[1800000000000]
    monkeypatch.setattr(game,'clock_ms',lambda:now[0])
    a.get('/api/fishing')
    collection={f[0]:1 for f in game.FISH if f[0] in game.HABITATS['quiet']}
    with db() as c:
        c.execute('UPDATE fishing_players SET level=6,collection=? WHERE user_id=?',(json.dumps(collection),uid))
    state=a.get('/api/fishing').json()
    assert next(m for m in state['mastery'] if m['id']=='quiet')['ready']
    m=a.post('/api/fishing/mastery',json={'lake':'quiet'}).json()
    assert m['earned']==len(game.HABITATS['quiet'])*25
    assert a.post('/api/fishing/mastery',json={'lake':'quiet'}).status_code==409
    # Begin, cancel, retry. No reward or win is granted until the final pull.
    cast=a.post('/api/fishing/boss',json={'boss':'crystal'}).json()['cast']
    assert cast['boss']=='crystal'
    assert a.post('/api/fishing/boss',json={'boss':'crystal'}).status_code==409
    a.post('/api/fishing/cancel')
    assert a.post('/api/fishing/reel',json={'token':cast['token']}).status_code==409
    s=a.post('/api/fishing/boss',json={'boss':'crystal'}).json()
    cast=s['cast']
    assert s['lake']=='mist' and cast['target']==game.fight_target('mist','crystal')+2
    now[0]=cast['bite_at']
    cast=a.post('/api/fishing/reel',json={'token':cast['token']}).json()['cast']
    target=cast['target']
    for _ in range(target):
        token=cast['token']
        now[0]=cast['bite_at']
        s=a.post('/api/fishing/reel',json={'token':token}).json()
        cast=s['cast']
    assert s['result']['boss']=='crystal' and s['result']['bonus']==250
    assert s['bag']['crystal']==1 and s['coins']==m['coins']+250
    assert next(b for b in s['bosses'] if b['id']=='crystal')['complete']
    assert a.post('/api/fishing/reel',json={'token':token}).status_code==409
    assert a.post('/api/fishing/boss',json={'boss':'crystal'}).status_code==409
    assert a.get('/api/fishing').json()['coins']==s['coins']

def test_shop_catalog_orders_and_receipts(monkeypatch):
    import json
    admin=logged_admin()
    a=register_user(admin,'fishing_shop_tester')
    b=register_user(admin,'fishing_shop_other')
    uid=a.get('/api/me').json()['user']['id']
    monkeypatch.setattr(game,'clock_ms',lambda:1800000000000)
    s=a.get('/api/fishing').json()
    assert len(s['baits'])==8 and len(s['gear_catalog'])==10 and len(s['skins'])==7 and len(s['market'])==7
    assert a.post('/api/fishing/skin',json={'skin':'mint'}).status_code==409
    with db() as c:
        c.execute('UPDATE fishing_players SET coins=500,bag=?,collection=? WHERE user_id=?',(json.dumps({'minnow':5}),json.dumps({'minnow':5}),uid))
    s=a.post('/api/fishing/skin',json={'skin':'mint'}).json()
    assert s['coins']==410 and s['skin_color']=='#83dfbd' and len(s['shop_receipts'])==1
    assert a.post('/api/fishing/skin',json={'skin':'mint'}).json()['coins']==410
    assert a.post('/api/fishing/skin',json={'skin':'royal'}).status_code==409
    s=a.post('/api/fishing/bait',json={'bait':'bread'}).json()
    assert s['coins']==365
    s=a.post('/api/fishing/gear',json={'gear':'spring'}).json()
    assert s['coins']==305
    s=a.post('/api/fishing/market',json={'order':'village'}).json()
    assert s['coins']==360 and s['bag']=={} and s['collection']=={'minnow':5}
    assert s['earned']==55 and s['shop_receipts'][0]['amount']==-55
    assert a.post('/api/fishing/market',json={'order':'village'}).status_code==409
    assert b.post('/api/fishing/market',json={'order':'village'}).status_code==409
    assert b.get('/api/fishing').json()['shop_receipts']==[]
    assert a.post('/api/fishing/upgrade',json={'level':2}).json()['shop_receipts'][0]['amount']==60
    for o in game.ORDERS:
        assert o['reward']>next(f[3] for f in game.FISH if f[0]==o['fish_id'])*o['quantity']
