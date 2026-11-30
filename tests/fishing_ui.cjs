'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('static/fishing.js','utf8');
const root={innerHTML:'',querySelector(){return null;},querySelectorAll(){return [];},closest(){return null;}};
const ctx={document:{hidden:false,getElementById:()=>root,addEventListener(){}},
 state:{user:{id:7,is_admin:false},tab:'fishing'},esc:String,Date,Math,Number,clearInterval,setInterval};
vm.createContext(ctx);vm.runInContext(source,ctx);
const fixture={skin:'original',skin_color:'#ee8060',skins:[{id:'original',name:'Phao cổ điển',price:0,unlock:1,color:'#ee8060',description:'Cơ bản'},{id:'mint',name:'Phao bạc hà',price:90,unlock:1,color:'#83dfbd',description:'Xanh'}],owned_skins:['original'],shop_receipts:[],market:[{id:'village',name:'Đơn hàng làng chài',unlock:1,fish_id:'minnow',quantity:5,reward:55,available:1,ready:false,complete:false}],bosses:[{id:'crystal',name:'Hộ vệ pha lê',unlock:6,species:6,reward:250,ready:false,complete:false}],mastery:[{id:'quiet',name:'Hồ Tĩnh Lặng',progress:1,target:13,reward:325,ready:false,claimed:false}],coins:200,level:2,caught:1,bag:{minnow:1},collection:{minnow:1},cast:null,
 lake:'quiet',lakes:[{id:'quiet',name:'Hồ Tĩnh Lặng',unlock:1,description:'Hồ đầu tiên'}],streak:1,best_streak:1,
 weather:{id:'clear',name:'Trời trong',description:'Cân bằng'},bait:'classic',baits:[{id:'classic',name:'Mồi cổ điển',price:0,unlock:1,description:'Cơ bản'}],owned_baits:['classic'],
 gear:'basic',gear_catalog:[{id:'basic',name:'Dây cơ bản',price:0,unlock:1,description:'Khởi đầu'},{id:'float',name:'Phao nhạy',price:100,unlock:2,description:'450 ms'}],owned_gear:['basic'],relaxed:true,
 records:{minnow:200},perfect_count:1,achievements:[{id:'first',name:'Cá đầu tiên',target:1,reward:20,progress:1,ready:true,claimed:false}],
 weekly:[{id:'perfect',name:'5 lượt kéo hoàn hảo',target:5,reward:75,progress:5,ready:true,claimed:false,period:'2026-11-23'}],
 aquarium:{fish:['minnow'],theme:'river',capacity:3,themes:[{id:'river',name:'Vườn thủy sinh',unlock:1}]},journal:[{fish_id:'minnow',grams:200,at:1795900000000,lake:'quiet',perfect:true}],daily:{caught:1,target:10,reward:100,claimed:false},
 fish:[{id:'minnow',name:'Cá lòng tong',rarity:'common',value:8,unlock:1,emoji:'🐟',chance:100}],rods:[{level:1,name:'Cần tre',price:0},{level:2,name:'Cần gỗ',price:60,window_bonus_ms:120,tension_penalty:38}]};
ctx.fixture=fixture;
vm.runInContext("fishingView.data=fixture; fishingView.owner=7; fishingView.section='shop'; renderFishing()",ctx);
assert(root.innerHTML.includes('Phao nhạy'));
assert(root.innerHTML.includes('data-gear="float"'));
assert(root.innerHTML.includes('Thư giãn: bật'));
vm.runInContext("fishingView.section='awards'; renderFishing()",ctx);
assert(root.innerHTML.includes('data-period="2026-11-23"'));
assert(root.innerHTML.includes('data-achievement="first"'));
vm.runInContext("fishingView.section='journal'; renderFishing()",ctx);
assert(root.innerHTML.includes('Cá lòng tong')&&root.innerHTML.includes('0.20 kg'));
assert.equal(vm.runInContext("fishingPhase({cast:{stage:'fight',bite_at:100,expires_at:300}},99)",ctx),'fight_wait');
assert.equal(vm.runInContext("fishingPhase({cast:{stage:'fight',bite_at:100,expires_at:300}},100)",ctx),'fight_pull');
console.log('Fishing web render, equipment, weekly claim, journal, relaxed mode and fight phase: PASS');

vm.runInContext("fishingView.section='aquarium'; renderFishing()",ctx);
assert(root.innerHTML.includes('tank-swimmer-0')&&root.innerHTML.includes('data-displayed="false"'));
assert(root.innerHTML.includes('1/3'));
console.log('Aquarium render and display controls: PASS');

vm.runInContext("fishingView.section='boss'; renderFishing()",ctx);
assert(root.innerHTML.includes('Hộ vệ pha lê')&&root.innerHTML.includes('data-boss="crystal"')&&root.innerHTML.includes('data-fish-action="mastery"'));
assert(source.includes('requestAnimationFrame(frame)')&&source.includes('cancelAnimationFrame(fishingView.timer)')&&source.includes("meter.style.transform='scaleX("));
console.log('Boss, mastery and refresh-aligned clock: PASS');

vm.runInContext("fishingView.section='shop'; fishingView.shopTab='skin'; renderFishing()",ctx);
assert(root.innerHTML.includes('Phao bạc hà')&&root.innerHTML.includes('data-skin="mint"')&&!root.innerHTML.includes('Phao nhạy'));
vm.runInContext("fishingView.shopTab='market'; renderFishing()",ctx);
assert(root.innerHTML.includes('Đơn hàng làng chài')&&root.innerHTML.includes('data-order="village"'));
vm.runInContext("fishingView.shopTab='receipts'; renderFishing()",ctx);
assert(root.innerHTML.includes('Chưa có giao dịch.'));
console.log('Shop categories, cosmetic purchase, market and receipts: PASS');

vm.runInContext("fishingView.section='collection'; fishingView.collectionFilter='missing'; renderFishing()",ctx);
assert(root.innerHTML.includes('Không có loài phù hợp bộ lọc.'));
vm.runInContext("fishingView.collectionFilter='seen'; renderFishing()",ctx);
assert(root.innerHTML.includes('Cá lòng tong'));
assert(root.innerHTML.indexOf('data-fish-play')<root.innerHTML.indexOf('class="fish-fight"'));
assert(source.includes("fresh=await api('/api/fishing')"));

fixture.styles=[{id:'classic',name:'Cân bằng',unlock:1,description:'Tiêu chuẩn'},{id:'trophy',name:'Săn cá quý',unlock:4}];
fixture.style='classic';
const offer={id:'survey',lake:'quiet',name:'Khảo sát hệ cá',target:4,reward:95,description:'Câu 4 loài khác nhau'};
fixture.expedition={offers:[offer],period:'2026-11-23',active:null};
fixture.cast={stage:'fight',target:4,progress:2,tension:55,can_power:false,can_slacken:true};
vm.runInContext("fishingView.section='expedition'; renderFishing()",ctx);
assert.match(root.innerHTML,/data-style="trophy"[^>]+data-locked="true"/);
assert.match(root.innerHTML,/data-fish-action="expedition\/start"[^>]+data-lake="quiet"/);
assert.match(root.innerHTML,/data-fish-move="power"/);
assert.match(root.innerHTML,/data-fish-move="slack"/);
fixture.expedition.active={...offer,progress:4,token:'expedition-token'};
vm.runInContext('renderFishing()',ctx);
assert.match(root.innerHTML,/data-fish-action="expedition\/claim" data-token="expedition-token"/);
console.log('Fishing styles, tactical reel controls and expedition rewards: PASS');

fixture.water={spot:'reed',depth:'bottom',spots:[
 {id:'reed',name:'Bờ lau',cue:'Bọt khí nổi sát bờ'},
 {id:'edge',name:'Rìa dòng chảy',cue:'Gợn nước chạy chéo'}
],depths:[{id:'surface',name:'Tầng mặt',cue:'Ánh vảy'}, {id:'bottom',name:'Tầng đáy',cue:'Cá lục bùn'}]};
fixture.cast.behavior={id:'dash',name:'Lao ngang',hint:'Kéo thường khi vào vùng xanh',power_cost:null};
vm.runInContext('renderFishing()',ctx);
assert.match(root.innerHTML,/data-spot="reed" data-depth="bottom"[^>]+aria-pressed="true"/);
assert.match(root.innerHTML,/data-spot="edge" data-depth="bottom"[^>]+aria-pressed="false"/);
assert.match(root.innerHTML,/fish-water-marker[^>]+data-selected="true"/);
assert.match(root.innerHTML,/data-pattern="dash"[^>]*><b>Lao ngang/);
assert.match(root.innerHTML,/Không thể kéo mạnh khi cá lao ngang/);
console.log('Lake clues, selected depth, map markers and fight behavior: PASS');

fixture.water={
 spot:'rapid',depth:'surface',
 current:{id:'high',name:'Dòng dâng',next_name:'Dòng êm',ends_at:1800000000000},
 spots:[{id:'eddy',name:'Vũng sau đá',cue:'Bọt xoay',pressure:0},{id:'rapid',name:'Luồng nước xiết',cue:'Vệt bọt trắng',pressure:13}],
 depths:[{id:'surface',name:'Tầng mặt',cue:'Dây chịu trọn sức dòng'}]
};
fixture.cast.behavior={id:'dive',name:'Lặn sâu',hint:'Cá đang ghì dây',normal_relief:0,power_cost:58};
fixture.cast.current={name:'Dòng dâng',pressure:13};
vm.runInContext('renderFishing()',ctx);
assert.match(root.innerHTML,/class="fish-current"><b>Dòng dâng/);
assert.match(root.innerHTML,/Tiếp theo Dòng êm lúc/);
assert.match(root.innerHTML,/Sức ghì 0 · Nước lặng/);
assert.match(root.innerHTML,/Sức ghì 13 · Khung kéo hẹp hơn/);
assert.match(root.innerHTML,/Sức ghì 13 · Kéo thường giữ nguyên độ căng/);
assert.match(root.innerHTML,/Kéo mạnh thêm 58 điểm căng/);
console.log('Stream forecast and pressure cues: PASS');

fixture.research={studied:0,total:40,notes:{},milestones:[{target:3,reward:70,ready:false,claimed:false}]};
vm.runInContext("fishingView.section='research'; renderFishing()",ctx);
assert.match(root.innerHTML,/data-fish-tab="research" aria-pressed="true"/);
assert.match(root.innerHTML,/data-fish-action="research\/release" data-fish-id="minnow"/);
assert.match(root.innerHTML,/data-fish-action="research\/claim" data-target="3" disabled/);
fixture.research.studied=1;
fixture.research.notes.minnow={habitats:['quiet'],opening:'Đổi hướng',sites:[{lake:'quiet',spots:['Bờ lau'],depths:['Tầng mặt']}]};
vm.runInContext('renderFishing()',ctx);
assert.match(root.innerHTML,/Hồ Tĩnh Lặng · Bờ lau · Tầng mặt/);
assert.match(root.innerHTML,/Phản ứng mở đầu khi đọc nước: Đổi hướng/);
assert.doesNotMatch(root.innerHTML,/data-fish-action="research\/release"/);
console.log('Research release, field notes and milestone controls: PASS');
