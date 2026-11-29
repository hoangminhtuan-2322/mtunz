/* Fishing is mounted only when the member opens the game. Server owns rewards. */
const fishingView={owner:null,data:null,busy:false,error:'',result:'',rank:null,offset:0,timer:null,section:'bag',generation:0,active:false,lastCatch:null,paintKey:''};
function fishingPage(){return memberHeader('mtunz Fishing','Một góc hồ bình yên · Xu ảo, không quy đổi tiền thật')+'<div class="main-body"><div id="fishing-root" class="fishing-root" aria-live="polite"></div></div>';}
function fishingActive(){return state.user&&!state.user.is_admin&&state.tab==='fishing'&&document.getElementById('fishing-root');}
function fishingClock(){return Date.now()+fishingView.offset;}
function fishingPhase(data,now){
 const cast=data?.cast;if(!cast||now>cast.expires_at)return 'idle';
 if(cast.stage==='fight')return now<cast.bite_at?'fight_wait':'fight_pull';
 return now<cast.bite_at?'wait':'bite';
}
const fishPhaseText={idle:['🎣 Thả câu','Mặt nước đang chờ bạn.'],wait:['Chờ cá cắn câu…','Hãy chờ phao phát sáng.'],bite:['⚡ GIẬT CẦN!','Cá cắn câu rồi!'],fight_wait:['Kéo cần','Cá đang vùng vẫy · chờ vùng xanh!'],fight_pull:['⚡ KÉO CÁ NGAY!','Dây đang chùng · kéo cá về bờ!']};
function fishLoss(reason){return ({early:'Giật cần quá sớm!',late:'Cá đã thoát mất!',broken:'Dây đã đứt! Chờ vùng xanh trước khi kéo.'})[reason]||'Cá đã thoát mất!';}
function mountFishing(){
 const root=fishingActive();
 if(!root){clearInterval(fishingView.timer);fishingView.timer=null;fishingView.active=false;return;}
 if(fishingView.owner!==state.user.id){clearInterval(fishingView.timer);Object.assign(fishingView,{owner:state.user.id,data:null,busy:false,error:'',result:'',rank:null,timer:null,section:'bag',active:false,lastCatch:null,paintKey:'',generation:fishingView.generation+1});}
 const entering=!fishingView.active;
 fishingView.active=true;
 if(!root.firstElementChild)renderFishing();
 if((entering||!fishingView.data)&&!fishingView.busy)void fishingRequest('read');
 syncFishingTimer();
}
function syncFishingTimer(){
 const should=fishingActive()&&!document.hidden&&fishingPhase(fishingView.data,fishingClock())!=='idle';
 if(!should){clearInterval(fishingView.timer);fishingView.timer=null;return;}
 if(!fishingView.timer)fishingView.timer=setInterval(()=>{if(!fishingActive()||document.hidden||state.user.id!==fishingView.owner){clearInterval(fishingView.timer);fishingView.timer=null;return;}paintFishingClock();if(fishingPhase(fishingView.data,fishingClock())==='idle')syncFishingTimer();},100);
}
async function fishingRequest(action,body){
 if(fishingView.busy||!fishingActive())return;
 const owner=state.user.id,generation=fishingView.generation;
 const current=()=>state.user?.id===owner&&fishingView.generation===generation;
 fishingView.busy=true;fishingView.error='';paintFishingClock();
 const initial=document.getElementById('fishing-root');initial?.querySelectorAll('button[data-fish-action]').forEach(b=>b.disabled=true);
 if(!fishingView.data)renderFishing();
 const sent=Date.now();
 try{
  const path='/api/fishing'+(action==='read'?'':'/'+action);
  const data=action==='read'||action==='ranking'?await api(path):await post(path,body||{});
  if(!current())return;
  if(action==='ranking'){fishingView.rank=data.ranking;}
  else {fishingView.data=data;fishingView.offset=data.server_now-Date.now()+Math.min(300,Math.max(0,(Date.now()-sent)/2));
   if(action==='cast'){fishingView.result='';fishingView.lastCatch=null;}
   if(action==='reel'&&data.cast?.stage==='fight')fishingView.result=data.cast.tension>=60?'Dây quá căng! Chờ vùng xanh.':'Đã mắc câu · hãy kéo đúng nhịp.';
   if(data.result){const fish=data.fish.find(f=>f.id===data.result.fish_id);fishingView.lastCatch=data.result.caught?{...data.result,fish}:null;fishingView.result=data.result.caught?'Đã câu được '+fish.name+'!':fishLoss(data.result.reason);}
   if(action==='sell')fishingView.result='Đã bán cá, xu đã vào ví.';
   if(action==='sell-all')fishingView.result='Đã bán toàn bộ cá · +'+data.earned+' xu!';
   if(action==='lake')fishingView.result='Đã chuyển hồ!';
   if(action==='upgrade')fishingView.result='Đã nâng cấp cần câu!';
   if(action==='daily')fishingView.result='Đã nhận 100 xu nhiệm vụ!';
   if(action==='bait')fishingView.result='Đã trang bị mồi câu!';
   if(action==='achievement')fishingView.result='Thành tựu hoàn thành · +'+data.earned+' xu!';
   if(action==='cancel'){fishingView.result='Đã thu cần. Bạn có thể nghỉ bất cứ lúc nào.';fishingView.lastCatch=null;}
  }
 }catch(e){if(current())fishingView.error=e.message||'Không thể kết nối.';}
 finally{if(current()){fishingView.busy=false;renderFishing();syncFishingTimer();}}
}
function paintFishingClock(){
 const root=fishingActive();if(!root)return;
 const phase=fishingPhase(fishingView.data,fishingClock()),button=root.querySelector('[data-fish-play]'),scene=root.querySelector('.fish-scene'),status=root.querySelector('.fish-status');
 if(!button||!scene||!status)return;
 if(scene.dataset.phase!==phase){scene.dataset.phase=phase;button.textContent=fishPhaseText[phase][0];status.textContent=fishPhaseText[phase][1];button.dataset.phase=phase;}
 button.disabled=fishingView.busy||phase==='wait';
 const fight=root.querySelector('.fish-fight'),meter=root.querySelector('.fish-timing-fill');
 if(fight)fight.hidden=!phase.startsWith('fight_');
 if(meter){const cast=fishingView.data?.cast;meter.style.width=cast&&phase.startsWith('fight_')?Math.max(0,Math.min(100,(cast.expires_at-fishingClock())/Math.max(1,cast.expires_at-cast.bite_at)*100))+'%':'0%';meter.dataset.ready=String(phase==='fight_pull');}
 const key=phase+'|'+fishingView.busy;
 if(fishingView.paintKey!==key){fishingView.paintKey=key;
 root.querySelectorAll('[data-fish-action="lake"],[data-fish-action="upgrade"],[data-fish-action="bait"]').forEach(b=>{b.disabled=fishingView.busy||phase!=='idle'||b.dataset.locked==='true';});
 const cancel=root.querySelector('[data-fish-action="cancel"]');if(cancel){cancel.hidden=phase==='idle';cancel.disabled=fishingView.busy;}}

}
function renderFishing(){
 const root=fishingActive();if(!root)return;const v=fishingView,d=v.data;
 const scroll=root.closest('.main-body'),top=scroll?.scrollTop||0;v.paintKey='';
 const rarity={common:'Thường',uncommon:'Ít gặp',rare:'Hiếm',epic:'Sử thi',legendary:'Huyền thoại'};
 const err=v.error?'<div class="fish-alert" role="alert">'+esc(v.error)+'</div>':'';
 if(!d){root.innerHTML='<div class="fish-panel">'+err+'<p>Đang mở hồ câu cá…</p><button data-fish-action="read" class="fish-btn" '+(v.busy?'disabled':'')+'>Thử lại</button></div>';return;}
 const next=d.rods[d.level],rod=d.rods[d.level-1],disabled=v.busy?'disabled':'',lake=d.lakes.find(l=>l.id===d.lake),cast=d.cast;
 const lakeRows=d.lakes.map(l=>'<button class="fish-lake" data-fish-action="lake" data-lake="'+esc(l.id)+'" data-locked="'+(d.level<l.unlock||d.lake===l.id)+'" aria-pressed="'+(d.lake===l.id)+'"><b>'+esc(l.name)+'</b><small>'+ (d.level<l.unlock?'🔒 Cần cấp '+l.unlock:esc(l.description))+'</small></button>').join('');
 const bagCount=Object.values(d.bag).reduce((a,b)=>a+b,0),bagValue=d.fish.reduce((sum,f)=>sum+(d.bag[f.id]||0)*f.value,0);
 const fightMarkup='<div class="fish-fight" hidden><div class="fish-meters"><span>Tiến độ kéo '+(cast?.progress||0)+'/'+(cast?.target||3)+'</span><progress max="'+(cast?.target||3)+'" value="'+(cast?.progress||0)+'"></progress><span>Độ căng dây '+(cast?.tension||0)+'%</span><progress class="fish-tension" max="100" value="'+(cast?.tension||0)+'"></progress></div><div class="fish-timing" aria-hidden="true"><div class="fish-timing-fill"></div></div><small>Vùng xanh = kéo · kéo sớm tăng lực căng, 100% đứt dây.</small></div>';
 const catchCard=v.lastCatch?'<div class="fish-catch" data-rarity="'+esc(v.lastCatch.fish.rarity)+'"><span class="fish-catch-icon">'+v.lastCatch.fish.emoji+'</span><div><small>'+esc(rarity[v.lastCatch.fish.rarity])+'</small><b>'+esc(v.lastCatch.fish.name)+'</b><p>'+(v.lastCatch.grams/1000).toLocaleString('vi-VN')+' kg · '+v.lastCatch.fish.value+' xu</p><small>'+[v.lastCatch.first?'Loài mới':'',v.lastCatch.record?'Kỷ lục mới':'',v.lastCatch.perfect?'Perfect catch':''].filter(Boolean).join(' · ')+'</small></div></div>':'';
 const shop=d.baits.map(b=>{const owned=d.owned_baits.includes(b.id),locked=d.level<b.unlock||(!owned&&d.coins<b.price)||d.bait===b.id;return '<div class="fish-item"><div><b>'+esc(b.name)+'</b><small>'+esc(b.description)+'</small></div><button class="fish-small" data-fish-action="bait" data-bait="'+esc(b.id)+'" data-locked="'+locked+'" '+(locked||v.busy?'disabled':'')+'>'+(d.bait===b.id?'Đang dùng':d.level<b.unlock?'Cấp '+b.unlock:owned?'Trang bị':b.price+' xu')+'</button></div>';}).join('');
 const awards=d.achievements.map(a=>'<div class="fish-item"><div><b>'+esc(a.name)+'</b><small>'+Math.min(a.progress,a.target)+'/'+a.target+' · '+a.reward+' xu</small></div><button class="fish-small" data-fish-action="achievement" data-achievement="'+esc(a.id)+'" '+(!a.ready||v.busy?'disabled':'')+'>'+(a.claimed?'Đã nhận':'Nhận thưởng')+'</button></div>').join('');
 const fishRows=d.fish.map(f=>{const n=d.bag[f.id]||0,seen=d.collection[f.id]||0;return v.section==='bag'?(n?'<div class="fish-item"><span class="fish-emoji">'+f.emoji+'</span><div><b>'+esc(f.name)+'</b><small>'+n+' con · '+f.value+' xu/con</small></div><button class="fish-small" data-fish-action="sell" data-fish-id="'+esc(f.id)+'" data-quantity="'+Math.min(n,1000)+'" '+disabled+'>Bán '+Math.min(n,1000)+'</button></div>':''):'<div class="fish-item '+(seen?'':'fish-locked')+'"><span class="fish-emoji">'+(seen?f.emoji:'?')+'</span><div><b>'+esc(f.name)+'</b><small>'+esc(({common:'Thường',uncommon:'Ít gặp',rare:'Hiếm',epic:'Sử thi',legendary:'Huyền thoại'})[f.rarity])+' · Cần cấp '+f.unlock+(d.records[f.id]?' · Kỷ lục '+(d.records[f.id]/1000).toLocaleString('vi-VN')+' kg':'')+(f.chance?' · '+f.chance+'% tại hồ này':' · Không có ở hồ/cấp này')+'</small></div><span>'+seen+'</span></div>';}).join('');
 root.innerHTML='<div class="fish-top"><div><small>MTUNZ GAMING</small><h1>'+esc(lake.name)+'</h1><p>Chuỗi câu: '+d.streak+' · Kỷ lục: '+d.best_streak+' · Perfect: '+d.perfect_count+'</p><span class="fish-weather">'+esc(d.weather.name)+' · '+esc(d.weather.description)+'</span></div><div class="fish-wallet">🪙 '+Number(d.coins).toLocaleString('vi-VN')+' xu</div></div>'+err+
 '<div class="fish-lakes" aria-label="Chọn hồ câu">'+lakeRows+'</div><div class="fish-layout"><section><div class="fish-scene" data-lake="'+esc(d.lake)+'" data-weather="'+esc(d.weather.id)+'" data-phase=""><div class="fish-moon"></div><div class="fish-hills"></div><div class="fish-water"></div><div class="fish-atmosphere" aria-hidden="true"></div><div class="fish-dock"></div><div class="fish-line"></div><div class="fish-bobber"></div><div class="fish-scene-caption">'+esc(lake.name.toUpperCase())+' · CẤP '+d.level+'</div></div><div class="fish-play"><p class="fish-status"></p>'+fightMarkup+'<button class="fish-btn fish-main-btn" data-fish-play></button><p class="fish-result">'+esc(v.result||'Thả câu và khám phá bộ sưu tập theo nhịp riêng của bạn.')+'</p>'+catchCard+'<button class="fish-small fish-cancel" data-fish-action="cancel" hidden>Thu cần / nghỉ</button></div><div class="fish-panel"><b>Nhiệm vụ hôm nay</b><p>Câu '+Math.min(d.daily.caught,d.daily.target)+' / '+d.daily.target+' cá</p><progress value="'+Math.min(d.daily.caught,d.daily.target)+'" max="'+d.daily.target+'"></progress><button class="fish-small" data-fish-action="daily" '+(v.busy||d.daily.claimed||d.daily.caught<d.daily.target?'disabled':'')+'>'+(d.daily.claimed?'Đã nhận':'Nhận 100 xu')+'</button></div></section>'+
 '<section class="fish-panel"><small>CẦN CÂU · '+d.level+'/10</small><h2>'+esc(rod.name)+'</h2><p>'+d.caught+' cá đã câu · '+Object.keys(d.collection).length+'/'+d.fish.length+' loài</p><p>Khung kéo +'+rod.window_bonus_ms+' ms · Lực căng khi kéo sớm +'+rod.tension_penalty+'%</p>'+(next?'<button class="fish-btn" data-fish-action="upgrade" data-level="'+next.level+'" data-locked="'+(d.coins<next.price)+'" '+(v.busy||d.coins<next.price?'disabled':'')+'>Nâng cấp · '+next.price+' xu</button>':'<p>Đã đạt cấp tối đa!</p>')+
 '<div class="fish-tabs"><button data-fish-tab="bag" aria-pressed="'+(v.section==='bag')+'">Giỏ cá</button><button data-fish-tab="collection" aria-pressed="'+(v.section==='collection')+'">Bộ sưu tập</button><button data-fish-tab="shop" aria-pressed="'+(v.section==='shop')+'">Mồi câu</button><button data-fish-tab="awards" aria-pressed="'+(v.section==='awards')+'">Thành tựu</button><button data-fish-tab="rank" aria-pressed="'+(v.section==='rank')+'">Xếp hạng</button></div>'+
 (v.section==='bag'&&bagCount?'<div class="fish-sale"><span>'+bagCount+' cá · '+bagValue+' xu</span><button class="fish-small" data-fish-action="sell-all" '+disabled+'>Bán tất cả</button></div>':'')+
 (v.section==='shop'?'<p>Mua một lần, dùng không giới hạn.</p>'+shop:v.section==='awards'?'<p>Thành tựu không hết hạn.</p>'+awards:v.section==='rank'?(v.rank?.map(r=>'<div class="fish-item"><b>#'+r.rank+' '+esc(r.name)+'</b><span>'+r.caught+' cá · Cấp '+r.level+'</span></div>').join('')||'<p>Chưa có ngư thủ trong bảng.</p>')+'<button data-fish-action="ranking" class="fish-small" '+disabled+'>Làm mới</button>':fishRows||'<p>Giỏ đang trống. Thả câu để bắt đầu!</p>')+'</section></div>';
 if(scroll)scroll.scrollTop=top;
 paintFishingClock();
}
document.addEventListener('visibilitychange',()=>{if(document.hidden){clearInterval(fishingView.timer);fishingView.timer=null;}else if(fishingActive()){void fishingRequest('read');syncFishingTimer();}});
document.addEventListener('click',event=>{
 const root=fishingActive();if(!root)return;
 const b=event.target.closest('button');if(!b||!root.contains(b)||b.disabled)return;
 if(b.hasAttribute('data-fish-play')){
  const d=fishingView.data,phase=fishingPhase(d,fishingClock());
  if(phase==='idle')void fishingRequest('cast');else if(['bite','fight_wait','fight_pull'].includes(phase))void fishingRequest('reel',{token:d.cast.token});
 }else if(b.dataset.fishTab){fishingView.section=b.dataset.fishTab;renderFishing();if(b.dataset.fishTab==='rank')void fishingRequest('ranking');}
 else if(b.dataset.fishAction){const a=b.dataset.fishAction;if(a==='sell')void fishingRequest(a,{fish_id:b.dataset.fishId,quantity:Number(b.dataset.quantity)});else if(a==='upgrade')void fishingRequest(a,{level:Number(b.dataset.level)});else if(a==='lake')void fishingRequest(a,{lake:b.dataset.lake});else if(a==='bait')void fishingRequest(a,{bait:b.dataset.bait});else if(a==='achievement')void fishingRequest(a,{achievement:b.dataset.achievement});else if(['read','daily','ranking','sell-all','cancel'].includes(a))void fishingRequest(a);}
});
