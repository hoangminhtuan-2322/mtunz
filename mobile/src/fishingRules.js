'use strict';
function fishingPhase(data,now){
  if(!data?.cast||now>data.cast.expires_at)return 'idle';
  if(data.cast.stage==='fight')return now<data.cast.bite_at?'fight_wait':'fight_pull';
  return now<data.cast.bite_at?'wait':'bite';
}
module.exports={fishingPhase};
