"""Cache independently sourced meanings and explicit US Scrabble checker verdicts for replay words."""
import argparse
import html
import json
import re
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
from replays.library import ROOT,save

OUT=ROOT/"viewer"/"words.json"
UA="SoloScrabbleResearch/1.0 (local word-game replay)"
CHECK="https://scrabble.merriam.com/finder/"
WIKI="https://en.wiktionary.org/wiki/"
CLOSED={"in":"Inside something, or within a place or period of time.","of":"Shows a connection, such as belonging to something or forming part of it.","it":"A pronoun for a thing or animal already mentioned.","at":"Indicates a place, time or target.","is":"A form of the verb ‘be’, as in ‘the game is over’.","am":"The form of ‘be’ that goes with ‘I’.","are":"A form of ‘be’, as in ‘these tiles are mine’.","be":"To exist, or to have a particular quality.","if":"Introduces a condition that something else depends on.","as":"In the role of, or in the same way that.","an":"An article used before a word that starts with a vowel sound.","the":"Points to a particular person or thing.","and":"Joins words or ideas together.","or":"Introduces another possibility.","by":"Near something, or through the action of someone.","to":"Indicates a direction or destination.","on":"Touching or resting against a surface.","do":"To carry out an action.","he":"A pronoun used for a male person or animal.","she":"A pronoun for a female person or animal.","me":"The person speaking, as the object of a verb or preposition.","we":"The speaker together with one or more other people.","us":"The speaker and others, as the object of a verb or preposition.","my":"Belonging to the person speaking.","you":"The person or people being addressed.","your":"Belonging to the person being addressed.","so":"To such a degree, or for that reason.","no":"A word used to refuse something or give a negative answer.","not":"A word that makes a statement negative.","up":"Toward a higher position.","ax":"A tool with a bladed head, used for chopping wood.","ox":"A bovine animal, especially one trained to pull loads.","fugio":"An early American copper coin bearing the Latin word fugio.","de":"From or of, used in some English expressions borrowed from other languages.","ta":"An informal way to say thank you.","oe":"A whirlwind, particularly one described in the Faroe Islands.","et":"A dialect form of ‘ate’, the past tense of ‘eat’.","el":"An elevated railway or train.","re":"The second note in the do–re–mi musical scale.","ti":"The seventh note in the do–re–mi musical scale.","ne":"Born with a particular name; the masculine form corresponding to née.","nu":"The thirteenth letter of the Greek alphabet."}

CLOSED.update({
    "mikra":"Microns, units equal to a millionth of a metre.",
    "gaed":"Went, from the Scots verb gae.",
    "eide":"The essential forms or natures of things. Plural of eidos.",
    "trowth":"An older spelling of truth.",
    "piu":"An Italian word meaning “more” in musical directions, as in a request to play more softly.",
    "nae": "A Scots word meaning no or none.",
    "soave": "A white wine from northeastern Italy.",
    "tae": "A Scots spelling of the preposition to.",
    "tokyo": "The capital of Japan. This spelling is a place name.",
    "utero": "The second word in the Latin expression in utero, meaning in the womb.",
    "wyle": "To charm or deceive someone.",
    "quai": "A built-up edge of a harbor where boats can tie up to load or unload.",
    "pele": "A tower built in medieval times to protect the people inside.",
    "outchide": "To scold more forcefully than someone else.",
    "outchid": "The past tense of outchide, meaning to have outdone someone in scolding.",
    "jesse": "To fasten the short leather straps a falconer uses on a bird’s legs.",
    "ae": "A Scots word for a single one.",
    "amis": "Friends. The singular form is ami.",
    "areae": "Regions of the brain’s outer layer that have particular jobs.",
    "assais": "Tropical palm trees, also known as açaí palms.",
    "avion": "An aircraft with wings, borrowed from the French word for airplane.",
    "awee": "For a little while.",
    "fixit": "Someone with a knack for repairing things.",
    "ar": "The name of the letter R when written as a word.",
    "ed": "A short form of education, as in driver’s ed."
})

def words_in_results():
    words=set()
    for path in [*(ROOT/"results").glob("*/moves.json"),ROOT/"results"/"greedy-reference.json"]:
        if not path.exists(): continue
        for t in json.loads(path.read_text()).get("turns",[]):
            words.update(w["word"].lower() for w in t["outcome"].get("words",[]))
            for a in t.get("attempts",[]):
                lines=[a.get("raw","")]
                if "options" in a:
                    lines=[re.sub(r"^(?:[-*] |[1-3][.)] )","",line.strip()) for line in a["raw"].splitlines()]
                for line in lines:
                    w=proposal(line)
                    if w: words.add(w)
    return sorted(words)

def proposal(raw):
    lines=[x.strip(' `*_.\"') for x in raw.strip().splitlines() if x.strip()]
    if not lines: return None
    line=lines[-1].upper()
    for pat in (r"(?:WORD|PLAY) (\??[A-Z?]{2,29})(?: (?:AT )?[A-O]\d{1,2} (?:ACROSS|DOWN|H|V))?",
                r"(?:PLAY )?[A-O]\d{1,2} (?:(?:ACROSS|DOWN|H|V) )?([A-Z?]{2,29})",r"([A-Z]{2,15})"):
        m=re.fullmatch(pat,line)
        if m:
            w=m[1].replace("?","").lower()
            return w if 2<=len(w)<=15 and w not in {"pass","exchange"} else None

class WordNet:
    def __init__(self,path):
        self.entries={};self.exceptions={}
        with zipfile.ZipFile(path) as z:
            (ROOT/"viewer"/"wordnet-license.txt").write_bytes(z.read("wordnet/LICENSE"))
            for part in ("noun","verb","adj","adv"):
                senses={}
                for line in z.read("wordnet/data."+part).decode().splitlines():
                    if not line[:1].isdigit():continue
                    desc,definition=line.split(" | ",1)
                    fields=desc.split()
                    names={fields[i] for i in range(4,4+2*int(fields[3],16),2)}
                    senses[fields[0]]=(names,definition.split('; "')[0].strip())
                for line in z.read("wordnet/index."+part).decode().splitlines():
                    if line.startswith(" "):continue
                    fields=line.split()
                    lemma=fields[0]
                    if "_" in lemma:continue
                    for offset in fields[6+int(fields[3]):]:
                        names,definition=senses[offset]
                        if lemma in names:
                            self.entries.setdefault(lemma,definition)
                            break
                for line in z.read("wordnet/"+part+".exc").decode().splitlines():
                    forms=line.split()
                    self.exceptions.setdefault(forms[0],[]).extend(forms[1:])
    def get(self,w):
        if w in self.entries: return self.entries[w]
        bases=self.exceptions.get(w,[])[:]
        for suffix,end in (("ies","y"),("ing",""),("ing","e"),("ed",""),("ed","e"),("es",""),("s","")):
            if len(w)>len(suffix)+1 and w.endswith(suffix):
                root=w[:-len(suffix)]
                bases.append(root+end)
                if suffix in {"ed","ing"} and len(root)>2 and root[-1]==root[-2]:bases.append(root[:-1])
        for b in bases:
            if b in self.entries:return "A form of "+b+". "+self.entries[b]

_lock=threading.Lock()
next_request={}
def fetch(url):
    host=urllib.parse.urlsplit(url).netloc
    for attempt in range(3):
        with _lock:
            when=max(time.monotonic(),next_request.get(host,0))
            next_request[host]=when+0.24
        time.sleep(max(0,when-time.monotonic()))
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=12) as r:
                return r.read().decode()
        except urllib.error.HTTPError as e:
            if e.code==429:
                try: delay=max(6,int(e.headers.get("Retry-After","10")))
                except ValueError:delay=15
                with _lock: next_request[host]=max(next_request.get(host,0),time.monotonic()+delay)
            elif e.code<500:return None
        except (OSError,UnicodeError): pass
    return None

def enrich(w,item,wn,enable):
    item=dict(item)
    item["game"]=w in enable
    if item.get("official") is None:
        page=fetch(CHECK+w)
        if page:
            match=re.search(r"\b"+re.escape(w)+r"\s+is\s+(not\s+)?a\s+playable\s+word\b",page,re.I)
            if match:
                item["official"]=not bool(match[1])
                item["checked"]=datetime.now(timezone.utc).date().isoformat()
    if not item.get("meaning"):
        if w in CLOSED: item.update(meaning=CLOSED[w],source="editor")
        elif (sense:=wn.get(w)):item.update(meaning=sense,source="wordnet")
        else:
            doc=fetch("https://en.wiktionary.org/api/rest_v1/page/definition/"+w)
            if doc:
                try: entries=json.loads(doc).get("en",[])
                except ValueError:entries=[]
                for entry in entries:
                    defs=entry.get("definitions",[])
                    if entry.get("partOfSpeech") in {"Proper noun","Abbreviation","Symbol"}:continue
                    for d in defs:
                        cleaned=html.unescape(re.sub(r"<[^>]+>","",d["definition"])).strip()
                        if cleaned and len(cleaned)<600:
                            item.update(meaning=cleaned,source="wiktionary")
                            break
                    if item.get("meaning"):break
    return w,item

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--wordnet",default="/tmp/scrabble-wordnet.zip",type=Path)
    archive=parser.parse_args().wordnet
    wn=WordNet(archive)
    enable=set((ROOT/"runtime"/"enable1.txt").read_text().splitlines())
    data=json.loads(OUT.read_text()) if OUT.exists() else {}
    for word in CLOSED.keys() & data.keys():
        data[word].update(meaning=CLOSED[word],source="editor")
    targets=words_in_results()
    pending=[w for w in targets if data.get(w,{}).get("official") is None or not data.get(w,{}).get("meaning")]
    print(len(targets),"words;",len(pending),"to look up",flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i,(w,item) in enumerate(pool.map(lambda w:enrich(w,data.get(w,{}),wn,enable),pending),1):
            data[w]=item
            if i%40==0:save(OUT,data)
    save(OUT,data)
    print("Missing meanings:",[w for w in targets if not data[w].get("meaning")],flush=True)
    print("Unverified officials:",[w for w in targets if data[w].get("official") is None],flush=True)
if __name__=="__main__":main()
