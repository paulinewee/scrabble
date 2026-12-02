'use strict';
const staticSite=document.documentElement.hasAttribute('data-snapshot');
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
const text = (id, value) => { $(id).textContent = value; };
const experiments = {
  permissive:{name:'Three open-weight models play multiple-choice Scrabble, better',question:'Three open-weight models play multiple-choice Scrabble, better',
    setup:['In this experiment, the referee finds legal words, works out where they fit on the board and offers the models a list of moves to choose from. I wanted to see how well the models could choose a move after all 15 games in the previous experiment stopped early when the models had to come up with their own words.',
      ['I gave Inkling 2 Small, Inkling 2 Mini and DeepSeek V4.1 Flash the same five tile orders again. ', el('strong','This time, the referee offered up to seven legal moves each turn.'), ' It showed how many points each move would earn and which letters the model would keep. The model could pick a number, name a listed word or rank its favorites.'],
      'The replay shows the choices on each turn, which move went on the board and who picked it.'],
    method:['The referee calculates each listed move’s score. DeepSeek replayed the five games under a stricter rule: it had to choose a number every turn, even when only one move was available. The two Inkling rows retain their original games.',
      'Once the bag is empty, the referee looks for moves that lead to an empty rack. A game can still end with stranded tiles. A reply cut off mid-answer is recorded as an interruption.',
      'The results report assisted game scores and tiles placed. Each replay identifies who chose the move, so you can see how much of the game the model played itself.']},
  catalog:{name:'Three open-weight models play open-ended Scrabble, badly',question:'Three open-weight models play open-ended Scrabble, badly',
    setup:['Once I had seen how the first six models played, I wanted to try models I could train myself. Could it learn to beat the greedy player over a whole game?',
      'First I needed to see how these models played before training. I had Inkling 2 Small, Inkling 2 Mini and DeepSeek V4.1 Flash each play five games of solo Scrabble. I used the same five tile orders as before so I could compare their scores with the first six models and the greedy player.',
      'Each model chooses its own word. It may choose the starting square and direction too. If it names only the word, the game finds the highest-scoring legal place for that word. The goal is to score as many points as possible by the end of the game.'],
    method:['The game gives each model seven letters and draws replacements after a play. Players can skip a turn or trade letters.',
      'After an illegal move, the game explains the problem and allows two more tries without suggesting words. Six scoreless turns in a row end the game.',
      'Each model may use up to 32,768 output tokens per reply and 200,000 per game. We record its points at a normal finish and count how many tiles it placed.']},
  ranked:{name:'Six models can give backup words',question:'Can all six models finish if they can give backup moves?',
    setup:['Claude Opus 5.5, GPT-6 Astra, Gemini 3.1 Pro, GPT-6.1 Sol, Kimi K3 and GLM 5.3 each play one full game. Every player draws the same starting letters as in game 1 of the previous six-model experiment.',
      'Each player can send one, two or three moves, with its favorite first. The game tries them in that order and plays the first one the rules allow. A model can choose a word and a square, or ask the game to find the best square for its word. The game supplies no words.'],
    method:['Eight of the previous 30 games stopped when a single reply reached its length limit. Four more stopped at the allowance for the whole game.',
      'This time a reply can use up to 12,000 tokens and a game can use up to 120,000 output tokens. Tokens are the pieces of text the platform counts, including internal model work when billed.',
      'If all proposed moves fail, the model sees the reasons and can try again twice. The final score counts at a normal end, including a game that stalls. We also report whether the model placed all 100 tiles.',
      'Repeating one bag tests whether this setup works. It gives us one score per player.']},
  open: {name:'Six models play open-ended Scrabble',question:'Six models play open-ended Scrabble',
    setup:['I started with a question: can a model score more over a whole game of solo Scrabble than a player who always picks the highest-scoring move available right now? I call that strategy “greedy.” Imagine you can earn four extra points by using your S now. Would you keep it if you thought you could earn more by turning a word into a plural later?',
      'To find out, I had Claude Opus 5.5, GPT-6 Astra, Gemini 3.1 Pro, GPT-6.1 Sol, Kimi K3 and GLM 5.3 each play solo Scrabble five times. I had the greedy computer player play the same five games and compared their final scores.',
      'For game 1, I shuffle 100 tiles once and give every model its own copy of that order. They all draw the same first seven letters. From there, a model that uses four tiles draws four replacements, while a model that uses two draws only two. I use a different starting order for each of the other four games.',
      'On each turn the model names the word it wants to play. It can also say exactly where to put it. If it gives only the word, the game searches the board for the place where that word earns the most points. The game never suggests a word in this experiment.'],
    method:['A model may trade letters or skip a turn. If it tries a move the rules forbid, the game tells it what went wrong and gives it two more tries.',
      'We record how many points the model earned and how many of its 100 tiles it used. Six turns in a row without scoring end a stalled game. A model can also run out of its allowance for reading and writing messages; in that case you can watch the moves it made, but we leave its final score blank.',
      'The greedy computer player searches the whole game dictionary on every turn to find its highest-scoring move.']},
  full: {name:'Qwen plays until it uses its tiles',question:'Can Qwen use all 100 tiles in a single game?',
    setup:['Qwen 3.6 35B is the AI player. I give it an empty board and seven letters. Each turn, the game shows Qwen several words it can legally play, where each word would go, and how many points it would earn. Qwen picks one.',
      'The board stays in place for the whole game. If Qwen uses three letters, it keeps its other four and draws three more. Even after the bag empties, Qwen keeps playing until it uses the letters it is holding or gets stuck. I give a second computer player the same starting order of tiles. That player always picks the move worth the most points this turn.'],
    method:['Once Qwen can see all the letters it has left, the game checks whether a move leaves a way to play every remaining tile. When it finds such moves, it offers those choices.',
      'The other computer player gets the same help. I compare their final scores and check whether either player used all 100 tiles.']},
  menu: {name:'Qwen chooses from suggested moves',question:'What happens if Qwen can focus on choosing a move?',
    setup:['In the first experiment, Qwen often lost a turn because it wrote a word or a position the game could not accept. Here I give Qwen a numbered list of moves that the game has already checked. Its job is to choose the one that will help it score the most points by the end.',
      'Suppose one choice scores 24 points and uses an S. Another scores 20 and lets Qwen keep the S. Qwen can take fewer points today if it thinks it can use that S to make a better word later. A second computer player always takes the highest score available right now. I call that rule “greedy.”',
      'Each player gets eight turns per game. In the first three games, I reuse the starting tile orders from Qwen’s first experiment. In the next six, I give both players tile orders Qwen has never played in these tests. Those six games give us a fairer test of whether Qwen’s choices help.'],
    method:['For each move, both players can see the board, their seven letters, the points each choice earns and the letters they would keep. Neither player can see the next draw.',
      'I add up the points each player earns in games 4 through 9 and compare the two totals.',
      'The first attempt stopped before Qwen made a move because I allowed too little space for its answer. I raised that limit for the second attempt.']},
  free: {name:'Qwen tries writing its own moves',question:'Can Qwen play Scrabble by sending written instructions?',
    setup:['I started with one AI model called Qwen 3.6 35B. I gave it an empty Scrabble board and seven letters. To make a move, Qwen had to tell the game three things: which word to spell, which square to start on, and whether to write the word across or down.',
      'Here’s what happened on its very first turn. Qwen wrote “G8 ZOO.” It gave a square and a word but left out the direction. The game asked Qwen to try again and showed it a few moves it could make. Qwen chose ZONE across, and the game gave it 26 points.',
      'I let Qwen take eight turns on that same board. Then I cleared the board, shuffled the letters in a different order and started another game. Qwen played three games in all. After the first and second games, I asked Qwen to write itself one piece of advice and showed it that advice the next time it played.'],
    method:['If Qwen sent two moves in a row that the game could not accept, it earned zero points for that turn and play continued.',
      'For comparison, I also ran a simple computer player that searched for words two to four letters long and always chose the one worth the most points immediately.']}
};
experiments.extended={...experiments.catalog,name:'Independent play · larger limits',question:'Can larger limits help the models finish?',method:[...experiments.catalog.method.slice(0,2),'Each model may use up to 65,536 output tokens per reply and 512,000 per game.']};
experiments.everyone={name:'Everyone plays multiple-choice Scrabble',question:'Everyone plays multiple-choice Scrabble',
  setup:['My first nine players were Gemini 3.1 Pro, GPT-6 Astra, GPT-6.1 Sol, Qwen 3.6 35B, Inkling 2 Mini, Inkling 2 Small, Kimi K3, Claude Opus 5.5 and GLM 5.3.',
    'I added Jev 1.14 to see how its choices stack up against those nine models and a greedy computer player. Jev picks a move by number. Greedy always picks the move on its menu worth the most points this turn. The goal for every player is the highest score at the end of the game.',
    'For each of the five games, everyone gets a copy of the same shuffled bag of 100 tiles. The first seven letters are identical, and replacement tiles come in the same order. If one player uses three tiles and another uses five, they draw the next three and the next five from their own bags, so they reach different points in that order. An exchange reshuffles the remaining tiles in that player’s bag.'],
  method:['Each turn, the referee offers up to seven legal moves. It shows how many points each move would score and which letters would stay on the rack. The player picks a number, even when there is only one option. The referee plays that move and draws replacement tiles.',
    'If a model gives an invalid answer, the referee asks again. A game ends without a final score if the model uses up its reply attempts or its text allowance before it can choose a move.']};
experiments.originalDeepSeek={...experiments.permissive,name:'DeepSeek’s first assisted games',question:'DeepSeek’s first assisted games',
  setup:['These are the five original DeepSeek attempts. Each replay records whether the model or the referee selected the move.']};
experiments.outputBudget={name:'Multiple-choice Scrabble with a visible token budget',question:'How do models play when they can see their remaining output tokens?',
  setup:['Before every reply, the model sees how many output tokens it can use now and how many remain for the whole game. It picks a legal move from the list.'],
  method:['If a reply reaches its output limit, the referee picks one listed move at random. The model chooses again next turn if it has output tokens left. Once the game allowance runs out, the referee draws a random move each remaining turn. Replays identify these moves. The final score includes both kinds of play.']};
experiments.jev={name:'Jev vs greedy',question:'Can Jev beat greedy at solo Scrabble?',
  setup:['Jev 1.14 and the greedy computer each play five games. In each game they start with the same seven letters and draw from the same tile order. Jev picks from up to seven legal moves. Greedy searches the whole dictionary and takes the move that earns the most points immediately.',
    'Compare the two scores in each game column. The total shows who earned more across all five games.'],
  method:['Jev selects a numbered move through Trajectory’s decision interface. The referee places the word and presents the next board. If only one legal move appears, Jev can confirm it or request the list again. The scoreboard counts a final score only when the game ends under its rules.']};
function experimentKey(run){
  if(run.spec.startsWith('solo-scrabble-permissive-full-bag-jev-'))return 'jev';
  if(run.spec==='solo-scrabble-permissive-full-bag-v3')return 'outputBudget';
  if(run.spec==='solo-scrabble-permissive-full-bag-v2'||run.spec.startsWith('solo-scrabble-permissive-full-bag-retry-'))return 'everyone';
  if(run.spec==='solo-scrabble-catalog-full-bag-v2')return 'extended';
  if(run.spec==='solo-scrabble-permissive-full-bag-v1' && run.model==='deepseek-ai/DeepSeek-V4.1-Flash')return 'originalDeepSeek';
  if(run.spec.startsWith('solo-scrabble-permissive-full-bag'))return 'permissive';
  if(run.spec.startsWith('solo-scrabble-catalog-full-bag'))return 'catalog';
  if(run.spec.startsWith('solo-scrabble-ranked'))return 'ranked';
  if(run.spec.startsWith('solo-scrabble-open-full-bag'))return 'open';
  if(run.spec.startsWith('solo-scrabble-full-bag'))return 'full';
  if(run.spec.startsWith('solo-scrabble-legal-strategy'))return 'menu';
  if(run.spec==='solo-scrabble-sequential-8turn-v1')return 'free';
  return run.spec;
}
function experiment(run){return experiments[experimentKey(run)]||{name:run.name,question:run.name,setup:run.spec,method:['See the recorded turns for the rules and scoring used in this run.']};}
const multi = key => ['open','ranked','catalog','extended','jev','outputBudget','everyone','permissive','originalDeepSeek'].includes(key);
const gameCount = key => key==='ranked'?1:5;
const isRetry = run => run.spec.includes('-full-bag-retry-')||(run.spec.startsWith('solo-scrabble-permissive-full-bag-jev-') && run.spec.includes('-retry-'));
const replayBags = run => isRetry(run)?run.spec.split('-games-')[1].split('-').map(Number):Array.from({length:gameCount(experimentKey(run))},(_,i)=>i+1);
function runName(run){
  if(isRetry(run))return shortModel(run)+' · Retry';
  if(multi(experimentKey(run)))return shortModel(run);
  return ({'solo-scrabble-full-bag-v1':'Full-bag trial','solo-scrabble-legal-strategy-v2':'First attempt',
    'solo-scrabble-legal-strategy-v2-1':'Revised reply format','solo-scrabble-sequential-8turn-v1':'Initial pilot'})[run.spec]||run.name;
}
const statusOf = run => run.members&&['completed','failed','cancelled'].includes(run.status)&&run.points==null?'finished, some games stopped early':run.ending==='TRUNCATION' ? 'stopped at the answer limit' : run.ending && run.ending!=='ENV_DONE' ? run.ending.toLowerCase() : run.status;
const modelNames={'typesafe/jev-1.14':'Jev 1.14','thinkingmachines/Inkling-2-Small':'Inkling 2 Small','thinkingmachines/Inkling-2-Mini':'Inkling 2 Mini','deepseek-ai/DeepSeek-V4.1-Flash':'DeepSeek V4.1 Flash','local/greedy':'Greedy computer player','openai/gpt-6-astra':'GPT-6 Astra','openai/gpt-6.1-sol':'GPT-6.1 Sol','anthropic/claude-opus-5.5':'Claude Opus 5.5','google/gemini-3.1-pro-preview':'Gemini 3.1 Pro','moonshotai/kimi-k3':'Kimi K3','z-ai/glm-5.3':'GLM 5.3','Qwen/Qwen3.6-35B-A3B':'Qwen 3.6 35B'};
const shortModel = run => modelNames[run.model]||(run.model || '').split('/').pop();
const finalCache=new Map();
async function readTrace(id){
  const [replay, conversation]=await Promise.all([get('/api/replay/'+id),get('/api/conversation/'+id)]);
  return {...replay, conversations:conversation.calls.map(call=>({...call,
    messages:call.messages.map(m=>({role:m.role,text:m.instruction==null?m.text:conversation.instructions[m.instruction]}))}))};
}
function groupRuns(raw){
  const out=[], grouped=new Map();
  for(const item of raw){
    if(item.local||!multi(experimentKey(item))){out.push(item);continue;}
    let group=grouped.get(item.run_id);
    if(!group){group={...item,trajectory_id:null,ending:null,recorded:0,points:null,members:[]};grouped.set(item.run_id,group);out.push(group);}
    if(item.trajectory_id){group.members.push(item);group.recorded+=item.recorded||0;}
  }
  for(const group of grouped.values()){
    if(group.members.length===replayBags(group).length&&group.members.every(m=>m.ending==='ENV_DONE'&&m.points!=null))
      group.points=group.members.reduce((a,m)=>a+m.points,0);
  }
  return out;
}
async function readRun(run){
  if(run.local)return get(run.run_id==='local-greedy-menu'?'/api/menu-control':'/api/control');
  if(!run.members)return run.trajectory_id?readTrace(encodeURIComponent(run.trajectory_id)):{turns:[]};
  const parts=await Promise.all(run.members.map(async m=>{
    if(finalCache.has(m.trajectory_id))return finalCache.get(m.trajectory_id);
    const item=await readTrace(encodeURIComponent(m.trajectory_id));
    if(item.ending)finalCache.set(m.trajectory_id,item);
    return item;
  }));
  const turns=parts.flatMap(p=>p.turns||[]).sort((a,b)=>a.game-b.game||a.turn-b.turn);
  const byBag=Object.fromEntries(run.members.map((m,i)=>[m.bag,parts[i]]));
  return {turns,byBag,conversations:parts.flatMap(p=>p.conversations||[]),summary:run.points==null?null:{total:run.points,totals:Array.from({length:Math.max(...run.members.map(m=>m.bag))},(_,i)=>byBag[i+1]?.summary?.total??null)}};
}
function scorecard(peer){
  if(!peer.members||!['open','everyone','jev'].includes(experimentKey(peer))||isRetry(peer))return peer;
  const retries=runs.filter(r=>isRetry(r)&&experimentKey(r)===experimentKey(peer)&&r.model===peer.model);
  if(!retries.length)return peer;
  const confirmed=retries.find(run=>run.run_id==='evr_586af6876a984b56b1399772b1dfe49e' &&
    run.members.length===5 && run.members.every(m=>m.ending==='ENV_DONE' && Number.isFinite(m.points)));
  if(confirmed)return confirmed;
  const members=peer.members.map(m=>{
    if(m.ending==='ENV_DONE')return m;
    const attempts=retries.flatMap(owner=>owner.members.filter(r=>r.bag===m.bag).map(r=>({...r,retry:true,owner})));
    return attempts.find(r=>r.ending==='ENV_DONE'&&Number.isFinite(r.points))||attempts[0]||m;
  });
  const complete=members.length===5&&members.every(m=>m.ending==='ENV_DONE'&&m.points!=null);
  return {...peer,members,points:complete?members.reduce((sum,m)=>sum+m.points,0):null};
}
function rankedScorecard(peer){
  const scores=(peer.members||peer.games||[]).filter(m=>m.ending==='ENV_DONE' && Number.isFinite(m.points))
    .map(m=>m.points).sort((a,b)=>a-b);
  const count=scores.length;
  const average=count?scores.reduce((sum,score)=>sum+score,0)/count:null;
  return {...peer,average,
    standardDeviation:count>1?Math.sqrt(scores.reduce((sum,score)=>sum+(score-average)**2,0)/count):null,
    median:count?(scores[Math.floor((count-1)/2)]+scores[Math.floor(count/2)])/2:null
  };
}
function belongsToComparison(run,key){
  return experimentKey(run)===key || (key==='everyone' && experimentKey(run)==='jev') || (key==='permissive' && experimentKey(run)==='everyone' && run.model==='deepseek-ai/DeepSeek-V4.1-Flash');
}
function comparisonPlayers(key){
  let peers=runs.filter(r=>belongsToComparison(r,key)&&!isRetry(r)&&!(key==='everyone'&&(r.local||r.model==='deepseek-ai/DeepSeek-V4.1-Flash'))).map(scorecard).map(rankedScorecard);
  const greedy=['jev','outputBudget','everyone','permissive','originalDeepSeek'].includes(key)?runs.find(r=>r.run_id===(key==='everyone'?'local-greedy-menu':'local-greedy-open')):null;
  if(greedy)peers.push(rankedScorecard(greedy));
  peers.sort((a,b)=>(b.average??-Infinity)-(a.average??-Infinity)||shortModel(a).localeCompare(shortModel(b)));
  return {peers,greedy};
}
function standings(key){
  const container=$('standings');container.hidden=!multi(key);
  if(container.hidden)return;
  const table=el('table'),head=el('tr');
  table.classList.add('score-standings');
  const gameColumns=['Player','Game 1','Game 2','Game 3','Game 4','Game 5'];
  const gameHeaders=key==='ranked'?['Player','Earlier game','This game','Tiles placed','Backup plays']:
    key==='open'?['Rank',...gameColumns]:gameColumns;
  const columns=[...gameHeaders,'Total','Average','Median'];
  if(key==='everyone'){
    columns.push('Std. dev.');
    table.classList.add('with-deviation');
  }
  columns.forEach(v=>head.append(el('th',v,v==='Player'?'player-column':undefined)));
  table.append(head);
  const {peers,greedy}=comparisonPlayers(key);
  head.children[columns.indexOf('Average')].setAttribute('aria-sort','descending');
  let rank=0;
  for(const [index,peer] of peers.entries()){
    const tr=el('tr');
    if(key==='open'){
      if(peer.average!==peers[index-1]?.average)rank=index+1;
      tr.append(el('td',peer.average==null?'—':rank));
    }
    const nameCell=el('th'),playerButton=el('button',shortModel(peer));
    playerButton.onclick=()=>openInspector(key,peer);nameCell.append(playerButton);tr.append(nameCell);
    if(key==='ranked'){
      const earlier=runs.find(r=>experimentKey(r)==='open' && !isRetry(r) && r.model===peer.model);
      const prior=earlier?.members?.find(m=>m.bag===1);
      const td=el('td');
      if(prior){const previous=el('button',prior.ending==='ENV_DONE'?prior.points:'Stopped early');previous.onclick=()=>openInspector('open',earlier,prior);td.append(previous);}
      tr.append(td);
    }
    for(let i=1;i<=gameCount(key);i++){
      const m=(peer.members||peer.games||[]).find(m=>m.bag===i),td=el('td');
      const caption=m?.ending==='ENV_DONE'&&m.points!=null?m.points:m?.ending?'Stopped early':m?.recorded?(staticSite?'Saved · ':'Live · ')+m.recorded+(m.recorded===1?' turn':' turns'):'—';
      const originalInterrupted=key==='jev'&&!m?.retry&&caption==='Stopped early';
      const markRetry=m?.retry && experimentKey(peer)!=='jev';
      const b=el('button',(originalInterrupted?'Original attempt stopped':String(caption))+(markRetry?'*':''));b.disabled=!m;
      b.setAttribute('aria-label',shortModel(peer)+', bag '+i+', '+caption+(markRetry?', retry':''));
      b.onclick=()=>openInspector(key,m?.owner||peer,m);td.append(b);tr.append(td);
    }
    const member=peer.members?.[0];
    if(key==='ranked')tr.append(el('td',member?.placed??member?.visible_tiles??'—'),el('td',member?.backup_plays??'—'));
    tr.append(el('td',peer.points??'—'),el('td',peer.average==null?'—':Number(peer.average.toFixed(1))),el('td',peer.median??'—'));
    if(key==='everyone')tr.append(el('td',peer.standardDeviation?.toFixed(1)??'—'));
    table.append(tr);
  }
  const hosted=peers.filter(p=>!p.local);
  const all=hosted.flatMap(p=>p.members||[]);
  const scored=all.filter(m=>m.ending==='ENV_DONE'&&m.points!=null);
  const cleared=scored.filter(m=>m.placed===100);
  const interrupted=all.filter(m=>m.ending&&m.ending!=='ENV_DONE');
  const complete=hosted.filter(p=>p.points!=null);
  const report=el('li',scored.length+' of '+(gameCount(key)*hosted.length)+' games have final scores. '+cleared.length+' used all 100 tiles.'+(interrupted.length?' '+interrupted.length+(interrupted.length===1?' game ended':' games ended')+' early without a final score.':''));
  const live=all.filter(m=>!m.ending).length;
  if(live)report.append(' '+live+(live===1?' game is':' games are')+' still in progress.');
  const findings=el('ul');
  findings.append(report);
  const notes=[];
  notes.push(el('p',key==='ranked'?'Total, average and median use the single game in this experiment.':'Average and median use finished games only. Total appears when all five games have final scores.'));
  if(key==='everyone')notes.push(el('p','Std. dev. measures the spread of a player’s finished scores in points. A smaller value means more consistent scores across these games. It appears after two finished games.'));
  if(key==='jev' && scored.length>0 && scored.length<5){
    findings.append(el('li','Jev has finished '+scored.length+' of the five games. “Original attempt stopped” means that game has no score from the corrected runner yet.'));
  }
  if(key==='jev' && scored.length===5 && greedy?.games?.length===5){
    const delta=scored.map(m=>m.points-greedy.games.find(g=>g.bag===m.bag).points);
    const wins=delta.filter(d=>d>0).length,ties=delta.filter(d=>d===0).length;
    const margin=delta.reduce((sum,d)=>sum+d,0);
    findings.append(el('li',`Jev outscored greedy on ${wins} of five matched tile orders and tied on ${ties}. Across the five games, Jev scored ${Math.abs(margin)} points ${margin<0?'fewer than':'more than'} greedy.`));
  }
  if(complete.length&&key!=='jev'){
    const leaders=complete.filter(p=>p.points===complete[0].points);
    findings.append(el('li',(leaders.map(shortModel).join(' and '))+(leaders.length>1?' share':' has')+(key==='ranked'?' the highest finished score so far, ':' the highest five-game total among the models, ')+complete[0].points+' points.'));
  }
  if(greedy){
    notes.push(el('p',key==='everyone'?'Greedy picked the highest-scoring move on the referee’s menu each turn. Ties went to the first move in alphabetical order by its placement command.':'The greedy player used the same five tile orders. On every turn it searched the whole dictionary and took the highest-scoring legal move. The models received a shorter list of legal moves.'));
    for(const player of hosted){
      let games=0,wins=0,difference=0;
      for(const game of player.members||[]){
        const control=greedy.games.find(g=>g.bag===game.bag);
        if(game.ending!=='ENV_DONE'||!Number.isFinite(game.points)||!Number.isFinite(control?.points))continue;
        games++;
        if(game.points>control.points)wins++;
        difference+=game.points-control.points;
      }
      if(games)findings.append(el('li',shortModel(player)+' beat greedy in '+wins+' of '+games+' finished games and '+(difference===0?'tied on total points.':'scored '+Math.abs(difference)+' '+(difference>0?'more':'fewer')+' points across those games.')));
    }
  }
  if(key==='ranked' && hosted.length===6 && all.length===6 && all.every(m=>m.ending)){
    const sum=(numbers)=>numbers.reduce((a,b)=>a+b,0);
    const backupCount=sum(all.map(m=>m.backup_plays||0));
    const earlier=runs.filter(r=>experimentKey(r)==='open'&&!isRetry(r)&&!r.local)
      .map(r=>r.members.find(m=>m.bag===1)).filter(m=>m?.ending==='ENV_DONE'&&m.placed===100).length;
    findings.append(el('li',cleared.length+' players cleared this bag, compared with '+earlier+' on their earlier attempt. The game used a player’s second or third choice on '+backupCount+' turns. We also increased the reply allowance, so one repeat cannot tell us how much each change helped.'));
    const reference=runs.find(r=>r.local&&experimentKey(r)==='open');
    const sameBag=reference?.games?.find(g=>g.bag===1);
    if(sameBag){
      const note=el('li','The greedy computer scored '+sameBag.points+' on these same tiles. It searched the whole game dictionary for the move that paid the most points immediately. ');
      const link=el('button','Watch the greedy game','text-link');link.onclick=()=>select(reference,1);
      note.append(link);findings.append(note);
    }
  }
  if(key==='ranked')notes.push(el('p','The earlier game used the same opening letters. A final score counts when the game reaches a normal ending. Backup plays counts turns when the game used the model’s second or third choice. Select a result to read the choices in order.'));
  if(key==='open' && runs.some(isRetry))notes.push(el('p','The 18 original final scores carry over.'));
  const scroll=el('div',undefined,'standings-scroll');
  scroll.append(table);
  const summary=el('section',undefined,'findings');
  summary.append(el('h2','Findings'),findings,...notes,el('p','Select a player or score for technical details and the replay.'));
  container.replaceChildren(scroll);
  if(peers.some(peer=>experimentKey(peer)!=='jev' && peer.members?.some(game=>game.retry))){
    container.append(el('p',key==='open'?'* This game was retried with the same tile order and a larger reply allowance.':'* A replay of an interrupted game. The referee accepted a clear numbered choice within a longer reply and requested shorter answers. Select the player to open either attempt.','legend'));
  }
  container.append(summary);
}

let runs=[], active=null, data={}, position=0, generation=0, refreshing=false;
let seenStatus='', indexSignature='', timer=null, replayGame=null, followEnd=true;
const hash = new URLSearchParams(location.hash.slice(1));
let atPlay=location.hash==='#play';
let atBoards=location.hash==='#boards';
let atHome=!atPlay&&!atBoards&&!hash.has('run')&&!hash.has('experiment');
function linkedView(params) {
  return params.get('view') || (params.has('turn') || params.has('game') ? 'results' : 'overview');
}
const compareExperiments=new Set(['everyone','permissive','catalog','open']);
const viewNames=['overview','results','compare','details'];
let currentView='overview';
function showView(view) {
  const available=active && compareExperiments.has(experimentKey(active));
  $('compare-tab').hidden=!available;
  currentView=viewNames.includes(view)?view:'overview';
  for (const name of viewNames) {
    const selected=name===currentView;
    $(name).hidden=!selected;
    $(name+'-tab').setAttribute('aria-selected',String(selected));
    $(name+'-tab').tabIndex=selected?0:-1;
  }
  if(currentView!=='compare')stopCompareReplay();
  if(currentView!=='results' && timer) $('play').click();
  if(currentView==='details' && active)drawDetails();
  if(currentView==='compare' && available)loadCompare();
}
for (const name of viewNames) {
  $(name+'-tab').onclick=()=>{showView(name);remember();};
}
$('view-tabs').onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
  e.preventDefault();e.stopPropagation();
  const visible=viewNames.filter(name=>!$(name+'-tab').hidden);
  const idx=visible.indexOf(currentView);
  const next=e.key==='Home'?'overview':e.key==='End'?'details':visible[(idx+(e.key==='ArrowRight'?1:visible.length-1))%visible.length];
  $(next+'-tab').focus();$(next+'-tab').click();
};
let compareTurn=1,compareVersion=0,compareKey='',compareCards=[];
let compareTimer=null;
function stopCompareReplay(){
  clearInterval(compareTimer);compareTimer=null;
  text('compare-play','Replay');
}
$('compare-play').onclick=()=>{
  if(compareTimer!==null){stopCompareReplay();return;}
  const last=Number($('compare-turn').max);
  if(compareTurn>=last){compareTurn=1;paintCompare();remember();}
  text('compare-play','Pause');
  compareTimer=setInterval(()=>{
    compareTurn++;
    paintCompare();remember();
    if(compareTurn>=last)stopCompareReplay();
  },1100);
};
$('compare-sort').onchange=()=>paintCompare();
function setCompareLocation(params){
  $('compare-game').value=String(Math.max(1,Math.min(5,Number(params.get('game'))||1)));
  compareTurn=Math.max(1,Number(params.get('turn'))||1);
}
if(linkedView(hash)==='compare')setCompareLocation(hash);
$('compare-game').onchange=()=>{compareTurn=1;loadCompare();remember();};
$('compare-turn').oninput=e=>{stopCompareReplay();compareTurn=Number(e.target.value);paintCompare();remember();};
function paintCompare(){
  text('compare-position',compareTurn+' of '+$('compare-turn').max);
  $('compare-turn').value=compareTurn;
  for(const card of compareCards){
    const row=card.turns[Math.min(compareTurn,card.turns.length)-1];
    if(!row)continue;
    const gain=row.after.total-row.before.total;
    const change=row.turn===compareTurn?' ('+(gain>=0?'+':'')+gain+')':'';
    card.score.textContent=row.after.total+' points'+change;
    if(card.row===row)continue;
    card.row=row;
    const board=row.after.board;
    for(const [coord,tile] of card.tiles){
      if(!(coord in board)){tile.remove();card.tiles.delete(coord);}
    }
    for(const [coord,letter] of Object.entries(board)){
      if(card.tiles.has(coord))continue;
      const r=coord.charCodeAt(0)-65,c=Number(coord.slice(1));
      const tile=tileFace(letter,r*15+c);
      tile.style.gridRow=String(r+1);tile.style.gridColumn=String(c);
      card.preview.append(tile);card.tiles.set(coord,tile);
    }
    card.status.textContent=row.turn===card.turns.length?card.endLabel+' '+row.turn:'';
  }
  const grid=$('compare-boards');
  const ordered=$('compare-sort').checked?[...compareCards].sort((a,b)=>
    (b.row?.after.total??-1)-(a.row?.after.total??-1)):compareCards;
  if(ordered.every((card,i)=>grid.children[i]===card.node))return;
  const animate=!matchMedia('(prefers-reduced-motion: reduce)').matches;
  const before=animate?ordered.map(card=>card.node.getBoundingClientRect()):[];
  for(const card of ordered)card.node.getAnimations().forEach(animation=>animation.cancel());
  grid.replaceChildren(...ordered.map(card=>card.node));
  if(animate){
    const after=ordered.map(card=>card.node.getBoundingClientRect());
    ordered.forEach((card,i)=>{
      const x=before[i].left-after[i].left,y=before[i].top-after[i].top;
      if(x||y)card.node.animate([{transform:`translate(${x}px,${y}px)`},{transform:'none'}],
        {duration:280,easing:'ease-out'});
    });
  }
}
async function loadCompare(){
  const game=Number($('compare-game').value);
  const experiment=experimentKey(active);
  const {peers}=comparisonPlayers(experiment);
  const entries=peers.map(peer=>({peer,member:peer.members?.find(m=>m.bag===game)}));
  const key=experiment+':'+game+':'+entries.map(e=>e.member?.trajectory_id||e.peer.run_id).join(',');
  if(key===compareKey){if(compareCards.length)paintCompare();return;}
  stopCompareReplay();
  compareKey=key;
  const version=++compareVersion;
  compareCards=[];
  $('compare-boards').replaceChildren();
  $('compare-play').disabled=$('compare-turn').disabled=true;
  text('compare-status','Loading boards…');
  try{
    const cards=await Promise.all(entries.map(async({peer,member})=>{
      const trace=peer.local?await readRun(peer):member?await get('/api/replay/'+encodeURIComponent(member.trajectory_id)):{turns:[]};
      const turns=trace.turns.filter(t=>t.game===game);
      const node=el('div',undefined,'board-card'),preview=el('div',undefined,'board-preview');
      preview.setAttribute('aria-hidden','true');
      const caption=el('div',undefined,'board-caption'),score=el('strong','','board-score');
      caption.append(score,el('span',shortModel(peer)));
      const status=el('small',turns.length?'':'No recorded turns');
      node.append(preview,caption,status);
      const endLabel=peer.local||member?.ending==='ENV_DONE'?'Finished on turn':member?.ending?'Stopped after turn':'Last recorded turn';
      return {node,turns,preview,score,status,endLabel,tiles:new Map()};
    }));
    if(version!==compareVersion)return;
    compareCards=cards;
    const max=Math.max(1,...cards.map(c=>c.turns.length));
    $('compare-turn').max=max;
    compareTurn=Math.min(compareTurn,max);
    $('compare-play').disabled=$('compare-turn').disabled=max===1;
    $('compare-boards').replaceChildren(...cards.map(c=>c.node));
    text('compare-status','');
    paintCompare();
  }catch(error){
    if(version===compareVersion){compareKey='';text('compare-status','Could not load the boards. Select the game again to retry.');}
  }
}
showView(linkedView(hash));
function remember() {
  if (!active) return;
  const row=(data.turns||[])[position];
  const params=new URLSearchParams({run:active.run_id,view:currentView});
  if (active.trajectory_id) params.set('trace',active.trajectory_id);
  if(currentView==='compare'){
    params.set('game',$('compare-game').value);
    params.set('turn',compareTurn);
  }else if (row) {params.set('game',row.game);params.set('turn',row.turn);}
  history.replaceState(null,'','#'+params);
}
function side() {
  const groups=$('experiments');
  groups.replaceChildren();
  const archived=new Set(['originalDeepSeek','ranked','full','menu','free']);
  const present=new Set(runs.map(experimentKey));
  const keys=new Set(['jev','everyone','permissive','catalog','open',...present].filter(key=>present.has(key)&&!archived.has(key)));
  for(const key of keys){
    if(key==='jev')continue;
    const members=runs.filter(r=>experimentKey(r)===key);
    const btn=el('button',experiment(members[0]).name);
    btn.setAttribute('aria-pressed',String(active&&experimentKey(active)===key));
    btn.onclick=()=>{showView('overview');select(members.find(r=>r.recorded>0)||members[0]);};groups.append(btn);
  }
  const archive=el('details');
  archive.append(el('summary','Earlier experiments'));
  archive.open=!!active&&archived.has(experimentKey(active));
  for(const key of archived){
    const run=runs.find(r=>experimentKey(r)===key&&r.recorded>0);
    if(!run)continue;
    const button=el('button',experiment(run).name);
    button.onclick=()=>{showView('overview');select(run);};archive.append(button);
  }
  if(archive.children.length>1)groups.append(archive);
  for(const [link,selected] of [['home-link',atHome],['boards-link',atBoards],['solo-link',atPlay]]){
    if(selected)$(link)?.setAttribute('aria-current','page');else $(link)?.removeAttribute('aria-current');
  }
  if(atHome){
    const list=$('home-experiments');list.replaceChildren();
    for(const key of keys){const members=runs.filter(r=>experimentKey(r)===key);const btn=el('button',experiment(members[0]).name+' →');
      btn.onclick=()=>{showView('overview');select(members.find(r=>r.recorded>0)||members[0]);};list.append(btn);}
  }

}
async function get(url) {
  let path=url.slice(1);
  if(staticSite&&path.startsWith('api/'))path+='.json';
  const response=await fetch(path,{cache:staticSite?'default':'no-store'});
  if (!response.ok) throw new Error('Unable to read the local run library.');
  return response.json();
}
async function select(run,game,turn,background=false) {
  atPlay=false;$('personal')?.setAttribute('hidden','');
  atBoards=false;$('boards').hidden=true;
  atHome=false;$('home').hidden=true;
  if(!background){stopPlayback();paused=false;followEnd=!turn;}
  const request=++generation;
  active=run;side();
  const snapshot=await readRun(run);
  if (generation!==request) return;
  const previous=data.turns?.[position];
  data=snapshot;
  const rows=data.turns||[];
  const g=Number(game)|| (run.status==='running' ? rows.at(-1)?.game : rows[0]?.game);
  let idx=rows.findIndex(r=>r.game===g&&r.turn===Number(turn));
  if(background&&timer&&previous)idx=rows.findIndex(r=>r.game===previous.game&&r.turn===previous.turn);
  if(idx<0)idx=rows.findLastIndex(r=>r.game===g);
  position=Math.max(0,idx);
  draw();remember();
}
function tileFace(ch,slot) {
  const face=el('span',undefined,'tile-face');
  const grain=ch.charCodeAt(0)*17+slot*43;
  face.style.setProperty('--grain-x',-(grain*47%260)+'px');
  face.style.setProperty('--grain-y',-(grain*31%173)+'px');
  face.style.setProperty('--grain-angle',grain%4===0?'90deg':'0deg');
  face.style.setProperty('--maple-tone','hsla('+(29+grain%13)+', '+(28+grain%9)+'%, '+(68+grain%12)+'%, .33)');
  face.append(el('span',ch.toUpperCase(),'tile-letter'));
  const points=ch===ch.toLowerCase()?0:values[ch];
  face.append(el('small',points,'tile-value'));
  return face;
}
function drawRack(id,letters) {
  const rack=$(id);
  rack.replaceChildren(...[...letters].map((letter,index)=>tileFace(letter,index)));
  rack.classList.toggle('empty-rack',letters.length===0);
  if(!letters.length)rack.textContent='Empty';
}
const squares=new Map();
let boardPosition;
function buildBoard() {
  const cells=[];
  for(let r=0;r<15;r++){
    const letter=String.fromCharCode(65+r);
    for(let c=0;c<15;c++){
      const coord=letter+(c+1),p=premium.get(r*15+c)||'';
      const square=el('span',coord==='H8'?'★':p,'square');
      square.dataset.coord=coord;
      if(p)square.classList.add(p);
      squares.set(coord,square);
      cells.push(square);
    }
  }
  $('board').replaceChildren(...cells);
  const first=cells[0];
  new ResizeObserver(()=>{
    const size=first.getBoundingClientRect().width;
    if(size>0)document.documentElement.style.setProperty('--loose-tile',size+'px');
  }).observe(first);
}
function board(row,previous) {
  if(!squares.size)buildBoard();
  const identity=[active.run_id,row.game,row.turn,row.command].join('/');
  if(identity!==boardPosition){
    hideWordTip();
    indexBoardWords(row);
    boardPosition=identity;
  }
  const placed=Object.keys(row.outcome.tiles||{});
  const moving=previous&&!matchMedia('(prefers-reduced-motion: reduce)').matches;
  const forward=moving&&row.turn>previous.turn;
  const pace=Math.min(1,Number($('speed').value)/1000);
  for(const [coord,square] of squares){
    square.querySelector('.departing')?.remove();
    const ch=row.after.board[coord],old=square.querySelector('.tile-face');
    if(old&&old.dataset.letter!==ch){
      if(moving&&!forward&&!ch){
        old.classList.add('departing');
        old.addEventListener('animationend',()=>old.remove(),{once:true});
      }else old.remove();
    }
    if(!ch){
      delete square.dataset.occupied;square.removeAttribute('tabindex');square.removeAttribute('role');square.removeAttribute('aria-label');
      square.title=coord+' · '+(premium.get((coord.charCodeAt(0)-65)*15+Number(coord.slice(1))-1)||'plain square');
      continue;
    }
    const face=old?.dataset.letter===ch?old:tileFace(ch,(coord.charCodeAt(0)-65)*15+Number(coord.slice(1)));
    const index=placed.indexOf(coord);
    face.dataset.letter=ch;
    face.classList.toggle('fresh',index>=0);
    if(face!==old){
      square.append(face);
      if(forward&&index>=0)face.animate([
        {transform:'translate(8%, -60%) rotate(5deg) scale(1.13)',opacity:0},
        {transform:'translateY(2%) scale(.98)',opacity:1,offset:.72},
        {transform:'none'}
      ],{duration:320*pace,delay:index*36*pace,fill:'backwards',easing:'ease-out'});
    }
    square.removeAttribute('title');square.dataset.occupied='';square.tabIndex=0;square.setAttribute('role','button');
    square.setAttribute('aria-label',coord+', '+ch.toUpperCase()+', '+face.lastChild.textContent+' points. Show word scores.');
  }
  const boardNode=$('board');
  boardNode.querySelector('.score-float')?.remove();
  $('gain').getAnimations().forEach(a=>a.cancel());
  if(forward&&placed.length&&row.outcome.points>0){
    const anchor=squares.get(placed[Math.floor(placed.length/2)]);
    const badge=el('span','+'+row.outcome.points,'score-float');
    badge.setAttribute('aria-hidden','true');
    anchor.append(badge);
    const delay=(placed.length*36+140)*pace;
    const flight=badge.animate([
      {opacity:0,transform:'translate(-50%,0) scale(.8)'},
      {opacity:1,transform:'translate(-50%,-35%)',offset:.23},
      {opacity:1,transform:'translate(-50%,-55%)',offset:.72},
      {opacity:0,transform:'translate(-50%,-90%)'}
    ],{duration:650*pace,delay,fill:'both'});
    flight.onfinish=()=>badge.remove();
    $('gain').animate([{transform:'scale(1)'},{transform:'scale(1.18)'},{transform:'scale(1)'}],
      {duration:360*pace,delay});
  }
}
const countText=value=>Number.isFinite(value)?value.toLocaleString():'Unavailable';
function measurements(entries){
  const sum=field=>entries.length&&entries.every(entry=>Number.isFinite(entry.usage?.[field]))?
    entries.reduce((v,entry)=>v+entry.usage[field],0):null;
  return {input:sum('input'),output:sum('output'),replies:sum('replies')};
}
function experimentRecords(key){
  return runs.filter(r=>belongsToComparison(r,key)&&!r.local).flatMap(r=>r.members||[r]);
}
function endingText(entry){
  if(entry.ending==='ENV_DONE')return entry.end_condition==='all 100 tiles placed'?'Used all 100 tiles':
    entry.end_condition?.includes('scoreless')?'Six turns without scoring':'Finished';
  if(entry.end_condition==='no valid model choice')return 'Three replies failed the number-only format';
  if(entry.end_condition==='model-token budget')return 'Reached the game’s token allowance';
  if(['length','max_tokens'].includes(entry.usage?.finish)||entry.end_condition==='reply cut off before a complete move')return 'Reached the reply length limit';
  if(entry.ending)return 'Stopped early ('+entry.ending.toLowerCase().replaceAll('_',' ')+')';
  return staticSite?'In progress at last export':'In progress';
}
function facts(items){
  const list=el('dl',undefined,'technical-facts');
  for(const [key,value] of items)list.append(el('dt',key),el('dd',typeof value==='number'?countText(value):value??'Not recorded'));
  return list;
}
function limitFacts(run){
  const key=experimentKey(run),opt=run.limits||{},unit=multi(key)?'game':'recorded attempt';
  const input=(isRetry(run)&&key==='open')||['ranked','catalog','extended'].includes(key)?200000:key==='open'?300000:['jev','outputBudget','everyone','permissive','originalDeepSeek'].includes(key)?100000:null;
  return facts([['Output tokens per reply',opt.max_output_tokens_per_turn],['Output tokens per '+unit,opt.max_output_tokens_per_trajectory],
    ...(input?[['Input tokens allowed by the game',input]]:[]),['Model calls per '+unit,opt.max_turns_per_trajectory],
    ['Time allowed per '+unit,opt.trajectory_timeout_seconds?opt.trajectory_timeout_seconds/60+' minutes':null],['Requested reasoning level',opt.reasoning_effort]]);
}
function drawDetails(){
  const key=experimentKey(active),records=experimentRecords(key),panel=$('details');
  const models=new Map();
  for(const r of records){if(!models.has(r.model))models.set(r.model,[]);models.get(r.model).push(r);}
  const counted=records.filter(r=>Number.isFinite(r.usage?.input)&&Number.isFinite(r.usage?.output));
  const usage=measurements(counted);
  panel.replaceChildren(el('h2','Experiment totals'),
    el('p',models.size+' '+(models.size===1?'model':'models')+' took part. These totals include completed games and interrupted attempts.'+
      (records.some(isRetry)?' They include both original attempts and retries.':'')),
    facts([['Input tokens recorded',usage.input],['Output tokens recorded',usage.output],
      ['Total tokens recorded',counted.length?usage.input+usage.output:null],['Replies with reported usage',usage.replies]]),
    el('p','A token is a small piece of text. Input includes repeated board positions and instructions. Output includes any reasoning the provider counted.'));
  if(counted.length!==records.length)panel.append(el('p','Usage is available for '+counted.length+' of '+records.length+' recorded attempts. The totals include those attempts only.'));
  panel.append(el('h3','Usage by model'));
  const scroll=el('div',undefined,'usage-scroll'),table=el('table'),head=el('tr');
  for(const h of ['Model','Recorded attempts','Replies','Input tokens','Output tokens','Total tokens'])head.append(el('th',h));
  head.lastElementChild.setAttribute('aria-sort','descending');
  table.append(head);
  const usageRows=Array.from(models.values(),group=>{
    const u=measurements(group);
    return {group,u,total:u.input==null||u.output==null?null:u.input+u.output};
  });
  usageRows.sort((a,b)=>(b.total??-1)-(a.total??-1)||shortModel(a.group[0]).localeCompare(shortModel(b.group[0])));
  for(const {group,u,total} of usageRows){
    const tr=el('tr'),name=el('th'),button=el('button',shortModel(group[0]));
    button.onclick=()=>openInspector(key,group[0]);name.scope='row';name.append(button);
    tr.append(name,...[group.length,u.replies,u.input,u.output,total].map(v=>el('td',countText(v))));table.append(tr);
  }
  scroll.append(table);panel.append(scroll,el('h3','How the game was run'));
  const exp=experiment(active);
  panel.append(...[].concat(exp.method).map(p=>el('p',p)));
  panel.append(el('h3','Limits used at launch'));
  const configs=new Map();
  for(const r of records){
    const scope=isRetry(r)?'retry':r.spec;
    const signature=JSON.stringify([scope,r.limits]);
    if(!configs.has(signature))configs.set(signature,r);
  }
  for(const r of configs.values()){
    const h=isRetry(r)?'Retried games':key==='open'?'Original games':key==='menu'?runName(r):'Recorded settings';
    panel.append(el('h4',h),limitFacts(r));
  }
}
function openInspector(key,peer,game){
  const dlg=$('run-inspector'),body=$('inspector-body');
  text('inspector-title',shortModel(peer)+(game?' · Game '+game.bag:''));
  body.replaceChildren();
  const rows=game?[game]:experimentRecords(key).filter(r=>r.model===peer.model);
  const addReplay=(owner,bag,label)=>{
    const button=el('button',label,'text-link');
    button.onclick=()=>{dlg.close();showView('results');select(runs.find(r=>r.run_id===owner.run_id)||owner,bag);$('active').scrollIntoView({block:'start'});};
    body.append(button);
  };
  if(peer.local){
    body.append(el('p',peer.run_id==='local-greedy-menu'?'This computer player picks the highest-scoring move on the same referee menu the models receive. It uses zero model tokens.':'This computer player searches the word list and chooses the highest-scoring legal move. It uses zero model tokens.'));
    for(const g of game?[game]:peer.games)addReplay(peer,g.bag,'Watch game '+g.bag+' · '+g.points+' points');
  }else{
    const u=measurements(rows);
    body.append(el('p',experiments[key]?.name||peer.name));
    if(peer.model==='typesafe/jev-1.14'&&isRetry(peer))body.append(el('p',peer.spec.includes('separate-retry')?'The runner kept one continuous board and sent each move to Jev in its own Trajectory record.':'Trajectory rejected move two because a decision must be the only inference step in its record.'));
    if(game)body.append(facts([['Outcome',endingText(game)],['Final score',game.ending==='ENV_DONE'?game.points:'No final score'],
        ['Tiles placed',game.placed??game.visible_tiles],['Turns recorded',game.recorded],...(game.retry||isRetry(peer)?[['Attempt','Retry']]:[])]));
    else body.append(el('p',rows.length+' recorded '+(rows.length===1?'attempt':'attempts')+', including '+rows.filter(r=>r.ending==='ENV_DONE').length+' that finished under the rules.'));
    body.append(el('h3','Model usage'),facts([['Replies',countText(u.replies)],['Input tokens',countText(u.input)],['Output tokens',countText(u.output)]]));
    const unique=new Map(rows.map(r=>[JSON.stringify(r.limits),r]));
    for(const r of unique.values())body.append(el('h3',unique.size>1?(isRetry(r)?'Retry limits':'Original limits'):'Limits'),limitFacts(r));
    body.append(el('h3','Replays'));
    for(const r of rows){
      if(r.recorded)addReplay(r,r.bag,'Watch '+(r.bag?'game '+r.bag:'attempt')+(isRetry(r)?' · Retry':''));
    }
    if(game && isRetry(peer)){
      const original=experimentRecords(key).find(r=>!isRetry(r)&&r.model===peer.model&&r.bag===game.bag);
      if(original){
        body.append(el('h3','Original attempt'),el('p',endingText(original)));
        if(original.recorded)addReplay(original,original.bag,'Watch the original attempt');
        if(original.usage?.link){const link=el('a','Read the original replies');link.href=original.usage.link;body.append(link);}
      }
    }
    if(game?.usage?.link){const link=el('a','View the recorded messages on Trajectory');link.href=game.usage.link;body.append(el('p'));body.append(link);}
  }
  if(!dlg.open)dlg.showModal();
  dlg.scrollTop=0;
}
$('close-inspector').onclick=()=>$('run-inspector').close();
$('run-inspector').onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();e.currentTarget.close();}};
$('run-inspector').addEventListener('click',e=>{
  if(e.target!==e.currentTarget)return;
  const rect=e.currentTarget.getBoundingClientRect();
  if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)e.currentTarget.close();
});
const otherMoves=el('section');
otherMoves.hidden=true;
$('location').after(otherMoves);
function showOtherMoves(row){
  const menu=row.menu||[];
  otherMoves.hidden=!menu.length;
  otherMoves.replaceChildren();
  if(!menu.length)return;
  const alternatives=menu.filter(option=>option.command!==row.command);
  if(!alternatives.length){
    otherMoves.append(el('p','This was the only move offered.'));
    return;
  }
  otherMoves.append(el('h3','Other moves offered'));
  for(const option of alternatives){
    const [square,direction,word]=option.command.split(' ');
    const label=word && ['ACROSS','DOWN'].includes(direction)
      ? word.toUpperCase()+' · '+square+' '+direction.toLowerCase() : option.command;
    const line=el('div',undefined,'opt');
    line.append(el('span',label),el('span',option.points+' '+(option.points===1?'point':'points')));
    otherMoves.append(line);
  }
}
function draw(previous=null) {
  $('empty').hidden=true;$('content').hidden=false;
  const rows=data.turns||[],row=rows[position], ref=data.baseline||data.short_word_greedy||[];
  const final=data.summary?.totals, group=new Map();
  for (const t of rows) group.set(t.game,t.after.total);
  const key=experimentKey(active), full=key==='full'||multi(key), exp=experiment(active);
  $('compare-tab').hidden=!compareExperiments.has(key);
  if(currentView==='compare')showView(compareExperiments.has(key)?'compare':'overview');
  standings(key);
  if(currentView==='details')drawDetails();
  const n=final?.length||((['open','catalog','extended','jev','outputBudget','everyone','permissive','originalDeepSeek'].includes(key))?5:full?1:key==='menu'?9:Math.max(3,group.size));
  text('title',exp.question);
  const description=$('description');
  description.replaceChildren(...[].concat(exp.setup).map(parts=>{
    const paragraph=el('p');
    paragraph.append(...[].concat(parts));
    return paragraph;
  }));
  if(key==='catalog'){
    const heading=el('h2','Open-ended is a difficult format');
    heading.style.marginBlockStart='20px';
    description.append(heading,
      el('p','All 15 games stopped before the referee could record a final score. In 12 games, Trajectory cut off a reply when the model reached the limit for one answer. In the other three, the game stopped because its remaining text allowance was too small to request another full reply. The models had already played words and earned points.'),
      el('p','I had started out with open-ended because I felt like it was a more accurate representation of what the models would “freely choose” without bias — after all, you and I don’t pick from multiple choice options when we play Scrabble, we have to come up with the words ourselves. But given the poor performance and the difficulties of banging up against text limits, I decided to try a new mode for the next experiment: offering up choices to models and seeing what they pick.'));
  }
  const methodParagraphs=[].concat(exp.method);
  if(key==='open'&&runs.some(isRetry)){
    methodParagraphs.push('The original run allowed 4,096 output tokens per reply and 32,000 per game. We repeated only interrupted games with 32,768 per reply and 200,000 per game.',
      'A token is a unit of text the model processes. The rules, opening tiles, and one-move reply format stayed the same.');
  }
  methodParagraphs.push('In every experiment, the game uses an English word list called ENABLE to check spelling. Using all seven letters in one turn earns 50 extra points.',
    'These are practice tests. We have not trained a model on the results yet.');
  $('method-body').replaceChildren(...methodParagraphs.map(paragraph=>el('p',paragraph)));
  const total=final?data.summary.total:null;
  const details=[isRetry(active)?'Retry of the original experiment':multi(key)?'':runName(active),statusOf(active),total==null?'':total+' points'].filter(Boolean);
  $('metadata').replaceChildren(el('strong',shortModel(active)),...details.map(detail=>' · '+detail));
  text('comparison',ref.length?'The first score is Qwen’s. The second is the greedy player’s.':'');
  const resultNote=$('result-note');
  resultNote.hidden=true;
  if(key==='menu'&&final?.length===9&&ref.length===9){
    const fresh=final.slice(3),base=ref.slice(3),sum=a=>a.reduce((x,y)=>x+y,0);
    resultNote.hidden=false;
    resultNote.textContent='In games 4 through 9, Qwen scored '+sum(fresh)+' points. The computer that always took the highest immediate score earned '+sum(base)+'. Qwen won '+fresh.filter((v,i)=>v>base[i]).length+' of those six games.';
  }
  const bagTrace=multi(key)?data.byBag?.[row?.game]:null;
  const bagResult=multi(key)?bagTrace?.summary:data.summary;
  if(multi(key)&&bagTrace?.ending&&bagTrace.ending!=='ENV_DONE'){
    const cutOff=['length','max_tokens'].includes(bagTrace.conversations?.at(-1)?.finish);
    const reason=bagResult?.end_condition==='model-token budget'?'The game reached its allowance for model messages. ':
      cutOff||bagResult?.end_condition==='reply cut off before a complete move'?'The model reached the length limit for one reply before it submitted a complete move. ':'';
    resultNote.hidden=false;resultNote.textContent=reason+'Game '+row.game+' ended early. You can replay the moves it made. This game has no final score.';
  }
  if(full&&bagResult&&(!bagTrace?.ending||bagTrace.ending==='ENV_DONE')){
    resultNote.hidden=false;
    resultNote.textContent=bagResult.placed===100?'The player put all 100 tiles on the board and finished with '+bagResult.total+' points.':'The player put '+bagResult.placed+' tiles on the board. It still held '+(bagResult.remaining_rack||'no letters')+' and the bag held '+bagResult.remaining_bag+' tiles when the game stopped.';
  }
  const tabs=[];
  const scale=Math.max(1,...group.values(),...ref);
  for(const g of (isRetry(active)?replayBags(active):Array.from({length:n},(_,i)=>i+1))){
    const b=el('button',undefined,'game');b.append(el('span','Game '+g),el('b',(final?.[g-1]??group.get(g)??'—')+(ref[g-1]!=null?' / '+ref[g-1]:'')));
    if(ref.length&&group.has(g)){
      const bars=el('div',undefined,'bars');
      bars.setAttribute('aria-hidden','true');
      for(const [cls,value] of [['model-bar',group.get(g)],['reference-bar',ref[g-1]]]){
        const bar=el('i',undefined,cls);bar.style.width=(value/scale*100)+'%';bars.append(bar);
      }
      b.append(bars);
    }
    b.disabled=!group.has(g);b.setAttribute('aria-pressed',String(row?.game===g));b.onclick=()=>{stopPlayback();paused=false;go(rows.findLastIndex(r=>r.game===g));followEnd=true;};tabs.push(b);
  }
  $('games').replaceChildren(...tabs);
  $('active').hidden=!row;$('waiting').hidden=!!row;
  drawConversation(row);
  if (!row){text('waiting',active.ending==='TRUNCATION'?'This attempt hit its response limit before recording a move. No game score was produced.':'No recorded turns. Sync runs to fetch available moves.');return;}
  text('position','Game '+row.game);text('phase',full?Object.keys(row.after.board).length+' / 100 tiles placed':active.strategy?(row.game<=3?'Same tile order as in the first experiment':'A different starting order of tiles'):'');
  const selector=$('turn');selector.replaceChildren(...rows.filter(t=>t.game===row.game).map(t=>new Option('Turn '+t.turn,t.turn)));
  selector.value=row.turn;
  $('prev').disabled=position===0;$('next').disabled=position===rows.length-1;
  board(row,previous);const parts=row.command.split(' ');
  if(row.outcome.action==='place'){
    const letters=placedSpelling(row);
    $('move').replaceChildren(wordTiles(letters));
  }else text('move',row.command);
  showMeanings((row.outcome.words||[]).map(w=>w.word));
  text('gain','+'+row.outcome.points);
  const words=(row.outcome.words||[]).map(w=>w.word+' +'+w.points);
  if (row.outcome.bingo) words.push('All seven tiles +50');
  text('location',row.outcome.action==='place'?parts[0]+' '+parts[1].toLowerCase()+' · '+words.join(', '):row.outcome.action);
  showOtherMoves(row);
  text('game-total',row.after.total+' points so far');text('source',multi(key)&&row.source.startsWith('model word')?(row.source.includes('referee')?'The model chose the word. The referee selected its position.':'The model chose the word and position.'):row.source.startsWith('referee')?'The game skipped this turn after it could not accept the player’s answers.':row.source==='assisted correction'?'The model chose this move after the game asked it to try again.':'');
  if(['jev','outputBudget','everyone','permissive','originalDeepSeek'].includes(key)){
    const sources={'random: reply output limit':'The reply reached its output limit. The referee drew this move at random.',
      'random: game output limit':'The game had no output tokens left. The referee drew this move at random.',
      'greedy menu choice':'Greedy chose the highest-scoring move on the menu.',
      'model menu choice':'The model chose this move from the menu.',
      'only legal menu option':'The referee played the only listed move.',
      'model delegated to referee':'The model delegated this move to the referee.',
      'remaining allowance: referee choice':'The referee chose this move because the remaining allowance was too small to request another full reply.',
      'unrecognized answer: referee choice':'The referee chose this move after an unrecognized answer.'};
    text('source',sources[row.source]||row.source);
    if(bagResult?.move_sources && bagTrace?.ending==='ENV_DONE'){
      const choices=bagResult.move_sources['model menu choice']||0;
      resultNote.append(' The model directly selected '+choices+' of '+bagResult.turns+' moves.');
    }
  }
  drawRack('before',row.before.rack);drawRack('after',row.after.rack);text('bag',row.after.bag_count+' tiles left to draw');
  const menu=row.menu||[],suggested=row.attempts.flatMap(a=>a.suggestions||[]);
  $('candidates').hidden=!menu.length&&!suggested.length;
  const options=menu.length?menu:suggested.map(command=>({command}));
  $('options').replaceChildren(...options.map((o,i)=>{
    const selected=o.command===row.command;const line=el('div',undefined,'opt'+(selected?' selected':''));
    line.append(el('span',(selected?'✓ ':'')+(i+1)+'. '+o.command),el('span',o.points==null?'':'+'+o.points));
    if(o.leave!==undefined)line.firstChild.append(el('small','Keep '+(o.leave||'none')));return line;
  }));
  const replies=el('details');
  replies.append(el('summary','Model replies on this turn'));
  for(const [index,a] of row.attempts.entries()){
    replies.append(el('h3','Reply '+(index+1)));
    if(a.options){
      for(const [rank,option] of a.options.entries()){
        const word=replySpelling(option.proposal);
        replies.append(el('p','Choice '+(rank+1)+(option.selected?' · Played':' · Rejected')));
        if(word)replies.append(wordTiles(option.selected&&row.outcome.action==='place'?placedSpelling(row):word));
        if(option.error)replies.append(el('p',option.error));
      }
    }
    const spelling=a.options?'':replySpelling(a.raw);
    if(spelling)replies.append(wordTiles(index===row.attempts.length-1 && row.outcome.action==='place' && spelling.toUpperCase()===placedSpelling(row).toUpperCase()?placedSpelling(row):spelling));
    if(!spelling && !a.options && !row.source.startsWith('random:') && row.menu?.length && index===row.attempts.length-1 && row.source!=='model delegated to referee' && !a.error && row.outcome.action==='place'){
      replies.append(el('p','Word attached to the option the model picked'),wordTiles(placedSpelling(row)));
    }
    replies.append(el('pre',a.raw||'(Empty reply)','message-text'));
    if(a.error) replies.append(el('p','The game rejected this reply. '+a.error));
  }
  $('replies').replaceChildren(...(row.attempts.length?[replies]:[]));
  if(row.attempts.length){
    const link=el('button','See what the game sent and what the model returned','text-link');
    link.onclick=()=>{stopPlayback();$('conversation').open=true;$('conversation').scrollIntoView({block:'start'});};
    $('replies').append(link);
  }
}
function go(i){if(i>=0&&i<(data.turns||[]).length){const previous=data.turns[position];position=i;draw(previous.game===data.turns[i].game&&Math.abs(previous.turn-data.turns[i].turn)===1?previous:null);remember();}}
function stopPlayback(){stopCompareReplay();if(timer)clearInterval(timer);timer=null;replayGame=null;text('play','Replay game');$('play').setAttribute('aria-pressed','false');}
function tick(){
  const next=data.turns?.[position+1];
  if(next?.game===replayGame){go(position+1);return;}
  if(active.status!=='running'||next)stopPlayback();
}
function startPlayback(resume=false){
  const rows=data.turns||[],current=rows[position];if(!current)return;
  if(timer)clearInterval(timer);
  replayGame=current.game;followEnd=false;
  if(!resume)go(rows.findIndex(t=>t.game===replayGame));
  text('play','Pause');$('play').setAttribute('aria-pressed','true');
  timer=setInterval(tick,Number($('speed').value));
}
let paused=false;
$('play').onclick=()=>{if(timer){stopPlayback();paused=true;text('play','Resume');}else{startPlayback(paused);paused=false;}};
$('speed').onchange=()=>{if(timer)startPlayback(true);};
function scrub(i){stopPlayback();paused=false;followEnd=false;go(i);}
$('prev').onclick=()=>scrub(position-1);$('next').onclick=()=>scrub(position+1);
$('turn').onchange=e=>scrub(data.turns.findIndex(t=>t.game===data.turns[position].game&&t.turn===Number(e.target.value)));
document.addEventListener('keydown',e=>{if(atPlay||atHome||$('results').hidden||e.target.closest('#board')||e.target.matches('select,input,textarea'))return;if(e.key==='ArrowLeft')scrub(position-1);if(e.key==='ArrowRight')scrub(position+1);});
async function load(quiet=false) {
  if(refreshing)return;
  refreshing=true;
  try{
    const body=await get('/api/runs');
    runs=groupRuns(body.runs);
    $('sync').disabled=body.syncing;
    text('sync-status',body.error|| (body.syncing?'Syncing…':''));
    if(atPlay){side();return;}
    if(atBoards){
      $('boards').hidden=false;$('home').hidden=true;$('content').hidden=true;$('empty').hidden=true;
      side();await drawGallery();return;
    }
    if(atHome){
      active=null;$('home').hidden=false;$('empty').hidden=true;$('content').hidden=true;if(!quiet||indexSignature!==JSON.stringify(runs))side();indexSignature=JSON.stringify(runs);return;
    }
    const run=runs.find(r=>active&&r.run_id===active.run_id&&r.trajectory_id===active.trajectory_id)||
        runs.find(r=>r.run_id===(active?.run_id||hash.get('run'))&&(!hash.get('trace')||hash.get('trace')===r.trajectory_id))||runs.find(r=>!r.local&&experimentKey(r)===hash.get('experiment')&&r.recorded>0)||runs.find(r=>experimentKey(r)===hash.get('experiment'))||runs.find(r=>r.recorded>0)||runs[0];
    if(run){
      if(!quiet||!active||run.run_id!==active.run_id||run.status!==seenStatus||['running','pending','registered'].includes(run.status)||indexSignature!==JSON.stringify(runs)){
        const cur=data.turns?.[position];await select(run,cur?.game||hash.get('game'),cur?(followEnd?null:cur.turn):hash.get('turn'),!!active);
      }
      seenStatus=run.status;indexSignature=JSON.stringify(runs);
    }else{
      $('empty').hidden=false;$('content').hidden=true;text('empty','No cached Scrabble runs. Choose Sync runs to load them.');
    }
  }catch(err){text('sync-status',err.message);}
  finally{refreshing=false;}
}
$('sync').onclick=async()=>{try{const r=await fetch('/api/sync',{method:'POST'});if(!r.ok)throw Error('Sync request failed');await load();}catch(err){text('sync-status',err.message);}};
function showHome(){
  hideWordTip();
  atPlay=false;$('personal')?.setAttribute('hidden','');
  atBoards=false;$('boards').hidden=true;
  ++generation;stopPlayback();paused=false;atHome=true;active=null;$('home').hidden=false;$('content').hidden=true;$('empty').hidden=true;
  history.replaceState(null,'','#home');side();window.scrollTo(0,0);
}
$('home-link').onclick=e=>{e.preventDefault();showHome();};
let galleryVersion=null, galleryBoards=[];
async function drawGallery(){
  const version=JSON.stringify(runs.flatMap(r=>r.local||r.ending==='ENV_DONE'?[r.run_id]:(r.members||[]).filter(m=>m.ending==='ENV_DONE').map(m=>m.trajectory_id)));
  if(version===galleryVersion)return;
  const boards=await get('/api/boards');
  if(!atBoards)return;
  galleryVersion=version;
  galleryBoards=boards;
  const player=$('board-player'),previous=player.value;
  const models=new Map(boards.map(entry=>[entry.model,shortModel(entry)]));
  player.replaceChildren(new Option('All players',''));
  for(const [model,name] of [...models].sort((a,b)=>a[1].localeCompare(b[1])))player.add(new Option(name,model));
  if(models.has(previous))player.value=previous;
  renderGallery();
}
function renderGallery(){
  const sort=$('board-sort').value,model=$('board-player').value;
  const selected=galleryBoards.filter(entry=>!model||entry.model===model);
  const byName=(a,b)=>shortModel(a).localeCompare(shortModel(b))||a.game-b.game;
  if(sort!=='experiment')selected.sort((a,b)=>(sort==='high'?b.score-a.score:a.score-b.score)||byName(a,b));
  const groups=new Map();
  for(const entry of selected){
    const key=sort!=='experiment'?'scores':entry.model==='local/greedy'?'greedy':experimentKey(entry);
    if(!groups.has(key))groups.set(key,[]);
    groups.get(key).push(entry);
  }
  const sections=[];
  for(const [key,entries] of groups){
    const section=el('section'),grid=el('div',undefined,'board-grid');
    if(sort==='experiment'){
      section.append(el('h2',key==='greedy'?'Greedy computer player':experiments[key]?.name||key));
      entries.sort(byName);
    }
    section.append(grid);
    for(const entry of entries){
      const card=el('a',undefined,'board-card'),preview=el('div',undefined,'board-preview');
      card.href='#'+new URLSearchParams({run:entry.run,game:entry.game,turn:entry.turn,view:'results'});
      const detail=shortModel(entry)+', game '+entry.game+', '+entry.score+' points. '+experiment(entry).name+(isRetry(entry)?', retry':'');
      card.setAttribute('aria-label',detail);card.title=detail;
      preview.setAttribute('aria-hidden','true');
      for(const [coord,letter] of Object.entries(entry.board)){
        const tile=tileFace(letter,(coord.charCodeAt(0)-65)*15+Number(coord.slice(1)));
        tile.style.gridRow=String(coord.charCodeAt(0)-64);
        tile.style.gridColumn=coord.slice(1);
        preview.append(tile);
      }
      const caption=el('div',undefined,'board-caption');
      caption.append(el('span',entry.score+' points','board-score'),el('span',shortModel(entry)));
      card.append(preview,caption);
      grid.append(card);
    }
    sections.push(section);
  }
  $('board-gallery').replaceChildren(...(sections.length?sections:[el('p','Finished boards will appear here.')]));
 }
$('board-player').onchange=renderGallery;
$('board-sort').onchange=renderGallery;
function showPersonal(){
  ++generation;stopPlayback();hideWordTip();active=null;atHome=false;atBoards=false;atPlay=true;
  for(const id of ['home','boards','content','empty'])$(id).hidden=true;
  $('personal').hidden=false;side();window.scrollTo(0,0);openPersonalGame();
}
window.addEventListener('hashchange',()=>{
  if(location.hash==='#play'){showPersonal();return;}
  atPlay=false;$('personal')?.setAttribute('hidden','');
  if(location.hash==='#boards'){
    ++generation;stopPlayback();hideWordTip();active=null;atHome=false;atBoards=true;
    $('home').hidden=true;$('content').hidden=true;$('empty').hidden=true;$('boards').hidden=false;
    side();drawGallery().catch(err=>text('sync-status',err.message));window.scrollTo(0,0);return;
  }
  const dest=new URLSearchParams(location.hash.slice(1));
  if(!dest.has('run')&&!dest.has('experiment')){showHome();return;}
  const run=runs.find(r=>r.run_id===dest.get('run'))||runs.find(r=>experimentKey(r)===dest.get('experiment')&&!r.local&&r.recorded>0);
  if(run && linkedView(dest)==='compare')setCompareLocation(dest);
  if(run){showView(linkedView(dest));select(run,dest.get('game'),dest.get('turn'));}
});
$('sync').hidden=staticSite;


function wordTiles(letters){
  const strip=el('span',undefined,'word-tiles');
  strip.setAttribute('aria-label',letters.toUpperCase());
  for(const [i,ch] of [...letters].entries()){const tile=tileFace(ch,i);tile.setAttribute('aria-hidden','true');strip.append(tile);}
  return strip;
}
function placedSpelling(row){
  const [start,way,word]=row.command.split(' ');
  const r=start.charCodeAt(0), c=Number(start.slice(1));
  return [...word].map((ch,i)=>row.after.board[String.fromCharCode(r+(way==='DOWN'?i:0))+(c+(way==='ACROSS'?i:0))]||ch).join('');
}
function replySpelling(raw){
  const line=(raw||'').trim().split('\n').map(t=>t.trim().replace(/^[`*_" ]+|[`*_" .]+$/g,'')).filter(Boolean).at(-1)||'';
  if(/^(PASS|EXCHANGE|PICK)\b/i.test(line))return '';
  const coord='[A-O](?:1[0-5]|[1-9])', way='(?:ACROSS|DOWN|HORIZONTAL|VERTICAL|H|V|A|D)', word='((?:\\??[A-Z]){2,15})';
  const match=line.match(new RegExp('^(?:WORD |PLAY )?'+word+'(?: (?:AT )?'+coord+' '+way+')?$','i'))||
    line.match(new RegExp('^(?:PLAY )?'+coord+' (?:'+way+' )?'+word+'$','i'));
  if(!match)return '';
  return match[1].replace(/\?([a-z])/gi,(_,ch)=>ch.toLowerCase());
}

function drawConversation(row){
  const calls=data.conversations||[], picker=$('call-choice'), panel=$('conversation');
  panel.hidden=!!active.local;
  if(panel.hidden)return;
  let selected=calls.findIndex(c=>row && c.turn===row.turn && c.game===row.game && c.kind==='move');
  const attempts=new Map();
  picker.replaceChildren(...calls.map((c,i)=>{
    const base='Game '+c.game+' · '+(c.kind==='move'?'Turn '+c.turn:c.kind==='strategy note'?'Strategy note':'Other message');
    const attempt=(attempts.get(base)||0)+1;
    attempts.set(base,attempt);
    return new Option(base+' · Call '+attempt,i);
  }));
  if(selected<0 && !row && calls.length)selected=0;
  if(selected<0){picker.prepend(new Option('No call for this turn',''));picker.value='';}
  else picker.value=String(selected);
  picker.disabled=!calls.length;
  function display(){
    const c=picker.value===''?null:calls[Number(picker.value)];
    const body=$('call-body');body.replaceChildren();
    if(!c){body.append(el('p',calls.length?'The game handled this turn without calling the model. You can read another exchange above.':'No exchange is available in the saved record.'));return;}
    for(const m of c.messages){
      const heading={system:'Rules sent to the model',user:'What the game sent',assistant:'What the model returned'}[m.role];
      body.append(el('h3',heading));
      if(m.role==='assistant'){
        const raw=m.text||'';
        const lines=raw.trim().split('\n').map(line=>line.trim().replace(/^(?:[-*] |[1-3][.)] )/,''));
        const proposals=lines.filter(line=>/^(WORD|PLAY)\s/i.test(line));
        const words=(proposals.length?proposals:[raw]).map(replySpelling).filter(Boolean);
        if(c.kind==='move'){
          for(const word of words){const block=el('div');block.append(wordTiles(word));body.append(block);}
        }
      }
      const pre=el('pre',undefined,'message-text board-message');
      const content=m.text==null||m.text===''?'(No text returned)':m.text;
      for(const line of content.split(/(^ +123456789012345\n(?:[A-O]   [^\n]{15}(?:\n|$)){15})/m)){
        pre.append(line.startsWith('    123456789012345')?el('span',line,'board-lines'):document.createTextNode(line));
      }
      body.append(pre);
    }
    if(c.finish && c.finish!=='stop')body.append(el('p','The platform recorded the reply ending as “'+c.finish+'”.'));
  }
  picker.onchange=display;
  display();
}

let dictionary={};
function sourceLink(label,url){
  const a=el('a',label);a.href=url;a.target='_blank';a.rel='noopener';return a;
}
function appendMeaning(container,word){
  const lower=word.toLowerCase(),entry=dictionary[lower]||{};
  container.append(el('h3',word.toUpperCase()),el('p',entry.meaning||'I couldn’t verify an English definition for this spelling.'));
  const gameResult=entry.game===true?'The game’s word list includes it. ':entry.game===false?'The game’s word list excludes it. ':'';
  const official=entry.official===true?'Merriam-Webster accepts it.':entry.official===false?'Merriam-Webster does not accept it.':'Merriam-Webster’s verdict is unverified.';
  const line=el('p',gameResult+official+' ');
  line.append(sourceLink('Check the entry','https://scrabble.merriam.com/finder/'+encodeURIComponent(lower)));
  if(entry.source==='wordnet'){
    line.append(' · ',sourceLink('Meaning from Princeton WordNet','https://wordnet.princeton.edu/'),' · ',sourceLink('License','wordnet-license.txt'));
  }else if(entry.source==='wiktionary'){
    line.append(' · ',sourceLink('Meaning from Wiktionary','https://en.wiktionary.org/wiki/'+encodeURIComponent(lower)+'#English'),' · ',sourceLink('CC BY-SA','https://creativecommons.org/licenses/by-sa/4.0/'));
  }
  container.append(line);
}
function showMeanings(words){
  const box=$('meanings');box.replaceChildren();
  const row=data.turns?.[position];
  if(!row)return;
  const proposals=row.attempts.flatMap(a=>(a.options||[{proposal:a.raw}]).map(o=>replySpelling(o.proposal).toUpperCase()).filter(Boolean));
  const scored=new Set(words.map(w=>w.toUpperCase()));
  const others=[...new Set(proposals.filter(w=>!scored.has(w)))];
  if(!scored.size&&!others.length)return;
  const d=el('details');d.append(el('summary','Words and dictionary checks'));
  d.append(el('p','The game uses an English word list called ENABLE. After each game I also check the spellings against Merriam-Webster’s U.S. home Scrabble dictionary.'));
  for(const word of scored)appendMeaning(d,word);
  if(others.length)d.append(el('h3','Other words the model tried'));
  for(const word of others)appendMeaning(d,word);
  box.append(d);
}
function searchWord(){
  const query=$('search-word').value.trim().toLowerCase(),results=$('search-results');
  results.replaceChildren();
  if(!query)return;
  if(Object.hasOwn(dictionary,query)){appendMeaning(results,query);return;}
  const matches=Object.keys(dictionary).filter(w=>w.startsWith(query)).sort().slice(0,12);
  if(!matches.length){results.append(el('p','No matching word in the saved games.'));return;}
  for(const word of matches){
    const btn=el('button',word);btn.onclick=()=>{$('search-word').value=word;searchWord();};results.append(btn);
  }
}
$('search-word').addEventListener('input',searchWord);
async function refreshDictionary(){
  try{dictionary=await get('/words.json');}catch{return;}
  searchWord();
  if(!atHome&&data.turns?.[position])showMeanings((data.turns[position].outcome.words||[]).map(w=>w.word));
}
$('word-search').addEventListener('toggle',()=>{if($('word-search').open)refreshDictionary();});
refreshDictionary();

let boardWords=new Map(), hoveredCell=null, tipPinned=false, closeTipTimer;
function lineThrough(grid,coord,down){
  let r=coord.charCodeAt(0)-65,c=Number(coord.slice(1))-1;
  const dy=Number(down),dx=1-dy;
  const key=(y,x)=>y>=0&&x>=0&&y<15&&x<15?String.fromCharCode(65+y)+(x+1):'';
  while(grid[key(r-dy,c-dx)]){r-=dy;c-=dx;}
  const cells=[];
  while(grid[key(r,c)]){cells.push(key(r,c));r+=dy;c+=dx;}
  return cells;
}
function indexBoardWords(row){
  const history=new Map();
  for(const move of data.turns){
    if(move.game!==row.game || move.turn>row.turn || move.outcome.action!=='place')continue;
    const [start,dir]=move.command.split(' '), down=dir==='DOWN', grid=move.after.board;
    const lines=[lineThrough(grid,start,down)];
    for(const cell of Object.keys(move.outcome.tiles)){
      const cross=lineThrough(grid,cell,!down);if(cross.length>1)lines.push(cross);
    }
    lines.forEach((cells,i)=>{
      const scored=move.outcome.words[i];
      if(!scored||scored.word!==cells.map(k=>grid[k].toUpperCase()).join(''))return;
      const bonuses=[];
      for(const key of cells){
        if(!Object.hasOwn(move.outcome.tiles,key))continue;
        const special=premium.get((key.charCodeAt(0)-65)*15+Number(key.slice(1))-1);
        if(special)bonuses.push(key+' '+({TW:'tripled the word',DW:'doubled the word',TL:'tripled the letter',DL:'doubled the letter'})[special]);
      }
      history.set(cells.join('/'),{...scored,cells,turn:move.turn,direction:(i===0?down:!down)?'down':'across',bonuses,bingo:move.outcome.bingo,total:move.outcome.points});
    });
  }
  boardWords=new Map();
  for(const coord of Object.keys(row.after.board)){
    const current=[false,true].map(down=>history.get(lineThrough(row.after.board,coord,down).join('/'))).filter(Boolean);
    boardWords.set(coord,current);
  }
}
function hideWordTip(){
  clearTimeout(closeTipTimer);
  if(hoveredCell){
    hoveredCell.removeAttribute('aria-describedby');
    $('board').querySelectorAll('.word-highlight').forEach(n=>n.classList.remove('word-highlight'));
  }
  hoveredCell=null;tipPinned=false;$('word-tip').hidden=true;
}
function showWordTip(cell){
  clearTimeout(closeTipTimer);
  if(!cell||hoveredCell===cell)return;
  hideWordTip();
  const words=boardWords.get(cell.dataset.coord)||[];if(!words.length)return;
  hoveredCell=cell;
  const tip=$('word-tip');tip.replaceChildren();
  for(const word of words){
    for(const k of word.cells)squares.get(k).classList.add('word-highlight');
    const group=el('section');
    group.append(el('strong',word.word+' · '+word.points+(word.points===1?' point':' points')),
      el('p','Turn '+word.turn+' · '+word.cells[0]+' '+word.direction));
    if(word.bonuses.length)group.append(el('p',word.bonuses.join(', ')+'.'));
    if(word.total!==word.points)group.append(el('p','The whole turn scored '+word.total+(word.bingo?', including 50 for using all seven tiles.':'.')));
    tip.append(group);
  }
  tip.hidden=false;cell.setAttribute('aria-describedby','word-tip');
  const rect=cell.getBoundingClientRect(), bounds=tip.getBoundingClientRect();
  tip.style.left=Math.max(8,Math.min(innerWidth-bounds.width-8,rect.left+(rect.width-bounds.width)/2))+'px';
  tip.style.top=Math.max(8,rect.top>=bounds.height+12?rect.top-bounds.height-6:Math.min(innerHeight-bounds.height-8,rect.bottom+6))+'px';
}
const boardElement=$('board');
const getCell=target=>target.closest?.('.square[data-occupied]');
boardElement.addEventListener('pointerover',e=>{if(!tipPinned && e.pointerType!=='touch')showWordTip(getCell(e.target));});
boardElement.addEventListener('pointerout',e=>{
  if(!tipPinned && getCell(e.target)!==getCell(e.relatedTarget||document.body))
    closeTipTimer=setTimeout(hideWordTip,150);
});
boardElement.addEventListener('focusin',e=>showWordTip(getCell(e.target)));
boardElement.addEventListener('focusout',e=>{if(!tipPinned && !boardElement.contains(e.relatedTarget))hideWordTip();});
boardElement.addEventListener('click',e=>{
  const cell=getCell(e.target);
  if(!cell || (cell===hoveredCell && tipPinned))hideWordTip();
  else {showWordTip(cell);tipPinned=true;}
});
boardElement.addEventListener('keydown',e=>{
  if(e.key==='Enter'||e.key===' '){e.preventDefault();getCell(e.target)?.click();}
});
$('word-tip').addEventListener('pointerenter',()=>clearTimeout(closeTipTimer));
$('word-tip').addEventListener('pointerleave',()=>{if(!tipPinned)hideWordTip();});
document.addEventListener('pointerdown',e=>{if(!boardElement.contains(e.target) && !$('word-tip').contains(e.target))hideWordTip();});
document.addEventListener('keydown',e=>{if(e.key==='Escape')hideWordTip();});
window.addEventListener('scroll',hideWordTip,{passive:true});
window.addEventListener('resize',hideWordTip);

if(atPlay)showPersonal();
load();if(!staticSite)setInterval(()=>load(true),7000);
