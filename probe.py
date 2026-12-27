import os,sys
import fetch_game_catalog as C
print('## start'); C.DIR=C.load_json.__globals__['DIR']='game-deals'
C.gog_full()
print(open('game-deals/catalog-gog.json').read()[:900])
os.system('git config user.name probe; git config user.email probe@example.com; git add -f game-deals/catalog-gog.json game-deals/img/gog-*; git commit -qm gog-data; git push origin HEAD:refs/heads/probe-gog 2>&1 | tail -1')
