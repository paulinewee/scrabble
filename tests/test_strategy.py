"""Regression tests for the matched information and response protocol."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"runtime"))
from strategy import Coach, Game, greedy, load_words, menu, parse_pick, leave

class Strategy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words=load_words()
        cls.coach=Coach(cls.words,max_length=7)

    def test_identical_public_state_identical_menu(self):
        a=Game(317153,self.words)
        b=Game(1,self.words)
        b.rack=list(reversed(a.rack))
        self.assertNotEqual(a.bag,b.bag)
        self.assertEqual(menu(a,self.coach),menu(b,self.coach))
        options=menu(a,self.coach)
        self.assertGreaterEqual(len(options),2)
        self.assertLessEqual(len(options),7)
        for o in options:
            actual=a.plan(o["command"])
            self.assertEqual(o["points"],actual.points)
            self.assertEqual(o["leave"],leave(a,actual))
        self.assertEqual(greedy(options)["points"],max(x["points"] for x in options))

    def test_strategy_priorities_and_ties(self):
        from permissive import fixed_pick
        menu = [dict(command=c, points=p, length=l, word_count=n) for c,p,l,n in
                [("A",20,5,1), ("B",19,7,1), ("C",15,8,1), ("D",15,4,3), ("E",15,2,3)]]
        for policy, expected in [("greedy","A"), ("seven","B"), ("longest","C"), ("combos","D")]:
            self.assertEqual(fixed_pick(list(reversed(menu)), policy)["command"], expected)
        self.assertEqual(fixed_pick([menu[0],menu[2]], "seven")["command"], "A")

    def test_explicit_pick(self):
        ids={"1","2","3"}
        for raw in ("2","pick 2","PICK 2.\nExplanation","Explanation.\nPICK 2"):
            self.assertEqual(parse_pick(raw,ids),"2")
        for raw in ("7","PICK 7","I considered 2 and 3",""):
            self.assertIsNone(parse_pick(raw,ids))



class RankedMoves(unittest.TestCase):
    def test_apply_only_first_legal_proposal(self):
        from openplay import play_ranked
        game=Game(3,{"CAT","DOG"})
        game.rack=list("CATDOG?")
        record={}
        cmd,_,outcome=play_ranked(game,"WORD QQQ\nPLAY CAT H7 ACROSS\nWORD DOG",record)
        self.assertEqual(cmd,"H7 ACROSS CAT")
        self.assertEqual(game.score,outcome["points"])
        self.assertEqual(len(game.board),3)
        self.assertEqual(len(record["options"]),2)
        self.assertIn("error",record["options"][0])
        self.assertTrue(record["options"][1]["selected"])

    def test_illegal_proposals_leave_the_position_intact(self):
        from openplay import play_ranked
        game=Game(3,{"CAT"})
        before=game.state()
        record={}
        with self.assertRaises(ValueError):
            play_ranked(game,"EXCHANGE ZZZZZZZ\nPLAY CAT O15 DOWN\nWORD XYZZY",record)
        self.assertEqual(game.state(),before)
        self.assertEqual(len(record["options"]),3)


if __name__=="__main__":
    unittest.main()
