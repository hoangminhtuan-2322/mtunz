import React,{useEffect,useRef,useState} from 'react';
import {View,Text,Pressable,ScrollView,StyleSheet,AppState,useWindowDimensions} from 'react-native';
const rarity={common:'Thường',uncommon:'Ít gặp',rare:'Hiếm',epic:'Sử thi',legendary:'Huyền thoại'};
import {fishingPhase} from './fishingRules';
function Button({title,onPress,disabled=false,small=false,warm=false}){return <Pressable accessibilityRole="button" accessibilityState={{disabled}} disabled={disabled} onPress={onPress} style={[s.button,small&&s.small,warm&&s.warm,disabled&&s.disabled]}><Text style={s.buttonText}>{title}</Text></Pressable>;}
export default function FishingScreen({invoke,onBack}){
 const [data,setData]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[result,setResult]=useState(''),[section,setSection]=useState('bag'),[rank,setRank]=useState([]),[phase,setPhase]=useState('idle');
 const offset=useRef(0),inFlight=useRef(false),mounted=useRef(false),dataRef=useRef(null),phaseRef=useRef('idle');
 const updatePhase=()=>{const next=fishingPhase(dataRef.current,Date.now()+offset.current);if(next!==phaseRef.current){phaseRef.current=next;setPhase(next);}};
 const {width}=useWindowDimensions();
 async function request(action,body){
  if(inFlight.current||!mounted.current)return;
  inFlight.current=true;setBusy(true);setError('');
  try{
   const path='/api/fishing'+(action==='read'?'':'/'+action);
   const d=await invoke(path,action==='read'||action==='ranking'?'GET':'POST',body||{});
   if(!mounted.current)return;
   if(action==='ranking')setRank(d.ranking);
   else {offset.current=d.server_now-Date.now();dataRef.current=d;updatePhase();setData(d);
    if(action==='cast')setResult('');
    if(action==='reel'&&d.cast?.stage==='fight')setResult(d.cast.tension>=60?'Dây quá căng! Chờ vùng xanh.':'Đã mắc câu · hãy kéo đúng nhịp.');
    if(d.result){const f=d.fish.find(x=>x.id===d.result.fish_id);setResult(d.result.caught?'🎉 Bạn đã câu được '+f.name+'!':(({early:'Giật cần quá sớm!',late:'Cá đã thoát mất!',broken:'Dây đã đứt! Chờ vùng xanh trước khi kéo.'})[d.result.reason]||'Cá đã thoát mất!'));}
    if(action==='sell')setResult('Đã bán cá!');if(action==='sell-all')setResult('Đã bán toàn bộ cá · +'+d.earned+' xu!');if(action==='lake')setResult('Đã chuyển hồ!');if(action==='upgrade')setResult('Đã nâng cấp cần câu!');if(action==='daily')setResult('Đã nhận 100 xu!');
   }
  }catch(e){if(mounted.current)setError(e.message||'Không thể kết nối.');}
  finally{inFlight.current=false;if(mounted.current)setBusy(false);}
 }
 useEffect(()=>{mounted.current=true;void request('read');let timer=null;
  const start=()=>{if(!timer)timer=setInterval(updatePhase,100);},stop=()=>{clearInterval(timer);timer=null;};
  if(AppState.currentState==='active')start();
  const sub=AppState.addEventListener('change',state=>{if(state==='active'){start();void request('read');}else stop();});
  return()=>{mounted.current=false;stop();sub.remove();};
 },[]);
 const rod=data?.rods[data.level-1],next=data?.rods[data.level],lake=data?.lakes.find(l=>l.id===data.lake),fight=data?.cast?.stage==='fight'&&phase.startsWith('fight_'),cast=data?.cast;
 const bagValue=data?.fish.reduce((sum,f)=>sum+(data.bag[f.id]||0)*f.value,0)||0;
 const colors=data?.lake==='mist'?['#94b7b9','#527b76','#35696b']:data?.lake==='ocean'?['#373f70','#292d58','#213b66']:['#47777c','#26505d','#1c4f63'];
 const play=()=>{if(phase==='idle')void request('cast');else if(['bite','fight_wait','fight_pull'].includes(phase))void request('reel',{token:data.cast.token});};
 return <ScrollView style={s.root} contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
  <View style={s.top}><Text style={s.eyebrow}>MTUNZ GAMING</Text><Button title="Quay lại" small onPress={onBack}/></View>
  <Text style={s.title}>{lake?.name||'mtunz Fishing'}</Text><Text style={s.muted}>Xu ảo · Không quy đổi tiền thật</Text>
  {!!error&&<Text accessibilityRole="alert" style={s.error}>{error}</Text>}
  {!data?<Button title={busy?'Đang kết nối…':'Thử lại'} disabled={busy} onPress={()=>request('read')}/>:<>
  <View style={s.top}><Text style={s.wallet}>🪙 {data.coins} xu</Text><Text style={s.muted}>Cần cấp {data.level}/10</Text></View>
  <Text style={s.muted}>Chuỗi câu: {data.streak} · Kỷ lục: {data.best_streak}</Text>
  <View style={s.lakes}>{data.lakes.map(l=><Pressable key={l.id} accessibilityRole="button" accessibilityState={{selected:l.id===data.lake,disabled:busy||phase!=='idle'||data.level<l.unlock||l.id===data.lake}} disabled={busy||phase!=='idle'||data.level<l.unlock||l.id===data.lake} style={[s.lake,l.id===data.lake&&s.active,data.level<l.unlock&&s.disabled]} onPress={()=>request('lake',{lake:l.id})}><Text style={s.label}>{l.name}</Text><Text style={s.muted}>{data.level<l.unlock?'🔒 Cần cấp '+l.unlock:l.description}</Text></Pressable>)}</View>
  <View style={[s.scene,{height:width>600?290:220,backgroundColor:colors[0]}]}><View style={s.moon}/><View style={[s.hill,{backgroundColor:colors[1]}]}/><View style={[s.water,{backgroundColor:colors[2]}]}/><View style={s.dock}/><View style={s.line}/><View style={[s.bobber,(phase==='bite'||phase==='fight_pull')&&s.bite,phase==='fight_wait'&&s.hot]}/><Text style={s.sceneLabel}>{lake.name.toUpperCase()}</Text></View>
  <Text style={s.center}>{phase==='fight_pull'?'Dây chùng · kéo cá ngay!':phase==='fight_wait'?'Cá vùng vẫy · chờ vùng xanh':phase==='bite'?'Cá cắn câu rồi!':phase==='wait'?'Chờ phao phát sáng…':'Thả câu để bắt đầu'}</Text>
  {fight&&<View style={s.panel}><Text style={s.label}>Tiến độ kéo {cast.progress}/{cast.target}</Text><View style={s.progress}><View style={[s.fill,{width:cast.progress/cast.target*100+'%'}]}/></View><Text style={s.label}>Độ căng dây {cast.tension}%</Text><View style={s.progress}><View style={[s.fill,{width:cast.tension+'%',backgroundColor:'#f2ab76'}]}/></View><View style={[s.signal,{backgroundColor:phase==='fight_pull'?'#a6efb6':'#f29c74'}]}><Text style={s.buttonText}>{phase==='fight_pull'?'VÙNG XANH · KÉO':'VÙNG CAM · CHỜ'}</Text></View><Text style={s.muted}>Kéo sớm tăng lực căng. 100% sẽ đứt dây.</Text></View>}
  <Button title={phase==='fight_pull'?'⚡ KÉO CÁ NGAY!':phase==='fight_wait'?'Kéo cần':phase==='bite'?'⚡ GIẬT CẦN!':phase==='wait'?'Đang chờ…':'🎣 Thả câu'} warm={phase==='fight_wait'} disabled={busy||phase==='wait'} onPress={play}/>
  <Text style={s.center}>{result||'Mỗi lần câu là một bất ngờ.'}</Text>
  <View style={s.panel}><Text style={s.heading}>{rod.name} · Cấp {data.level}/10</Text><Text style={s.muted}>{data.caught} cá · {Object.keys(data.collection).length}/{data.fish.length} loài</Text>
    {next?<Button title={'Nâng cấp · '+next.price+' xu'} disabled={busy||data.coins<next.price||phase!=='idle'} onPress={()=>request('upgrade',{level:next.level})}/>:<Text style={s.muted}>Đã đạt cấp tối đa!</Text>}</View>
  <View style={s.panel}><Text style={s.heading}>Nhiệm vụ hôm nay</Text><Text style={s.muted}>Câu {Math.min(data.daily.caught,data.daily.target)}/{data.daily.target} cá</Text><View style={s.progress}><View style={[s.fill,{width:Math.min(100,data.daily.caught/data.daily.target*100)+'%'}]}/></View><Button title={data.daily.claimed?'Đã nhận':'Nhận 100 xu'} disabled={busy||data.daily.claimed||data.daily.caught<data.daily.target} onPress={()=>request('daily')}/></View>
  <View style={s.panel}><View style={s.tabs}>{[['bag','Giỏ cá'],['collection','Bộ sưu tập'],['rank','Xếp hạng']].map(([key,label])=><Pressable key={key} accessibilityRole="tab" accessibilityState={{selected:section===key}} style={[s.tab,section===key&&s.active]} onPress={()=>{setSection(key);if(key==='rank')void request('ranking');}}><Text style={s.tabText}>{label}</Text></Pressable>)}</View>
  {section==='rank'?<>{rank.map(r=><View key={r.rank} style={s.item}><Text style={s.label}>#{r.rank} {r.name}</Text><Text style={s.muted}>{r.caught} cá · Cấp {r.level}</Text></View>)}<Button title="Làm mới" small disabled={busy} onPress={()=>request('ranking')}/></>:<>
   {section==='bag'&&bagValue>0&&<View style={s.top}><Text style={s.label}>Tổng giá: {bagValue} xu</Text><Button title="Bán tất cả" small disabled={busy} onPress={()=>request('sell-all')}/></View>}
   {data.fish.filter(f=>section==='collection'||data.bag[f.id]>0).map(f=><View style={s.item} key={f.id}><Text style={s.emoji}>{section==='bag'||data.collection[f.id]?f.emoji:'?'}</Text><View style={{flex:1}}><Text style={s.label}>{f.name}</Text><Text style={s.muted}>{section==='bag'?data.bag[f.id]+' con · '+f.value+' xu/con':rarity[f.rarity]+' · Cần cấp '+f.unlock+' · '+(data.collection[f.id]||0)+(f.chance?' · '+f.chance+'%':' · Chưa có ở hồ/cấp này')}</Text></View>{section==='bag'&&<Button title={'Bán '+Math.min(data.bag[f.id],1000)} small disabled={busy} onPress={()=>request('sell',{fish_id:f.id,quantity:Math.min(data.bag[f.id],1000)})}/>}</View>)}
   {section==='bag'&&!Object.keys(data.bag).length&&<Text style={s.muted}>Giỏ đang trống.</Text>}
  </>}</View></>}
 </ScrollView>;
}
const s=StyleSheet.create({warm:{backgroundColor:'#f1b48c'},hot:{backgroundColor:'#f29c74'},signal:{padding:10,borderRadius:9,alignItems:'center'},lakes:{gap:7},lake:{borderWidth:1,borderColor:'#466966',backgroundColor:'#183944',padding:10,borderRadius:12,gap:3},root:{flex:1,backgroundColor:'#102c38'},content:{padding:16,gap:12,paddingBottom:32},top:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',gap:8},eyebrow:{color:'#91b9af',fontWeight:'700',letterSpacing:2,fontSize:12},title:{fontSize:30,color:'#eff8e9',fontWeight:'800'},muted:{color:'#a5c4bd',fontSize:13},wallet:{color:'#ffe6a2',fontWeight:'800',fontSize:20},scene:{backgroundColor:'#47777c',borderRadius:20,overflow:'hidden',position:'relative'},moon:{position:'absolute',top:20,right:34,width:54,height:54,borderRadius:27,backgroundColor:'#fff4c7'},hill:{position:'absolute',left:-25,right:-20,top:72,height:135,backgroundColor:'#26505d',borderTopLeftRadius:100,borderTopRightRadius:70,transform:[{rotate:'-5deg'}]},water:{position:'absolute',left:0,right:0,bottom:0,height:'43%',backgroundColor:'#1c4f63',borderTopWidth:2,borderTopColor:'#70a6a5'},dock:{position:'absolute',bottom:0,left:0,width:'34%',height:40,backgroundColor:'#635440',borderTopColor:'#ad8a61',borderTopWidth:4},line:{position:'absolute',left:'26%',top:'43%',width:'43%',height:'30%',borderTopWidth:1,borderRightWidth:1,borderTopRightRadius:90,borderColor:'#dfd5a7'},bobber:{position:'absolute',left:'66%',top:'72%',width:15,height:15,borderRadius:8,backgroundColor:'#ee8060',borderWidth:3,borderColor:'#ffdf9f'},bite:{backgroundColor:'#fff7ae',borderColor:'#fff',borderWidth:4,transform:[{scale:1.55}]},sceneLabel:{position:'absolute',top:12,left:12,color:'#e9f7ef',fontSize:11,letterSpacing:1},center:{textAlign:'center',color:'#dbeedb',fontSize:14},panel:{borderWidth:1,borderColor:'#466966',backgroundColor:'#183944',borderRadius:18,padding:14,gap:10},heading:{fontSize:18,fontWeight:'800',color:'#e5f4eb'},button:{padding:14,borderRadius:12,backgroundColor:'#aee4c3',alignItems:'center',justifyContent:'center',minHeight:48},small:{minHeight:38,padding:9},buttonText:{color:'#12352d',fontWeight:'800',textAlign:'center'},disabled:{opacity:.45},error:{color:'#ffd5bc',backgroundColor:'#603d3c',padding:10,borderRadius:10},progress:{height:8,borderRadius:6,backgroundColor:'#2f5458',overflow:'hidden'},fill:{height:8,backgroundColor:'#b3e8a9'},tabs:{flexDirection:'row',gap:5},tab:{flex:1,backgroundColor:'#2b5157',padding:9,borderRadius:9},active:{backgroundColor:'#466f62'},tabText:{textAlign:'center',color:'#e7f5e8',fontSize:12,fontWeight:'700'},item:{flexDirection:'row',alignItems:'center',gap:9,justifyContent:'space-between',paddingVertical:9,borderBottomWidth:1,borderBottomColor:'#36535b'},emoji:{fontSize:24},label:{fontWeight:'700',color:'#e8f4e9'}});
