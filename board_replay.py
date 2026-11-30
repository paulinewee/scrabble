"""Render an offline, keyboard-navigable board replay from the verified log."""
import html
import json
import sys
from pathlib import Path
from runtime.game import PREMIUM,VALUE,label

def escape(value):
    return html.escape(str(value))

def board_page(r):
    before, after, outcome=r['before'],r['after'],r['outcome']
    played=outcome.get("tiles",{})
    cells=['<i></i>']+[f'<i>{i+1}</i>' for i in range(15)]
    for row in range(15):
        cells.append(f'<i>{chr(65+row)}</i>')
        for col in range(15):
            square=label((row,col))
            letter=after["board"].get(square)
            premium=PREMIUM.get((row,col),"")
            if letter:
                cls="placed" if square in played else "tile"
                points=0 if letter.islower() else VALUE[letter]
                value=f'{escape(letter.upper())}<small>{points}</small>'
                desc=f"{square} {letter.upper()}, {points} points"
            else:
                cls=premium
                value="★" if square=="H8" else premium
                desc=f"{square} {premium or 'ordinary'}"
            cells.append(f'<span class="{cls}" title="{desc}">{value}</span>')
    def rack(s):
        return "".join(f'<b>{ch}<small>{VALUE[ch]}</small></b>' for ch in s)
    words=", ".join(f"{w['word']} +{w['points']}" for w in outcome.get('words',[]))
    if outcome.get('bingo'): words+=" · seven-tile bonus +50"
    attempts=[]
    for a in r['attempts']:
        attempts.append('<p><code>'+escape(a['raw'])+'</code></p>')
        if 'error' in a: attempts.append('<p>'+escape(a['error'])+'</p>')
        if a.get('suggestions'): attempts.append('<p>Offered moves · '+escape(" / ".join(a['suggestions']))+'</p>')
    return f'''<article hidden><header><div>Game {r['game']} · Turn {r['turn']} of 8</div><h1>{escape(r['command'])}</h1></header>
    <section><div class="board" aria-label="Board after this turn">{''.join(cells)}</div>
    <aside><h2>Game score</h2><strong>{after['total']}</strong> <em>+{outcome['points']}</em>
    <p>{escape(words)}</p><h2>Rack before play</h2><div class="rack">{rack(before['rack'])}</div>
    <h2>Rack after draw</h2><div class="rack">{rack(after['rack'])}</div><p>{after['bag_count']} tiles left in the bag</p>
    <h2>Move source</h2><p>{escape(r['source'])}</p>
    <details><summary>Model replies</summary>{''.join(attempts)}</details></aside></section></article>'''

def write(path):
    data=json.loads(path.read_text())
    pages="".join(board_page(r) for r in data['turns'])
    if not pages: return
    page='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Solo Scrabble replay</title><style>
    *{box-sizing:border-box}body{max-width:980px;margin:auto;padding:24px;font:15px/1.45 Helvetica,Arial,sans-serif;color:#202b26;background:#fafaf5}
    nav,section{display:flex;gap:24px}nav{align-items:center;gap:8px;flex-wrap:wrap;border-bottom:1px solid #bcc6be;padding-bottom:12px}nav b{margin-right:auto}button,select{font:inherit;padding:6px 10px}
    header{margin:18px 0 8px}h1{font-size:clamp(21px,4vw,30px);margin:2px 0}header div,h2{font-size:13px;font-weight:bold;color:#4d5b50}section{align-items:flex-start}.board{flex:0 1 600px;display:grid;grid-template-columns:.65fr repeat(15,1fr);gap:2px}
    .board span,.board i,.rack b{display:flex;align-items:center;justify-content:center;position:relative;aspect-ratio:1}.board i{font-size:clamp(8px,1.3vw,12px);font-style:normal}
    .board span{background:#e0e4d9;color:#485448;border-radius:2px;font-size:clamp(7px,1.4vw,12px)}
    .board .DW{background:#efc9b9}.board .TW{background:#df9b92}.board .DL{background:#c9dff0}.board .TL{background:#9bbcd8}
    .board .tile,.board .placed,.rack b{background:#ffedc9;color:#24251e;font-weight:bold;font-size:clamp(12px,2.15vw,22px);box-shadow:inset 0 -2px rgba(44,43,31,.18)}
    .board .placed{background:#176447;color:white}.board small,.rack small{font-size:.44em;position:absolute;bottom:2px;right:3px}
    aside{flex:1;min-width:180px}h2{margin:16px 0 3px}aside h2:first-child{margin-top:3px}p{margin:3px 0 10px}strong{font-size:34px}em{color:#176447;font-style:normal;font-weight:bold}.rack{display:flex;gap:3px}.rack b{padding:3px;width:28px;font-size:16px}
    code{overflow-wrap:anywhere}details{margin-top:10px}footer{margin-top:12px;font-size:13px;color:#4d5b50}@media(max-width:700px){body{padding:12px}section{display:block}.board{gap:1px}.board small{right:1px;bottom:0}aside{margin-top:12px}}
    </style><nav><b>Solo Scrabble replay</b><select aria-label="Select game"></select><button id="prev">Previous</button><button id="next">Next</button></nav>'''+pages+'''
    <footer>Green tiles were played this turn. A tile showing 0 is a blank.</footer><script>
    const pages=[...document.querySelectorAll('article')],sel=document.querySelector('select'),prev=document.querySelector('#prev'),next=document.querySelector('#next');
    let i=0;for(let j=0;j<pages.length;j+=8){sel.add(new Option('Game '+(j/8+1),j));}
    function show(n){pages[i].hidden=true;i=Math.max(0,Math.min(n,pages.length-1));pages[i].hidden=false;sel.value=String(i-i%8);prev.disabled=i===0;next.disabled=i===pages.length-1;}
    prev.onclick=()=>show(i-1);next.onclick=()=>show(i+1);sel.onchange=()=>show(Number(sel.value));
    document.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT')return;if(e.key==='ArrowLeft')show(i-1);if(e.key==='ArrowRight')show(i+1);});show(0);
    </script></html>'''
    path.with_name('board.html').write_text(page)

if __name__=="__main__":
    write(Path(sys.argv[1]))
