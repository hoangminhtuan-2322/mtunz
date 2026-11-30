/* Fishing is mounted only when the member opens the game. Server owns rewards. */
const fishingView={owner:null,data:null,busy:false,error:'',result:'',rank:null,offset:0,timer:null,section:'bag',generation:0,active:false,lastCatch:null,paintKey:'',guide:false,sound:false,audio:null,lastPhase:'idle',refresh:0,frameAt:0,clockPaintAt:0,frameMeter:null,shopTab:'all',collectionFilter:'all',guideDismissed:false};
function fishingPage(){return memberHeader('mtunz Fishing','Một góc hồ bình yên · Xu ảo, không quy đổi tiền thật')+'<div class="main-body"><div id="fishing-root" class="fishing-root" aria-live="polite"></div></div>';}
function fishingActive(){return state.user&&!state.user.is_admin&&state.tab==='fishing'&&document.getElementById('fishing-root');}
function fishingTone(kind){
 if(!fishingView.sound||document.hidden)return;
 try{const audio=fishingView.audio;if(!audio||audio.state!=='running')return;
 const start=audio.currentTime,notes=kind==='catch'?[523,659,784]:kind==='bite'?[740]:[330];
 notes.forEach((hz,i)=>{const osc=audio.createOscillator(),gain=audio.createGain(),at=start+i*.09;osc.type='sine';osc.frequency.value=hz;gain.gain.setValueAtTime(0,at);gain.gain.linearRampToValueAtTime(.055,at+.012);gain.gain.exponentialRampToValueAtTime(.001,at+.13);osc.connect(gain);gain.connect(audio.destination);osc.start(at);osc.stop(at+.15);osc.onended=()=>{osc.disconnect();gain.disconnect();};});
 }catch{}
}
function fishingToggleSound(){
 const v=fishingView;
 if(v.sound){v.sound=false;try{void v.audio?.suspend().catch(()=>{});}catch{}}
 else{try{const Audio=window.AudioContext||window.webkitAudioContext;if(!Audio)return;v.audio=v.audio||new Audio();v.sound=true;void v.audio.resume().catch(()=>{v.sound=false;renderFishing();});}catch{v.sound=false;}}
 renderFishing();
}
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
 if(!root){stopFishingFrames();fishingView.active=false;fishingView.lastPhase='idle';if(fishingView.sound){fishingView.sound=false;try{void fishingView.audio?.suspend().catch(()=>{});}catch{}}return;}
 if(fishingView.owner!==state.user.id){stopFishingFrames();Object.assign(fishingView,{owner:state.user.id,data:null,busy:false,error:'',result:'',rank:null,timer:null,section:'bag',active:false,lastCatch:null,paintKey:'',guide:false,sound:false,lastPhase:'idle',shopTab:'all',collectionFilter:'all',guideDismissed:false,generation:fishingView.generation+1});}
 const entering=!fishingView.active;
 fishingView.active=true;
 if(!root.firstElementChild)renderFishing();
 if((entering||!fishingView.data)&&!fishingView.busy)void fishingRequest('read');
 syncFishingTimer();
}
function stopFishingFrames(){if(fishingView.timer!==null){cancelAnimationFrame(fishingView.timer);fishingView.timer=null;}fishingView.frameAt=0;fishingView.clockPaintAt=0;}
function syncFishingTimer(){
 const should=fishingActive()&&!document.hidden&&fishingPhase(fishingView.data,fishingClock())!=='idle';
 if(!should){stopFishingFrames();return;}
 if(fishingView.timer!==null)return;
 const frame=at=>{
  if(!fishingActive()||document.hidden||state.user.id!==fishingView.owner){stopFishingFrames();return;}
  const phase=fishingPhase(fishingView.data,fishingClock()),cast=fishingView.data?.cast;
  if(phase!==fishingView.lastPhase||at-fishingView.clockPaintAt>=50){paintFishingClock();fishingView.clockPaintAt=at;}
  const interval=fishingView.refresh===60?1000/60:1000/120;
  if(at-fishingView.frameAt>=interval-1){const meter=fishingView.frameMeter;if(meter&&cast&&phase.startsWith('fight_'))meter.style.transform='scaleX('+Math.max(0,Math.min(1,(cast.expires_at-fishingClock())/Math.max(1,cast.expires_at-cast.bite_at)))+')';fishingView.frameAt=at;}
  if(phase==='idle'){stopFishingFrames();return;}
  fishingView.timer=requestAnimationFrame(frame);
 };
 fishingView.timer=requestAnimationFrame(frame);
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
   if(action==='cast'||action==='boss'){fishingView.result='';fishingView.lastCatch=null;}
   if(action==='reel'&&data.cast?.stage==='fight')fishingView.result=body?.move==='slack'?'Đã nhả dây, giảm 35 điểm căng.':data.cast.tension>=60?'Dây quá căng! Chờ vùng xanh.':'Cá đã mắc câu · kéo đúng nhịp.';
   if(action==='expedition/claim')fishingView.result='Hoàn thành chuyến thám hiểm · +'+data.earned+' xu!';
   if(action==='research/release')fishingView.result='Đã thả cá và mở ghi chép về loài này.';
   if(action==='research/claim')fishingView.result='Đã nhận '+data.earned+' xu nghiên cứu.';
   if(data.result){if(data.result.caught&&fishingActive())fishingTone('catch');const fish=data.fish.find(f=>f.id===data.result.fish_id);fishingView.lastCatch=data.result.caught?{...data.result,fish}:null;fishingView.result=data.result.caught?'Đã câu được '+fish.name+'!':fishLoss(data.result.reason);}
   if(action==='sell')fishingView.result='Đã bán cá, xu đã vào ví.';
   if(action==='sell-all')fishingView.result='Đã bán toàn bộ cá · +'+data.earned+' xu!';
   if(action==='lake')fishingView.result='Đã chuyển hồ!';
   if(action==='upgrade')fishingView.result='Đã nâng cấp cần câu!';
   if(action==='daily')fishingView.result='Đã nhận 100 xu nhiệm vụ!';
   if(action==='bait')fishingView.result='Đã trang bị mồi câu!';
   if(action==='gear')fishingView.result='Đã trang bị phụ kiện!';
   if(action==='skin')fishingView.result='Đã trang bị mẫu phao!';
   if(action==='market')fishingView.result='Đã giao đơn hàng · +'+data.earned+' xu!';
   if(action==='mastery')fishingView.result='Hoàn thành bộ sưu tập vùng câu · +'+data.earned+' xu!';
   if(action==='aquarium/fish'||action==='aquarium/theme')fishingView.result='Đã cập nhật thủy cung!';
   if(action==='relaxed')fishingView.result=data.relaxed?'Đã bật chế độ thư giãn.':'Đã trở về chế độ thường.';
   if(action==='weekly')fishingView.result='Nhiệm vụ tuần hoàn thành · +'+data.earned+' xu!';
   if(action==='achievement')fishingView.result='Thành tựu hoàn thành · +'+data.earned+' xu!';
   if(action==='cancel'){fishingView.result='Đã thu cần. Bạn có thể nghỉ bất cứ lúc nào.';fishingView.lastCatch=null;}
  }
 }catch(e){if(current()){
  fishingView.error=e.message||'Không thể kết nối.';
  // Recover authoritative state after an uncertain mutation; never replay a purchase or pull.
  if(action!=='read'&&action!=='ranking'){try{const started=Date.now(),fresh=await api('/api/fishing');if(current()){fishingView.data=fresh;fishingView.offset=fresh.server_now-Date.now()+Math.min(300,Math.max(0,(Date.now()-started)/2));}}catch{}}
 }}
 finally{if(current()){fishingView.busy=false;renderFishing();syncFishingTimer();}}
}
function paintFishingClock(){
 const root=fishingActive();if(!root)return;
 const phase=fishingPhase(fishingView.data,fishingClock()),button=root.querySelector('[data-fish-play]'),scene=root.querySelector('.fish-scene'),status=root.querySelector('.fish-status');
 if(!button||!scene||!status)return;
 if(fishingView.lastPhase!==phase){if(phase==='bite'||phase==='fight_pull')fishingTone('bite');fishingView.lastPhase=phase;}
 if(scene.dataset.phase!==phase){scene.dataset.phase=phase;button.textContent=fishPhaseText[phase][0];status.textContent=fishPhaseText[phase][1];button.dataset.phase=phase;}
 button.disabled=fishingView.busy||phase==='wait';
 if(fishingView.busy){button.textContent='Đang xử lý…';}else if(button.textContent!==fishPhaseText[phase][0])button.textContent=fishPhaseText[phase][0];
 const fight=root.querySelector('.fish-fight'),meter=root.querySelector('.fish-timing-fill');
 if(fight)fight.hidden=!phase.startsWith('fight_');
 fishingView.frameMeter=meter;
 if(meter){meter.dataset.ready=String(phase==='fight_pull');if(!phase.startsWith('fight_'))meter.style.transform='scaleX(0)';}
 const key=phase+'|'+fishingView.busy;
 if(fishingView.paintKey!==key){fishingView.paintKey=key;
 const cast=fishingView.data?.cast;
 for(const move of root.querySelectorAll('[data-fish-move]')){
  const ready=move.dataset.fishMove==='slack'?phase.startsWith('fight_')&&cast?.can_slacken:phase==='fight_pull'&&cast?.can_power;
  move.disabled=fishingView.busy||!ready;
 }
 root.querySelectorAll('[data-fish-between-casts],[data-fish-action="lake"],[data-fish-action="upgrade"],[data-fish-action="bait"],[data-fish-action="gear"],[data-fish-action="relaxed"],[data-fish-action="boss"],[data-fish-action="skin"]').forEach(b=>{b.disabled=fishingView.busy||phase!=='idle'||b.dataset.locked==='true';});
 const cancel=root.querySelector('[data-fish-action="cancel"]');if(cancel){cancel.hidden=phase==='idle';cancel.disabled=fishingView.busy;}}

}
function fishingStyles(data){
 const styles=data.styles||[];
 if(!styles.length)return '';
 const selected=styles.find(style=>style.id===data.style);
 return '<div class="fish-panel fish-strategy"><b>Lối câu</b><div class="fish-guide">'+styles.map(style=>{
  const current=style.id===data.style,locked=data.level<style.unlock;
  return '<button class="fish-small" data-fish-action="style" data-style="'+esc(style.id)+'" data-fish-between-casts data-locked="'+(current||locked)+'" aria-pressed="'+current+'">'+esc(style.name)+(locked?' · Cấp '+style.unlock:'')+'</button>';
 }).join('')+'</div><p>'+esc(selected?.description||'')+'</p></div>';
}
function fishingWater(water){
 if(!water)return '';
 const current=water.current;
 const forecast=current?'<p class="fish-current"><b>'+esc(current.name)+'</b><span>Tiếp theo '+esc(current.next_name)+' lúc '+esc(new Date(current.ends_at).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',timeZone:'Asia/Ho_Chi_Minh'}))+'</span></p>':'';
 const spots=water.spots.map(spot=>{
  const selected=spot.id===water.spot;
  const pressure=current?'<small>Sức ghì '+spot.pressure+' · '+(spot.pressure?'Khung kéo hẹp hơn':'Nước lặng')+'</small>':'';
  return '<button class="fish-water-spot" data-fish-action="water" data-spot="'+esc(spot.id)+'" data-depth="'+esc(water.depth)+'" data-fish-between-casts data-locked="'+selected+'" aria-pressed="'+selected+'"><b>'+esc(spot.name)+'</b><span>'+esc(spot.cue)+'</span>'+pressure+'</button>';
 }).join('');
 const depths=water.depths.map(depth=>{
  const selected=depth.id===water.depth&&!!water.spot;
  return '<button class="fish-small" data-fish-action="water" data-spot="'+esc(water.spot)+'" data-depth="'+esc(depth.id)+'" data-fish-between-casts data-locked="'+(selected||!water.spot)+'" aria-pressed="'+selected+'">'+esc(depth.name)+'</button>';
 }).join('');
 const clue=water.spot?water.depths.find(depth=>depth.id===water.depth)?.cue:'Chọn một điểm để dùng dấu hiệu nơi đó và chọn độ sâu.';
 return '<section class="fish-panel fish-water-panel"><h3>Đọc mặt nước</h3>'+forecast+'<div class="fish-water-spots">'+spots+'</div><div class="fish-guide" aria-label="Độ sâu">'+depths+'</div><p>'+esc(clue||'')+'</p>'+
  (water.spot?'<button class="fish-small" data-fish-action="water" data-spot="" data-depth="surface" data-fish-between-casts>Câu tự do</button>':'')+'</section>';
}
function fishingExpeditions(data){
 const board=data.expedition;
 if(!board)return '<p>Chuyến thám hiểm chưa khả dụng.</p>';
 if(board.claimed)return '<p>Bạn đã nhận thưởng thám hiểm tuần này. Chuyến mới mở vào thứ Hai.</p>';
 const active=board.active;
 if(active){
  const place=data.lakes.find(lake=>lake.id===active.lake);
  const done=active.progress>=active.target;
  return '<div class="fish-expedition"><b>'+esc(active.name)+'</b><p>'+esc(place?.name||'')+' · '+active.reward+' xu</p><p>'+esc(active.description)+'</p><label>Tiến độ '+active.progress+'/'+active.target+'<progress value="'+active.progress+'" max="'+active.target+'"></progress></label><div class="fish-guide">'+
   (done?'<button class="fish-small" data-fish-action="expedition/claim" data-token="'+esc(active.token)+'">Nhận '+active.reward+' xu</button>':
    (active.lake===data.lake?'':'<button class="fish-small" data-fish-action="lake" data-lake="'+esc(active.lake)+'">Đến hồ nhiệm vụ</button>')+'<button class="fish-small" data-fish-action="expedition/abandon" data-fish-between-casts data-token="'+esc(active.token)+'">Bỏ chuyến và mất tiến độ</button>')+'</div></div>';
 }
 return '<p>Chọn một chuyến. Tiến độ được giữ sang tuần sau, mỗi tuần nhận thưởng một lần.</p>'+board.offers.map(offer=>{
  const place=data.lakes.find(lake=>lake.id===offer.lake);
  return '<div class="fish-expedition"><b>'+esc(offer.name)+'</b><p>'+esc(place?.name||'')+' · '+offer.target+' mục tiêu · '+offer.reward+' xu</p><p>'+esc(offer.description)+'</p><button class="fish-small" data-fish-action="expedition/start" data-fish-between-casts data-expedition="'+esc(offer.id)+'" data-lake="'+esc(offer.lake)+'" data-period="'+esc(board.period)+'">Nhận chuyến</button></div>';
 }).join('');
}
function fishingResearch(data){
 const research=data.research;
 if(!research)return '';
 const lakeName=id=>data.lakes.find(lake=>lake.id===id)?.name||id;
 const milestones=research.milestones.map(item=>'<div class="fish-item"><b>'+item.target+' loài · '+item.reward+' xu</b><button class="fish-small" data-fish-action="research/claim" data-target="'+item.target+'" '+(!item.ready||fishingView.busy?'disabled':'')+'>'+(item.claimed?'Đã nhận':'Nhận thưởng')+'</button></div>').join('');
 const entries=data.fish.filter(fish=>data.collection[fish.id]||research.notes[fish.id]).map(fish=>{
  const note=research.notes[fish.id],count=data.bag[fish.id]||0;
  const sites=note?.sites.map(site=>{
   const clues=[site.spots.join(', '),site.depths.join(', ')].filter(Boolean).join(' · ');
   return clues?'<small>'+esc(lakeName(site.lake))+' · '+esc(clues)+'</small>':'';
  }).join('')||'';
  return '<div class="fish-expedition"><b>'+fish.emoji+' '+esc(fish.name)+'</b>'+
   (note?'<p>'+esc(note.habitats.map(lakeName).join(' · '))+'</p>'+sites+(note.opening?'<small>Phản ứng mở đầu khi đọc nước: '+esc(note.opening)+'</small>':''):
    '<small>'+count+' con trong giỏ</small><button class="fish-small" data-fish-action="research/release" data-fish-id="'+esc(fish.id)+'" '+(!count||fishingView.busy?'disabled':'')+'>Thả 1 con</button>')+'</div>';
 }).join('');
 return '<h3>Sổ nghiên cứu · '+research.studied+'/'+research.total+' loài</h3><p>Thả một con từ giỏ để mở ghi chép. Loài đã sưu tầm vẫn được giữ trong bộ sưu tập.</p><progress aria-label="Tiến độ nghiên cứu" max="'+research.total+'" value="'+research.studied+'"></progress>'+milestones+(entries||'<p>Câu loài đầu tiên để bắt đầu nghiên cứu.</p>');
}
function renderFishing(){
 const root=fishingActive();if(!root)return;const v=fishingView,d=v.data;
 const scroll=root.closest('.main-body'),top=scroll?.scrollTop||0;v.paintKey='';
 const rarity={common:'Thường',uncommon:'Ít gặp',rare:'Hiếm',epic:'Sử thi',legendary:'Huyền thoại'};
 const err=v.error?'<div class="fish-alert" role="alert">'+esc(v.error)+'</div>':'';
 if(!d){root.innerHTML='<div class="fish-panel">'+err+'<p>Đang mở hồ câu cá…</p><button data-fish-action="read" class="fish-btn" '+(v.busy?'disabled':'')+'>Thử lại</button></div>';return;}
 const next=d.rods[d.level],rod=d.rods[d.level-1],disabled=v.busy?'disabled':'',lake=d.lakes.find(l=>l.id===d.lake),cast=d.cast;
 const expedition=d.expedition?.active;
 const expeditionHud=expedition?'<p class="fish-expedition-hud">'+esc(expedition.name)+' · '+expedition.progress+'/'+expedition.target+
  (expedition.progress>=expedition.target?' · Có thể nhận thưởng':expedition.lake===d.lake?'':' · '+esc(d.lakes.find(l=>l.id===expedition.lake)?.name||''))+'</p>':'';
 const lakeRows=d.lakes.map(l=>'<button class="fish-lake" data-fish-action="lake" data-lake="'+esc(l.id)+'" data-locked="'+(d.level<l.unlock||d.lake===l.id)+'" aria-pressed="'+(d.lake===l.id)+'"><b>'+esc(l.name)+'</b><small>'+ (d.level<l.unlock?'🔒 Cần cấp '+l.unlock:esc(l.description))+'</small></button>').join('');
 const bagCount=Object.values(d.bag).reduce((a,b)=>a+b,0),bagValue=d.fish.reduce((sum,f)=>sum+(d.bag[f.id]||0)*f.value,0);
 const behavior=cast?.behavior;
 const currentCue=cast?.current&&behavior?'<span class="fish-current-cue">'+esc(cast.current.name)+' · Sức ghì '+cast.current.pressure+' · Kéo thường '+(behavior.normal_relief?'giảm '+behavior.normal_relief+' điểm căng':'giữ nguyên độ căng')+'</span>':'';
 const behaviorCue=behavior?'<p class="fish-behavior" data-pattern="'+esc(behavior.id)+'"><b>'+esc(behavior.name)+'</b> '+esc(behavior.hint)+currentCue+'</p>':'';
 const powerCost=behavior?behavior.power_cost:35;
 const moveHint=powerCost===null?'Không thể kéo mạnh khi cá lao ngang.':'Kéo mạnh thêm '+powerCost+' điểm căng ở vùng xanh khi còn ít nhất 3 nhịp.';
 const moves=typeof cast?.can_power==='boolean'?'<div class="fish-guide fish-moves"><button class="fish-small" data-fish-move="power" disabled>Kéo mạnh · +2 nhịp</button><button class="fish-small" data-fish-move="slack" disabled>Nhả dây · −35 căng</button></div><small>'+moveHint+' Nhả dây một lần khi căng từ 35%.</small>':'';
 const fightMarkup='<div class="fish-fight" hidden>'+(cast?.boss?'<strong>⚔️ THỬ THÁCH BOSS</strong>':'')+behaviorCue+'<div class="fish-meters"><span>Tiến độ kéo '+(cast?.progress||0)+'/'+(cast?.target||3)+'</span><progress max="'+(cast?.target||3)+'" value="'+(cast?.progress||0)+'"></progress><span>Độ căng dây '+(cast?.tension||0)+'%</span><progress class="fish-tension" max="100" value="'+(cast?.tension||0)+'"></progress></div><div class="fish-timing" aria-hidden="true"><div class="fish-timing-fill"></div></div>'+moves+'<small>Kéo sớm tăng lực căng, 100% đứt dây.</small></div>';
 const caughtId=v.lastCatch?.fish.id;
 const releaseCatch=d.research&&d.bag[caughtId]&&!d.research.notes[caughtId]?'<button class="fish-small fish-release-catch" data-fish-action="research/release" data-fish-id="'+esc(caughtId)+'" '+disabled+'>Thả 1 con để nghiên cứu</button>':'';
 const catchCard=v.lastCatch?'<div class="fish-catch" data-rarity="'+esc(v.lastCatch.fish.rarity)+'"><span class="fish-catch-icon">'+v.lastCatch.fish.emoji+'</span><div><small>'+esc(rarity[v.lastCatch.fish.rarity])+'</small><b>'+esc(v.lastCatch.fish.name)+'</b><p>'+(v.lastCatch.grams/1000).toLocaleString('vi-VN')+' kg · '+v.lastCatch.fish.value+' xu</p><small>'+[v.lastCatch.first?'Loài mới':'',v.lastCatch.record?'Kỷ lục mới':'',v.lastCatch.perfect?'Perfect catch':'',v.lastCatch.boss?'Hạ boss · +'+v.lastCatch.bonus+' xu':''].filter(Boolean).join(' · ')+'</small>'+releaseCatch+'</div></div>':'';
 const shopMarkup=()=>{
 const shopCategories=[['all','Tất cả'],['rod','Cần câu'],['bait','Mồi'],['gear','Phụ kiện'],['skin','Mẫu phao'],['owned','Đã sở hữu'],['market','Thu mua'],['receipts','Giao dịch']];
 const shopCard=(item,kind,owned,equipped,locked,body,icon,stats)=>'<article class="fish-shop-card"><div class="fish-shop-head"><span class="fish-shop-icon">'+icon+'</span><div><b>'+esc(item.name)+'</b><small>'+ (equipped?'Đang dùng':owned?'Đã sở hữu':'Cấp '+item.unlock)+'</small></div></div><p>'+esc(item.description||'')+'</p><small>'+esc(stats||'')+'</small><button class="fish-small" data-fish-action="'+kind+'" '+body+' data-locked="'+locked+'" '+(locked||v.busy?'disabled':'')+'>'+(equipped?'Đang dùng':owned?(kind==='upgrade'?'Đã sở hữu':'Trang bị'):d.level<item.unlock?'Cấp '+item.unlock:kind==='upgrade'&&item.level!==d.level+1?'Nâng cấp tuần tự':d.coins<item.price?'Thiếu '+(item.price-d.coins)+' xu':'Mua · '+item.price+' xu')+'</button></article>';
 const cards=[];
 d.rods.forEach(r=>{const owned=r.level<=d.level;cards.push({kind:'rod',owned,html:shopCard({...r,unlock:r.level-1,description:'Cần câu cấp '+r.level},'upgrade',owned,r.level===d.level,owned||r.level!==d.level+1||d.coins<r.price,'data-level="'+r.level+'"','🎣','Khung kéo +'+r.window_bonus_ms+' ms · căng +'+r.tension_penalty+'%')});});
 d.baits.forEach(b=>{const owned=d.owned_baits.includes(b.id);cards.push({kind:'bait',owned,html:shopCard(b,'bait',owned,d.bait===b.id,d.level<b.unlock||(!owned&&d.coins<b.price)||d.bait===b.id,'data-bait="'+esc(b.id)+'"','🪱','Mua một lần · dùng lâu dài')});});
 d.gear_catalog.forEach(g=>{const owned=d.owned_gear.includes(g.id);cards.push({kind:'gear',owned,html:shopCard(g,'gear',owned,d.gear===g.id,d.level<g.unlock||(!owned&&d.coins<g.price)||d.gear===g.id,'data-gear="'+esc(g.id)+'"','🧰','+'+(g.window_ms||0)+' ms · giảm '+(g.tension_reduction||0)+' điểm căng')});});
 d.skins.forEach(skin=>{const owned=d.owned_skins.includes(skin.id);cards.push({kind:'skin',owned,html:shopCard(skin,'skin',owned,d.skin===skin.id,d.level<skin.unlock||(!owned&&d.coins<skin.price)||d.skin===skin.id,'data-skin="'+esc(skin.id)+'"','<span class="fish-skin-dot" style="background:'+esc(skin.color)+'"></span>','Chỉ trang trí, không đổi tỷ lệ cá')});});
 const orders=d.market.map(o=>{const fish=d.fish.find(f=>f.id===o.fish_id);return '<article class="fish-shop-card"><b>'+esc(o.name)+'</b><p>'+esc(fish?.name||o.fish_id)+' · '+Math.min(o.available,o.quantity)+'/'+o.quantity+' con</p><small>Bán thường '+((fish?.value||0)*o.quantity)+' xu · Đơn hàng '+o.reward+' xu</small><button class="fish-small" data-fish-action="market" data-order="'+esc(o.id)+'" '+(v.busy||!o.ready?'disabled':'')+'>'+(o.complete?'Đã giao':d.level<o.unlock?'Cấp '+o.unlock:'Giao cá · +'+o.reward+' xu')+'</button></article>';}).join('');
 const receipts=d.shop_receipts.map(r=>{const item=r.kind==='rod'?d.rods.find(x=>x.level===Number(r.item)):r.kind==='bait'?d.baits.find(x=>x.id===r.item):r.kind==='gear'?d.gear_catalog.find(x=>x.id===r.item):r.kind==='skin'?d.skins.find(x=>x.id===r.item):d.market.find(x=>x.id===r.item);return '<div class="fish-item"><div><b>'+esc(item?.name||r.item)+'</b><small>'+esc(new Date(r.at).toLocaleString('vi-VN'))+'</small></div><b>'+(r.amount>0?'−':'+')+Math.abs(r.amount)+' xu</b></div>';}).join('');
 return '<div class="fish-shop-summary"><b>🪙 '+Number(d.coins).toLocaleString('vi-VN')+' xu</b><small>Xu ảo · mua một lần, dùng lâu dài</small></div><div class="fish-shop-filters">'+shopCategories.map(([key,label])=>'<button class="fish-small" data-shop-tab="'+key+'" aria-pressed="'+(v.shopTab===key)+'">'+label+'</button>').join('')+'</div>'+(v.shopTab==='market'?'<p>Đơn hàng cố định, giao một lần. Cá được trừ khỏi giỏ khi giao.</p><div class="fish-shop-grid">'+orders+'</div>':v.shopTab==='receipts'?'<p>24 giao dịch cửa hàng gần nhất</p>'+(receipts||'<p>Chưa có giao dịch.</p>'):'<div class="fish-shop-grid">'+cards.filter(c=>v.shopTab==='all'||v.shopTab==='owned'&&c.owned||v.shopTab===c.kind).map(c=>c.html).join('')+'</div>');
 };
 const weekly=d.weekly.map(m=>'<div class="fish-item"><div><b>'+esc(m.name)+'</b><small>'+Math.min(m.progress,m.target)+'/'+m.target+' · '+m.reward+' xu</small><progress max="'+m.target+'" value="'+Math.min(m.progress,m.target)+'"></progress></div><button class="fish-small" data-fish-action="weekly" data-mission="'+esc(m.id)+'" data-period="'+esc(m.period)+'" '+(!m.ready||v.busy?'disabled':'')+'>'+(m.claimed?'Đã nhận':'Nhận thưởng')+'</button></div>').join('');
 const bossRows=d.bosses.map(b=>'<div class="fish-item"><div><b>'+esc(b.name)+'</b><small>Cấp '+b.unlock+' · '+b.species+' loài · thưởng '+b.reward+' xu</small></div><button class="fish-small" data-fish-action="boss" data-boss="'+esc(b.id)+'" data-locked="'+!b.ready+'" '+(v.busy||!b.ready?'disabled':'')+'>'+(b.complete?'Đã hạ':b.ready?'Thử thách':'Chưa mở')+'</button></div>').join('');
 const masteryRows=d.mastery.map(m=>'<div class="fish-item"><div><b>'+esc(m.name)+'</b><small>'+m.progress+'/'+m.target+' loài · '+m.reward+' xu</small><progress value="'+m.progress+'" max="'+m.target+'"></progress></div><button class="fish-small" data-fish-action="mastery" data-lake="'+esc(m.id)+'" '+(v.busy||!m.ready?'disabled':'')+'>'+(m.claimed?'Đã nhận':'Nhận thưởng')+'</button></div>').join('');
 const refreshControls='<div class="fish-guide">'+[[0,'Tự động'],[60,'60 Hz'],[120,'120 Hz']].map(([hz,label])=>'<button class="fish-small" data-fish-local="refresh" data-hz="'+hz+'" aria-pressed="'+(v.refresh===hz)+'">'+label+'</button>').join('')+'<small>Khung hình mục tiêu, phụ thuộc thiết bị và trình duyệt.</small></div>';
 const tank=d.aquarium;
 const tankMarkup=()=>{const colors={common:'#80b8cc',uncommon:'#80d6b0',rare:'#83b7ff',epic:'#c9a1ef',legendary:'#f7cf72'};
 const swimmers=tank.fish.map((id,i)=>{const fish=d.fish.find(f=>f.id===id);if(!fish)return '';return '<div class="tank-swimmer tank-swimmer-'+i+'" title="'+esc(fish.name)+'" style="--fish-color:'+colors[fish.rarity]+'"><svg viewBox="0 0 90 48" aria-hidden="true"><path fill="currentColor" d="M25 24L4 7 6 41Z"/><ellipse cx="52" cy="24" rx="30" ry="17" fill="currentColor"/><path d="M41 9L53 0 64 10M42 38L54 47 65 37" fill="currentColor" opacity=".75"/><path d="M51 17Q43 24 51 31" stroke="#153746" fill="none" opacity=".55"/><circle cx="70" cy="19" r="4" fill="#e9f6ef"/><circle cx="71" cy="19" r="2" fill="#193645"/></svg></div>';}).join('');
 const themes=tank.themes.map(t=>'<button class="fish-small" data-fish-action="aquarium/theme" data-theme="'+esc(t.id)+'" '+(v.busy||t.id===tank.theme||d.level<t.unlock?'disabled':'')+'>'+esc(t.name)+(d.level<t.unlock?' · Cấp '+t.unlock:t.id===tank.theme?' ✓':'')+'</button>').join('');
 const choices=d.fish.filter(f=>d.collection[f.id]).map(f=>{const added=tank.fish.includes(f.id);return '<div class="fish-item"><span class="fish-emoji">'+f.emoji+'</span><div><b>'+esc(f.name)+'</b><small>'+esc(rarity[f.rarity])+'</small></div><button class="fish-small" data-fish-action="aquarium/fish" data-fish-id="'+esc(f.id)+'" data-displayed="'+!added+'" '+(v.busy||(!added&&tank.fish.length>=tank.capacity)?'disabled':'')+'>'+(added?'Bỏ khỏi bể':'Trưng bày')+'</button></div>';}).join('');
 return '<h3>Thủy cung cá nhân · '+tank.fish.length+'/'+tank.capacity+'</h3><div class="fish-tank" data-theme="'+esc(tank.theme)+'" aria-label="Thủy cung cá nhân"><div class="tank-light"></div><div class="tank-plants"></div><div class="tank-floor"></div>'+swimmers+(tank.fish.length?'':'<span class="tank-empty">Chọn cá đã khám phá để trưng bày</span>')+'</div><p>Trưng bày không tiêu hao cá, không cần cho ăn và không mất tiến trình khi nghỉ.</p><div class="fish-tank-themes">'+themes+'</div>'+ (choices||'<p>Hãy câu được loài đầu tiên.</p>');};
 const journal=d.journal.map(j=>{const fish=d.fish.find(f=>f.id===j.fish_id),place=d.lakes.find(l=>l.id===j.lake);return fish?'<div class="fish-item"><span class="fish-emoji">'+fish.emoji+'</span><div><b>'+esc(fish.name)+'</b><small>'+esc([place?.name,j.water_label].filter(Boolean).join(' · '))+' · '+(j.grams/1000).toFixed(2)+' kg'+(j.perfect?' · Perfect':'')+'</small><small>'+esc(new Date(j.at).toLocaleString('vi-VN'))+'</small></div></div>':'';}).join('');
 const guide='<div class="fish-guide"><button class="fish-small" data-fish-local="guide" aria-expanded="'+v.guide+'">'+((v.guide||d.caught===0&&!v.guideDismissed)?'Ẩn hướng dẫn':'Cách chơi')+'</button><button class="fish-small" data-fish-action="read" '+(v.busy?'disabled':'')+'>Đồng bộ lại</button><button class="fish-small" data-fish-local="sound" aria-pressed="'+v.sound+'">'+(v.sound?'🔊 Âm thanh bật':'🔇 Âm thanh tắt')+'</button><button class="fish-small" data-fish-action="relaxed" aria-pressed="'+d.relaxed+'" data-enabled="'+!d.relaxed+'" data-locked="false">'+(d.relaxed?'Thư giãn: bật':'Thư giãn: tắt')+'</button></div>'+((v.guide||d.caught===0&&!v.guideDismissed)?'<div class="fish-guide-text"><b>Hướng dẫn</b><p>1. Thả câu và chờ phao báo cá cắn. 2. Giật cần, rồi kéo khi vùng xanh xuất hiện. 3. Bán cá để mua cần, mồi và phụ kiện. Chế độ thư giãn thêm 900 ms mỗi nhịp, không trừ thưởng.</p><p>Phím tắt: Space để thả hoặc kéo, K để kéo mạnh, N để nhả dây.</p></div>':'');
 const awards=d.achievements.map(a=>'<div class="fish-item"><div><b>'+esc(a.name)+'</b><small>'+Math.min(a.progress,a.target)+'/'+a.target+' · '+a.reward+' xu</small></div><button class="fish-small" data-fish-action="achievement" data-achievement="'+esc(a.id)+'" '+(!a.ready||v.busy?'disabled':'')+'>'+(a.claimed?'Đã nhận':'Nhận thưởng')+'</button></div>').join('');
 const collectionFilters=[['all','Tất cả'],['seen','Đã bắt'],['missing','Chưa bắt'],['local','Hồ hiện tại'],['legendary','Huyền thoại']];
 const filterMarkup='<div class="fish-shop-filters">'+collectionFilters.map(([key,label])=>'<button class="fish-small" data-collection-filter="'+key+'" aria-pressed="'+(v.collectionFilter===key)+'">'+label+'</button>').join('')+'</div>';
 const fishRows=(v.section==='collection'||v.section==='bag'?d.fish:[]).filter(f=>v.section!=='collection'||v.collectionFilter==='all'||v.collectionFilter==='seen'&&d.collection[f.id]||v.collectionFilter==='missing'&&!d.collection[f.id]||v.collectionFilter==='local'&&f.chance>0||v.collectionFilter==='legendary'&&f.rarity==='legendary').map(f=>{const n=d.bag[f.id]||0,seen=d.collection[f.id]||0;return v.section==='bag'?(n?'<div class="fish-item"><span class="fish-emoji">'+f.emoji+'</span><div><b>'+esc(f.name)+'</b><small>'+n+' con · '+f.value+' xu/con</small></div><button class="fish-small" data-fish-action="sell" data-fish-id="'+esc(f.id)+'" data-quantity="'+Math.min(n,1000)+'" '+disabled+'>Bán '+Math.min(n,1000)+'</button></div>':''):'<div class="fish-item '+(seen?'':'fish-locked')+'"><span class="fish-emoji">'+(seen?f.emoji:'?')+'</span><div><b>'+esc(f.name)+'</b><small>'+esc(({common:'Thường',uncommon:'Ít gặp',rare:'Hiếm',epic:'Sử thi',legendary:'Huyền thoại'})[f.rarity])+' · Cần cấp '+f.unlock+(d.records[f.id]?' · Kỷ lục '+(d.records[f.id]/1000).toLocaleString('vi-VN')+' kg':'')+(f.chance?' · '+f.chance+'% tại hồ này':' · Không có ở hồ/cấp này')+'</small></div><span>'+seen+'</span></div>';}).join('');
 const waterMarkers=d.water?.spots.map(spot=>'<span class="fish-water-marker" aria-hidden="true" data-spot="'+esc(spot.id)+'" data-selected="'+(spot.id===d.water.spot)+'"></span>').join('')||'';
 root.innerHTML='<div class="fish-top"><div><small>MTUNZ GAMING</small><h1>'+esc(lake.name)+'</h1><p>Chuỗi câu: '+d.streak+' · Kỷ lục: '+d.best_streak+' · Perfect: '+d.perfect_count+'</p><span class="fish-weather">'+esc(d.weather.name)+' · '+esc(d.weather.description)+'</span></div><div class="fish-wallet">🪙 '+Number(d.coins).toLocaleString('vi-VN')+' xu</div></div>'+err+
 guide+refreshControls+'<div class="fish-lakes" aria-label="Chọn hồ câu">'+lakeRows+'</div><div class="fish-layout"><section><div class="fish-scene" data-lake="'+esc(d.lake)+'" data-weather="'+esc(d.weather.id)+'" data-water-spot="'+esc(d.water?.spot||'')+'" data-phase=""><div class="fish-moon"></div><div class="fish-hills"></div><div class="fish-water"></div><div class="fish-ripples" aria-hidden="true"></div>'+waterMarkers+'<div class="fish-atmosphere" aria-hidden="true"></div><div class="fish-dock"></div><div class="fish-line"></div><div class="fish-bobber" style="--bobber-skin:'+esc(d.skin_color)+'"></div><div class="fish-scene-caption">'+esc(lake.name.toUpperCase())+' · CẤP '+d.level+'</div></div><div class="fish-play"><p class="fish-status"></p><button class="fish-btn fish-main-btn" data-fish-play></button>'+fightMarkup+'<p class="fish-result">'+esc(v.result||'Thả câu và khám phá bộ sưu tập theo nhịp riêng của bạn.')+'</p>'+catchCard+'<button class="fish-small fish-cancel" data-fish-action="cancel" hidden>Thu cần / nghỉ</button></div>'+expeditionHud+fishingWater(d.water)+fishingStyles(d)+'<div class="fish-panel"><b>Nhiệm vụ hôm nay</b><p>Câu '+Math.min(d.daily.caught,d.daily.target)+' / '+d.daily.target+' cá</p><progress value="'+Math.min(d.daily.caught,d.daily.target)+'" max="'+d.daily.target+'"></progress><button class="fish-small" data-fish-action="daily" '+(v.busy||d.daily.claimed||d.daily.caught<d.daily.target?'disabled':'')+'>'+(d.daily.claimed?'Đã nhận':'Nhận 100 xu')+'</button></div></section>'+
 '<section class="fish-panel"><small>CẦN CÂU · '+d.level+'/10</small><h2>'+esc(rod.name)+'</h2><p>'+d.caught+' cá đã câu · '+Object.keys(d.collection).length+'/'+d.fish.length+' loài</p><p>Khung kéo +'+rod.window_bonus_ms+' ms · Lực căng khi kéo sớm +'+rod.tension_penalty+'%</p>'+(next?'<button class="fish-btn" data-fish-action="upgrade" data-level="'+next.level+'" data-locked="'+(d.coins<next.price)+'" '+(v.busy||d.coins<next.price?'disabled':'')+'>Nâng cấp · '+next.price+' xu</button>':'<p>Đã đạt cấp tối đa!</p>')+
 '<div class="fish-tabs"><button data-fish-tab="bag" aria-pressed="'+(v.section==='bag')+'">Giỏ cá</button><button data-fish-tab="collection" aria-pressed="'+(v.section==='collection')+'">Bộ sưu tập</button><button data-fish-tab="aquarium" aria-pressed="'+(v.section==='aquarium')+'">Thủy cung</button><button data-fish-tab="boss" aria-pressed="'+(v.section==='boss')+'">Thử thách</button><button data-fish-tab="expedition" aria-pressed="'+(v.section==='expedition')+'">Thám hiểm</button><button data-fish-tab="shop" aria-pressed="'+(v.section==='shop')+'">Cửa hàng</button>'+(d.research?'<button data-fish-tab="research" aria-pressed="'+(v.section==='research')+'">Nghiên cứu</button>':'')+'<button data-fish-tab="journal" aria-pressed="'+(v.section==='journal')+'">Nhật ký</button><button data-fish-tab="awards" aria-pressed="'+(v.section==='awards')+'">Thành tựu</button><button data-fish-tab="rank" aria-pressed="'+(v.section==='rank')+'">Xếp hạng</button></div>'+
 (v.section==='bag'&&bagCount?'<div class="fish-sale"><span>'+bagCount+' cá · '+bagValue+' xu</span><button class="fish-small" data-fish-action="sell-all" '+disabled+'>Bán tất cả</button></div>':'')+
 (v.section==='collection'?filterMarkup:'')+(v.section==='boss'?'<h3>Cá boss · chinh phục một lần</h3>'+bossRows+'<h3>Khám phá từng vùng</h3>'+masteryRows:v.section==='aquarium'?tankMarkup():v.section==='expedition'?fishingExpeditions(d):v.section==='research'?fishingResearch(d):v.section==='shop'?shopMarkup():v.section==='journal'?'<p>16 lượt câu thành công gần nhất.</p>'+(journal||'<p>Chưa có cá.</p>'):v.section==='awards'?'<h3>Nhiệm vụ tuần (tùy chọn)</h3><p>Không ảnh hưởng tiến trình nếu bỏ qua.</p>'+weekly+'<h3>Thành tựu không hết hạn</h3>'+awards:v.section==='rank'?(v.rank?.map(r=>'<div class="fish-item"><b>#'+r.rank+' '+esc(r.name)+'</b><span>'+r.caught+' cá · Cấp '+r.level+'</span></div>').join('')||'<p>Chưa có ngư thủ trong bảng.</p>')+'<button data-fish-action="ranking" class="fish-small" '+disabled+'>Làm mới</button>':fishRows||(v.section==='collection'?'<p>Không có loài phù hợp bộ lọc.</p>':'<p>Giỏ đang trống. Thả câu để bắt đầu!</p>'))+'</section></div>';
 if(scroll)scroll.scrollTop=top;
 paintFishingClock();
}
document.addEventListener('visibilitychange',()=>{if(document.hidden){stopFishingFrames();try{void fishingView.audio?.suspend().catch(()=>{});}catch{}}else if(fishingActive()){if(fishingView.sound){try{void fishingView.audio?.resume().catch(()=>{});}catch{}}fishingView.lastPhase=fishingPhase(fishingView.data,fishingClock());void fishingRequest('read');syncFishingTimer();}});
document.addEventListener('keydown',event=>{
 const root=fishingActive(),target=event.target;
 if(!root||event.repeat||event.defaultPrevented||event.ctrlKey||event.altKey||event.metaKey||
    (target!==document.body&&!root.contains(target))||
    target?.closest?.('input, textarea, select, [contenteditable], [role="dialog"]')||
    document.querySelector('#modal-root .modal-backdrop'))return;
 if(event.code==='Space'&&target?.closest?.('button, a'))return;
 const selector={Space:'[data-fish-play]',KeyK:'[data-fish-move="power"]',KeyN:'[data-fish-move="slack"]'}[event.code];
 const button=selector&&root.querySelector(selector);
 if(button&&!button.disabled){
  event.preventDefault();
  button.click();
 }
});
document.addEventListener('click',event=>{
 const root=fishingActive();if(!root)return;
 const b=event.target.closest('button');if(!b||!root.contains(b)||b.disabled)return;
 if(b.dataset.collectionFilter){fishingView.collectionFilter=b.dataset.collectionFilter;renderFishing();return;}
 if(b.dataset.shopTab){fishingView.shopTab=b.dataset.shopTab;renderFishing();return;}
 if(b.dataset.fishLocal==='refresh'){const hz=Number(b.dataset.hz);if([0,60,120].includes(hz)){fishingView.refresh=hz;renderFishing();syncFishingTimer();}return;}
 if(b.dataset.fishLocal==='guide'){const shown=fishingView.guide||fishingView.data?.caught===0&&!fishingView.guideDismissed;fishingView.guide=!shown;fishingView.guideDismissed=true;renderFishing();return;}
 if(b.dataset.fishLocal==='sound'){fishingToggleSound();return;}
 if(b.dataset.fishMove){
  const cast=fishingView.data?.cast,phase=fishingPhase(fishingView.data,fishingClock());
  if(cast?.stage==='fight'&&phase.startsWith('fight_')&&(b.dataset.fishMove==='slack'?cast.can_slacken:phase==='fight_pull'&&cast.can_power)){
   void fishingRequest('reel',{token:cast.token,move:b.dataset.fishMove});
  }
 }else if(b.hasAttribute('data-fish-play')){
  const d=fishingView.data,phase=fishingPhase(d,fishingClock());
  if(phase==='idle')void fishingRequest('cast');else if(['bite','fight_wait','fight_pull'].includes(phase))void fishingRequest('reel',{token:d.cast.token});
 }else if(b.dataset.fishTab){fishingView.section=b.dataset.fishTab;renderFishing();if(b.dataset.fishTab==='rank')void fishingRequest('ranking');}
 else if(b.dataset.fishAction){const a=b.dataset.fishAction;if(a==='research/release')void fishingRequest(a,{fish_id:b.dataset.fishId});else if(a==='research/claim')void fishingRequest(a,{target:Number(b.dataset.target)});else if(a==='water')void fishingRequest(a,{spot:b.dataset.spot,depth:b.dataset.depth});else if(a==='style')void fishingRequest(a,{style:b.dataset.style});else if(a==='expedition/start')void fishingRequest(a,{expedition:b.dataset.expedition,lake:b.dataset.lake,period:b.dataset.period});else if(a==='expedition/claim'||a==='expedition/abandon')void fishingRequest(a,{token:b.dataset.token});else if(a==='sell')void fishingRequest(a,{fish_id:b.dataset.fishId,quantity:Number(b.dataset.quantity)});else if(a==='upgrade')void fishingRequest(a,{level:Number(b.dataset.level)});else if(a==='lake')void fishingRequest(a,{lake:b.dataset.lake});else if(a==='bait')void fishingRequest(a,{bait:b.dataset.bait});else if(a==='achievement')void fishingRequest(a,{achievement:b.dataset.achievement});else if(a==='gear')void fishingRequest(a,{gear:b.dataset.gear});else if(a==='skin')void fishingRequest(a,{skin:b.dataset.skin});else if(a==='market')void fishingRequest(a,{order:b.dataset.order});else if(a==='boss'){fishingView.section='bag';void fishingRequest(a,{boss:b.dataset.boss});}else if(a==='mastery')void fishingRequest(a,{lake:b.dataset.lake});else if(a==='aquarium/fish')void fishingRequest(a,{fish_id:b.dataset.fishId,displayed:b.dataset.displayed==='true'});else if(a==='aquarium/theme')void fishingRequest(a,{theme:b.dataset.theme});else if(a==='relaxed')void fishingRequest(a,{enabled:b.dataset.enabled==='true'});else if(a==='weekly')void fishingRequest(a,{mission:b.dataset.mission,period:b.dataset.period});else if(['read','daily','ranking','sell-all','cancel'].includes(a))void fishingRequest(a);}
});
