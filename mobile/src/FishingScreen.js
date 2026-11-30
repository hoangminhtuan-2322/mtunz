import React,{useEffect,useRef,useState} from 'react';
import {View,Text,Pressable,ScrollView,StyleSheet,AppState,useWindowDimensions,Vibration,Animated,AccessibilityInfo,NativeModules} from 'react-native';
const rarity={common:'Thường',uncommon:'Ít gặp',rare:'Hiếm',epic:'Sử thi',legendary:'Huyền thoại'};
import {fishingMoveAllowed,fishingPhase} from './fishingRules';
function Button({title,onPress,disabled=false,small=false,warm=false}){return <Pressable accessibilityRole="button" accessibilityState={{disabled}} disabled={disabled} onPress={onPress} style={[s.button,small&&s.small,warm&&s.warm,disabled&&s.disabled]}><Text style={s.buttonText}>{title}</Text></Pressable>;}
const tankColors={river:['#2b7380','#173e4c'],coral:['#597cbb','#244e77'],sunset:['#c18a79','#815368'],stellar:['#555f99','#25264f']};
const fishColors={common:'#80b8cc',uncommon:'#80d6b0',rare:'#83b7ff',epic:'#c9a1ef',legendary:'#f7cf72'};
const TankFish=React.memo(function TankFish({fish,index,travel,running}){
 const x=useRef(new Animated.Value(index%2?1:0)).current;
 useEffect(()=>{if(!running)return;const loop=Animated.loop(Animated.sequence([Animated.timing(x,{toValue:1,duration:4300+index*540,useNativeDriver:true,isInteraction:false}),Animated.timing(x,{toValue:0,duration:4300+index*540,useNativeDriver:true,isInteraction:false})]));loop.start();return()=>loop.stop();},[running,x,index]);
 const color=fishColors[fish.rarity]||fishColors.common;
 return <Animated.View accessibilityLabel={fish.name} style={[s.tankSwimmer,{top:12+(index%6)*29,transform:[{translateX:x.interpolate({inputRange:[0,1],outputRange:[0,travel]})}]}]}><View style={[s.tankTail,{borderRightColor:color}]}/><View style={[s.tankBody,{backgroundColor:color}]}><View style={s.tankEye}/></View></Animated.View>;
});
function Aquarium({data,busy,request}){
 const [width,setWidth]=useState(240),[active,setActive]=useState(AppState.currentState==='active'),[reduce,setReduce]=useState(true);
 useEffect(()=>{let live=true;AccessibilityInfo.isReduceMotionEnabled().then(v=>{if(live)setReduce(v);}).catch(()=>{});const a=AccessibilityInfo.addEventListener('reduceMotionChanged',setReduce);const b=AppState.addEventListener('change',v=>setActive(v==='active'));return()=>{live=false;a.remove();b.remove();};},[]);
 const tank=data.aquarium,colors=tankColors[tank.theme]||tankColors.river;
 return <><Text style={s.heading}>Thủy cung cá nhân · {tank.fish.length}/{tank.capacity}</Text><View style={[s.tank,{backgroundColor:colors[0]}]} onLayout={e=>setWidth(e.nativeEvent.layout.width)}><View style={[s.tankFloor,{backgroundColor:colors[1]}]}/>{[0,1,2].map(i=><View key={i} style={[s.tankPlant,{left:12+i*14,bottom:15,height:38+i*12,transform:[{rotate:(i*16-16)+'deg'}]}]}/>)}{tank.fish.map((id,index)=>{const fish=data.fish.find(f=>f.id===id);return fish?<TankFish key={id} fish={fish} index={index} travel={Math.max(0,width-85)} running={active&&!reduce}/>:null;})}{!tank.fish.length&&<Text style={s.tankEmpty}>Chọn cá đã khám phá để trưng bày.</Text>}</View><Text style={s.muted}>Trưng bày không tiêu hao cá, không cần cho ăn.</Text><View style={s.tabs}>{tank.themes.map(t=><Button key={t.id} small title={t.name+(data.level<t.unlock?' · Cấp '+t.unlock:t.id===tank.theme?' ✓':'')} disabled={busy||data.level<t.unlock||t.id===tank.theme} onPress={()=>request('aquarium/theme',{theme:t.id})}/>)}</View>{data.fish.filter(f=>data.collection[f.id]).map(f=>{const added=tank.fish.includes(f.id);return <View style={s.item} key={f.id}><Text style={s.emoji}>{f.emoji}</Text><View style={{flex:1}}><Text style={s.label}>{f.name}</Text><Text style={s.muted}>{rarity[f.rarity]}</Text></View><Button small title={added?'Bỏ khỏi bể':'Trưng bày'} disabled={busy||(!added&&tank.fish.length>=tank.capacity)} onPress={()=>request('aquarium/fish',{fish_id:f.id,displayed:!added})}/></View>;})}</>;
}
function Shop({data,busy,phase,request}){
 const [tab,setTab]=useState('all');
 const categories=[['all','Tất cả'],['rod','Cần câu'],['bait','Mồi'],['gear','Phụ kiện'],['skin','Mẫu phao'],['owned','Đã sở hữu'],['market','Thu mua'],['receipts','Giao dịch']];
 const blocked=busy||phase!=='idle';
 const cards=[
 ...data.rods.map(r=>({kind:'rod',id:String(r.level),name:r.name,price:r.price,unlock:r.level-1,owned:r.level<=data.level,equipped:r.level===data.level,locked:r.level!==data.level+1,icon:'🎣',detail:'Khung kéo +'+r.window_bonus_ms+' ms · căng +'+r.tension_penalty+'%',act:()=>request('upgrade',{level:r.level})})),
 ...data.baits.map(b=>({...b,kind:'bait',owned:data.owned_baits.includes(b.id),equipped:data.bait===b.id,icon:'🪱',detail:b.description,act:()=>request('bait',{bait:b.id})})),
 ...data.gear_catalog.map(g=>({...g,kind:'gear',owned:data.owned_gear.includes(g.id),equipped:data.gear===g.id,icon:'🧰',detail:'+'+g.window_ms+' ms · giảm '+g.tension_reduction+' điểm căng',act:()=>request('gear',{gear:g.id})})),
 ...data.skins.map(skin=>({...skin,kind:'skin',owned:data.owned_skins.includes(skin.id),equipped:data.skin===skin.id,detail:'Chỉ trang trí · '+skin.description,act:()=>request('skin',{skin:skin.id})})),
 ];
 return <><View style={s.shopWallet}><Text style={s.wallet}>🪙 {data.coins} xu</Text><Text style={s.muted}>Mua một lần, dùng lâu dài</Text></View><View style={s.tabs}>{categories.map(([key,label])=><Pressable key={key} accessibilityRole="tab" accessibilityState={{selected:tab===key}} style={[s.tab,tab===key&&s.active]} onPress={()=>setTab(key)}><Text style={s.tabText}>{label}</Text></Pressable>)}</View>
 {tab==='market'?<><Text style={s.muted}>Đơn hàng cố định, giao một lần. Cá được trừ khỏi giỏ.</Text>{data.market.map(o=>{const fish=data.fish.find(f=>f.id===o.fish_id);return <View key={o.id} style={s.shopCard}><Text style={s.label}>{o.name}</Text><Text style={s.muted}>{fish?.name} · {Math.min(o.available,o.quantity)}/{o.quantity} con</Text><Text style={s.muted}>Bán thường {(fish?.value||0)*o.quantity} xu · Đơn hàng {o.reward} xu</Text><Button small title={o.complete?'Đã giao':data.level<o.unlock?'Cấp '+o.unlock:'Giao cá · +'+o.reward+' xu'} disabled={busy||!o.ready} onPress={()=>request('market',{order:o.id})}/></View>;})}</>:tab==='receipts'?<><Text style={s.muted}>24 giao dịch cửa hàng gần nhất</Text>{data.shop_receipts.map((r,i)=>{const item=r.kind==='rod'?data.rods.find(x=>x.level===Number(r.item)):r.kind==='bait'?data.baits.find(x=>x.id===r.item):r.kind==='gear'?data.gear_catalog.find(x=>x.id===r.item):r.kind==='skin'?data.skins.find(x=>x.id===r.item):data.market.find(x=>x.id===r.item);return <View key={i+':'+r.at} style={s.item}><View style={{flex:1}}><Text style={s.label}>{item?.name||r.item}</Text><Text style={s.muted}>{new Date(r.at).toLocaleString('vi-VN')}</Text></View><Text style={s.label}>{r.amount>0?'−':'+'}{Math.abs(r.amount)} xu</Text></View>;})}{!data.shop_receipts.length&&<Text style={s.muted}>Chưa có giao dịch.</Text>}</>:<View style={s.shopGrid}>{cards.filter(c=>tab==='all'||tab==='owned'&&c.owned||tab===c.kind).map(c=>{const locked=c.equipped||c.locked||data.level<c.unlock||(!c.owned&&data.coins<c.price);const label=c.equipped?'Đang dùng':c.owned?(c.kind==='rod'?'Đã sở hữu':'Trang bị'):data.level<c.unlock?'Cấp '+c.unlock:c.locked?'Nâng cấp tuần tự':data.coins<c.price?'Thiếu '+(c.price-data.coins)+' xu':'Mua · '+c.price+' xu';return <View key={c.kind+':'+c.id} style={s.shopCard}><View style={s.top}>{c.color?<View style={[s.skinDot,{backgroundColor:c.color}]}/>:<Text style={s.emoji}>{c.icon}</Text>}<View style={{flex:1}}><Text style={s.label}>{c.name}</Text><Text style={s.muted}>{c.equipped?'Đang dùng':c.owned?'Đã sở hữu':'Cấp '+c.unlock}</Text></View></View><Text style={s.muted}>{c.detail}</Text><Button small title={label} disabled={blocked||locked} onPress={c.act}/></View>;})}</View>}
 </>;
}
function useGameRefresh(hz){
 useEffect(()=>{
  const module=NativeModules.FishingRefresh;if(!module?.setTarget)return;
  const apply=state=>module.setTarget(state==='active'?hz:0);
  apply(AppState.currentState);
  const sub=AppState.addEventListener('change',apply);
  return()=>{sub.remove();module.setTarget(0);};
 },[hz]);
}
const WaterMotion=React.memo(function WaterMotion({running}){
 const wave=useRef(new Animated.Value(0)).current;
 useEffect(()=>{if(!running){wave.setValue(0);return;}const loop=Animated.loop(Animated.sequence([Animated.timing(wave,{toValue:1,duration:1800,useNativeDriver:true,isInteraction:false}),Animated.timing(wave,{toValue:0,duration:1800,useNativeDriver:true,isInteraction:false})]));loop.start();return()=>loop.stop();},[running,wave]);
 return <Animated.View pointerEvents="none" style={[s.wave,{opacity:wave.interpolate({inputRange:[0,1],outputRange:[.18,.55]}),transform:[{translateX:wave.interpolate({inputRange:[0,1],outputRange:[-12,12]})}]}]}/>;
});
function FishingStyles({data,disabled,request}){
 const styles=data.styles||[];
 if(!styles.length)return null;
 return <View style={s.panel}>
  <Text style={s.heading}>Lối câu</Text>
  <View style={s.tabs}>{styles.map(style=>{
   const selected=style.id===data.style,locked=data.level<style.unlock,unavailable=disabled||selected||locked;
   return <Pressable key={style.id} accessibilityRole="button" accessibilityState={{selected,disabled:unavailable}}
    disabled={unavailable} style={[s.tab,selected&&s.active,locked&&s.disabled]} onPress={()=>request('style',{style:style.id})}>
    <Text style={s.tabText}>{style.name}{locked?' · Cấp '+style.unlock:''}</Text>
   </Pressable>;
  })}</View>
  <Text style={s.muted}>{styles.find(style=>style.id===data.style)?.description}</Text>
 </View>;
}
function FishingWater({water,disabled,request}){
 if(!water)return null;
 const choose=(spot,depth)=>request('water',{spot,depth});
 const current=water.current;
 return <View style={s.panel}>
  <Text style={s.heading}>Đọc mặt nước</Text>
  {current&&<View>
   <Text style={s.label}>{current.name}</Text>
   <Text style={s.muted}>Tiếp theo {current.next_name} lúc {new Date(current.ends_at).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',timeZone:'Asia/Ho_Chi_Minh'})}</Text>
  </View>}
  <View style={s.tabs}>{water.spots.map(spot=>{
   const selected=spot.id===water.spot;
   return <Pressable key={spot.id} accessibilityRole="button" accessibilityState={{selected,disabled:disabled||selected}}
    disabled={disabled||selected} onPress={()=>choose(spot.id,water.depth)} style={[waterStyle.spot,selected&&waterStyle.selected]}>
    <Text style={s.label}>{spot.name}</Text>
    <Text style={s.muted}>{spot.cue}</Text>
    {current&&<Text style={s.muted}>Sức ghì {spot.pressure} · {spot.pressure?'Khung kéo hẹp hơn':'Nước lặng'}</Text>}
   </Pressable>;
  })}</View>
  <View style={s.tabs}>{water.depths.map(depth=>{
   const selected=!!water.spot&&depth.id===water.depth;
   const unavailable=disabled||!water.spot||selected;
   return <Pressable key={depth.id} accessibilityRole="button" accessibilityState={{selected,disabled:unavailable}}
    disabled={unavailable} onPress={()=>choose(water.spot,depth.id)} style={[s.tab,selected&&s.active,!water.spot&&s.disabled,waterStyle.depth]}>
    <Text style={s.tabText}>{depth.name}</Text>
   </Pressable>;
  })}</View>
  <Text style={s.muted}>{water.spot?water.depths.find(depth=>depth.id===water.depth)?.cue:'Chọn một điểm để dùng dấu hiệu nơi đó và chọn độ sâu.'}</Text>
  {!!water.spot&&<Button small title="Câu tự do" disabled={disabled} onPress={()=>choose('','surface')}/>}
 </View>;
}
const waterStyle=StyleSheet.create({
 spot:{flexGrow:1,flexBasis:130,borderWidth:1,borderColor:'#598176',backgroundColor:'#203e43',padding:10,borderRadius:10,gap:4},
 selected:{borderColor:'#a5edbf',backgroundColor:'#28534d'},
 depth:{minHeight:44,justifyContent:'center'},
 marker:{position:'absolute',top:'73%',width:24,height:8,borderWidth:1,borderStyle:'dashed',borderColor:'#ecf3ce95',borderRadius:5},
 marked:{borderWidth:2,borderStyle:'solid',borderColor:'#d6ffe0'},
 bankLine:{width:'9%'},
 bankBobber:{left:'32%'},
 behavior:{backgroundColor:'#1a3943',borderLeftWidth:3,borderLeftColor:'#91d8b4',borderRadius:5,padding:8,gap:4},
});
function FishingResearch({data,busy,request}){
 const research=data.research;
 if(!research)return null;
 const lakeName=id=>data.lakes.find(lake=>lake.id===id)?.name||id;
 const known=data.fish.filter(fish=>data.collection[fish.id]||research.notes[fish.id]);
 return <>
  <Text style={s.heading}>Sổ nghiên cứu · {research.studied}/{research.total} loài</Text>
  <Text style={s.muted}>Thả một con từ giỏ để mở ghi chép. Loài đã sưu tầm vẫn được giữ trong bộ sưu tập.</Text>
  <View style={s.progress}><View style={[s.fill,{width:research.studied/research.total*100+'%'}]}/></View>
  {research.milestones.map(item=><View key={item.target} style={s.item}>
   <Text style={s.label}>{item.target} loài · {item.reward} xu</Text>
   <Button small disabled={busy||!item.ready} title={item.claimed?'Đã nhận':'Nhận thưởng'} onPress={()=>request('research/claim',{target:item.target})}/>
  </View>)}
  {known.map(fish=>{
   const note=research.notes[fish.id],count=data.bag[fish.id]||0;
   return <View key={fish.id} style={s.panel}>
    <Text style={s.label}>{fish.emoji} {fish.name}</Text>
    {note?<>
     <Text style={s.muted}>{note.habitats.map(lakeName).join(' · ')}</Text>
     {note.sites.map(site=>{
      const clues=[site.spots.join(', '),site.depths.join(', ')].filter(Boolean).join(' · ');
      return clues?<Text key={site.lake} style={s.muted}>{lakeName(site.lake)} · {clues}</Text>:null;
     })}
     {!!note.opening&&<Text style={s.muted}>Phản ứng mở đầu khi đọc nước: {note.opening}</Text>}
    </>:<>
     <Text style={s.muted}>{count} con trong giỏ</Text>
     <Button small disabled={busy||!count} title="Thả 1 con" onPress={()=>request('research/release',{fish_id:fish.id})}/>
    </>}
   </View>;
  })}
  {!known.length&&<Text style={s.muted}>Câu loài đầu tiên để bắt đầu nghiên cứu.</Text>}
 </>;
}
function Expeditions({data,busy,phase,request}){
 const board=data.expedition;
 if(!board)return <Text style={s.muted}>Chuyến thám hiểm chưa khả dụng.</Text>;
 if(board.claimed)return <Text style={s.muted}>Bạn đã nhận thưởng thám hiểm tuần này. Chuyến mới mở vào thứ Hai.</Text>;
 const active=board.active;
 const placeName=id=>data.lakes.find(lake=>lake.id===id)?.name;
 const betweenCasts=busy||phase!=='idle';
 if(active){
  const done=active.progress>=active.target;
  return <View style={s.shopCard}>
   <Text style={s.label}>{active.name}</Text>
   <Text style={s.muted}>{placeName(active.lake)} · {active.reward} xu</Text>
   <Text style={s.muted}>{active.description}</Text>
   <Text style={s.label}>Tiến độ {active.progress}/{active.target}</Text>
   <View style={s.progress}><View style={[s.fill,{width:active.progress/active.target*100+'%'}]}/></View>
   {done?<Button small title={'Nhận '+active.reward+' xu'} disabled={busy} onPress={()=>request('expedition/claim',{token:active.token})}/>:<>
    {active.lake!==data.lake&&<Button small title="Đến hồ nhiệm vụ" disabled={betweenCasts} onPress={()=>request('lake',{lake:active.lake})}/>}
    <Button small title="Bỏ chuyến và mất tiến độ" disabled={betweenCasts} onPress={()=>request('expedition/abandon',{token:active.token})}/>
   </>}
  </View>;
 }
 return <>
  <Text style={s.muted}>Chọn một chuyến. Tiến độ được giữ sang tuần sau, mỗi tuần nhận thưởng một lần.</Text>
  {board.offers.map(offer=><View key={offer.id} style={s.shopCard}>
   <Text style={s.label}>{offer.name}</Text>
   <Text style={s.muted}>{placeName(offer.lake)} · {offer.target} mục tiêu · {offer.reward} xu</Text>
   <Text style={s.muted}>{offer.description}</Text>
   <Button small title="Nhận chuyến" disabled={betweenCasts} onPress={()=>request('expedition/start',{expedition:offer.id,lake:offer.lake,period:board.period})}/>
  </View>)}
 </>;
}
export default function FishingScreen({invoke,onBack}){
 const [data,setData]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[result,setResult]=useState(''),[section,setSection]=useState('bag'),[rank,setRank]=useState([]),[phase,setPhase]=useState('idle'),[lastCatch,setLastCatch]=useState(null),[guide,setGuide]=useState(false),[haptics,setHaptics]=useState(false),[refresh,setRefresh]=useState(0),[motion,setMotion]=useState(false),[visible,setVisible]=useState(AppState.currentState==='active'),[collectionFilter,setCollectionFilter]=useState('all'),[guideDismissed,setGuideDismissed]=useState(false);
 useGameRefresh(refresh);
 useEffect(()=>{let live=true;AccessibilityInfo.isReduceMotionEnabled().then(v=>{if(live)setMotion(!v);}).catch(()=>{});const sub=AccessibilityInfo.addEventListener('reduceMotionChanged',v=>setMotion(!v));return()=>{live=false;sub.remove();};},[]);
 const offset=useRef(0),inFlight=useRef(false),mounted=useRef(false),dataRef=useRef(null),phaseRef=useRef('idle'),timerRef=useRef(null),foreground=useRef(AppState.currentState==='active'),hapticsRef=useRef(false);
 const updatePhase=()=>{const next=fishingPhase(dataRef.current,Date.now()+offset.current);if(next!==phaseRef.current){phaseRef.current=next;setPhase(next);if(hapticsRef.current&&foreground.current&&(next==='bite'||next==='fight_pull'))Vibration.vibrate(35);}if(next==='idle'){clearInterval(timerRef.current);timerRef.current=null;}};
 const syncTimer=()=>{if(foreground.current&&phaseRef.current!=='idle'&&!timerRef.current)timerRef.current=setInterval(updatePhase,100);};
 const {width}=useWindowDimensions();
 async function request(action,body){
  if(inFlight.current||!mounted.current)return;
  inFlight.current=true;setBusy(true);setError('');const sent=Date.now();
  try{
   const path='/api/fishing'+(action==='read'?'':'/'+action);
   const readOnly=action==='read'||action==='ranking';
   const d=await invoke(path,readOnly?'GET':'POST',readOnly?undefined:body||{});
   if(!mounted.current)return;
   if(action==='ranking')setRank(d.ranking);
   else {offset.current=d.server_now-Date.now()+Math.min(300,Math.max(0,(Date.now()-sent)/2));dataRef.current=d;updatePhase();syncTimer();setData(d);
    if(action==='cast'||action==='boss'){setResult('');setLastCatch(null);}
    if(action==='reel'&&d.cast?.stage==='fight')setResult(body?.move==='slack'?'Đã nhả dây, giảm 35 điểm căng.':d.cast.tension>=60?'Dây quá căng! Chờ vùng xanh.':'Cá đã mắc câu · kéo đúng nhịp.');
    if(action==='expedition/claim')setResult('Hoàn thành chuyến thám hiểm · +'+d.earned+' xu!');
    if(action==='research/release')setResult('Đã thả cá và mở ghi chép về loài này.');
    if(action==='research/claim')setResult('Đã nhận '+d.earned+' xu nghiên cứu.');
    if(d.result){if(d.result.caught&&hapticsRef.current&&foreground.current)Vibration.vibrate(65);const f=d.fish.find(x=>x.id===d.result.fish_id);setLastCatch(d.result.caught?{...d.result,fish:f}:null);setResult(d.result.caught?'🎉 Bạn đã câu được '+f.name+'!':(({early:'Giật cần quá sớm!',late:'Cá đã thoát mất!',broken:'Dây đã đứt! Chờ vùng xanh trước khi kéo.'})[d.result.reason]||'Cá đã thoát mất!'));}
    if(action==='sell')setResult('Đã bán cá!');if(action==='sell-all')setResult('Đã bán toàn bộ cá · +'+d.earned+' xu!');if(action==='lake')setResult('Đã chuyển hồ!');if(action==='upgrade')setResult('Đã nâng cấp cần câu!');if(action==='daily')setResult('Đã nhận 100 xu!');if(action==='bait')setResult('Đã trang bị mồi!');if(action==='gear')setResult('Đã trang bị phụ kiện!');if(action==='skin')setResult('Đã trang bị mẫu phao!');if(action==='market')setResult('Đã giao đơn hàng · +'+d.earned+' xu!');if(action==='mastery')setResult('Hoàn thành bộ sưu tập vùng câu · +'+d.earned+' xu!');if(action==='aquarium/fish'||action==='aquarium/theme')setResult('Đã cập nhật thủy cung!');if(action==='relaxed')setResult(d.relaxed?'Đã bật chế độ thư giãn.':'Đã trở về chế độ thường.');if(action==='weekly')setResult('Nhiệm vụ tuần · +'+d.earned+' xu!');if(action==='achievement')setResult('Thành tựu hoàn thành · +'+d.earned+' xu!');if(action==='cancel'){setResult('Đã thu cần.');setLastCatch(null);}
   }
  }catch(e){if(mounted.current){
   setError(e.message||'Không thể kết nối.');
   if(action!=='read'&&action!=='ranking'&&e.status!==401&&e.status!==503){
    try{const started=Date.now(),fresh=await invoke('/api/fishing');if(mounted.current){offset.current=fresh.server_now-Date.now()+Math.min(300,Math.max(0,(Date.now()-started)/2));dataRef.current=fresh;updatePhase();syncTimer();setData(fresh);}}catch{}
   }
  }}
  finally{inFlight.current=false;if(mounted.current)setBusy(false);}
 }
 useEffect(()=>{mounted.current=true;void request('read');
  const stop=()=>{clearInterval(timerRef.current);timerRef.current=null;};
  const sub=AppState.addEventListener('change',state=>{foreground.current=state==='active';setVisible(foreground.current);if(foreground.current){updatePhase();syncTimer();void request('read');}else{stop();Vibration.cancel();}});
  return()=>{mounted.current=false;stop();Vibration.cancel();sub.remove();};
 },[]);
 const rod=data?.rods[data.level-1],next=data?.rods[data.level],lake=data?.lakes.find(l=>l.id===data.lake),fight=data?.cast?.stage==='fight'&&phase.startsWith('fight_'),cast=data?.cast;
 const expedition=data?.expedition?.active;
 const caughtId=lastCatch?.fish.id;
 const canResearch=!!(data?.research&&data.bag[caughtId]&&!data.research.notes[caughtId]);
 const behavior=cast?.behavior,powerCost=behavior?behavior.power_cost:35;
 const current=cast?.current;
 const nearBank=['reed','eddy'].includes(data?.water?.spot);
 const bagValue=data?.fish.reduce((sum,f)=>sum+(data.bag[f.id]||0)*f.value,0)||0;
 const colors=({quiet:['#47777c','#26505d','#1c4f63'],mist:['#94b7b9','#527b76','#35696b'],sunset:['#dc9969','#76516a','#95646c'],ocean:['#373f70','#292d58','#213b66'],abyss:['#273b64','#17284b','#153d55']})[data?.lake]||['#47777c','#26505d','#1c4f63'];
 const play=()=>{if(inFlight.current)return;const latest=fishingPhase(dataRef.current,Date.now()+offset.current);if(latest==='idle')void request('cast');else if(['bite','fight_wait','fight_pull'].includes(latest)&&dataRef.current?.cast)void request('reel',{token:dataRef.current.cast.token});};
 const fightMove=move=>{
  const current=dataRef.current?.cast,latest=fishingPhase(dataRef.current,Date.now()+offset.current);
  if(!fishingMoveAllowed(current,latest,move))return;
  void request('reel',{token:current.token,move});
 };
 return <ScrollView style={s.root} contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
  <View style={s.top}><Text style={s.eyebrow}>MTUNZ GAMING</Text><Button title="Quay lại" small onPress={onBack}/></View>
  <Text style={s.title}>{lake?.name||'mtunz Fishing'}</Text><Text style={s.muted}>Xu ảo · Không quy đổi tiền thật</Text><View style={s.tabs}>{[[0,'Tự động'],[60,'60 Hz'],[120,'120 Hz']].map(([hz,label])=><Pressable key={hz} accessibilityRole="button" accessibilityState={{selected:refresh===hz}} onPress={()=>setRefresh(hz)} style={[s.tab,refresh===hz&&s.active]}><Text style={s.tabText}>{label}</Text></Pressable>)}</View><Text style={s.muted}>Tần số quét ưu tiên; FPS thực tế tùy màn hình, hiệu năng và hệ điều hành.</Text>
  {!!error&&<Text accessibilityRole="alert" style={s.error}>{error}</Text>}
  {!data?<Button title={busy?'Đang kết nối…':'Thử lại'} disabled={busy} onPress={()=>request('read')}/>:<>
  <View style={s.top}><Text style={s.wallet}>🪙 {data.coins} xu</Text><Text style={s.muted}>Cần cấp {data.level}/10</Text></View>
  <View style={s.tabs}><Button small title={guide||data.caught===0&&!guideDismissed?'Ẩn hướng dẫn':'Cách chơi'} onPress={()=>{setGuide(!(guide||data.caught===0&&!guideDismissed));setGuideDismissed(true);}}/><Button small title="Đồng bộ lại" disabled={busy} onPress={()=>request('read')}/><Button small title={haptics?'Rung: bật':'Rung: tắt'} onPress={()=>{hapticsRef.current=!haptics;setHaptics(!haptics);if(haptics)Vibration.cancel();}}/><Button small title={data.relaxed?'Thư giãn: bật':'Thư giãn: tắt'} disabled={busy||phase!=='idle'} onPress={()=>request('relaxed',{enabled:!data.relaxed})}/></View>
  {(guide||data.caught===0&&!guideDismissed)&&<View style={s.panel}><Text style={s.label}>Hướng dẫn</Text><Text style={s.muted}>Thả câu, đợi phao báo cá cắn rồi giật cần. Kéo khi vùng xanh xuất hiện. Bán cá để nâng cấp. Chế độ thư giãn thêm 900 ms mỗi nhịp, không trừ thưởng.</Text></View>}
  <Text style={s.muted}>Chuỗi câu: {data.streak} · Kỷ lục: {data.best_streak} · Perfect: {data.perfect_count}</Text><Text style={s.muted}>{data.weather.name} · {data.weather.description}</Text>
  <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.lakes}>{data.lakes.map(l=><Pressable key={l.id} accessibilityRole="button" accessibilityState={{selected:l.id===data.lake,disabled:busy||phase!=='idle'||data.level<l.unlock||l.id===data.lake}} disabled={busy||phase!=='idle'||data.level<l.unlock||l.id===data.lake} style={[s.lake,l.id===data.lake&&s.active,data.level<l.unlock&&s.disabled]} onPress={()=>request('lake',{lake:l.id})}><Text style={s.label}>{l.name}</Text><Text style={s.muted}>{data.level<l.unlock?'🔒 Cần cấp '+l.unlock:l.description}</Text></Pressable>)}</ScrollView>
  <View style={[s.scene,{height:width>600?290:220,backgroundColor:colors[0]}]}><View style={s.moon}/><View style={[s.hill,{backgroundColor:colors[1]}]}/><View style={[s.water,{backgroundColor:colors[2]}]}/><WaterMotion running={visible&&motion&&phase!=='idle'}/><View style={s.dock}/>{data.water?.spots.map(spot=><View key={spot.id} pointerEvents="none" style={[waterStyle.marker,{left:['reed','eddy'].includes(spot.id)?'28%':'68%'},spot.id===data.water.spot&&waterStyle.marked]}/>)}{phase!=='idle'&&<><View style={[s.line,nearBank&&waterStyle.bankLine]}/><View style={[s.bobber,nearBank&&waterStyle.bankBobber,phase==='wait'&&{backgroundColor:data.skin_color},(phase==='bite'||phase==='fight_pull')&&s.bite,phase==='fight_wait'&&s.hot]}/></>}<Text style={s.sceneLabel}>{lake.name.toUpperCase()}</Text></View>
  <Text style={[s.center,s.stableStatus]}>{phase==='fight_pull'?'Dây chùng · kéo cá ngay!':phase==='fight_wait'?'Cá vùng vẫy · chờ vùng xanh':phase==='bite'?'Cá cắn câu rồi!':phase==='wait'?'Chờ phao phát sáng…':'Thả câu để bắt đầu'}</Text>
  <Button title={busy?'Đang xử lý…':phase==='fight_pull'?'⚡ KÉO CÁ NGAY!':phase==='fight_wait'?'Kéo cần':phase==='bite'?'⚡ GIẬT CẦN!':phase==='wait'?'Đang chờ…':'🎣 Thả câu'} warm={phase==='fight_wait'} disabled={busy||phase==='wait'} onPress={play}/>
  {fight&&<View style={s.panel}>{cast.boss&&<Text style={s.heading}>⚔️ THỬ THÁCH BOSS</Text>}{behavior&&<View style={waterStyle.behavior}><Text style={s.label}>{behavior.name}</Text><Text style={s.muted}>{behavior.hint}</Text>{current&&<Text style={s.muted}>{current.name} · Sức ghì {current.pressure} · Kéo thường {behavior.normal_relief?'giảm '+behavior.normal_relief+' điểm căng':'giữ nguyên độ căng'}</Text>}</View>}<Text style={s.label}>Tiến độ kéo {cast.progress}/{cast.target}</Text><View style={s.progress}><View style={[s.fill,{width:cast.progress/cast.target*100+'%'}]}/></View><Text style={s.label}>Độ căng dây {cast.tension}%</Text><View style={s.progress}><View style={[s.fill,{width:cast.tension+'%',backgroundColor:'#f2ab76'}]}/></View><View style={[s.signal,{backgroundColor:phase==='fight_pull'?'#a6efb6':'#f29c74'}]}><Text style={s.buttonText}>{phase==='fight_pull'?'VÙNG XANH · KÉO':'VÙNG CAM · CHỜ'}</Text></View>{typeof cast.can_power==='boolean'&&<>
    <View style={s.tabs}>
     <Button small title="Kéo mạnh · +2 nhịp" disabled={busy||!fishingMoveAllowed(cast,phase,'power')} onPress={()=>fightMove('power')}/>
     <Button small title="Nhả dây · −35 căng" disabled={busy||!fishingMoveAllowed(cast,phase,'slack')} onPress={()=>fightMove('slack')}/>
    </View>
    <Text style={s.muted}>{powerCost===null?'Không thể kéo mạnh khi cá lao ngang.':'Kéo mạnh thêm '+powerCost+' điểm căng ở vùng xanh khi còn ít nhất 3 nhịp.'} Nhả dây một lần khi căng từ 35%.</Text>
   </>}<Text style={s.muted}>Kéo sớm tăng lực căng. 100% sẽ đứt dây.</Text></View>}
  <Text style={s.center}>{result||'Thả câu theo nhịp riêng của bạn.'}</Text>
  {lastCatch&&<View style={[s.panel,s.catchCard,lastCatch.fish.rarity==='legendary'&&{borderColor:'#f4d58c'}]}><Text style={s.catchEmoji}>{lastCatch.fish.emoji}</Text><View style={{flex:1}}><Text style={s.heading}>{lastCatch.fish.name}</Text><Text style={s.muted}>{rarity[lastCatch.fish.rarity]} · {(lastCatch.grams/1000).toFixed(2)} kg · {lastCatch.fish.value} xu</Text><Text style={s.label}>{[lastCatch.first?'Loài mới':'',lastCatch.record?'Kỷ lục mới':'',lastCatch.perfect?'Perfect catch':'',lastCatch.boss?'Hạ boss · +'+lastCatch.bonus+' xu':''].filter(Boolean).join(' · ')}</Text>{canResearch&&<Button small title="Thả 1 con để nghiên cứu" disabled={busy} onPress={()=>request('research/release',{fish_id:caughtId})}/>}</View></View>}
  {phase!=='idle'&&<Button title="Thu cần / nghỉ" small disabled={busy} onPress={()=>request('cancel')}/>}
  {expedition&&<Text style={s.muted}>{expedition.name} · {expedition.progress}/{expedition.target}{expedition.progress>=expedition.target?' · Có thể nhận thưởng':expedition.lake!==data.lake?' · '+data.lakes.find(l=>l.id===expedition.lake)?.name:''}</Text>}
  <FishingWater water={data.water} disabled={busy||phase!=='idle'} request={request}/>
  <FishingStyles data={data} disabled={busy||phase!=='idle'} request={request}/>
  <View style={s.panel}><Text style={s.heading}>{rod.name} · Cấp {data.level}/10</Text><Text style={s.muted}>{data.caught} cá · {Object.keys(data.collection).length}/{data.fish.length} loài</Text><Text style={s.muted}>Khung kéo +{rod.window_bonus_ms} ms · Lực căng khi kéo sớm +{rod.tension_penalty}%</Text>
    {next?<Button title={'Nâng cấp · '+next.price+' xu'} disabled={busy||data.coins<next.price||phase!=='idle'} onPress={()=>request('upgrade',{level:next.level})}/>:<Text style={s.muted}>Đã đạt cấp tối đa!</Text>}</View>
  <View style={s.panel}><Text style={s.heading}>Nhiệm vụ hôm nay</Text><Text style={s.muted}>Câu {Math.min(data.daily.caught,data.daily.target)}/{data.daily.target} cá</Text><View style={s.progress}><View style={[s.fill,{width:Math.min(100,data.daily.caught/data.daily.target*100)+'%'}]}/></View><Button title={data.daily.claimed?'Đã nhận':'Nhận 100 xu'} disabled={busy||data.daily.claimed||data.daily.caught<data.daily.target} onPress={()=>request('daily')}/></View>
  <View style={s.panel}><View style={s.tabs}>{[['bag','Giỏ cá'],['collection','Bộ sưu tập'],['aquarium','Thủy cung'],['boss','Thử thách'],['expedition','Thám hiểm'],['shop','Cửa hàng'],...(data.research?[['research','Nghiên cứu']]:[]),['journal','Nhật ký'],['awards','Thành tựu'],['rank','Xếp hạng']].map(([key,label])=><Pressable key={key} accessibilityRole="tab" accessibilityState={{selected:section===key}} style={[s.tab,section===key&&s.active]} onPress={()=>{setSection(key);if(key==='rank')void request('ranking');}}><Text style={s.tabText}>{label}</Text></Pressable>)}</View>
  {section==='boss'?<><Text style={s.heading}>Cá boss · chinh phục một lần</Text>{data.bosses.map(b=><View key={b.id} style={s.item}><View style={{flex:1}}><Text style={s.label}>{b.name}</Text><Text style={s.muted}>Cấp {b.unlock} · {b.species} loài · thưởng {b.reward} xu</Text></View><Button small title={b.complete?'Đã hạ':b.ready?'Thử thách':'Chưa mở'} disabled={busy||phase!=='idle'||!b.ready} onPress={()=>{setSection('bag');request('boss',{boss:b.id});}}/></View>)}<Text style={s.heading}>Khám phá từng vùng</Text>{data.mastery.map(m=><View key={m.id} style={s.item}><View style={{flex:1}}><Text style={s.label}>{m.name}</Text><Text style={s.muted}>{m.progress}/{m.target} loài · {m.reward} xu</Text></View><Button small title={m.claimed?'Đã nhận':'Nhận thưởng'} disabled={busy||!m.ready} onPress={()=>request('mastery',{lake:m.id})}/></View>)}</>:section==='aquarium'?<Aquarium data={data} busy={busy} request={request}/>:section==='expedition'?<Expeditions data={data} busy={busy} phase={phase} request={request}/>:section==='research'?<FishingResearch data={data} busy={busy} request={request}/>:section==='shop'?<Shop data={data} busy={busy} phase={phase} request={request}/>:section==='journal'?<><Text style={s.muted}>16 lượt câu thành công gần nhất.</Text>{data.journal.map((j,i)=>{const f=data.fish.find(x=>x.id===j.fish_id),place=data.lakes.find(l=>l.id===j.lake);return f?<View key={j.at+':'+i} style={s.item}><Text style={s.emoji}>{f.emoji}</Text><View style={{flex:1}}><Text style={s.label}>{f.name}</Text><Text style={s.muted}>{[place?.name,j.water_label].filter(Boolean).join(' · ')} · {(j.grams/1000).toFixed(2)} kg {j.perfect?'· Perfect':''}</Text><Text style={s.muted}>{new Date(j.at).toLocaleString('vi-VN')}</Text></View></View>:null;})}</>:section==='awards'?<><Text style={s.heading}>Nhiệm vụ tuần (tùy chọn)</Text><Text style={s.muted}>Bỏ qua không ảnh hưởng tiến trình.</Text>{data.weekly.map(m=><View key={m.id} style={s.item}><View style={{flex:1}}><Text style={s.label}>{m.name}</Text><Text style={s.muted}>{Math.min(m.progress,m.target)}/{m.target} · {m.reward} xu</Text></View><Button small title={m.claimed?'Đã nhận':'Nhận thưởng'} disabled={busy||!m.ready} onPress={()=>request('weekly',{mission:m.id,period:m.period})}/></View>)}<Text style={s.heading}>Thành tựu không hết hạn</Text>{data.achievements.map(a=><View key={a.id} style={s.item}><View style={{flex:1}}><Text style={s.label}>{a.name}</Text><Text style={s.muted}>{Math.min(a.progress,a.target)}/{a.target} · {a.reward} xu</Text></View><Button small title={a.claimed?'Đã nhận':'Nhận thưởng'} disabled={busy||!a.ready} onPress={()=>request('achievement',{achievement:a.id})}/></View>)}</>:section==='rank'?<>{rank.map(r=><View key={r.rank} style={s.item}><Text style={s.label}>#{r.rank} {r.name}</Text><Text style={s.muted}>{r.caught} cá · Cấp {r.level}</Text></View>)}<Button title="Làm mới" small disabled={busy} onPress={()=>request('ranking')}/></>:<>
   {section==='bag'&&bagValue>0&&<View style={s.top}><Text style={s.label}>Tổng giá: {bagValue} xu</Text><Button title="Bán tất cả" small disabled={busy} onPress={()=>request('sell-all')}/></View>}
   {section==='collection'&&<View style={s.tabs}>{[['all','Tất cả'],['seen','Đã bắt'],['missing','Chưa bắt'],['local','Hồ hiện tại'],['legendary','Huyền thoại']].map(([key,label])=><Pressable key={key} accessibilityRole="tab" accessibilityState={{selected:collectionFilter===key}} onPress={()=>setCollectionFilter(key)} style={[s.tab,collectionFilter===key&&s.active]}><Text style={s.tabText}>{label}</Text></Pressable>)}</View>}
   {data.fish.filter(f=>section==='collection'?(collectionFilter==='all'||collectionFilter==='seen'&&data.collection[f.id]||collectionFilter==='missing'&&!data.collection[f.id]||collectionFilter==='local'&&f.chance>0||collectionFilter==='legendary'&&f.rarity==='legendary'):data.bag[f.id]>0).map(f=><View style={s.item} key={f.id}><Text style={s.emoji}>{section==='bag'||data.collection[f.id]?f.emoji:'?'}</Text><View style={{flex:1}}><Text style={s.label}>{f.name}</Text><Text style={s.muted}>{section==='bag'?data.bag[f.id]+' con · '+f.value+' xu/con':rarity[f.rarity]+' · Cần cấp '+f.unlock+' · '+(data.collection[f.id]||0)+(data.records[f.id]?' · Kỷ lục '+(data.records[f.id]/1000).toFixed(2)+' kg':'')+(f.chance?' · '+f.chance+'%':' · Chưa có ở hồ/cấp này')}</Text></View>{section==='bag'&&<Button title={'Bán '+Math.min(data.bag[f.id],1000)} small disabled={busy} onPress={()=>request('sell',{fish_id:f.id,quantity:Math.min(data.bag[f.id],1000)})}/>}</View>)}
   {section==='bag'&&!Object.keys(data.bag).length&&<Text style={s.muted}>Giỏ đang trống.</Text>}
  </>}</View></>}
 </ScrollView>;
}
const s=StyleSheet.create({stableStatus:{minHeight:38,textAlignVertical:'center'},shopWallet:{padding:12,backgroundColor:'#254b4c',borderRadius:12,gap:4},shopGrid:{gap:9},shopCard:{padding:12,borderWidth:1,borderColor:'#507b73',borderRadius:14,backgroundColor:'#203e43',gap:8},skinDot:{width:30,height:30,borderRadius:15,borderWidth:3,borderColor:'#ecf4d7'},wave:{position:'absolute',left:0,right:0,bottom:'35%',height:3,borderRadius:3,backgroundColor:'#bce8df'},tank:{height:220,borderRadius:18,borderWidth:2,borderColor:'#7ab0b2',position:'relative',overflow:'hidden'},tankFloor:{position:'absolute',bottom:0,left:0,right:0,height:31},tankPlant:{position:'absolute',width:10,borderRadius:8,backgroundColor:'#72b99a'},tankSwimmer:{position:'absolute',left:8,width:68,height:26,flexDirection:'row',alignItems:'center'},tankTail:{width:0,height:0,borderTopWidth:10,borderBottomWidth:10,borderRightWidth:17,borderTopColor:'transparent',borderBottomColor:'transparent'},tankBody:{width:48,height:25,borderRadius:20,justifyContent:'flex-start',alignItems:'flex-end',padding:5},tankEye:{width:6,height:6,borderRadius:3,backgroundColor:'#153746',borderWidth:1,borderColor:'#eaf4ed'},tankEmpty:{textAlign:'center',marginTop:80,color:'#d7f1ec',padding:15},warm:{backgroundColor:'#f1b48c'},hot:{backgroundColor:'#f29c74'},signal:{padding:10,borderRadius:9,alignItems:'center'},lakes:{gap:7},catchCard:{flexDirection:'row',alignItems:'center'},catchEmoji:{fontSize:42},lake:{width:152,borderWidth:1,borderColor:'#466966',backgroundColor:'#183944',padding:10,borderRadius:12,gap:3},root:{flex:1,backgroundColor:'#102c38'},content:{padding:16,gap:12,paddingBottom:32},top:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:8},eyebrow:{color:'#91b9af',fontWeight:'700',letterSpacing:2,fontSize:12},title:{fontSize:30,color:'#eff8e9',fontWeight:'800'},muted:{color:'#a5c4bd',fontSize:13},wallet:{color:'#ffe6a2',fontWeight:'800',fontSize:20},scene:{backgroundColor:'#47777c',borderRadius:20,overflow:'hidden',position:'relative'},moon:{position:'absolute',top:20,right:34,width:54,height:54,borderRadius:27,backgroundColor:'#fff4c7'},hill:{position:'absolute',left:-25,right:-20,top:72,height:135,backgroundColor:'#26505d',borderTopLeftRadius:100,borderTopRightRadius:70,transform:[{rotate:'-5deg'}]},water:{position:'absolute',left:0,right:0,bottom:0,height:'43%',backgroundColor:'#1c4f63',borderTopWidth:2,borderTopColor:'#70a6a5'},dock:{position:'absolute',bottom:0,left:0,width:'34%',height:40,backgroundColor:'#635440',borderTopColor:'#ad8a61',borderTopWidth:4},line:{position:'absolute',left:'26%',top:'43%',width:'43%',height:'30%',borderTopWidth:1,borderRightWidth:1,borderTopRightRadius:90,borderColor:'#dfd5a7'},bobber:{position:'absolute',left:'66%',top:'72%',width:15,height:15,borderRadius:8,backgroundColor:'#ee8060',borderWidth:3,borderColor:'#ffdf9f'},bite:{backgroundColor:'#fff7ae',borderColor:'#fff',borderWidth:4,transform:[{scale:1.55}]},sceneLabel:{position:'absolute',top:12,left:12,color:'#e9f7ef',fontSize:11,letterSpacing:1},center:{textAlign:'center',color:'#dbeedb',fontSize:14},panel:{borderWidth:1,borderColor:'#466966',backgroundColor:'#183944',borderRadius:18,padding:14,gap:10},heading:{fontSize:18,fontWeight:'800',color:'#e5f4eb'},button:{padding:14,borderRadius:12,backgroundColor:'#aee4c3',alignItems:'center',justifyContent:'center',minHeight:48},small:{minHeight:38,padding:9},buttonText:{color:'#12352d',fontWeight:'800',textAlign:'center'},disabled:{opacity:.45},error:{color:'#ffd5bc',backgroundColor:'#603d3c',padding:10,borderRadius:10},progress:{height:8,borderRadius:6,backgroundColor:'#2f5458',overflow:'hidden'},fill:{height:8,backgroundColor:'#b3e8a9'},tabs:{flexDirection:'row',gap:5,flexWrap:'wrap'},tab:{flexGrow:1,minWidth:80,backgroundColor:'#2b5157',padding:9,borderRadius:9},active:{backgroundColor:'#466f62'},tabText:{textAlign:'center',color:'#e7f5e8',fontSize:12,fontWeight:'700'},item:{flexDirection:'row',alignItems:'center',gap:9,justifyContent:'space-between',paddingVertical:9,borderBottomWidth:1,borderBottomColor:'#36535b'},emoji:{fontSize:24},label:{fontWeight:'700',color:'#e8f4e9'}});
