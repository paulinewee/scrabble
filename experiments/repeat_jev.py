from concurrent.futures import ThreadPoolExecutor
from experiments.jev_turn_records import play,run_id,ROOT,connect

def game(bag):
    path=ROOT/"results"/run_id(bag,True)
    if (path/"record.json").exists():return
    result=play(connect(),path,bag,True)
    print("GAME",bag,result,flush=True)

if __name__=="__main__":
    import sys
    bags=range(6,11) if "--extra" in sys.argv else range(1,6)
    with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(game,bags))
