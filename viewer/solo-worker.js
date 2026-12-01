// Search the ENABLE dictionary on a worker so the board stays responsive.
importScripts('tiles.js');
let dictionary, trie;
async function loadDictionary(){
  const response=await fetch('enable1.txt');
  if(!response.ok)throw Error('The dictionary could not be loaded. Please try again.');
  const words=(await response.text()).trim().toUpperCase().split(/\s+/).filter(w=>w.length>=2&&w.length<=15);
  dictionary=new Set(words);
  trie={};
  for(const word of words){
    let node=trie;
    for(const ch of word)node=node[ch]??={};
    node.end=true;
  }
}
function next(cell,step){
  const dest=cell+step;
  return dest<0||dest>=225||(Math.abs(step)===1&&Math.floor(dest/15)!==Math.floor(cell/15))?-1:dest;
}
function search({board,rack,word,start,direction}){
  if(word&&!dictionary.has(word))throw Error(word+' is outside the ENABLE word list.');
  const opening=board.every(ch=>!ch), best=new Map();
  const held={};
  for(const ch of rack)held[ch]=(held[ch]||0)+1;
  const plain=ch=>ch===ch.toLowerCase()?0:values[ch];
  for(const step of [1,15]){
    if(start!=null && direction!==step)continue;
    const cross=step===1?15:1;
    const info=board.map((ch,pos)=>{
      let left='',right='';
      for(let c=next(pos,-cross);c>=0&&board[c];c=next(c,-cross))left=board[c]+left;
      for(let c=next(pos,cross);c>=0&&board[c];c=next(c,cross))right+=board[c];
      const letters=left+right;
      const p=premium.get(pos);
      const valid=letters?new Set([...'ABCDEFGHIJKLMNOPQRSTUVWXYZ'].filter(l=>dictionary.has((left+l+right).toUpperCase()))):null;
      return {valid,crossScore:[...letters].reduce((n,l)=>n+plain(l),0),lm:p==='DL'?2:p==='TL'?3:1,wm:p==='DW'?2:p==='TW'?3:1};
    });
    for(let origin=0;origin<225;origin++){
      if(start!=null&&origin!==start||board[next(origin,-step)])continue;
      let reachable=false,empty=0;
      for(let c=origin;c>=0;c=next(c,step)){
        if(!board[c]&&++empty>rack.length)break;
        if(board[c]||info[c].valid||opening&&c===112){reachable=true;break;}
      }
      if(!reachable)continue;
      const placed=[];
      function visit(pos,node,spelling,main,mult,extra,joined){
        if(node.end&&placed.length&&joined&&!board[pos]&&(!word||spelling===word)){
          const points=main*mult+extra+(placed.length===7?50:0);
          if(!best.has(spelling)||points>best.get(spelling).points)
            best.set(spelling,{word:spelling,start:origin,step,points,tiles:placed.slice()});
        }
        if(pos<0||word&&spelling.length>=word.length)return;
        const dest=next(pos,step),target=word?.[spelling.length];
        if(board[pos]){
          const l=board[pos].toUpperCase();
          if(node[l]&&(!target||l===target))visit(dest,node[l],spelling+l,main+plain(board[pos]),mult,extra,true);
          return;
        }
        const {valid,crossScore,lm,wm}=info[pos];
        for(const tile of Object.keys(held)){
          if(!held[tile])continue;
          const letters=tile==='?'?(target?[target]:Object.keys(node)): [tile];
          for(const l of letters){
            if(l==='end'||!node[l]||target&&target!==l||valid&&!valid.has(l))continue;
            const score=values[tile]*lm;
            placed.push([pos,tile==='?'?l.toLowerCase():l]);held[tile]--;
            visit(dest,node[l],spelling+l,main+score,mult*wm,extra+(valid?(crossScore+score)*wm:0),joined||!!valid||opening&&pos===112);
            held[tile]++;placed.pop();
          }
        }
      }
      visit(origin,trie,'',0,1,0,false);
    }
  }
  return [...best.values()].sort((a,b)=>b.points-a.points||a.word.localeCompare(b.word)).slice(0,5);
}
let ready;
onmessage=async ({data})=>{
  try{
    await (ready??=loadDictionary().catch(err=>{ready=null;throw err;}));
    postMessage({id:data.id,moves:search(data)});
  }catch(err){postMessage({id:data.id,error:err.message});}
};
