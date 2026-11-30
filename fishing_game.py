"""Server-authoritative, account-bound cozy fishing game. All currency is virtual."""
import json
import secrets
import time
from functools import lru_cache
from datetime import date, datetime, timezone, timedelta
from typing import Literal
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field
from fishing_water import (CURRENTS, WATER_MAPS, current_phase, current_pressure, fish_pattern,
                           research_water_notes, water_label, water_state, weight_at)

FISH = [
    ('minnow','Cá lòng tong','common',8,1,38,'🐟'),
    ('carp','Cá chép','common',14,1,30,'🐟'),
    ('perch','Cá rô','common',18,1,25,'🐠'),
    ('tilapia','Cá rô phi','common',24,2,22,'🐟'),
    ('catfish','Cá trê','uncommon',42,2,15,'🐟'),
    ('koi','Cá koi','uncommon',65,3,12,'🐠'),
    ('salmon','Cá hồi','rare',115,4,8,'🐟'),
    ('puffer','Cá nóc','rare',165,5,6,'🐡'),
    ('ray','Cá đuối','rare',240,6,5,'🐟'),
    ('moon','Cá ánh trăng','epic',400,7,3,'🐠'),
    ('dragon','Cá rồng','epic',650,8,2,'🐉'),
    ('gold','Cá vàng thần thoại','legendary',1100,9,1,'🐠'),
    ('star','Cá sao đại dương','legendary',1800,10,1,'🌟'),
    ('goby','Cá bống','common',20,1,24,'🐟'),
    ('eel','Cá chình','uncommon',85,3,10,'🐟'),
    ('bass','Cá vược','uncommon',90,4,16,'🐟'),
    ('trout','Cá hồi suối','rare',150,4,9,'🐟'),
    ('crystal','Cá pha lê','epic',500,6,3,'🐠'),
    ('tuna','Cá ngừ','uncommon',140,7,19,'🐟'),
    ('octopus','Bạch tuộc','rare',330,7,9,'🐙'),
    ('sword','Cá kiếm','epic',780,9,3,'🐟'),
    ('leviathan','Thủy long cổ đại','legendary',2400,10,1,'🐉'),
    ('silver','Cá bạc','common',12,1,24,'🐟'),
    ('loach','Cá chạch','common',26,2,20,'🐟'),
    ('barb','Cá hồng kim','uncommon',38,2,14,'🐠'),
    ('sunfish','Cá mặt trời','uncommon',80,3,12,'🐠'),
    ('whitefish','Cá thịt trắng','common',45,4,18,'🐟'),
    ('brook','Cá hồi đốm','rare',155,4,8,'🐟'),
    ('jade','Cá ngọc bích','rare',190,5,7,'🐠'),
    ('lotus','Cá sen','uncommon',110,6,18,'🐠'),
    ('amber','Cá hổ phách','rare',250,6,10,'🐠'),
    ('scarlet','Cá hồng vảy đỏ','epic',510,7,4,'🐠'),
    ('phoenix','Cá phượng hoàng','legendary',1500,9,1,'🐠'),
    ('mackerel','Cá thu','common',100,7,24,'🐟'),
    ('squid','Mực ống','uncommon',160,7,14,'🦑'),
    ('coral','Cá san hô','rare',360,8,8,'🐠'),
    ('angler','Cá cần câu biển sâu','uncommon',290,9,18,'🐟'),
    ('ghost','Cá bóng ma','rare',480,9,9,'🐟'),
    ('abyssal','Cá vực thẳm','epic',940,9,4,'🐟'),
    ('aurora','Cá cực quang','legendary',3000,10,1,'🌟'),
]
RODS = [
    ('Cần tre',0),('Cần gỗ',60),('Cần sợi carbon',160),
    ('Cần bạc',340),('Cần thủy triều',650),('Cần san hô',1100),
    ('Cần ánh trăng',1800),('Cần đại dương',2900),
    ('Cần hoàng kim',4600),('Cần thiên hà',7200),
]
def clock_ms():
    return int(time.time()*1000)
def day_key(ms):
    return datetime.fromtimestamp(ms/1000,timezone(timedelta(hours=7))).date().isoformat()
def week_key(ms):
    date=datetime.fromtimestamp(ms/1000,timezone(timedelta(hours=7))).date()
    return (date-timedelta(days=date.weekday())).isoformat()
LAKES = [
    {'id':'quiet','name':'Hồ Tĩnh Lặng','unlock':1,'description':'Hồ yên ả cho người mới.'},
    {'id':'mist','name':'Suối Sương Mù','unlock':4,'description':'Dòng nước mạnh, cá hiếm hơn.'},
    {'id':'sunset','name':'Đầm Hoàng Hôn','unlock':6,'description':'Đầm sen rực rỡ, cá màu quý hiếm.'},
    {'id':'ocean','name':'Vịnh Ánh Sao','unlock':7,'description':'Vùng nước sâu, cá huyền thoại.'},
    {'id':'abyss','name':'Vực Biển Huyền Bí','unlock':9,'description':'Cá khổng lồ và thử thách cuối game.'},
]
HABITATS = {
    'quiet':{'minnow','carp','perch','tilapia','catfish','koi','goby','eel','gold','silver','loach','barb','sunfish'},
    'mist':{'carp','catfish','koi','salmon','bass','trout','crystal','moon','dragon','whitefish','brook','jade'},
    'sunset':{'tilapia','koi','sunfish','lotus','amber','scarlet','phoenix','gold'},
    'ocean':{'tuna','octopus','puffer','ray','moon','dragon','sword','star','leviathan','mackerel','squid','coral'},
    'abyss':{'tuna','sword','leviathan','star','angler','ghost','abyssal','aurora'},
}
BOSSES=(
    {'id':'crystal','name':'Hộ vệ pha lê','lake':'mist','unlock':6,'species':6,'reward':250},
    {'id':'dragon','name':'Long vương biển sao','lake':'ocean','unlock':8,'species':12,'reward':500},
    {'id':'phoenix','name':'Phượng hoàng hoàng hôn','lake':'sunset','unlock':9,'species':16,'reward':750},
    {'id':'leviathan','name':'Thủy long cổ đại','lake':'abyss','unlock':10,'species':20,'reward':1200},
)
def boss_data(row,collection):
    completed=set(json.loads(row['boss_wins']))
    return [{**b,'complete':b['id'] in completed,
             'ready':row['level']>=b['unlock'] and len(collection)>=b['species'] and b['id'] not in completed}
            for b in BOSSES]
def mastery_data(row,collection):
    claimed=set(json.loads(row['mastery_claimed']))
    return [{'id':l['id'],'name':l['name'],'progress':sum(1 for f in HABITATS[l['id']] if collection.get(f)),
             'target':len(HABITATS[l['id']]),'reward':len(HABITATS[l['id']])*25,'claimed':l['id'] in claimed,
             'ready':all(collection.get(f) for f in HABITATS[l['id']]) and l['id'] not in claimed} for l in LAKES]
BAITS = (
    {'id':'classic','name':'Mồi cổ điển','price':0,'unlock':1,'description':'Dễ câu, phù hợp mọi hồ.'},
    {'id':'herbal','name':'Mồi thảo mộc','price':80,'unlock':2,'description':'Tăng cơ hội cá ít gặp và hiếm.'},
    {'id':'glow','name':'Mồi phát sáng','price':320,'unlock':5,'description':'Tăng cơ hội cá sử thi và huyền thoại.'},
    {'id':'bread','name':'Mồi bánh mì','price':45,'unlock':1,'description':'Tăng trọng số cá thường 50%.'},
    {'id':'insect','name':'Mồi côn trùng','price':180,'unlock':3,'description':'Tăng trọng số cá ít gặp 100%.'},
    {'id':'shrimp','name':'Mồi tôm','price':480,'unlock':6,'description':'Tăng trọng số cá hiếm 80%.'},
    {'id':'moonbait','name':'Mồi ánh trăng','price':950,'unlock':8,'description':'Tăng trọng số cá sử thi 120%.'},
    {'id':'starbait','name':'Mồi sao biển','price':2200,'unlock':10,'description':'Tăng trọng số cá huyền thoại 200%.'},
)
GEAR = (
    {'id':'basic','name':'Dây cơ bản','price':0,'unlock':1,'window_ms':0,'tension_reduction':0,'description':'Bộ phụ kiện khởi đầu.'},
    {'id':'float','name':'Phao nhạy','price':100,'unlock':2,'window_ms':450,'tension_reduction':0,'description':'Thêm 450 ms để phản ứng.'},
    {'id':'braid','name':'Dây bện','price':260,'unlock':3,'window_ms':0,'tension_reduction':12,'description':'Giảm 12 điểm căng khi kéo sớm.'},
    {'id':'balanced','name':'Bộ cân bằng','price':800,'unlock':6,'window_ms':300,'tension_reduction':8,'description':'Dễ canh nhịp và giữ dây.'},
    {'id':'deep','name':'Bộ biển sâu','price':1800,'unlock':9,'window_ms':600,'tension_reduction':16,'description':'Phù hợp các loài khó kéo.'},
    {'id':'spring','name':'Phao lò xo','price':60,'unlock':1,'window_ms':250,'tension_reduction':2,'description':'Thêm 250 ms, giảm 2 điểm căng.'},
    {'id':'silk','name':'Dây tơ bền','price':390,'unlock':4,'window_ms':150,'tension_reduction':15,'description':'Thêm 150 ms, giảm 15 điểm căng.'},
    {'id':'precision','name':'Bộ định nhịp','price':600,'unlock':5,'window_ms':750,'tension_reduction':0,'description':'Thêm 750 ms để phản ứng.'},
    {'id':'anchor','name':'Bộ giữ lực','price':1250,'unlock':7,'window_ms':200,'tension_reduction':20,'description':'Thêm 200 ms, giảm 20 điểm căng.'},
    {'id':'nebula','name':'Bộ thiên hà','price':3600,'unlock':10,'window_ms':900,'tension_reduction':22,'description':'Thêm 900 ms, giảm 22 điểm căng.'},
)
GEAR_BY_ID={g['id']:g for g in GEAR}
SKINS=(
    {'id':'original','name':'Phao cổ điển','price':0,'unlock':1,'color':'#ee8060','description':'Kiểu dáng nguyên bản.'},
    {'id':'mint','name':'Phao bạc hà','price':90,'unlock':1,'color':'#83dfbd','description':'Tông xanh dịu.'},
    {'id':'peach','name':'Phao hoàng hôn','price':180,'unlock':3,'color':'#f7ab7a','description':'Tông cam ấm.'},
    {'id':'crystal','name':'Phao pha lê','price':420,'unlock':5,'color':'#9cc5ff','description':'Tông xanh pha lê.'},
    {'id':'violet','name':'Phao tử tinh','price':900,'unlock':7,'color':'#c9a1ef','description':'Tông tím huyền ảo.'},
    {'id':'royal','name':'Phao hoàng kim','price':1500,'unlock':9,'color':'#f7cf72','description':'Tông vàng quý.'},
    {'id':'aurora','name':'Phao cực quang','price':3000,'unlock':10,'color':'#86e9ef','description':'Tông xanh cực quang.'},
)
ORDERS=(
    {'id':'village','name':'Đơn hàng làng chài','unlock':1,'fish_id':'minnow','quantity':5,'reward':55},
    {'id':'kitchen','name':'Bếp ven hồ','unlock':2,'fish_id':'carp','quantity':5,'reward':90},
    {'id':'garden','name':'Vườn cá koi','unlock':3,'fish_id':'koi','quantity':3,'reward':245},
    {'id':'stream','name':'Quán suối núi','unlock':4,'fish_id':'trout','quantity':3,'reward':550},
    {'id':'lotus','name':'Nhà hàng đầm sen','unlock':6,'fish_id':'lotus','quantity':5,'reward':670},
    {'id':'ocean','name':'Bến cảng ánh sao','unlock':7,'fish_id':'tuna','quantity':5,'reward':850},
    {'id':'deep','name':'Bảo tàng biển sâu','unlock':9,'fish_id':'ghost','quantity':2,'reward':1200},
)
def shop_receipts(row,kind,item,price,now):
    receipts=json.loads(row['shop_receipts'])
    if price:
        receipts.insert(0,{'kind':kind,'item':str(item),'amount':price,'at':now})
    return json.dumps(receipts[:24])
def market_data(row,bag):
    done=set(json.loads(row['market_done']))
    return [{**o,'complete':o['id'] in done,'available':bag.get(o['fish_id'],0),
             'ready':o['id'] not in done and row['level']>=o['unlock'] and bag.get(o['fish_id'],0)>=o['quantity']} for o in ORDERS]

TANK_THEMES=(
    {'id':'river','name':'Vườn thủy sinh','unlock':1},
    {'id':'coral','name':'Rạn san hô','unlock':4},
    {'id':'sunset','name':'Hoàng hôn','unlock':6},
    {'id':'stellar','name':'Thiên hà','unlock':9},
)
def tank_capacity(level):
    return 3+int(level>=4)+int(level>=7)+int(level>=10)
WEEKLY=(('catch','Câu 25 cá',25,150,'weekly_count'),('perfect','5 lượt kéo hoàn hảo',5,75,'weekly_perfect'))
def weekly_data(row,now):
    period=week_key(now)
    current=row['weekly_period']==period
    claimed=set(json.loads(row['weekly_claimed'])) if current else set()
    return [{'id':key,'name':name,'target':target,'reward':reward,
             'progress':row[column] if current else 0,'claimed':key in claimed,
             'ready':current and row[column]>=target and key not in claimed,'period':period}
            for key,name,target,reward,column in WEEKLY]
def equipped_gear(row):
    return GEAR_BY_ID[row['gear']]
def timing_bonus(row):
    return equipped_gear(row)['window_ms']+(900 if row['relaxed'] else 0)
WEATHERS = (
    {'id':'clear','name':'Trời trong','description':'Tỷ lệ cá cân bằng.'},
    {'id':'rain','name':'Mưa nhẹ','description':'Cá ít gặp và hiếm hoạt động mạnh hơn.'},
    {'id':'moon','name':'Đêm trăng','description':'Cơ hội gặp cá sử thi cao hơn.'},
)
STYLES = {
    'classic': {'name':'Cân bằng','unlock':1,'description':'Nhịp câu và tỷ lệ cá tiêu chuẩn.',
                'delay_ms':0,'window_ms':0},
    'swift': {'name':'Câu tốc độ','unlock':2,'description':'Cá cắn và vùng xanh đến sớm hơn. Khung phản ứng thu hẹp.',
              'delay_ms':-280,'window_ms':-280},
    'trophy': {'name':'Săn cá quý','unlock':4,'description':'Gấp đôi trọng số cá hiếm trở lên. Cần thêm một nhịp kéo.',
               'delay_ms':0,'window_ms':0},
}
EXPEDITIONS = {
    'survey': {'name':'Khảo sát hệ cá','description':'Câu các loài khác nhau tại hồ chỉ định.','target':4,'reward':95},
    'precision': {'name':'Bậc thầy nhịp kéo','description':'Hoàn thành lượt câu mà không kéo hụt nhịp.','target':3,'reward':75},
    'rare': {'name':'Truy tìm cá quý','description':'Câu cá ít gặp trở lên tại hồ chỉ định.','target':2,'reward':110},
}
HEAVY_TENSION = 35
SLACK_REDUCTION = 35
WATER_COLUMNS = {'quiet': ('water_spot', 'water_depth'), 'mist': ('stream_spot', 'stream_depth')}
RESEARCH_MILESTONES = {3:70,8:160,16:350,28:650,40:1200}


def weather_for(now,lake):
    # Shared deterministic conditions, no timers/jobs or location collection.
    index=next(i for i,l in enumerate(LAKES) if l['id']==lake)
    return WEATHERS[(now//7200000+index)%len(WEATHERS)]
@lru_cache(maxsize=1200)
def weighted_pool(level,lake='quiet',bait='classic',weather='clear',style='classic',spot='',depth='surface',current=''):
    pool=[]
    for f in FISH:
        if f[4]>level or f[0] not in HABITATS[lake]:continue
        rarity=f[2]
        # Keep legendary rarity meaningful at high level instead of amplifying all rare fish indiscriminately.
        weight=f[5]*(12-level if rarity=='common' else level+2 if rarity in ('uncommon','rare') else 3 if rarity=='epic' else 1)
        if bait=='herbal' and rarity in ('uncommon','rare'):weight=weight*3//2
        if bait=='glow' and rarity in ('epic','legendary'):weight=weight*2
        if bait=='bread' and rarity=='common':weight=weight*3//2
        if bait=='insect' and rarity=='uncommon':weight=weight*2
        if bait=='shrimp' and rarity=='rare':weight=weight*9//5
        if bait=='moonbait' and rarity=='epic':weight=weight*11//5
        if bait=='starbait' and rarity=='legendary':weight=weight*3
        if weather=='rain' and rarity in ('uncommon','rare'):weight=weight*5//4
        if weather=='moon' and rarity=='epic':weight=weight*3//2
        if style=='trophy' and rarity in ('rare','epic','legendary'):weight*=2
        weight=weight_at(lake,f[0],weight,spot,depth,weather,current)
        pool.append((f,max(1,weight)))
    return tuple(pool)
def weighted_fish(level,lake='quiet',bait='classic',weather='clear',style='classic',spot='',depth='surface',current=''):
    pool=weighted_pool(level,lake,bait,weather,style,spot,depth,current)
    draw=secrets.randbelow(sum(w for _,w in pool))
    for f,w in pool:
        if draw<w:return f
        draw-=w
    raise RuntimeError('empty fish pool')
def active_cast(row,now):
    return bool(row['cast_token'] and now<=row['bite_ms']+row['window_ms'])
def fight_target(lake,fish_id=None):
    base={'quiet':2,'mist':3,'sunset':3,'ocean':4,'abyss':5}[lake]
    f=next((f for f in FISH if f[0]==fish_id),None)
    return base+({'common':0,'uncommon':0,'rare':1,'epic':2,'legendary':3}.get(f[2],0) if f else 0)
ACHIEVEMENTS=(
    ('first','Lần đầu thả lưới',1,20,'caught'),
    ('ten','Ngư thủ tập sự',10,50,'caught'),
    ('collector','Nhà sưu tầm',10,120,'species'),
    ('precision','Bậc thầy nhịp kéo',5,75,'perfect'),
    ('explorer','Chinh phục dòng suối',4,100,'level'),
    ('legend','Gặp huyền thoại',1,200,'legendary'),
    ('veteran','Ngư thủ kỳ cựu',100,300,'caught'),
    ('atlas','Bách khoa thủy sinh',40,1000,'species'),
)
def water_choice(row):
    columns=WATER_COLUMNS.get(row['lake'])
    return (row[columns[0]],row[columns[1]]) if columns else ('','surface')


def reads_water(row):
    return not row['boss_active'] and bool(water_choice(row)[0])


def cast_pressure(row):
    spot,depth=water_choice(row)
    return current_pressure(spot,depth,row['cast_current'])


def cast_behavior(row):
    if reads_water(row):
        pattern=fish_pattern(row['hooked_fish'],row['fight_progress'])
        pressure=cast_pressure(row)
        pattern['normal_relief']=max(0,pattern['normal_relief']-pressure)
        if pattern['power_cost'] is not None:
            pattern['power_cost']+=pressure
        return pattern
    return None


def cast_target(row):
    target=fight_target(row['lake'],row['hooked_fish'])
    if reads_water(row):
        target=max(3,target)
    return target+(2 if row['boss_active'] else int(row['style']=='trophy'))


def can_power_reel(row,target,cost):
    return cost is not None and target-row['fight_progress']>2 and row['tension']+cost<100


def expedition_offers(level,period):
    rotation=date.fromisoformat(period).toordinal()//7
    unlocked=[l['id'] for l in LAKES if l['unlock']<=level]
    offers=[]
    for index,(key,details) in enumerate(EXPEDITIONS.items()):
        lakes=unlocked
        if key=='survey':
            lakes=[lake for lake in lakes if len(weighted_pool(level,lake))>=details['target']]
        if key=='rare':
            lakes=[lake for lake in lakes if any(f[2]!='common' for f,_ in weighted_pool(level,lake))]
        if lakes:
            offers.append({'id':key,'lake':lakes[(rotation+index)%len(lakes)],**details})
    return offers


def expedition_state(row,now):
    active=json.loads(row['expedition'])
    period=week_key(now)
    claimed=row['expedition_claimed_week']==period
    return {'period':period,'claimed':claimed,
            'offers':[] if active or claimed else expedition_offers(row['level'],period),
            'active':{**EXPEDITIONS[active['id']],**active} if active else None}


def advance_expedition(row,fish,perfect):
    raw=row['expedition']
    active=json.loads(raw)
    if not active or active['lake']!=row['lake']:
        return raw
    key=active['id']
    if active['progress']>=EXPEDITIONS[key]['target']:
        return raw
    if key=='survey':
        if fish[0] in active['species']:
            return raw
        active['species'].append(fish[0])
    if (key=='precision' and not perfect) or (key=='rare' and fish[2]=='common'):
        return raw
    active['progress']+=1
    return json.dumps(active)
def achievement_data(row,collection):
    claimed=set(json.loads(row['achievements']))
    counts={'caught':row['caught'],'species':len(collection),'perfect':row['perfect_count'],'level':row['level'],
            'legendary':sum(collection.get(f[0],0) for f in FISH if f[2]=='legendary')}
    return [{'id':a,'name':name,'target':target,'reward':reward,'progress':counts[kind],
             'claimed':a in claimed,'ready':counts[kind]>=target and a not in claimed}
            for a,name,target,reward,kind in ACHIEVEMENTS]
def fish_record(f):
    # Integer grams avoid float/storage drift. Fantasy fish are deliberately bounded.
    cap={'common':800,'uncommon':2500,'rare':8000,'epic':18000,'legendary':45000}[f[2]]
    return cap//10+secrets.randbelow(cap-cap//10+1)


@lru_cache(maxsize=len(FISH))
def fish_research_notes(fish_id):
    habitats=[lake['id'] for lake in LAKES if fish_id in HABITATS[lake['id']]]
    sites=research_water_notes(fish_id,habitats)
    return {'habitats':habitats,'sites':sites,
            'opening':fish_pattern(fish_id,0)['name'] if sites else None}


def research_data(row):
    released=json.loads(row['research_released'])
    claimed=set(json.loads(row['research_claimed']))
    studied=len(released)
    return {'studied':studied,'total':len(FISH),'notes':{fish:fish_research_notes(fish) for fish in released},
            'milestones':[{'target':target,'reward':reward,'claimed':target in claimed,
                           'ready':studied>=target and target not in claimed}
                          for target,reward in RESEARCH_MILESTONES.items()]}
def data_for(row,now):
    bag=json.loads(row['bag']); collection=json.loads(row['collection'])
    cast=None
    if active_cast(row,now):
        fighting=row['cast_stage']=='fight'
        target=cast_target(row)
        behavior=cast_behavior(row) if fighting else None
        cast={'token':row['cast_token'],'bite_at':row['bite_ms'],'expires_at':row['bite_ms']+row['window_ms'],
              'stage':row['cast_stage'],'progress':row['fight_progress'],'tension':row['tension'],
              'target':target,'boss':row['boss_active'] or None,
              'can_slacken':fighting and not row['slack_used'] and row['tension']>=SLACK_REDUCTION,
              'can_power':fighting and can_power_reel(row,target,behavior['power_cost'] if behavior else HEAVY_TENSION),
              'behavior':behavior,
              'current':{'name':CURRENTS[row['cast_current']]['name'],'pressure':cast_pressure(row)}
              if row['cast_current'] else None,
              'rarity_hint':next((f[2] for f in FISH if f[0]==row['hooked_fish']),None) if fighting else None}
    weather=weather_for(now,row['lake'])
    spot,depth=water_choice(row)
    current=current_phase(now)[0] if row['lake']=='mist' and spot else ''
    pool={f[0]:w for f,w in weighted_pool(row['level'],row['lake'],row['bait'],weather['id'],row['style'],spot,depth,current)}
    total=sum(pool.values())
    today=day_key(now)
    journal=json.loads(row['journal'])
    for entry in journal:
        label=water_label(entry.get('lake'),entry.get('spot'),entry.get('depth'))
        if label:
            current_at_catch=CURRENTS.get(entry.get('current'))
            entry['water_label']=f"{label} · {current_at_catch['name']}" if current_at_catch else label
    return {'coins':row['coins'],'level':row['level'],'caught':row['caught'],
            'bag':bag,'collection':collection,'cast':cast,'server_now':now,
            'lake':row['lake'],'lakes':LAKES,'streak':row['streak'],'best_streak':row['best_streak'],
            'weather':weather,'bait':row['bait'],'baits':BAITS,'owned_baits':json.loads(row['owned_baits']),
            'style':row['style'],'styles':[{'id':key,**value} for key,value in STYLES.items()],
            'water':water_state(row['lake'],spot,depth,weather['id'],now),
            'research':research_data(row),
            'expedition':expedition_state(row,now),
            'records':json.loads(row['records']),'perfect_count':row['perfect_count'],
            'gear':row['gear'],'gear_catalog':GEAR,'owned_gear':json.loads(row['owned_gear']),
            'skin':row['skin'],'skins':SKINS,'owned_skins':json.loads(row['owned_skins']),
            'skin_color':next(s['color'] for s in SKINS if s['id']==row['skin']),
            'shop_receipts':json.loads(row['shop_receipts']),'market':market_data(row,bag),
            'relaxed':bool(row['relaxed']),'weekly':weekly_data(row,now),
            'journal':journal,
            'aquarium':{'fish':json.loads(row['tank_fish']),'theme':row['tank_theme'],
                        'capacity':tank_capacity(row['level']),'themes':TANK_THEMES},
            'achievements':achievement_data(row,collection),
            'bosses':boss_data(row,collection),'mastery':mastery_data(row,collection),
            'daily':{'caught':row['daily_count'] if row['daily_day']==today else 0,
                     'claimed':bool(row['daily_claimed']) if row['daily_day']==today else False,'target':10,'reward':100},
            'fish':[{'id':f[0],'name':f[1],'rarity':f[2],'value':f[3],'unlock':f[4],'emoji':f[6],
                     'chance':round(pool.get(f[0],0)*100/total,2),
                     'lakes':[lake['id'] for lake in LAKES if f[0] in HABITATS[lake['id']]]} for f in FISH],
            'rods':[{'level':i+1,'name':r[0],'price':r[1],'window_bonus_ms':i*120,'tension_penalty':40-i*2} for i,r in enumerate(RODS)]}

class Reel(BaseModel):
    token:str=Field(min_length=10,max_length=80)
    move:Literal['normal','power','slack']='normal'
class Style(BaseModel):
    style:Literal['classic','swift','trophy']
class WaterChoice(BaseModel):
    spot:Literal['','reed','edge','eddy','rapid']
    depth:Literal['surface','bottom']
class ExpeditionStart(BaseModel):
    expedition:Literal['survey','precision','rare']
    lake:str=Field(min_length=1,max_length=16)
    period:str=Field(min_length=10,max_length=10)
class ExpeditionAction(BaseModel):
    token:str=Field(min_length=10,max_length=80)
class Sell(BaseModel):
    fish_id:str=Field(min_length=1,max_length=40)
    quantity:int=Field(ge=1,le=1000)
class ResearchRelease(BaseModel):
    fish_id:str=Field(min_length=1,max_length=40)
class ResearchClaim(BaseModel):
    target:Literal[3,8,16,28,40]
class Lake(BaseModel):
    lake:str=Field(min_length=1,max_length=16)
class Bait(BaseModel):
    bait:str=Field(min_length=1,max_length=16)
class Achievement(BaseModel):
    achievement:str=Field(min_length=1,max_length=32)
class Skin(BaseModel):
    skin:str=Field(min_length=1,max_length=16)
class MarketOrder(BaseModel):
    order:str=Field(min_length=1,max_length=16)
class Gear(BaseModel):
    gear:str=Field(min_length=1,max_length=16)
class Weekly(BaseModel):
    mission:str=Field(min_length=1,max_length=16)
    period:str=Field(min_length=10,max_length=10)
class Boss(BaseModel):
    boss:str=Field(min_length=1,max_length=16)
class Mastery(BaseModel):
    lake:str=Field(min_length=1,max_length=16)
class AquariumFish(BaseModel):
    fish_id:str=Field(min_length=1,max_length=40)
    displayed:bool
class AquariumTheme(BaseModel):
    theme:str=Field(min_length=1,max_length=16)
class Relaxed(BaseModel):
    enabled:bool
class Upgrade(BaseModel):
    level:int=Field(ge=2,le=10)

def install(core):
    app,db,one=core.app,core.db,core.one
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS fishing_players (
            user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            coins BIGINT NOT NULL DEFAULT 0 CHECK(coins>=0),
            level INTEGER NOT NULL DEFAULT 1 CHECK(level>=1 AND level<=10),
            caught BIGINT NOT NULL DEFAULT 0,
            bag TEXT NOT NULL DEFAULT '{}', collection TEXT NOT NULL DEFAULT '{}',
            cast_token TEXT, bite_ms BIGINT NOT NULL DEFAULT 0, window_ms INTEGER NOT NULL DEFAULT 0,
            daily_day TEXT NOT NULL DEFAULT '', daily_count INTEGER NOT NULL DEFAULT 0,
            daily_claimed INTEGER NOT NULL DEFAULT 0,
            lake TEXT NOT NULL DEFAULT 'quiet', cast_stage TEXT NOT NULL DEFAULT 'hook',
            fight_progress INTEGER NOT NULL DEFAULT 0, tension INTEGER NOT NULL DEFAULT 0,
            streak INTEGER NOT NULL DEFAULT 0,best_streak INTEGER NOT NULL DEFAULT 0)""")
        # Idempotent migration also supports a database created by the preview.
        columns={r['name'] for r in c.execute('PRAGMA table_info(fishing_players)').fetchall()}
        for name,definition in {
            'lake':"TEXT NOT NULL DEFAULT 'quiet'", 'cast_stage':"TEXT NOT NULL DEFAULT 'hook'",
            'fight_progress':'INTEGER NOT NULL DEFAULT 0', 'tension':'INTEGER NOT NULL DEFAULT 0',
            'streak':'INTEGER NOT NULL DEFAULT 0','best_streak':'INTEGER NOT NULL DEFAULT 0',
            'bait':"TEXT NOT NULL DEFAULT 'classic'", 'owned_baits':"TEXT NOT NULL DEFAULT '[\"classic\"]'",
            'hooked_fish':'TEXT', 'fight_mistakes':'INTEGER NOT NULL DEFAULT 0',
            'perfect_count':'BIGINT NOT NULL DEFAULT 0', 'records':"TEXT NOT NULL DEFAULT '{}'",
            'achievements':"TEXT NOT NULL DEFAULT '[]'",
            'gear':"TEXT NOT NULL DEFAULT 'basic'", 'owned_gear':"TEXT NOT NULL DEFAULT '[\"basic\"]'",
            'relaxed':'INTEGER NOT NULL DEFAULT 0',
            'weekly_period':"TEXT NOT NULL DEFAULT ''",'weekly_count':'INTEGER NOT NULL DEFAULT 0',
            'weekly_perfect':'INTEGER NOT NULL DEFAULT 0','weekly_claimed':"TEXT NOT NULL DEFAULT '[]'",
            'journal':"TEXT NOT NULL DEFAULT '[]'",
            'tank_fish':"TEXT NOT NULL DEFAULT '[]'",'tank_theme':"TEXT NOT NULL DEFAULT 'river'",
            'boss_active':"TEXT NOT NULL DEFAULT ''",'boss_wins':"TEXT NOT NULL DEFAULT '[]'",
            'mastery_claimed':"TEXT NOT NULL DEFAULT '[]'",
            'skin':"TEXT NOT NULL DEFAULT 'original'",'owned_skins':"TEXT NOT NULL DEFAULT '[\"original\"]'",
            'shop_receipts':"TEXT NOT NULL DEFAULT '[]'",'market_done':"TEXT NOT NULL DEFAULT '[]'",
            'style':"TEXT NOT NULL DEFAULT 'classic'",'slack_used':'INTEGER NOT NULL DEFAULT 0',
            'water_spot':"TEXT NOT NULL DEFAULT ''",'water_depth':"TEXT NOT NULL DEFAULT 'surface'",
            'stream_spot':"TEXT NOT NULL DEFAULT ''",'stream_depth':"TEXT NOT NULL DEFAULT 'surface'",
            'cast_current':"TEXT NOT NULL DEFAULT ''",
            'research_released':"TEXT NOT NULL DEFAULT '[]'",'research_claimed':"TEXT NOT NULL DEFAULT '[]'",
            'expedition':"TEXT NOT NULL DEFAULT '{}'",'expedition_claimed_week':"TEXT NOT NULL DEFAULT ''",
        }.items():
            if name not in columns:
                c.execute('ALTER TABLE fishing_players ADD COLUMN '+name+' '+definition)
    def user(request,action):
        u=core.current_user(request)
        if u['is_admin']:raise HTTPException(403,'Dùng tài khoản thành viên để chơi.')
        core.throttle(request,'fishing-'+action,120,60,str(u['id']))
        return u['id']
    def lock(c,uid):
        # Insert/upsert and row write serialize state changes on SQLite and PostgreSQL.
        c.execute('INSERT INTO fishing_players(user_id) VALUES(?) ON CONFLICT(user_id) DO NOTHING',(uid,))
        c.execute('UPDATE fishing_players SET level=level WHERE user_id=?',(uid,))
        return one(c,'SELECT * FROM fishing_players WHERE user_id=?',(uid,))
    def state(c,uid,now):
        return data_for(one(c,'SELECT * FROM fishing_players WHERE user_id=?',(uid,)),now)
    @app.get('/api/fishing')
    def fishing_state(request:Request):
        uid=user(request,'read')
        with db() as c:
            row=one(c,'SELECT * FROM fishing_players WHERE user_id=?',(uid,))
            if row is None:row=lock(c,uid)
            return data_for(row,clock_ms())
    @app.post('/api/fishing/skin')
    def fishing_skin(request:Request,body:Skin):
        uid=user(request,'skin')
        skin=next((s for s in SKINS if s['id']==body.skin),None)
        if skin is None:raise HTTPException(404,'Không có mẫu phao này.')
        with db() as c:
            row=lock(c,uid);now=clock_ms();owned=json.loads(row['owned_skins'])
            if active_cast(row,now):raise HTTPException(409,'Kết thúc lượt câu trước khi đổi mẫu phao.')
            if row['level']<skin['unlock']:raise HTTPException(409,'Chưa mở khóa mẫu phao.')
            price=0 if body.skin in owned else skin['price']
            if row['coins']<price:raise HTTPException(409,'Không đủ xu.')
            if body.skin not in owned:owned.append(body.skin)
            c.execute('UPDATE fishing_players SET skin=?,owned_skins=?,coins=coins-?,shop_receipts=? WHERE user_id=?',
                      (body.skin,json.dumps(owned),price,shop_receipts(row,'skin',body.skin,price,now),uid))
            return state(c,uid,now)
    @app.post('/api/fishing/market')
    def fishing_market(request:Request,body:MarketOrder):
        uid=user(request,'market')
        with db() as c:
            row=lock(c,uid);now=clock_ms();bag=json.loads(row['bag'])
            order=next((o for o in market_data(row,bag) if o['id']==body.order and o['ready']),None)
            if not order:raise HTTPException(409,'Đơn hàng chưa đủ điều kiện hoặc đã giao.')
            done=json.loads(row['market_done']);done.append(body.order)
            key=order['fish_id'];bag[key]-=order['quantity']
            if not bag[key]:del bag[key]
            c.execute('UPDATE fishing_players SET bag=?,market_done=?,coins=coins+?,shop_receipts=? WHERE user_id=?',
                      (json.dumps(bag),json.dumps(done),order['reward'],shop_receipts(row,'market',body.order,-order['reward'],now),uid))
            return {**state(c,uid,now),'earned':order['reward']}
    @app.post('/api/fishing/bait')
    def fishing_bait(request:Request,body:Bait):
        uid=user(request,'bait')
        bait=next((b for b in BAITS if b['id']==body.bait),None)
        if not bait:raise HTTPException(404,'Không có mồi này.')
        with db() as c:
            row=lock(c,uid);now=clock_ms();owned=json.loads(row['owned_baits'])
            if active_cast(row,now):raise HTTPException(409,'Kết thúc lượt câu trước khi đổi mồi.')
            if row['level']<bait['unlock']:raise HTTPException(409,'Chưa mở khóa mồi.')
            price=0 if body.bait in owned else bait['price']
            if row['coins']<price:raise HTTPException(409,'Không đủ xu.')
            if body.bait not in owned:owned.append(body.bait)
            c.execute('UPDATE fishing_players SET bait=?,owned_baits=?,coins=coins-?,shop_receipts=? WHERE user_id=?',
                      (body.bait,json.dumps(owned),price,shop_receipts(row,'bait',body.bait,price,now),uid))
            return state(c,uid,now)
    @app.post('/api/fishing/aquarium/fish')
    def fishing_aquarium_fish(request:Request,body:AquariumFish):
        uid=user(request,'aquarium-fish')
        with db() as c:
            row=lock(c,uid);collection=json.loads(row['collection']);fish=json.loads(row['tank_fish'])
            if body.displayed:
                if not collection.get(body.fish_id) or not any(f[0]==body.fish_id for f in FISH):
                    raise HTTPException(409,'Hãy khám phá loài cá trước.')
                if body.fish_id not in fish:
                    if len(fish)>=tank_capacity(row['level']):
                        raise HTTPException(409,'Bể đã đầy. Bỏ một loài hoặc nâng cấp cần câu.')
                    fish.append(body.fish_id)
            elif body.fish_id in fish:fish.remove(body.fish_id)
            c.execute('UPDATE fishing_players SET tank_fish=? WHERE user_id=?',(json.dumps(fish),uid))
            return state(c,uid,clock_ms())
    @app.post('/api/fishing/aquarium/theme')
    def fishing_aquarium_theme(request:Request,body:AquariumTheme):
        uid=user(request,'aquarium-theme')
        theme=next((theme for theme in TANK_THEMES if theme['id']==body.theme),None)
        if not theme:raise HTTPException(404,'Không có cảnh nền này.')
        with db() as c:
            row=lock(c,uid)
            if row['level']<theme['unlock']:raise HTTPException(409,'Chưa mở khóa cảnh nền.')
            c.execute('UPDATE fishing_players SET tank_theme=? WHERE user_id=?',(body.theme,uid))
            return state(c,uid,clock_ms())
    @app.post('/api/fishing/gear')
    def fishing_gear(request:Request,body:Gear):
        uid=user(request,'gear')
        gear=GEAR_BY_ID.get(body.gear)
        if gear is None:raise HTTPException(404,'Không có phụ kiện này.')
        with db() as c:
            row=lock(c,uid);now=clock_ms();owned=json.loads(row['owned_gear'])
            if active_cast(row,now):raise HTTPException(409,'Kết thúc lượt câu trước khi đổi phụ kiện.')
            if row['level']<gear['unlock']:raise HTTPException(409,'Chưa mở khóa phụ kiện.')
            price=0 if body.gear in owned else gear['price']
            if row['coins']<price:raise HTTPException(409,'Không đủ xu.')
            if body.gear not in owned:owned.append(body.gear)
            c.execute('UPDATE fishing_players SET gear=?,owned_gear=?,coins=coins-?,shop_receipts=? WHERE user_id=?',
                      (body.gear,json.dumps(owned),price,shop_receipts(row,'gear',body.gear,price,now),uid))
            return state(c,uid,now)
    @app.post('/api/fishing/relaxed')
    def fishing_relaxed(request:Request,body:Relaxed):
        uid=user(request,'relaxed')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            if active_cast(row,now):raise HTTPException(409,'Kết thúc lượt câu trước khi đổi chế độ.')
            c.execute('UPDATE fishing_players SET relaxed=? WHERE user_id=?',(int(body.enabled),uid))
            return state(c,uid,now)
    @app.post('/api/fishing/weekly')
    def fishing_weekly(request:Request,body:Weekly):
        uid=user(request,'weekly')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            award=next((m for m in weekly_data(row,now) if m['id']==body.mission and m['period']==body.period),None)
            if not award or not award['ready']:raise HTTPException(409,'Chưa hoàn thành, đã nhận hoặc đã sang tuần mới.')
            claimed=json.loads(row['weekly_claimed']);claimed.append(body.mission)
            c.execute('UPDATE fishing_players SET weekly_claimed=?,coins=coins+? WHERE user_id=?',
                      (json.dumps(claimed),award['reward'],uid))
            return {**state(c,uid,now),'earned':award['reward']}
    @app.post('/api/fishing/achievement')
    def fishing_achievement(request:Request,body:Achievement):
        uid=user(request,'achievement')
        with db() as c:
            row=lock(c,uid);claimed=json.loads(row['achievements'])
            award=next((a for a in achievement_data(row,json.loads(row['collection'])) if a['id']==body.achievement),None)
            if not award or not award['ready']:raise HTTPException(409,'Chưa hoàn thành hoặc đã nhận thưởng.')
            claimed.append(body.achievement)
            c.execute('UPDATE fishing_players SET achievements=?,coins=coins+? WHERE user_id=?',
                      (json.dumps(claimed),award['reward'],uid))
            return {**state(c,uid,clock_ms()),'earned':award['reward']}
    @app.post('/api/fishing/cancel')
    def fishing_cancel(request:Request):
        uid=user(request,'cancel')
        with db() as c:
            row=lock(c,uid)
            if row['cast_token']:
                c.execute("UPDATE fishing_players SET cast_token=NULL,cast_stage='hook',fight_progress=0,tension=0,hooked_fish=NULL,boss_active='',fight_mistakes=0,streak=0 WHERE user_id=?",(uid,))
            return state(c,uid,clock_ms())
    def miss(c,uid,now,reason):
        c.execute("UPDATE fishing_players SET cast_token=NULL,cast_stage='hook',fight_progress=0,tension=0,hooked_fish=NULL,boss_active='',streak=0 WHERE user_id=?",(uid,))
        return {**state(c,uid,now),'result':{'caught':False,'reason':reason}}
    def schedule_pull(c,uid,now,row,progress,tension):
        # Rotate token after every action: a duplicate request cannot count twice.
        style=STYLES['classic' if row['boss_active'] else row['style']]
        delay=550+secrets.randbelow(650)+style['delay_ms']
        window=1650+(row['level']-1)*120+timing_bonus(row)+style['window_ms']-({'quiet':0,'mist':100,'sunset':150,'ocean':200,'abyss':250}[row['lake']])
        if reads_water(row):
            delay+=250
            window+=500-cast_pressure(row)*25
        c.execute("""UPDATE fishing_players SET cast_token=?,bite_ms=?,window_ms=?,cast_stage='fight',
                     fight_progress=?,tension=? WHERE user_id=?""",
                  (secrets.token_urlsafe(18),now+delay,window,progress,tension,uid))
        return state(c,uid,now)
    @app.post('/api/fishing/water')
    def fishing_water(request:Request,body:WaterChoice):
        uid=user(request,'water')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            lake=row['lake']
            if lake not in WATER_COLUMNS or (body.spot and body.spot not in WATER_MAPS[lake][0]):
                raise HTTPException(409,'Điểm câu này không có ở hồ hiện tại.')
            if active_cast(row,now):
                raise HTTPException(409,'Kết thúc lượt câu trước khi đổi điểm hoặc độ sâu.')
            spot_column,depth_column=WATER_COLUMNS[lake]
            c.execute(f'UPDATE fishing_players SET {spot_column}=?,{depth_column}=? WHERE user_id=?',
                      (body.spot,body.depth if body.spot else 'surface',uid))
            return state(c,uid,now)
    @app.post('/api/fishing/style')
    def fishing_style(request:Request,body:Style):
        uid=user(request,'style')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            if row['level']<STYLES[body.style]['unlock']:
                raise HTTPException(409,'Cần nâng cấp cần câu để mở lối câu này.')
            if active_cast(row,now):
                raise HTTPException(409,'Kết thúc lượt câu trước khi đổi lối câu.')
            c.execute('UPDATE fishing_players SET style=? WHERE user_id=?',(body.style,uid))
            return state(c,uid,now)
    @app.post('/api/fishing/expedition/start')
    def fishing_expedition_start(request:Request,body:ExpeditionStart):
        uid=user(request,'expedition')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            board=expedition_state(row,now)
            offer=next((o for o in board['offers'] if o['id']==body.expedition and o['lake']==body.lake),None)
            if not offer or board['period']!=body.period or active_cast(row,now):
                raise HTTPException(409,'Chuyến câu đã đổi hoặc bạn đang có một lượt câu.')
            active={'id':offer['id'],'lake':offer['lake'],'progress':0,'species':[],'token':secrets.token_urlsafe(18)}
            c.execute('UPDATE fishing_players SET expedition=? WHERE user_id=?',(json.dumps(active),uid))
            return state(c,uid,now)
    @app.post('/api/fishing/expedition/claim')
    def fishing_expedition_claim(request:Request,body:ExpeditionAction):
        uid=user(request,'expedition')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            board=expedition_state(row,now);active=board['active']
            if not active or active['token']!=body.token or active['progress']<active['target'] or board['claimed']:
                raise HTTPException(409,'Chuyến câu chưa hoàn thành hoặc đã nhận thưởng.')
            reward=active['reward']
            c.execute("UPDATE fishing_players SET expedition='{}',expedition_claimed_week=?,coins=coins+? WHERE user_id=?",
                      (board['period'],reward,uid))
            return {**state(c,uid,now),'earned':reward}
    @app.post('/api/fishing/expedition/abandon')
    def fishing_expedition_abandon(request:Request,body:ExpeditionAction):
        uid=user(request,'expedition')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            active=expedition_state(row,now)['active']
            if not active or active['token']!=body.token or active['progress']>=active['target'] or active_cast(row,now):
                raise HTTPException(409,'Không thể bỏ chuyến câu này.')
            c.execute("UPDATE fishing_players SET expedition='{}' WHERE user_id=?",(uid,))
            return state(c,uid,now)
    @app.post('/api/fishing/lake')
    def fishing_lake(request:Request,body:Lake):
        uid=user(request,'lake')
        lake=next((l for l in LAKES if l['id']==body.lake),None)
        if not lake:raise HTTPException(404,'Không có hồ này.')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            if row['level']<lake['unlock']:raise HTTPException(409,'Cần nâng cấp cần câu để mở hồ.')
            if active_cast(row,now):raise HTTPException(409,'Kết thúc lượt câu trước khi đổi hồ.')
            c.execute("UPDATE fishing_players SET lake=?,streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END,cast_token=NULL,hooked_fish=NULL,boss_active='' WHERE user_id=?",(body.lake,uid))
            return state(c,uid,now)
    @app.post('/api/fishing/mastery')
    def fishing_mastery(request:Request,body:Mastery):
        uid=user(request,'mastery')
        with db() as c:
            row=lock(c,uid);collection=json.loads(row['collection'])
            award=next((m for m in mastery_data(row,collection) if m['id']==body.lake and m['ready']),None)
            if not award:raise HTTPException(409,'Chưa hoàn thành bộ sưu tập hoặc đã nhận thưởng.')
            claimed=json.loads(row['mastery_claimed']);claimed.append(body.lake)
            c.execute('UPDATE fishing_players SET mastery_claimed=?,coins=coins+? WHERE user_id=?',(json.dumps(claimed),award['reward'],uid))
            return {**state(c,uid,clock_ms()),'earned':award['reward']}
    @app.post('/api/fishing/boss')
    def fishing_boss(request:Request,body:Boss):
        uid=user(request,'boss')
        with db() as c:
            row=lock(c,uid);now=clock_ms();collection=json.loads(row['collection'])
            boss=next((b for b in boss_data(row,collection) if b['id']==body.boss and b['ready']),None)
            if not boss:raise HTTPException(409,'Chưa đủ điều kiện hoặc đã chinh phục cá boss.')
            if active_cast(row,now):raise HTTPException(409,'Kết thúc lượt câu hiện tại.')
            bite=now+1600+secrets.randbelow(1000)
            window=1650+(row['level']-1)*120+timing_bonus(row)
            c.execute("""UPDATE fishing_players SET lake=?,cast_token=?,bite_ms=?,window_ms=?,cast_stage='hook',
                         fight_progress=0,tension=0,hooked_fish=?,boss_active=?,fight_mistakes=0,slack_used=0,cast_current='',
                         streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END WHERE user_id=?""",
                      (boss['lake'],secrets.token_urlsafe(18),bite,window,boss['id'],boss['id'],uid))
            return state(c,uid,now)
    @app.post('/api/fishing/cast')
    def fishing_cast(request:Request):
        uid=user(request,'cast')
        with db() as c:
            row=lock(c,uid); now=clock_ms()
            if row['cast_token'] and now<=row['bite_ms']+row['window_ms']:
                return data_for(row,now)
            style=STYLES[row['style']]
            bite=now+1200+secrets.randbelow(1700)+style['delay_ms']
            window=1650+(row['level']-1)*120+timing_bonus(row)+style['window_ms']
            spot,depth=water_choice(row)
            current=current_phase(now)[0] if row['lake']=='mist' and spot else ''
            window-=current_pressure(spot,depth,current)*25
            hooked=weighted_fish(row['level'],row['lake'],row['bait'],weather_for(now,row['lake'])['id'],row['style'],spot,depth,current)
            c.execute("""UPDATE fishing_players SET cast_token=?,bite_ms=?,window_ms=?,cast_stage='hook',
                         fight_progress=0,tension=0,hooked_fish=?,boss_active='',fight_mistakes=0,slack_used=0,
                         cast_current=?,streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END WHERE user_id=?""",
                      (secrets.token_urlsafe(18),bite,window,hooked[0],current,uid))
            return state(c,uid,now)
    @app.post('/api/fishing/reel')
    def fishing_reel(request:Request,body:Reel):
        uid=user(request,'reel')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            if not row['cast_token'] or body.token!=row['cast_token']:
                raise HTTPException(409,'Lượt câu đã kết thúc. Hãy tải lại.')
            if now>row['bite_ms']+row['window_ms']:
                return miss(c,uid,now,'late')
            if row['cast_stage']=='hook':
                if body.move!='normal':raise HTTPException(409,'Hãy giật cần trước.')
                if now<row['bite_ms']:return miss(c,uid,now,'early')
                return schedule_pull(c,uid,now,row,0,20)
            if body.move=='slack':
                if row['slack_used'] or row['tension']<SLACK_REDUCTION:
                    raise HTTPException(409,'Chưa thể nhả dây.')
                c.execute('UPDATE fishing_players SET slack_used=1 WHERE user_id=?',(uid,))
                return schedule_pull(c,uid,now,row,row['fight_progress'],row['tension']-SLACK_REDUCTION)
            power=body.move=='power'
            target=cast_target(row)
            behavior=cast_behavior(row)
            power_cost=behavior['power_cost'] if behavior else HEAVY_TENSION
            if power and (now<row['bite_ms'] or not can_power_reel(row,target,power_cost)):
                raise HTTPException(409,'Chờ vùng xanh và đến lúc cá để lộ sơ hở, dây đủ chùng và còn ít nhất 3 nhịp.')
            if now<row['bite_ms']:
                tension=row['tension']+max(8,40-(row['level']-1)*2-equipped_gear(row)['tension_reduction'])
                if tension>=100:return miss(c,uid,now,'broken')
                c.execute('UPDATE fishing_players SET fight_mistakes=fight_mistakes+1 WHERE user_id=?',(uid,))
                return schedule_pull(c,uid,now,row,row['fight_progress'],tension)
            progress=row['fight_progress']+(2 if power else 1)
            normal_relief=behavior['normal_relief'] if behavior else 15
            tension=row['tension']+power_cost if power else max(0,row['tension']-normal_relief)
            if progress<target:
                return schedule_pull(c,uid,now,row,progress,tension)
            f=next((f for f in FISH if f[0]==row['hooked_fish']),None)
            if f is None:return miss(c,uid,now,'late')
            bag=json.loads(row['bag']);collection=json.loads(row['collection'])
            first=not collection.get(f[0],0)
            bag[f[0]]=bag.get(f[0],0)+1;collection[f[0]]=collection.get(f[0],0)+1
            records=json.loads(row['records']);grams=fish_record(f);record=grams>records.get(f[0],0)
            if record:records[f[0]]=grams
            perfect=row['fight_mistakes']==0
            day=day_key(now);count=row['daily_count'] if row['daily_day']==day else 0
            claimed=row['daily_claimed'] if row['daily_day']==day else 0
            streak=row['streak']+1
            week=week_key(now);same_week=row['weekly_period']==week
            weekly_count=(row['weekly_count'] if same_week else 0)+1
            weekly_perfect=(row['weekly_perfect'] if same_week else 0)+int(perfect)
            weekly_claimed=row['weekly_claimed'] if same_week else '[]'
            journal=json.loads(row['journal'])
            entry={'fish_id':f[0],'grams':grams,'at':now,'lake':row['lake'],'perfect':perfect}
            if behavior:
                spot,depth=water_choice(row)
                entry.update(spot=spot,depth=depth)
                if row['cast_current']:
                    entry['current']=row['cast_current']
            journal.insert(0,entry)
            journal=journal[:16]
            wins=json.loads(row['boss_wins']);boss_id=row['boss_active'];bonus=0
            if boss_id and boss_id not in wins:
                boss=next((b for b in BOSSES if b['id']==boss_id and b['id']==f[0]),None)
                if boss:
                    wins.append(boss_id);bonus=boss['reward']
            c.execute("""UPDATE fishing_players SET bag=?,collection=?,caught=caught+1,
                daily_day=?,daily_count=?,daily_claimed=?,cast_token=NULL,cast_stage='hook',
                fight_progress=0,tension=0,streak=?,best_streak=?,records=?,perfect_count=perfect_count+?,
                hooked_fish=NULL,fight_mistakes=0,weekly_period=?,weekly_count=?,weekly_perfect=?,
                weekly_claimed=?,journal=?,boss_active='',boss_wins=?,coins=coins+?,expedition=? WHERE user_id=?""",
                (json.dumps(bag),json.dumps(collection),day,count+1,claimed,streak,max(streak,row['best_streak']),json.dumps(records),int(perfect),
                 week,weekly_count,weekly_perfect,weekly_claimed,json.dumps(journal),json.dumps(wins),bonus,
                 advance_expedition(row,f,perfect),uid))
            return {**state(c,uid,now),'result':{'caught':True,'fish_id':f[0],'grams':grams,
                   'first':first,'record':record,'perfect':perfect,'boss':boss_id or None,'bonus':bonus}}
    @app.post('/api/fishing/research/release')
    def fishing_research_release(request:Request,body:ResearchRelease):
        uid=user(request,'research')
        with db() as c:
            row=lock(c,uid)
            released=json.loads(row['research_released'])
            bag=json.loads(row['bag'])
            if body.fish_id in released:
                raise HTTPException(409,'Loài này đã được ghi vào sổ nghiên cứu.')
            if body.fish_id not in bag or bag[body.fish_id]<1:
                raise HTTPException(409,'Giỏ không còn cá này để thả.')
            bag[body.fish_id]-=1
            if not bag[body.fish_id]:
                del bag[body.fish_id]
            released.append(body.fish_id)
            c.execute('UPDATE fishing_players SET bag=?,research_released=? WHERE user_id=?',
                      (json.dumps(bag),json.dumps(released),uid))
            return state(c,uid,clock_ms())
    @app.post('/api/fishing/research/claim')
    def fishing_research_claim(request:Request,body:ResearchClaim):
        uid=user(request,'research')
        with db() as c:
            row=lock(c,uid)
            claimed=json.loads(row['research_claimed'])
            if body.target in claimed or len(json.loads(row['research_released']))<body.target:
                raise HTTPException(409,'Chưa đạt hoặc đã nhận thưởng mốc nghiên cứu này.')
            claimed.append(body.target)
            reward=RESEARCH_MILESTONES[body.target]
            c.execute('UPDATE fishing_players SET research_claimed=?,coins=coins+? WHERE user_id=?',
                      (json.dumps(claimed),reward,uid))
            return {**state(c,uid,clock_ms()),'earned':reward}
    @app.post('/api/fishing/sell')
    def fishing_sell(request:Request,body:Sell):
        uid=user(request,'sell')
        f=next((f for f in FISH if f[0]==body.fish_id),None)
        if not f:raise HTTPException(404,'Không có loại cá này.')
        with db() as c:
            row=lock(c,uid);bag=json.loads(row['bag'])
            if bag.get(f[0],0)<body.quantity:raise HTTPException(409,'Không đủ cá trong giỏ.')
            bag[f[0]]-=body.quantity
            if not bag[f[0]]:del bag[f[0]]
            c.execute('UPDATE fishing_players SET bag=?,coins=coins+? WHERE user_id=?',
                      (json.dumps(bag),f[3]*body.quantity,uid))
            return state(c,uid,clock_ms())
    @app.post('/api/fishing/sell-all')
    def fishing_sell_all(request:Request):
        uid=user(request,'sell-all')
        with db() as c:
            row=lock(c,uid);bag=json.loads(row['bag'])
            earned=sum(bag.get(f[0],0)*f[3] for f in FISH)
            if not earned:raise HTTPException(409,'Giỏ cá đang trống.')
            c.execute("UPDATE fishing_players SET bag='{}',coins=coins+? WHERE user_id=?",(earned,uid))
            return {**state(c,uid,clock_ms()),'earned':earned}
    @app.post('/api/fishing/upgrade')
    def fishing_upgrade(request:Request,body:Upgrade):
        uid=user(request,'upgrade')
        with db() as c:
            row=lock(c,uid)
            if row['cast_token'] and clock_ms()<=row['bite_ms']+row['window_ms']:
                raise HTTPException(409,'Kết thúc lượt câu trước khi nâng cần.')
            if body.level!=row['level']+1:raise HTTPException(409,'Chỉ được nâng cấp từng cấp.')
            price=RODS[body.level-1][1]
            if row['coins']<price:raise HTTPException(409,'Không đủ xu.')
            c.execute('UPDATE fishing_players SET level=?,coins=coins-?,shop_receipts=? WHERE user_id=?',
                      (body.level,price,shop_receipts(row,'rod',body.level,price,clock_ms()),uid))
            return state(c,uid,clock_ms())
    @app.post('/api/fishing/daily')
    def fishing_daily(request:Request):
        uid=user(request,'daily')
        with db() as c:
            row=lock(c,uid);now=clock_ms()
            if row['daily_day']!=day_key(now) or row['daily_count']<10 or row['daily_claimed']:
                raise HTTPException(409,'Chưa hoàn thành hoặc đã nhận thưởng.')
            c.execute('UPDATE fishing_players SET daily_claimed=1,coins=coins+100 WHERE user_id=?',(uid,))
            return state(c,uid,now)
    @app.get('/api/fishing/ranking')
    def fishing_ranking(request:Request):
        uid=user(request,'ranking')
        with db() as c:
            rows=core.many(c,'SELECT user_id,caught,level FROM fishing_players WHERE caught>0 ORDER BY caught DESC,user_id ASC LIMIT 20')
        return {'ranking':[{'rank':i+1,'name':'Bạn' if row['user_id']==uid else 'Ngư thủ '+str(i+1),
                            'caught':row['caught'],'level':row['level']} for i,row in enumerate(rows)]}
