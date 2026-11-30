"""Find short legal rescue options from current, public information only."""
from collections import Counter
from game import label, shifted

class Coach:
    def __init__(self,words, max_length=4):
        self.max_length = max_length
        self.trie = {}
        for word in words:
            if len(word)>self.max_length: continue
            node = self.trie
            for ch in word: node = node.setdefault(ch,{})
            node["!"] = {}

    def options(self, game, limit=4, all_placements=False):
        anchors = {(7,7)}
        if game.board:
            anchors = set(game.board)
            for p in game.board:
                anchors.update(shifted(p,d) for d in ((1,0),(-1,0),(0,1),(0,-1)))
        best = {}
        rack = Counter(game.rack)
        for direction,step in [("ACROSS",(0,1)),("DOWN",(1,0))]:
            starts = {shifted(p,step,-n) for p in anchors for n in range(self.max_length)}
            for start in sorted(starts):
                if min(start)<0 or max(start)>14 or shifted(start,step,-1) in game.board: continue
                def visit(p,node,word):
                    if "!" in node and p not in game.board:
                        cmd = f"{label(start)} {direction} {word}"
                        try: move = game.plan(cmd)
                        except ValueError: pass
                        else:
                            key=cmd if all_placements else word.upper()
                            if key not in best or move.points>best[key].points:
                                best[key]=move
                            elif self.max_length>4 and move.points==best[key].points and cmd<best[key].command:
                                best[key]=move
                    if max(p)>14: return
                    nxt = shifted(p,step)
                    if p in game.board:
                        ch=game.board[p].upper()
                        if ch in node: visit(nxt,node[ch],word+ch)
                        return
                    for tile,count in rack.items():
                        if not count: continue
                        rack[tile]-=1
                        if tile=="?":
                            for ch,branch in node.items():
                                if ch!="!": visit(nxt,branch,word+ch.lower())
                        elif tile in node: visit(nxt,node[tile],word+tile)
                        rack[tile]+=1
                visit(start,self.trie,"")
        return sorted(best.values(),key=lambda m:(-m.points,m.command))[:limit]
