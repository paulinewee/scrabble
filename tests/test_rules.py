import sys
import unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from game import COUNTS, PREMIUM, Game
from harness import play_series

class Rules(unittest.TestCase):
    def setUp(self):
        self.g=Game(12,{"CAT","AT","AS","TO","SAT","SALT","SALTERS","CATS","ME","MA","ET","AX","OX","AAAAAAA"})
    def test_tiles_layout(self):
        self.assertEqual(Counter(PREMIUM.values()),{"TW":8,"DW":17,"TL":12,"DL":24})
        self.assertEqual(sum(COUNTS.values()),100)
        self.g.check()
    def test_center_and_reuse(self):
        self.g.rack=list("CATSXX?")
        self.assertEqual(self.g.play("H7 ACROSS CAT")["points"],10)
        self.assertEqual(self.g.play("H7 ACROSS CATS")["points"],6)
    def test_cross_and_blank(self):
        self.g.board={(7,7):"A",(7,8):"T"}
        self.g.rack=list("M?AAAAA")
        out=self.g.play("G8 ACROSS Me")
        self.assertEqual([w['word'] for w in out['words']],["ME","MA","ET"])
        self.assertEqual(out['points'],8)
        self.assertEqual(self.g.board[6,8],"e")
    def test_bingo(self):
        self.g.rack=list("SALTERS")
        out=self.g.play("H5 ACROSS SALTERS")
        self.assertTrue(out["bingo"])
        self.assertEqual(out["points"],64)
    def test_invalid_is_atomic(self):
        self.g.board={(7,7):"A",(7,8):"T"}
        self.g.rack=list("CATSXYZ")
        for cmd in ("A1 ACROSS CAT","O15 ACROSS CAT","H8 DOWN CAT","G8 ACROSS AT","H8 ACROSS AT",
                    "G8 ACROSS ME","EXCHANGE G","garbage"):
            before=self.g.state()
            with self.assertRaises(ValueError): self.g.play(cmd)
            self.assertEqual(before,self.g.state())
    def test_exchange(self):
        oldbag=list(self.g.bag)
        exchanged="".join(self.g.rack[:3])
        self.g.play("EXCHANGE "+exchanged)
        self.g.check()
        self.assertEqual(self.g.rack[-3:], oldbag[-3:][::-1])
    def test_series_hidden_and_assisted(self):
        import ast
        logs={}
        def choose(rules,prompt):
            self.assertNotIn("71109",prompt)
            if "strategy tip" in rules: return "Preserve flexible letters.","stop"
            if "Rejected" in prompt:
                options=ast.literal_eval(prompt.split("verified option: ")[1].split(". PASS")[0])
                return options[0] if options else "PASS","stop"
            return "illegal","stop"
        points=play_series(choose,logs.__setitem__)
        self.assertEqual(logs['series-result']['turns'],24)
        self.assertEqual(points,sum(logs['series-result']['totals']))
        self.assertGreater(points,0)
        for g in range(1,4):
            last=None
            for t in range(1,9):
                row=logs[f'g{g}-t{t:02}']
                if last: self.assertEqual(last,row['before'])
                self.assertLessEqual(len(row['before']['rack']),7)
                last=row['after']

if __name__=="__main__":
    unittest.main()
