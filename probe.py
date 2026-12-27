import re,json,html
import fetch_game_catalog as C
from fetch_game_deals import get
print('## start')
D=json.JSONDecoder()
for n in (1,2,3,4,5,6,7,8,9,10,12,14,17,20,25,30,40):
    h=get(f'https://store-jp.nintendo.com/list/software/?srule=new-arrival&page={n}',.4,text=True); i=h.index('"resultProducts":')+17
    P=[p for p in D.raw_decode(re.sub(r':undefined(?=[,}])',':null',h[i:]))[0] if re.fullmatch(r'70(01|07)\d{10}',p['id'])]
    S={str(x['title_id']):x for x in get('https://api.ec.nintendo.com/v1/price?country=JP&lang=ja&ids='+','.join(p['id'] for p in P))['prices']}
    print(n,[(S.get(p['id'],{}).get('sales_status')) for p in P]); 
    p=P[0]; t=get('https://store-jp.nintendo.com/item/software/D'+p['id'],.4,text=True); print('   ',p['name'][:20],S.get(p['id'],{}).get('sales_status'),re.findall(r'"validFrom":\{"default":"([^"]+)"',t)[:1],re.findall(r'"([a-zA-Z_]*(?:[Rr]elease|onlineFrom|[Ss]ale[A-Za-z]*Date|[Dd]eliver)[A-Za-z_]*)":("[^"]{4,40}")',t)[:8])
    if n==1:
        x=re.sub(r'<script.*?</script>|<style.*?</style>','',t,flags=re.S); x=html.unescape(re.sub(r'<[^>]+>','|',x)); x=re.sub(r'\|[\s|]*','|',x); k=x.find('発売'); print('TXT',[x[max(0,m.start()-60):m.end()+60] for m in list(re.finditer('発売日|配信日|配信予定|予約',x))[:6]])
