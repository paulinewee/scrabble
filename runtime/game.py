"""Solo English crossword tile game. Lowercase board letters are physical blanks."""
import random
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

COUNTS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ?", (9,2,2,4,12,2,3,2,9,1,1,4,2,6,8,2,1,6,4,6,4,2,2,1,2,1,2)))
VALUE = {letter: points for points, letters in [(1,"EAIONRTLSU"),(2,"DG"),(3,"BCMP"),(4,"FHVWY"),(5,"K"),(8,"JX"),(10,"QZ"),(0,"?")] for letter in letters}
PREMIUM = {}
for kind, coords in {"TW":[(0,0),(0,7)], "DW":[(1,1),(2,2),(3,3),(4,4),(7,7)],
                     "TL":[(1,5),(5,5)], "DL":[(0,3),(2,6),(3,7),(6,6)]}.items():
    for r,c in coords:
        for a,b in [(r,c),(c,r)]:
            for i in {a,14-a}:
                for j in {b,14-b}:
                    PREMIUM[i,j] = kind

def load_words():
    return {w.upper() for w in Path(__file__).with_name("enable1.txt").read_text().splitlines() if 2<=len(w)<=15}

def label(pos):
    return chr(65+pos[0])+str(pos[1]+1)

def worth(ch):
    return 0 if ch.islower() else VALUE[ch]

def physical(ch):
    return "?" if ch.islower() else ch

def shifted(pos, delta, n=1):
    return pos[0]+delta[0]*n, pos[1]+delta[1]*n

@dataclass
class Placement:
    command: str
    tiles: dict
    words: list
    points: int

class Game:
    def __init__(self, seed, words):
        self.words = words
        self.rng = random.Random(seed)
        self.bag = list(Counter(COUNTS).elements())
        self.rng.shuffle(self.bag)
        self.board = {}
        self.rack = []
        self.score = 0
        self.draw()

    def draw(self):
        while self.bag and len(self.rack)<7:
            self.rack.append(self.bag.pop())

    def state(self):
        return dict(board={label(k):v for k,v in sorted(self.board.items())},
                    rack="".join(self.rack),bag_count=len(self.bag),total=self.score)

    def plan(self, command):
        m = re.fullmatch(r"([A-O])(1[0-5]|[1-9]) (ACROSS|DOWN) ([a-zA-Z]{2,15})",command)
        if not m:
            raise ValueError("Use e.g. H7 ACROSS CAT. Use lowercase in the word only for a blank.")
        start = ord(m[1])-65,int(m[2])-1
        step = (0,1) if m[3]=="ACROSS" else (1,0)
        cross = step[::-1]
        word = m[4]
        if word.upper() not in self.words:
            raise ValueError(f"{word.upper()} is absent from ENABLE.")
        if shifted(start,step,-1) in self.board or shifted(start,step,len(word)) in self.board:
            raise ValueError("Include the entire word through existing letters.")
        cells = [shifted(start,step,i) for i in range(len(word))]
        if any(max(p)>14 for p in cells):
            raise ValueError("Word extends off the board.")
        tiles = {}
        connected = False
        for pos,ch in zip(cells,word):
            if pos in self.board:
                if self.board[pos].upper()!=ch.upper():
                    raise ValueError("Conflicting letter at "+label(pos))
                connected = True
            else:
                tiles[pos] = ch
        if not tiles or Counter(physical(ch) for ch in tiles.values()) - Counter(self.rack):
            raise ValueError("Place at least one new tile and use only tiles on your rack.")
        if not self.board and (7,7) not in tiles:
            raise ValueError("Opening word must touch H8.")
        def letter(p):
            return tiles[p] if p in tiles else self.board[p]
        def scored(line):
            total, mult = 0,1
            for p in line:
                premium = PREMIUM.get(p) if p in tiles else None
                total += worth(letter(p))*{"DL":2,"TL":3}.get(premium,1)
                mult *= {"DW":2,"TW":3}.get(premium,1)
            return dict(word="".join(letter(p) for p in line).upper(),points=total*mult)
        words = [scored(cells)]
        for p in tiles:
            lo = hi = 0
            while shifted(p,cross,lo-1) in self.board: lo -= 1
            while shifted(p,cross,hi+1) in self.board: hi += 1
            if lo != hi:
                connected = True
                item = scored([shifted(p,cross,k) for k in range(lo,hi+1)])
                if item["word"] not in self.words:
                    raise ValueError("Invalid crossing word "+item["word"])
                words.append(item)
        if self.board and not connected:
            raise ValueError("Connect the word to a tile on the board.")
        return Placement(command,tiles,words,sum(w["points"] for w in words)+(50 if len(tiles)==7 else 0))

    def play(self, command):
        if command == "PASS":
            return dict(action="pass", points=0)
        if command.startswith("EXCHANGE "):
            letters = command[9:]
            if not re.fullmatch(r"[A-Z?]{1,7}",letters) or Counter(letters)-Counter(self.rack) or len(self.bag)<7:
                raise ValueError("Exchange requires owned tiles and at least seven tiles in bag.")
            for ch in letters: self.rack.remove(ch)
            self.draw()
            self.bag.extend(letters)
            self.rng.shuffle(self.bag)
            return dict(action="exchange",returned=letters,points=0)
        move = self.plan(command)
        for ch in move.tiles.values(): self.rack.remove(physical(ch))
        self.board.update(move.tiles)
        self.score += move.points
        self.draw()
        return dict(action="place",tiles={label(p):ch for p,ch in move.tiles.items()},
                    words=move.words,bingo=len(move.tiles)==7,points=move.points)

    def check(self):
        assert Counter(self.rack)+Counter(self.bag)+Counter(map(physical,self.board.values()))==Counter(COUNTS)
        assert len(self.rack)==min(7,100-len(self.board))

    def diagram(self):
        symbols={"TW":"3","DW":"2","TL":"#","DL":"+"}
        rows=["    123456789012345"]
        for r in range(15):
            rows.append(chr(65+r)+"   "+"".join(self.board.get((r,c),symbols.get(PREMIUM.get((r,c)),".")) for c in range(15)))
        return "\n".join(rows)
