"""Server-authoritative, account-bound cozy fishing game. All currency is virtual."""
import json
import secrets
import time
from functools import lru_cache
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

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
BAITS = (
    {'id':'classic','name':'Mồi cổ điển','price':0,'unlock':1,'description':'Dễ câu, phù hợp mọi hồ.'},
    {'id':'herbal','name':'Mồi thảo mộc','price':80,'unlock':2,'description':'Tăng cơ hội cá ít gặp và hiếm.'},
    {'id':'glow','name':'Mồi phát sáng','price':320,'unlock':5,'description':'Tăng cơ hội cá sử thi và huyền thoại.'},
)
GEAR = (
    {'id':'basic','name':'Dây cơ bản','price':0,'unlock':1,'window_ms':0,'tension_reduction':0,'description':'Bộ phụ kiện khởi đầu.'},
    {'id':'float','name':'Phao nhạy','price':100,'unlock':2,'window_ms':450,'tension_reduction':0,'description':'Thêm 450 ms để phản ứng.'},
    {'id':'braid','name':'Dây bện','price':260,'unlock':3,'window_ms':0,'tension_reduction':12,'description':'Giảm 12 điểm căng khi kéo sớm.'},
    {'id':'balanced','name':'Bộ cân bằng','price':800,'unlock':6,'window_ms':300,'tension_reduction':8,'description':'Dễ canh nhịp và giữ dây.'},
    {'id':'deep','name':'Bộ biển sâu','price':1800,'unlock':9,'window_ms':600,'tension_reduction':16,'description':'Phù hợp các loài khó kéo.'},
)
GEAR_BY_ID={g['id']:g for g in GEAR}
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
def weather_for(now,lake):
    # Shared deterministic conditions, no timers/jobs or location collection.
    index=next(i for i,l in enumerate(LAKES) if l['id']==lake)
    return WEATHERS[(now//7200000+index)%len(WEATHERS)]
@lru_cache(maxsize=450)
def weighted_pool(level,lake='quiet',bait='classic',weather='clear'):
    pool=[]
    for f in FISH:
        if f[4]>level or f[0] not in HABITATS[lake]:continue
        rarity=f[2]
        # Keep legendary rarity meaningful at high level instead of amplifying all rare fish indiscriminately.
        weight=f[5]*(12-level if rarity=='common' else level+2 if rarity in ('uncommon','rare') else 3 if rarity=='epic' else 1)
        if bait=='herbal' and rarity in ('uncommon','rare'):weight=weight*3//2
        if bait=='glow' and rarity in ('epic','legendary'):weight=weight*2
        if weather=='rain' and rarity in ('uncommon','rare'):weight=weight*5//4
        if weather=='moon' and rarity=='epic':weight=weight*3//2
        pool.append((f,max(1,weight)))
    return tuple(pool)
def weighted_fish(level,lake='quiet',bait='classic',weather='clear'):
    pool=weighted_pool(level,lake,bait,weather)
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
def data_for(row,now):
    bag=json.loads(row['bag']); collection=json.loads(row['collection'])
    cast=None
    if active_cast(row,now):
        cast={'token':row['cast_token'],'bite_at':row['bite_ms'],'expires_at':row['bite_ms']+row['window_ms'],
              'stage':row['cast_stage'],'progress':row['fight_progress'],'tension':row['tension'],
              'target':fight_target(row['lake'],row['hooked_fish']),
              'rarity_hint':next((f[2] for f in FISH if f[0]==row['hooked_fish']),None) if row['cast_stage']=='fight' else None}
    weather=weather_for(now,row['lake'])
    pool=dict((f[0],w) for f,w in weighted_pool(row['level'],row['lake'],row['bait'],weather['id']))
    total=sum(pool.values())
    today=day_key(now)
    return {'coins':row['coins'],'level':row['level'],'caught':row['caught'],
            'bag':bag,'collection':collection,'cast':cast,'server_now':now,
            'lake':row['lake'],'lakes':LAKES,'streak':row['streak'],'best_streak':row['best_streak'],
            'weather':weather,'bait':row['bait'],'baits':BAITS,'owned_baits':json.loads(row['owned_baits']),
            'records':json.loads(row['records']),'perfect_count':row['perfect_count'],
            'gear':row['gear'],'gear_catalog':GEAR,'owned_gear':json.loads(row['owned_gear']),
            'relaxed':bool(row['relaxed']),'weekly':weekly_data(row,now),
            'journal':json.loads(row['journal']),
            'achievements':achievement_data(row,collection),
            'daily':{'caught':row['daily_count'] if row['daily_day']==today else 0,
                     'claimed':bool(row['daily_claimed']) if row['daily_day']==today else False,'target':10,'reward':100},
            'fish':[{'id':f[0],'name':f[1],'rarity':f[2],'value':f[3],'unlock':f[4],'emoji':f[6],
                     'chance':round(pool.get(f[0],0)*100/total,2),
                     'lakes':[lake['id'] for lake in LAKES if f[0] in HABITATS[lake['id']]]} for f in FISH],
            'rods':[{'level':i+1,'name':r[0],'price':r[1],'window_bonus_ms':i*120,'tension_penalty':40-i*2} for i,r in enumerate(RODS)]}

class Reel(BaseModel):
    token:str=Field(min_length=10,max_length=80)
class Sell(BaseModel):
    fish_id:str=Field(min_length=1,max_length=40)
    quantity:int=Field(ge=1,le=1000)
class Lake(BaseModel):
    lake:str=Field(min_length=1,max_length=16)
class Bait(BaseModel):
    bait:str=Field(min_length=1,max_length=16)
class Achievement(BaseModel):
    achievement:str=Field(min_length=1,max_length=32)
class Gear(BaseModel):
    gear:str=Field(min_length=1,max_length=16)
class Weekly(BaseModel):
    mission:str=Field(min_length=1,max_length=16)
    period:str=Field(pattern=r'^\d{4}-\d{2}-\d{2}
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
            c.execute('UPDATE fishing_players SET bait=?,owned_baits=?,coins=coins-? WHERE user_id=?',
                      (body.bait,json.dumps(owned),price,uid))
            return state(c,uid,now)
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
            c.execute('UPDATE fishing_players SET gear=?,owned_gear=?,coins=coins-? WHERE user_id=?',
                      (body.gear,json.dumps(owned),price,uid))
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
                c.execute("UPDATE fishing_players SET cast_token=NULL,cast_stage='hook',fight_progress=0,tension=0,hooked_fish=NULL,fight_mistakes=0,streak=0 WHERE user_id=?",(uid,))
            return state(c,uid,clock_ms())
    def miss(c,uid,now,reason):
        c.execute("UPDATE fishing_players SET cast_token=NULL,cast_stage='hook',fight_progress=0,tension=0,streak=0 WHERE user_id=?",(uid,))
        return {**state(c,uid,now),'result':{'caught':False,'reason':reason}}
    def schedule_pull(c,uid,now,row,progress,tension):
        # Rotate token after every action: a duplicate request cannot count twice.
        delay=550+secrets.randbelow(650)
        window=1650+(row['level']-1)*120+timing_bonus(row)-({'quiet':0,'mist':100,'sunset':150,'ocean':200,'abyss':250}[row['lake']])
        c.execute("""UPDATE fishing_players SET cast_token=?,bite_ms=?,window_ms=?,cast_stage='fight',
                     fight_progress=?,tension=? WHERE user_id=?""",
                  (secrets.token_urlsafe(18),now+delay,window,progress,tension,uid))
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
            c.execute("UPDATE fishing_players SET lake=?,streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END,cast_token=NULL WHERE user_id=?",(body.lake,uid))
            return state(c,uid,now)
    @app.post('/api/fishing/cast')
    def fishing_cast(request:Request):
        uid=user(request,'cast')
        with db() as c:
            row=lock(c,uid); now=clock_ms()
            if row['cast_token'] and now<=row['bite_ms']+row['window_ms']:
                return data_for(row,now)
            bite=now+1200+secrets.randbelow(1700)
            window=1650+(row['level']-1)*120+timing_bonus(row)
            hooked=weighted_fish(row['level'],row['lake'],row['bait'],weather_for(now,row['lake'])['id'])
            c.execute("""UPDATE fishing_players SET cast_token=?,bite_ms=?,window_ms=?,cast_stage='hook',
                         fight_progress=0,tension=0,hooked_fish=?,fight_mistakes=0,streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END WHERE user_id=?""",
                      (secrets.token_urlsafe(18),bite,window,hooked[0],uid))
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
                if now<row['bite_ms']:return miss(c,uid,now,'early')
                return schedule_pull(c,uid,now,row,0,20)
            if now<row['bite_ms']:
                tension=row['tension']+max(8,40-(row['level']-1)*2-equipped_gear(row)['tension_reduction'])
                if tension>=100:return miss(c,uid,now,'broken')
                c.execute('UPDATE fishing_players SET fight_mistakes=fight_mistakes+1 WHERE user_id=?',(uid,))
                return schedule_pull(c,uid,now,row,row['fight_progress'],tension)
            progress=row['fight_progress']+1
            tension=max(0,row['tension']-15)
            if progress<fight_target(row['lake'],row['hooked_fish']):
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
            journal.insert(0,{'fish_id':f[0],'grams':grams,'at':now,'lake':row['lake'],'perfect':perfect})
            journal=journal[:16]
            c.execute("""UPDATE fishing_players SET bag=?,collection=?,caught=caught+1,
                daily_day=?,daily_count=?,daily_claimed=?,cast_token=NULL,cast_stage='hook',
                fight_progress=0,tension=0,streak=?,best_streak=?,records=?,perfect_count=perfect_count+?,
                hooked_fish=NULL,fight_mistakes=0,weekly_period=?,weekly_count=?,weekly_perfect=?,
                weekly_claimed=?,journal=? WHERE user_id=?""",
                (json.dumps(bag),json.dumps(collection),day,count+1,claimed,streak,max(streak,row['best_streak']),json.dumps(records),int(perfect),
                 week,weekly_count,weekly_perfect,weekly_claimed,json.dumps(journal),uid))
            return {**state(c,uid,now),'result':{'caught':True,'fish_id':f[0],'grams':grams,
                   'first':first,'record':record,'perfect':perfect}}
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
            c.execute('UPDATE fishing_players SET level=?,coins=coins-? WHERE user_id=?',(body.level,price,uid))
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
)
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
            c.execute('UPDATE fishing_players SET bait=?,owned_baits=?,coins=coins-? WHERE user_id=?',
                      (body.bait,json.dumps(owned),price,uid))
            return state(c,uid,now)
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
                c.execute("UPDATE fishing_players SET cast_token=NULL,cast_stage='hook',fight_progress=0,tension=0,hooked_fish=NULL,fight_mistakes=0,streak=0 WHERE user_id=?",(uid,))
            return state(c,uid,clock_ms())
    def miss(c,uid,now,reason):
        c.execute("UPDATE fishing_players SET cast_token=NULL,cast_stage='hook',fight_progress=0,tension=0,streak=0 WHERE user_id=?",(uid,))
        return {**state(c,uid,now),'result':{'caught':False,'reason':reason}}
    def schedule_pull(c,uid,now,row,progress,tension):
        # Rotate token after every action: a duplicate request cannot count twice.
        delay=550+secrets.randbelow(650)
        window=1650+(row['level']-1)*120-({'quiet':0,'mist':100,'sunset':150,'ocean':200,'abyss':250}[row['lake']])
        c.execute("""UPDATE fishing_players SET cast_token=?,bite_ms=?,window_ms=?,cast_stage='fight',
                     fight_progress=?,tension=? WHERE user_id=?""",
                  (secrets.token_urlsafe(18),now+delay,window,progress,tension,uid))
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
            c.execute("UPDATE fishing_players SET lake=?,streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END,cast_token=NULL WHERE user_id=?",(body.lake,uid))
            return state(c,uid,now)
    @app.post('/api/fishing/cast')
    def fishing_cast(request:Request):
        uid=user(request,'cast')
        with db() as c:
            row=lock(c,uid); now=clock_ms()
            if row['cast_token'] and now<=row['bite_ms']+row['window_ms']:
                return data_for(row,now)
            bite=now+1200+secrets.randbelow(1700)
            window=1650+(row['level']-1)*120
            hooked=weighted_fish(row['level'],row['lake'],row['bait'],weather_for(now,row['lake'])['id'])
            c.execute("""UPDATE fishing_players SET cast_token=?,bite_ms=?,window_ms=?,cast_stage='hook',
                         fight_progress=0,tension=0,hooked_fish=?,fight_mistakes=0,streak=CASE WHEN cast_token IS NOT NULL THEN 0 ELSE streak END WHERE user_id=?""",
                      (secrets.token_urlsafe(18),bite,window,hooked[0],uid))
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
                if now<row['bite_ms']:return miss(c,uid,now,'early')
                return schedule_pull(c,uid,now,row,0,20)
            if now<row['bite_ms']:
                tension=row['tension']+40-(row['level']-1)*2
                if tension>=100:return miss(c,uid,now,'broken')
                c.execute('UPDATE fishing_players SET fight_mistakes=fight_mistakes+1 WHERE user_id=?',(uid,))
                return schedule_pull(c,uid,now,row,row['fight_progress'],tension)
            progress=row['fight_progress']+1
            tension=max(0,row['tension']-15)
            if progress<fight_target(row['lake'],row['hooked_fish']):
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
            c.execute("""UPDATE fishing_players SET bag=?,collection=?,caught=caught+1,
                daily_day=?,daily_count=?,daily_claimed=?,cast_token=NULL,cast_stage='hook',
                fight_progress=0,tension=0,streak=?,best_streak=?,records=?,perfect_count=perfect_count+?,
                hooked_fish=NULL,fight_mistakes=0 WHERE user_id=?""",
                (json.dumps(bag),json.dumps(collection),day,count+1,claimed,streak,max(streak,row['best_streak']),json.dumps(records),int(perfect),uid))
            return {**state(c,uid,now),'result':{'caught':True,'fish_id':f[0],'grams':grams,
                   'first':first,'record':record,'perfect':perfect}}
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
            c.execute('UPDATE fishing_players SET level=?,coins=coins-? WHERE user_id=?',(body.level,price,uid))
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
