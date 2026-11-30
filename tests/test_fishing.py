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
    monkeypatch.setattr(game,'weighted_fish',lambda *args:game.FISH[0])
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


def test_fishing_tactical_moves_and_style_lock(monkeypatch):
    player=register_user(logged_admin(),'fishing_tactics')
    now=[1800000000000]
    monkeypatch.setattr(game,'clock_ms',lambda:now[0])
    monkeypatch.setattr(game.secrets,'randbelow',lambda size:0)
    monkeypatch.setattr(game,'weighted_fish',lambda *args:next(f for f in game.FISH if f[0]=='trout'))

    def post(action,body=None):
        response=player.post('/api/fishing/'+action,json=body or {})
        assert response.status_code==200,response.text
        return response.json()

    assert player.post('/api/fishing/style',json={'style':'swift'}).status_code==409
    player.get('/api/fishing')
    with db() as conn:
        conn.execute('UPDATE fishing_players SET level=4')
    post('lake',{'lake':'mist'})
    assert post('style',{'style':'swift'})['style']=='swift'
    cast=post('cast')['cast']
    assert cast['bite_at']-now[0]==920
    assert cast['expires_at']-cast['bite_at']==1730
    assert player.post('/api/fishing/style',json={'style':'trophy'}).status_code==409
    post('cancel')
    assert post('style',{'style':'trophy'})['style']=='trophy'
    base={f[0]:weight for f,weight in game.weighted_pool(4,'mist')}
    trophy={f[0]:weight for f,weight in game.weighted_pool(4,'mist',style='trophy')}
    assert trophy['trout']==2*base['trout'] and trophy['carp']==base['carp']

    cast=post('cast')['cast']
    now[0]=cast['bite_at']
    fight=post('reel',{'token':cast['token']})['cast']
    assert fight['target']==5 and fight['tension']==20 and fight['can_power']
    power={'token':fight['token'],'move':'power'}
    assert player.post('/api/fishing/reel',json=power).status_code==409
    now[0]=fight['bite_at']
    fight=post('reel',power)['cast']
    assert fight['progress']==2 and fight['tension']==55 and fight['can_slacken']
    assert player.post('/api/fishing/reel',json=power).status_code==409

    fight=post('reel',{'token':fight['token'],'move':'slack'})['cast']
    assert (fight['progress'],fight['tension'],fight['can_slacken'])==(2,20,False)
    now[0]=fight['bite_at']
    fight=post('reel',{'token':fight['token'],'move':'power'})['cast']
    assert (fight['progress'],fight['tension'],fight['can_power'],fight['can_slacken'])==(4,55,False,False)
    now[0]=fight['bite_at']
    assert post('reel',{'token':fight['token']})['result']['perfect']


def test_fishing_expedition_progress_and_claim(monkeypatch):
    admin=logged_admin()
    player=register_user(admin,'expedition_alice')
    other=register_user(admin,'expedition_bob')
    now=[1800000000000]
    monkeypatch.setattr(game,'clock_ms',lambda:now[0])
    species=[game.FISH[0]]
    monkeypatch.setattr(game,'weighted_fish',lambda *args:species[0])

    def post(action,body=None):
        response=player.post('/api/fishing/'+action,json=body or {})
        assert response.status_code==200,response.text
        return response.json()

    def catch(fish):
        species[0]=fish
        cast=post('cast')['cast']
        while cast:
            now[0]=cast['bite_at']
            caught=post('reel',{'token':cast['token']})
            cast=caught['cast']
        return caught['expedition']['active']['progress']

    board=player.get('/api/fishing').json()['expedition']
    survey=next(offer for offer in board['offers'] if offer['id']=='survey')
    selection={'expedition':'survey','lake':survey['lake'],'period':board['period']}
    assert player.post('/api/fishing/expedition/start',json={**selection,'lake':'abyss'}).status_code==409
    old=post('expedition/start',selection)['expedition']['active']
    post('expedition/abandon',{'token':old['token']})
    active=post('expedition/start',selection)['expedition']['active']
    claim={'token':active['token']}
    assert player.post('/api/fishing/expedition/abandon',json={'token':old['token']}).status_code==409
    assert other.post('/api/fishing/expedition/claim',json=claim).status_code==409
    assert player.post('/api/fishing/expedition/claim',json=claim).status_code==409
    assert catch(game.FISH[0])==1
    assert catch(game.FISH[0])==1
    now[0]+=7*86400000
    assert player.get('/api/fishing').json()['expedition']['active']['progress']==1
    for expected,fish in zip((2,3,4),(game.FISH[1],game.FISH[2],game.FISH[13])):
        assert catch(fish)==expected
    reward=post('expedition/claim',claim)
    assert reward['earned']==95 and reward['coins']==95
    assert reward['expedition']['claimed'] and not reward['expedition']['offers']
    assert player.post('/api/fishing/expedition/claim',json=claim).status_code==409
    now[0]+=7*86400000
    assert player.get('/api/fishing').json()['expedition']['offers']


def test_quiet_lake_water_positions_shift_the_actual_pool():
    from fishing_water import fish_pattern

    def pool(lake='quiet',spot='',depth='surface',weather='clear',level=4):
        return {fish[0]:weight for fish,weight in game.weighted_pool(level,lake,weather=weather,spot=spot,depth=depth)}

    default=pool()
    reeds=pool(spot='reed')
    deep_reeds=pool(spot='reed',depth='bottom')
    edge=pool(spot='edge')
    assert reeds['minnow']==3*default['minnow']
    assert deep_reeds['catfish']==3*default['catfish']
    assert edge['perch']==3*default['perch']
    assert deep_reeds['catfish']>reeds['catfish']
    assert pool(spot='reed',depth='bottom',weather='rain')['catfish']>deep_reeds['catfish']
    assert pool(lake='mist',spot='reed',depth='bottom')==pool(lake='mist')
    assert set(reeds)==set(default)
    assert [fish_pattern(fish,0)['id'] for fish in ('carp','perch','minnow')]==['dive','dash','turn']


def test_quiet_lake_reel_rules_and_saved_water_choice(monkeypatch):
    admin=logged_admin()
    player=register_user(admin,'quiet_explorer')
    other=register_user(admin,'quiet_guest')
    now=[1800000000000]
    selected_fish=['perch']
    monkeypatch.setattr(game,'clock_ms',lambda:now[0])

    def weighted_fish(level,lake,bait,weather,style,spot,depth,current):
        assert (lake,spot,depth)==('quiet','edge','bottom')
        return next(f for f in game.FISH if f[0]==selected_fish[0])

    monkeypatch.setattr(game,'weighted_fish',weighted_fish)

    def post(action,body=None):
        response=player.post('/api/fishing/'+action,json=body or {})
        assert response.status_code==200,response.text
        return response.json()

    profile={'spot':'edge','depth':'bottom'}
    initial=player.get('/api/fishing').json()
    assert not initial['water']['spot']
    choice=post('water',profile)
    assert choice['water']['spot']=='edge' and choice['water']['depth']=='bottom'
    assert player.get('/api/fishing').json()['water']==choice['water']
    assert next(f for f in choice['fish'] if f['id']=='carp')['chance']>next(f for f in initial['fish'] if f['id']=='carp')['chance']
    assert not other.get('/api/fishing').json()['water']['spot']

    def reel(cast,move='normal',wait=True):
        if wait:
            now[0]=cast['bite_at']
        return post('reel',{'token':cast['token'],'move':move})

    cast=post('cast')['cast']
    assert cast['behavior'] is None
    assert player.post('/api/fishing/water',json={'spot':'reed','depth':'surface'}).status_code==409
    fight=reel(cast)['cast']
    assert fight['target']==3 and fight['behavior']['id']=='dash'
    assert fight['expires_at']-fight['bite_at']==2150
    now[0]=fight['bite_at']
    assert not fight['can_power']
    assert player.post('/api/fishing/reel',json={'token':fight['token'],'move':'power'}).status_code==409
    fight=reel(fight)['cast']
    assert (fight['progress'],fight['tension'],fight['behavior']['id'])==(1,0,'turn')
    fight=reel(fight)['cast']
    assert fight['behavior']['id']=='dive'
    caught=reel(fight)
    assert caught['result']['fish_id']=='perch'
    assert caught['journal'][0]['spot']=='edge' and caught['journal'][0]['depth']=='bottom'

    selected_fish[0]='carp'
    fight=reel(post('cast')['cast'])['cast']
    assert fight['behavior']['id']=='dive' and fight['can_power']
    fight=reel(fight,'power')['cast']
    assert (fight['tension'],fight['progress'],fight['behavior']['id'])==(65,2,'turn')
    assert fight['can_slacken']
    fight=reel(fight,'slack',wait=False)['cast']
    assert (fight['tension'],fight['progress'],fight['behavior']['id'])==(30,2,'turn')
    assert reel(fight)['result']['caught']

    selected_fish[0]='minnow'
    fight=reel(post('cast')['cast'])['cast']
    assert fight['behavior']['id']=='turn'
    fight=reel(fight,'power')['cast']
    assert fight['tension']==40
    post('cancel')
    post('water',{'spot':'','depth':'bottom'})
    water=player.get('/api/fishing').json()['water']
    assert ('','surface')==(water['spot'],water['depth'])


def test_mist_stream_changes_weights_and_pressure_by_current():
    from fishing_water import CURRENT_PERIOD_MS, current_phase, current_pressure

    def pool(spot, depth, current):
        return {
            fish[0]:weight
            for fish,weight in game.weighted_pool(4,'mist',spot=spot,depth=depth,current=current)
        }

    assert current_phase(CURRENT_PERIOD_MS*3-1)==('high','low',CURRENT_PERIOD_MS*3)
    assert current_phase(CURRENT_PERIOD_MS*3)==('low','steady',CURRENT_PERIOD_MS*4)
    calm=pool('rapid','surface','low')
    fast=pool('rapid','surface','high')
    assert fast['trout']==calm['trout']*3//2
    assert fast['carp']==calm['carp']
    assert pool('eddy','surface','low')==pool('eddy','surface','high')
    assert current_pressure('eddy','surface','high')==0
    assert current_pressure('rapid','surface','high')==13
    assert current_pressure('rapid','bottom','high')==9
    assert current_pressure('rapid','bottom','low')==0


def test_mist_stream_freezes_current_for_a_cast_and_remembers_spots(monkeypatch):
    from fishing_water import CURRENT_PERIOD_MS

    player=register_user(logged_admin(),'stream_explorer')
    # One millisecond before a high-to-low current transition.
    now=[CURRENT_PERIOD_MS*1500-1]
    monkeypatch.setattr(game,'clock_ms',lambda:now[0])
    draw_args=[]

    def draw(*args):
        draw_args.append(args)
        return next(f for f in game.FISH if f[0]=='carp')

    monkeypatch.setattr(game,'weighted_fish',draw)

    def post(action,body=None):
        response=player.post('/api/fishing/'+action,json=body or {})
        assert response.status_code==200,response.text
        return response.json()

    def reel(cast,move='normal',wait=True):
        if wait:
            now[0]=cast['bite_at']
        return post('reel',{'token':cast['token'],'move':move})

    assert player.post('/api/fishing/lake',json={'lake':'mist'}).status_code==409
    post('water',{'spot':'edge','depth':'bottom'})
    with db() as conn:
        conn.execute('UPDATE fishing_players SET level=4')
    stream=post('lake',{'lake':'mist'})['water']
    assert not stream['spot'] and stream['current']['id']=='high'
    assert player.post('/api/fishing/water',json={'spot':'edge','depth':'surface'}).status_code==409
    selection=post('water',{'spot':'rapid','depth':'surface'})['water']
    assert [s['pressure'] for s in selection['spots']]==[0,13]

    cast=post('cast')['cast']
    assert draw_args[-1][-3:]==('rapid','surface','high')
    assert cast['current']=={'name':'Dòng dâng','pressure':13}
    assert cast['expires_at']-cast['bite_at']==1685
    assert player.post('/api/fishing/water',json={'spot':'eddy','depth':'surface'}).status_code==409
    fight=reel(cast)
    assert fight['water']['current']['id']=='low'
    cast=fight['cast']
    assert cast['current']['pressure']==13
    assert cast['behavior']['normal_relief']==0 and cast['behavior']['power_cost']==58
    assert cast['expires_at']-cast['bite_at']==2085
    cast=reel(cast,'power')['cast']
    assert (cast['progress'],cast['tension'],cast['can_slacken'])==(2,78,True)
    cast=reel(cast,'slack',wait=False)['cast']
    assert cast['tension']==43
    caught=reel(cast)
    assert caught['result']['caught']
    assert caught['journal'][0]['water_label']=='Luồng nước xiết · Tầng mặt · Dòng dâng'

    quiet=post('lake',{'lake':'quiet'})['water']
    assert (quiet['spot'],quiet['depth'])==('edge','bottom')
    stream=post('lake',{'lake':'mist'})['water']
    assert (stream['spot'],stream['depth'])==('rapid','surface')
    moved=post('water',{'spot':'eddy','depth':'bottom'})
    assert moved['water']['spot']=='eddy'
    cast=post('cast')['cast']
    assert cast['current']=={'name':'Dòng êm','pressure':0}
    assert cast['expires_at']-cast['bite_at']==2010
    post('cancel')
    post('water',{'spot':'','depth':'surface'})
    assert post('cast')['cast']['current'] is None


def test_research_releases_a_single_fish_and_awards_milestones_once():
    admin=logged_admin()
    player=register_user(admin,'researcher')
    other=register_user(admin,'researchguest')
    assert player.get('/api/fishing').json()['research']['studied']==0
    with db() as conn:
        conn.execute('UPDATE fishing_players SET bag=?,collection=?,caught=5',
                     ('{"carp":2,"perch":1,"minnow":1,"silver":1}',
                      '{"carp":2,"perch":1,"minnow":1,"silver":1}'))

    def release(client, fish):
        return client.post('/api/fishing/research/release',json={'fish_id':fish})

    def claim(target):
        return player.post('/api/fishing/research/claim',json={'target':target})

    assert claim(3).status_code==409
    assert claim(2).status_code==422
    assert release(other,'carp').status_code==409
    assert release(player,'legendary_missing').status_code==409
    first=release(player,'carp')
    assert first.status_code==200
    first=first.json()
    assert first['bag']['carp']==1
    assert first['collection']['carp']==2 and first['caught']==5 and first['coins']==0
    note=first['research']['notes']['carp']
    assert note['habitats']==['quiet','mist']
    assert note['opening']=='Lặn sâu'
    assert note['sites'][1]=={'lake':'mist','spots':['Vũng sau đá'],'depths':['Tầng đáy']}
    assert release(player,'carp').status_code==409
    assert player.get('/api/fishing').json()['bag']['carp']==1
    assert release(player,'perch').status_code==200
    assert release(player,'minnow').status_code==200
    assert player.get('/api/fishing').json()['research']['milestones'][0]['ready']
    reward=claim(3).json()
    assert reward['earned']==70 and reward['coins']==70 and reward['research']['studied']==3
    assert reward['research']['milestones'][0]['claimed']
    assert claim(3).status_code==409 and claim(8).status_code==409

    assert player.post('/api/fishing/sell',json={'fish_id':'silver','quantity':1}).status_code==200
    assert release(player,'silver').status_code==409
    assert other.get('/api/fishing').json()['research']['studied']==0
