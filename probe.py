import json,urllib.parse,time
from fetch_game_deals import get
print('## start')
def q(st,sort,data):
    b={'query':{'start':st,'count':1000,'sort':sort,'filters':{'released_only':True,'type_filters':{'include_games':True}}},'context':{'language':'japanese','country_code':'JP'},'data_request':data}
    return get('https://api.steampowered.com/IStoreQueryService/Query/v1/?'+urllib.parse.urlencode({'input_json':json.dumps(b)}),.6)['response']
t=time.time(); A={}; st=0; D={'include_assets':True,'include_basic_info':True,'include_tag_count':12,'include_release':True,'include_reviews':True,'include_ratings':True,'include_supported_languages':True}
while 1:
    r=q(st,2,D); I=r.get('store_items') or []; n=len(r.get('ids') or [])
    if st==0: print({k:v for k,v in I[5].items() if k in('supported_languages','content_descriptorids','is_free')})
    if not n: break
    for x in I: A[x['appid']]=x
    st+=n
print('full',st,len(A),round(time.time()-t)); t=time.time()
R=[]
for s in range(0,200000,1000):
    ids=[i['appid'] for i in q(s,12,{}).get('ids') or []]
    if not ids: break
    R+=ids
print('rank',len(R),len(set(R)),len(set(A)-set(R)),round(time.time()-t)); rank={a:n for n,a in reversed(list(enumerate(R)))}
V=[]
for a,x in A.items():
    b=x.get('best_purchase_option') or {}; free=x.get('is_free')
    if x.get('success')!=1 or not x.get('visible') or x.get('type') or (not b.get('final_price_in_cents') and not free): continue
    V.append((a,((x.get('reviews') or {}).get('summary_filtered') or {}).get('review_count') or 0,any(l.get('elanguage')==10 and l.get('supported') for l in x.get('supported_languages') or []),not b.get('final_price_in_cents'),bool({3,4}&set(x.get('content_descriptorids') or [])),x['name'],rank.get(a,999999)))
print('usable',len(V),'free',sum(v[3] for v in V),'adult',sum(v[4] for v in V),'jp',sum(v[2] for v in V))
for m in (1,10,20,50,100,200,500,1000): print(m,'paid',sum(v[1]>=m and not v[3] for v in V),'free',sum(v[1]>=m and v[3] for v in V),'paid jp',sum(v[1]>=m and not v[3] and v[2] for v in V),'free jp',sum(v[1]>=m and v[3] and v[2] for v in V))
V.sort(key=lambda v:v[6])
for k in range(0,140000,10000): print(k,[ (v[5][:20],v[1]) for v in V[k:k+5]],sorted(v[1] for v in V[k:k+2000])[::250])
print([v for v in V if 'NEEDY' in v[5].upper()])
print('title bytes',sum(len(v[5].encode()) for v in V))
