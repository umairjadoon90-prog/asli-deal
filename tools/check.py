"""Reads the public price lists of the brands, remembers prices, and writes the best real deals.
Usage: check.py <state.json> <deals.json> [--cache DIR]   (--cache reads saved lists instead of the shops, for testing)

A shop's crossed-out price is not trusted. What an item "usually" costs is
 1. the price we have seen ourselves for most of the last 90 days, once we have watched it for 14 days;
 2. until then, an estimate: the crossed-out price less the discount that brand gives on almost everything."""
import bisect,gzip,json,os,re,statistics,sys,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
import shops
BRANDS={'outfitters.com.pk':('Outfitters',''),'breakout.com.pk':('Breakout',''),'engine.com.pk':('Engine',''),'www.gulahmedshop.com':('Gul Ahmed',''),'www.junaidjamshed.com':('J.',''),
 'www.almirah.com.pk':('Almirah',''),'www.alkaramstudio.com':('Alkaram','women'),'bonanzasatrangi.com':('Bonanza Satrangi',''),'nishatlinen.com':('Nishat Linen','women'),'beechtree.pk':('Beechtree','women'),
 'pk.ethnc.com':('Ethnic','women'),'www.limelight.pk':('Limelight','women'),'www.bata.com.pk':('Bata',''),'www.servis.pk':('Servis',''),'www.ndure.com':('Ndure',''),'stylo.pk':('Stylo','women'),'www.hushpuppies.com.pk':('Hush Puppies',''),
 'www.daraz.pk':('Daraz','tech'),'priceoye.pk':('PriceOye','tech'),**{h:(n,'tech') for h,n in shops.SHOPIFY.items()}}
WATCHED,WINDOW,PER_BRAND=14,90,450
MOST={'www.daraz.pk':1200}
TODAY=int(time.time()//86400)
def get(u,tries=3):
  for i in range(tries):
    try:
      r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; price-checker)','Accept-Encoding':'gzip'}),timeout=40);b=r.read()
      return json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b)
    except Exception as e:
      if i==tries-1: raise
      time.sleep(3*(i+1))
def fetch(h):
  if h=='www.daraz.pk': return shops.daraz()
  if h=='priceoye.pk': return shops.priceoye()
  try: cur=get(f'https://{h}/cart.js',1).get('currency')
  except Exception: cur=None
  if cur not in(None,'PKR'): raise RuntimeError('prices in '+cur)
  out={}
  for p in range(1,101):
    P=get(f'https://{h}/products.json?limit=250&page={p}')['products']
    for x in P: out[x['id']]=x
    if len(P)<250: break
    time.sleep(.4)
  return list(out.values())

W=lambda s:re.compile(r'(?<![a-z])(?:'+s+r')(?![a-z])')
KIDS,WOMEN,MEN=W(r"kids?|boys?|girls?|junior|juniors|infants?|toddlers?|baby|bubble ?gummers|b-?first|school shoes?|\d+-\d+ ?y(ears|rs)?"),W(r"wom[ae]ns?|women's|lad(y|ies)|female|dupatta|lehenga|kurti|abaya"),W(r"m[ae]ns?|men's|gents?|male|menswear")
HOME=W(r"home|bed ?sheets?|bed ?ding|towels?|cushions?|comforters?|throw|quilts?|curtains?|duvet|pillows?|blankets?|rugs?|table (cover|cloth)|bath ?robe")
CATS=[(k,W(v)) for k,v in [
 ('skip',r"gift ?(card|box|voucher)s?|shopping bag|donation|sample|shoe (care|polish|cream|brush)|insoles?|laces?(?= polish)"),
 ('scent',r"fragrances?|perfumes?|body (spray|mist)|edp|edt|attar|deodorant"),('beauty',r"beauty|cosmetics?|skin ?care|lipsticks?|nail|makeup|soap|lotion|mascara"),
 ('jewel',r"jewell?ery|earrings?|necklaces?|bracelets?|bangles?|rings?"),
 ('socks',r"bras?|panty|panties|lingerie|socks?|underwear|boxers?|briefs?|vests?|trunks?|inners?|innerwear|loungewear|night ?(wear|suit)s?|sleepwear"),
 ('bags',r"(hand|shoulder|tote|cross ?body|school|travel|laptop)? ?bags?|clutch(es)?|backpacks?|wallets?|purses?"),
 ('shoes',r"shoes?|foot ?wear|sneakers?|sandals?|slippers?|slides?|heels?|pumps?|khuss?as?|loafers?|mocc?s|moccasins?|mocassino|boots?|chapp?als?|peshawari|flip[- ]?flops?|joggers? shoes?|formals?(?= shoes)|softys?|trainers?|court shoes?|clogs?|flats"),
 ('unstitched',r"un-?stitched|ready to stitch|fabric|\d+(\.\d+)? ?meters?|meter"),
 ('winter',r"jackets?|coats?|outer ?wear|hoodies?|sweat ?shirts?|sweaters?|cardigans?|pull ?overs?|puffers?|blazers?|waist ?coats?|shrugs?|capes?|zippers?"),
 ('scarf',r"shawls?|scar(f|ves)|stoles?|dupattas?(?! suit)|hijabs?|mufflers?|caps?|hats?|headwear|gloves?|beanies?|belts?|sunglasses|watch(es)?|ties?|cufflinks?|accessories|head ?bands?|hair"),
 ('eastern',r"\d ?-?(pc|pcs|piece|pieces)|(kameez|kurta|shalwar)[a-z &]*|kurtas?|kurtis?|kurti|suits?|abayas?|pret|co-?ords?|frocks?|lehenga|maxi|peshwas|saree|eastern"),
 ('bottoms',r"trousers?|jeans?|denims?|pants?|shorts?|joggers?|chinos?|bottoms?|culottes?|tights?|leggings?|skirts?|cargo|shalwars?|pajamas?|pyjamas?"),
 ('tops',r"t-?shirts?|tees?|polos?|shirts?|tops?|blouses?|uppers?|knits?|woven|tank|tunics?|dress(es)?|jump ?suits?|western")]]
def sort_out(p,h):
  if BRANDS[h][1]=='tech':
    k=p.get('kind') or shops.kind(p['title'],p['product_type'],h in shops.OWN_BRAND,None if h in shops.OWN_BRAND else p['tags'])
    if h=='alfatah.pk' and not re.search('elec|appliance',' '.join(p['tags']).lower()) or h in('telemart.pk','alfatah.pk') and not shops.known(p['title']): k=None
    return 'tech',k or 'skip'
  own=' '.join((p['title'],p['product_type'],p['vendor'],*(o['name'] for o in p['options']))).lower();tags=' '.join(p['tags'] if isinstance(p['tags'],list) else [p['tags']]).lower()
  own=re.sub(r'gul ?ahmed ideas pk|^ideas home','',own) if h=='www.gulahmedshop.com' and 'ideas home' not in own else own
  who=None
  for t in(own,tags):
    for n,r in(('home',HOME),('kids',KIDS),('women',WOMEN),('men',MEN)):
      if r.search(t): who=n;break
    if who: break
  who=who or BRANDS[h][1] or 'all'
  for t in(p['title'].lower(),p['product_type'].lower(),tags):
    for n,r in CATS:
      if r.search(t): return who,('home' if who=='home' and n not in('skip',) else n)
  return who,'home' if who=='home' else 'other'

def usual_seen(H,price):
  """Median price by days watched, or None when we have not watched long enough. H=[last seen, day, price, day, price, …]"""
  ev=[(max(d,TODAY-WINDOW),q) for d,q in zip(H[1::2],H[2::2])]
  if TODAY-ev[0][0]<WATCHED: return None
  span=sorted((q,(ev[i+1][0] if i+1<len(ev) else TODAY+1)-d) for i,(d,q) in enumerate(ev));half=sum(n for _,n in span)/2
  for q,n in span:
    half-=n
    if half<=0: return q

def read(h,P,old):
  """Items in stock, and the updated price memory of one brand."""
  items=[];mem={k:v for k,v in old.items() if TODAY-v[0]<120}
  for p in P:
    V=p['variants'];A=[v for v in V if v.get('available')]
    if not A: continue
    v=min(A,key=lambda v:float(v['price']));price=round(float(v['price']));was=round(float(v['compare_at_price'] or 0))
    if price<150 or not p['images']: continue
    if was<=price or price/was<.12: was=0          # beyond 88% off is a typing slip in the shop's list
    who,cat=sort_out(p,h)
    if cat=='skip': continue
    k=str(p['id']);H=mem.get(k) or [TODAY,TODAY,price]
    if H[-1]!=price: H+= [TODAY,price]
    H[0]=TODAY
    while len(H)>5 and H[3]<TODAY-WINDOW: del H[1:3]
    mem[k]=H
    at=next((i for i,o in enumerate(p['options']) if 'size' in o['name'].lower()),None)
    size=lambda V:list(dict.fromkeys(str(x[f'option{at+1}']) for x in V)) if at is not None else []
    cheap=[x for x in A if float(x['price'])==float(v['price'])]
    items.append(dict(k=k,h=h,t=re.sub(r'\s+',' ',p['title']).strip(),u=p['handle'],img=p['images'][0]['src'],who=who,cat=cat,p=price,was=was,sz=size(cheap),all=len(size(V)),H=H,same=shops.same(p['title'],cat) if who=='tech' else None,**{q:p[q] for q in('url','stars','reviews','sold','mall','seller') if p.get(q)}))
  return items,mem

def judge(items):
  by={}
  for x in items:
    by.setdefault(x['h'],[]).append(x)
    if x['who']=='tech': by.setdefault((x['h'],x['cat']),[]).append(x)   # a big shop has a different habit for phones than for earbuds
  habit={}
  for h,X in by.items():
    on=[1-x['p']/x['was'] for x in X if x['was']];share=len(on)/len(X)
    habit[h]=(share,statistics.median([1-x['p']/x['was'] if x['was'] else 0 for x in X]))
  peers={}
  for x in items: peers.setdefault((x['who'],x['cat']),[]).append(x)
  rank={g:sorted(x['p'] for x in X) for g,X in peers.items() if len(X)>=40 and len({x['h'] for x in X})>=3 and g[1]!='other' and g[0]!='tech'}
  twins={}
  for x in items:
    if x['same']: twins.setdefault(x['same'],[]).append(x)
  sellers={}
  for x in items:
    if x.get('seller') and x['was']: sellers.setdefault(x['seller'],[]).append(1-x['p']/x['was'])
  def custom(x):
    c=habit[(x['h'],x['cat'])][1] if x['who']=='tech' and len(by[x['h'],x['cat']])>=40 else habit[x['h']][1]
    if x['who']!='tech': return c
    # A maker whose own shop always sells far below its tags does so everywhere; so does a single seller on Daraz.
    for r,h in(('zero','zerolifestyle.co'),('audionic|dany','www.audionic.co'),('ronin','ronin.pk')):
      if h in habit and re.search(rf'\b({r})\b',x['t'].lower()): c=max(c,habit[h][1])
    own=sellers.get(x.get('seller'),[])
    return max(c,statistics.median(own)) if len(own)>=5 else c
  for x in items:
    x['habit']=custom(x)
    seen=usual_seen(x['H'],x['p']);x['seen']=seen is not None
    x['usual']=seen or round(x['was']*(1-custom(x))) if (seen or x['was']) else x['p']
    x['real']=max(0,1-x['p']/x['usual']) if x['usual'] else 0
    r=rank.get((x['who'],x['cat']));x['cheaper']=(len(r)-bisect.bisect_right(r,x['p']))/len(r) if r else None
    if not x['seen'] and x['cat'] in('phone','laptop','tv','appliance','kitchen','camera') and x['real']>.35: x['usual']=x['p'];x['real']=0   # big items are never cut this much; the tag is wrong
    others={}
    for y in twins.get(x['same'],[]) if x['same'] else []:
      if y['h']!=x['h'] and .5<y['p']/x['p']<2 and y['p']<others.get(y['h'],y)['p']+1: others[y['h']]=y
    x['alt']=min(others.values(),key=lambda y:y['p']) if others else None;x['shops']=len(others)+1
    if x['alt']: x['usual']=max(x['p'],x['alt']['p']);x['real']=1-x['p']/x['usual']   # what another shop asks today for the same model says more than any tag
    if x['alt']: x['cheaper']=1. if x['p']<=x['alt']['p'] else 0.
    E=x['H'];x['drop']=1-E[-1]/E[-3] if len(E)>=5 and E[-2]>=TODAY-3 and E[-1]<E[-3] else 0
    x['low']=x['seen'] and x['p']<=min(E[2::2]) and x['real']>.05
    left=len(x['sz'])/x['all'] if x['all'] else 1
    x['score']=100*(.62*min(1,max(x['real'],x['drop'])/.6)+.23*(x['cheaper'] if x['cheaper'] is not None else .4)+.15*min(1,left*1.5))
    if x['alt'] and x['real']>=.08: x['score']+=12                  # proven against another shop, not only a tag
    if x['who']=='tech' and x['h'] not in shops.OWN_BRAND and not shops.known(x['t']): x['score']*=.8 if x.get('mall') else .65   # no maker's name to trust
    if x['all']>=4 and len(x['sz'])==1: x['score']*=.7
  return habit

def tell(items,state,status):
  """Phone alerts through ntfy.sh, only when the NTFY_TOPIC secret is set. At most three a run, never at night in Pakistan, each item once."""
  topic=os.environ.get('NTFY_TOPIC');sent=state.setdefault('_sent',{});new='_told' not in state;state['_told']=1
  try: want=json.load(open('alerts.json'))
  except FileNotFoundError: want={}
  ok=lambda x:(not want.get('who') or x['who'] in want['who']) and (not want.get('categories') or x['cat'] in want['categories']) and x['p']<=want.get('max_price',10**9) and x['cat'] not in('socks','other')
  best=sorted((x for x in items if (x['drop']>=.25 and x['real']>=.3 or x['score']>=want.get('min_score',88)) and ok(x) and x['k'] not in sent),key=lambda x:-(x['score']+60*x['drop']))
  if new:                                          # the first run only learns what is already there
    sent.update({x['k']:TODAY for x in best});return
  if not topic or not 8<=(time.gmtime().tm_hour+5)%24<22: return
  brands=set()
  for x in best:
    if len(brands)==3: break
    if x['h'] in brands: continue
    m=dict(topic=topic,title=f"{BRANDS[x['h']][0]}: Rs {x['p']:,}, usually about Rs {x['usual']:,}",message=x['t'][:90]+(f" (sizes {', '.join(x['sz'][:6])})" if x['sz'] else ''),click=x.get('url') or f"https://{x['h']}/products/{x['u']}",attach=x['img'],tags=['moneybag'])
    try: urllib.request.urlopen(urllib.request.Request('https://ntfy.sh',json.dumps(m).encode()),timeout=20)
    except Exception as e: print('alert not sent',type(e).__name__);return
    sent[x['k']]=TODAY;brands.add(x['h'])
  for k in [k for k,d in sent.items() if TODAY-d>120]: del sent[k]

def main():
  state_f,out_f=sys.argv[1:3];cache=sys.argv[4] if '--cache' in sys.argv else None
  try: state=json.load(open(state_f))
  except FileNotFoundError: state={}
  def one(h):
    try: return h,(json.load(open(f'{cache}/{h}.json')) if cache else fetch(h)),''
    except Exception as e: return h,None,f'{type(e).__name__}: {e}'[:160]
  items=[];status={}
  with ThreadPoolExecutor(len(BRANDS)) as ex:
    for h,P,err in ex.map(one,BRANDS):
      old=state.get(h,{})
      if P is not None:
        X,mem=read(h,P,old)
        # A list that suddenly halves in size or whose prices all jump is a fault (or another currency), not a sale.
        both=[x['p']/old[x['k']][-1] for x in X if x['k'] in old];was_live=sum(v[0]>=TODAY-2 for v in old.values())
        if not X or (was_live>50 and len(X)<was_live*.35) or (len(both)>30 and not .3<statistics.median(both)<3): err=f'list looks wrong ({len(X)} items)'
      if err: status[h]=dict(ok=0,why=err);print('SKIPPED',h,err);continue
      state[h]=mem;items+=X;status[h]=dict(ok=1,n=len(X))
  if not items: sys.exit('no brand could be read')
  habit=judge(items);tell(items,state,status)
  keep=[]
  for h in status:
    X=sorted((x for x in items if x['h']==h and x['real']>=.08 or x['h']==h and x['drop']>=.08),key=lambda x:-x['score']);status[h].update(name=BRANDS[h][0],kept=min(len(X),MOST.get(h,PER_BRAND)))
    if h in habit: status[h].update(share=round(habit[h][0],2),usual=round(habit[h][1],2))
    seen={}                                        # the same design in many colours should not fill the list
    for x in X:
      n=re.sub(r'[^a-z ]','',x['t'].lower())[:40],x['p'];seen[n]=seen.get(n,0)+1
      if seen[n]<=2 and status[h].setdefault('_',0)<MOST.get(h,PER_BRAND): keep.append(x);status[h]['_']+=1
    status[h]['kept']=status[h].pop('_',0)
  keep.sort(key=lambda x:-x['score'])
  hs=list(BRANDS)
  D=[dict(i=x['k'],b=hs.index(x['h']),t=x['t'][:90],u=x['u'],g=x['img'].split('?')[0],w=x['who'],c=x['cat'],p=x['p'],o=x['was'],n=x['usual'],r=round(x['real'],2),q=None if x['cheaper'] is None or x['alt'] else round(x['cheaper'],2),z=x['sz'][:14],a=x['all'],s=round(x['score']),**({'d':round(x['drop'],2)} if x['drop'] else {}),**({'v':1} if x['seen'] else {}),**({'l':1} if x['low'] else {}),**({'k':[x['alt']['p'],hs.index(x['alt']['h']),x['shops'],x['alt'].get('url') or 'https://'+x['alt']['h']+'/products/'+x['alt']['u']]} if x['alt'] else {}),**({'L':x['url']} if x.get('url') else {}),**({'m':[x['stars'],x['reviews'],x.get('sold',''),int(bool(x.get('mall'))),x.get('seller','')]} if x.get('stars') else {}),**({'h2':round(x['habit'],2)} if x['who']=='tech' else {})) for x in keep]
  first=min((v[1] for h,m in state.items() if h[0]!='_' for v in m.values()),default=TODAY)
  json.dump(dict(at=int(time.time()),since=first,total=len(items),onsale=sum(x['was']>0 for x in items),brands=[dict(host=h,**status[h]) if 'name' in status[h] else dict(host=h,name=BRANDS[h][0],**status[h]) for h in hs],deals=D),open(out_f,'w'),ensure_ascii=False,separators=(',',':'))
  json.dump(state,open(state_f,'w'),separators=(',',':'))
  print(len(items),'in stock;',len(D),'kept;',sum(status[h]['ok'] for h in hs),'of',len(hs),'brands')
if __name__=='__main__': main()
