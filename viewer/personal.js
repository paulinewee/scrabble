'use strict';
const personalGame=(()=>{
  const counts=[9,2,2,4,12,2,3,2,9,1,1,4,2,6,8,2,1,6,4,6,4,2,2,1,2,1,2];
  const storage='solo-scrabble-player-v1';
  let game,worker,request=0,busy=false,start=null;
  const squareName=i=>String.fromCharCode(65+Math.floor(i/15))+(i%15+1);
  function shuffle(tiles){
    for(let i=tiles.length-1;i>0;i--){
      const j=Math.floor(Math.random()*(i+1));
      [tiles[i],tiles[j]]=[tiles[j],tiles[i]];
    }
  }
  function fresh(mode){
    const bag=[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ?'].flatMap((ch,i)=>Array(counts[i]).fill(ch));
    shuffle(bag);
    return {mode,bag,rack:bag.splice(-7),board:Array(225).fill(''),score:0,turn:1,scoreless:0,last:'Opening move must cover the center star.',recent:[],end:''};
  }
  function save(){try{localStorage.setItem(storage,JSON.stringify(game));}catch{}}
  function message(msg,error=false){text('solo-message',msg);$('solo-message').classList.toggle('error',error);}
  function cancel(){request++;if(worker)worker.terminate();worker=null;busy=false;}
  function render(){
    const guided=game.mode==='guided';
    $('solo-mode').value=game.mode;
    text('solo-score',game.score+' points');text('solo-count',(game.end?'Game over':'Turn '+game.turn)+' · '+game.bag.length+' tiles in the bag');
    text('solo-last',game.last);
    $('solo-rack').replaceChildren(...game.rack.map((ch,i)=>tileFace(ch,i)));
    $('solo-rack').setAttribute('aria-label','Rack: '+game.rack.join(' '));
    $('solo-form').hidden=guided;$('solo-guidance').hidden=!guided;$('solo-actions').hidden=!!game.end;
    $('solo-position').textContent=start===null?'Auto-place finds the best square for your word. Select a board square to place it yourself.':'Start at '+squareName(start);
    document.querySelector('.solo-position-controls').hidden=start===null;
    $('solo-exchange').querySelector('button').disabled=game.bag.length<7||busy;
    $('solo-trade').disabled=game.bag.length<7||busy;
    $('solo-pass').disabled=busy;$('solo-form').querySelector('button').disabled=busy;
    const cells=game.board.map((ch,i)=>{
      const coord=squareName(i),p=premium.get(i)||'';
      const cell=el('button',i===112?'★':p,'square');
      if(p)cell.classList.add(p);
      if(ch){const face=tileFace(ch,i);if(game.recent.includes(i))face.classList.add('fresh');cell.replaceChildren(face);}
      cell.disabled=guided||!!game.end||busy;
      cell.setAttribute('aria-label',coord+' '+(ch||p||'plain square'));
      cell.setAttribute('aria-pressed',String(i===start));
      cell.title=coord+' '+(ch||p);
      cell.onclick=()=>{start=i;render();$('solo-word').focus();};
      return cell;
    });
    $('solo-board').replaceChildren(...cells);
  }
  function finishTurn(last,points){
    game.last=last;
    game.turn++;game.score+=points;game.scoreless=points?0:game.scoreless+1;
    game.end=!game.rack.length?'You used all 100 tiles!':game.scoreless>=6?'Game over after six scoreless turns.':'';
    start=null;$('solo-word').value='';$('solo-trade').value='';
    save();update();
  }
  function place(move){
    for(const [i,ch] of move.tiles){
      game.board[i]=ch;const tile=ch===ch.toLowerCase()?'?':ch;
      game.rack.splice(game.rack.indexOf(tile),1);
    }
    game.recent=move.tiles.map(([i])=>i);
    while(game.rack.length<7&&game.bag.length)game.rack.push(game.bag.pop());
    finishTurn(move.word+' · '+squareName(move.start)+' '+(move.step===1?'across':'down')+' · +'+move.points,move.points);
  }
  function search(word){
    const id=++request;
    busy=true;render();message(word?'Checking your word…':'Finding the best moves…');
    function fail(msg){busy=false;render();message(msg,true);}
    try{
      worker??=new Worker('solo-worker.js');
      worker.onerror=()=>{if(id!==request)return;cancel();fail('The referee could not load. Switch modes or try your word again.');};
      worker.onmessage=({data})=>{
        if(data.id!==request)return;
        busy=false;
        if(data.error){fail(data.error);return;}
        const moves=data.moves;
        if(word){
          if(moves.length)place(moves[0]);
          else fail(start===null?'That word has no legal placement with this rack.':'That placement does not fit. Try Auto-place or another word.');
          return;
        }
        if(!moves.length&&game.bag.length<7){game.end='Game over. No legal placement or exchange remains.';save();}
        render();message(game.end||(!moves.length?'No legal placement. You can exchange tiles.':''));
        $('solo-choices').replaceChildren(...moves.map(move=>{
          const btn=el('button'),name=el('span',move.word);
          name.append(el('small',squareName(move.start)+' '+(move.step===1?'across':'down')));
          btn.append(name,el('b','+'+move.points));btn.onclick=()=>place(move);return btn;
        }));
      };
      worker.postMessage({id,board:game.board,rack:game.rack,word,start:word?start:null,direction:$('solo-direction').value==='Across'?1:15});
    }catch{fail('The referee could not start. Please reload the page.');}
  }
  function update(){
    $('solo-choices').replaceChildren();message(game.end);render();
    if(!game.end&&(game.mode==='guided'||game.bag.length<7))search(null);
  }
  return ()=>{
    if(game)return;
    try{const saved=JSON.parse(localStorage.getItem(storage));if(saved?.board?.length===225&&Array.isArray(saved.rack)&&Array.isArray(saved.bag))game=saved;}catch{}
    game??=fresh('open');
    $('solo-mode').onchange=e=>{cancel();game.mode=e.target.value;start=null;save();update();};
    $('solo-reset').onclick=()=>{if(!game.end&&game.turn>1&&!confirm('Start a new game and replace this board?'))return;cancel();start=null;game=fresh(game.mode);$('solo-word').value='';$('solo-trade').value='';save();update();};
    $('solo-auto').onclick=()=>{start=null;render();$('solo-word').focus();};
    $('solo-form').onsubmit=e=>{e.preventDefault();if(busy||game.end)return;const word=$('solo-word').value.trim().toUpperCase();if(!/^[A-Z]{2,15}$/.test(word)){message('Enter a word of 2 to 15 letters.',true);return;}search(word);};
    $('solo-pass').onclick=()=>{if(busy||game.end)return;game.recent=[];finishTurn('Passed this turn.',0);};
    $('solo-exchange').onsubmit=e=>{
      e.preventDefault();if(busy||game.end)return;
      const letters=$('solo-trade').value.trim().toUpperCase(),kept=game.rack.slice();
      if(!/^[A-Z?]{1,7}$/.test(letters)||game.bag.length<7){message('Trade 1–7 rack letters while at least seven tiles remain in the bag.',true);return;}
      for(const ch of letters){const i=kept.indexOf(ch);if(i<0){message('You can only trade tiles on your rack.',true);return;}kept.splice(i,1);}
      game.rack=kept.concat(game.bag.splice(-letters.length));game.bag.push(...letters);shuffle(game.bag);
      game.recent=[];finishTurn('Exchanged '+letters+'.',0);
    };
    save();update();
  };
})();
function openPersonalGame(){personalGame();}
