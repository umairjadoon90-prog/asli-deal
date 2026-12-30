"""Reads the public price lists of the brands, remembers prices, and writes the best real deals.
Usage: check.py <state.json> <deals.json> [--cache DIR]   (--cache reads saved lists instead of the shops, for testing)

A shop's crossed-out price is not trusted. What an item "usually" costs is
 1. the price we have seen ourselves for most of the last 90 days, once we have watched it for 14 days;
 2. until then, an estimate: the crossed-out price less the discount that brand gives on almost everything."""
import calendar,bisect,gzip,html,json,os,re,statistics,sys,threading,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
import quality,shops
BRANDS={'outfitters.com.pk':('Outfitters',''),'breakout.com.pk':('Breakout',''),'engine.com.pk':('Engine',''),'www.gulahmedshop.com':('Gul Ahmed',''),'www.junaidjamshed.com':('J.',''),
 'www.almirah.com.pk':('Almirah',''),'www.alkaramstudio.com':('Alkaram','women'),'bonanzasatrangi.com':('Bonanza Satrangi',''),'nishatlinen.com':('Nishat Linen','women'),'beechtree.pk':('Beechtree','women'),
 'pk.ethnc.com':('Ethnic','women'),'www.limelight.pk':('Limelight','women'),'www.bata.com.pk':('Bata',''),'www.servis.pk':('Servis',''),'www.ndure.com':('Ndure',''),'stylo.pk':('Stylo','women'),'www.hushpuppies.com.pk':('Hush Puppies',''),
 'www.daraz.pk':('Daraz','tech'),'priceoye.pk':('PriceOye','tech'),**{h:(n,'tech') for h,n in shops.SHOPIFY.items()},
 'www.calza.com.pk':('Calza',''),'www.urbansole.com.pk':('Urbansole',''),'jangomall.com':('Jango Mall',''),'eminent.pk':('Eminent',''),'chasevalue.pk':('Chase Value',''),
 'www.exportleftovers.com':('Export Leftovers',''),'swag-kicks.com':('Swag Kicks',''),
 'idreesleather.com':('Idrees Leather','men'),'kordovanleather.com':('Kordovan','men'),'www.thejacketmaker.pk':('The Jacket Maker','men'),'www.houseofleather.pk':('House of Leather','men'),'hussainleathers.store':('Hussain Leathers','men'),'www.julke.pk':('Julke','women'),'paylessfactoryoutlet.com':('Payless Factory Outlet','men'),'stepabove.pk':('Step Above',None),'gomilaintersole.pk':('Gomila Intersole','men'),
 'timeporium.com':('Timeporium',''),'nizamwatch.com':('Nizam Watch House',''),'shopows.pk':('OWS',''),'ecasiocentre.pk':('ECasio Centre',''),'watchclubpakistan.pk':('Watch Club Pakistan',''),
 'leathermanpk.com':('Leather-Man','men'),'jildcraft.com':('Jild Craft','men')}      # these two are read for their watch straps only
HIDDEN={'www.exportleftovers.com':'leftover','swag-kicks.com':'used'}      # sellers without the usual brand premium
CLEAR=re.compile(r'clearance|closing (down|sale)|final sale|last pieces?',re.I)
COPY=re.compile(r'\breplicas?\b(?! (?:car|model|of))|master copy|first copy|\bgrade 1:1|\b1:1 (?:quality|premium|copy|replica)|mirror copy|\baaa\+? (?:quality|copy)|7a quality',re.I)      # shops say so themselves, in the small print
DENIAL=re.compile(r"\b(?:not?|never|isn.t|don.t (?:sell|deal in)|without)(?: an?| any)? (?:fakes?|first copy|master copy|replicas?|copy|copies)(?:(?: or|,|/| and)+ (?:replicas?|first copy|master copy|copies))*",re.I)
def copy(p):
  """Does the shop itself call it a copy? "Not a replica" does not count."""
  return bool(COPY.search(DENIAL.sub(' ',p['title']+' '+re.sub('<[^>]+>',' ',p.get('body_html') or '')+' '+str(p.get('tags') or ''))))
NOTYET=re.compile(r'pre-?order|sold ?out|coming soon|out of stock|notify me',re.I)
CLOSING=re.compile(r'(store|shop|business|brand|we are|we.re) (is |are )?(closing|shutting) (down|sale|forever)|closing[- ]down|going out of business|winding up|closure sale',re.I)
FOREIGN=re.compile(r'\b(ecco|clarks|stacy ?adams|hoka|skechers?|nike|adidas|puma|new balance|reebok|jordan|asics|under armou?r|converse|vans|crocs|yeezy|gucci|balenciaga)\b',re.I)
GENUINE=('stepabove.pk','swag-kicks.com','www.bata.com.pk','www.hushpuppies.com.pk')      # elsewhere a new pair of these for a few thousand rupees is a copy
SOFT=re.compile(r'memory foam|memory impression|ortholite|arch ?(?:fit|support)|go ?walk|slip-?ins|fresh foam|shock absor|\bbounce',re.I);PAD=re.compile(r'cushion(?:ed|ing)|padded insole|soft insole|soft footbed|cushiony',re.I)
def comfort(t):
  """Shoes the shop itself describes with a real comfort feature; the bare word "comfort" is on everything."""
  return bool(re.search('skecher',t,re.I) or SOFT.search(t) or len({m.lower()[:6] for m in PAD.findall(t)})>=2)
def condition(p):
  t=' '.join(p['tags']);m=re.search(r'\b0?(\d|10)/10\b',t)
  if m: return int(m[1])
  if 'brand new' in t.lower(): return 10
  b=(p.get('body_html') or '').lower();return 9 if re.search('excellent|like[- ]new',b) else 8 if 'very good' in b else 7
WATCHED,WINDOW,PER_BRAND=14,90,450
MOST={'www.daraz.pk':1200}
TODAY=int(time.time()//86400)
PACE=1.0 if os.environ.get('CI') else .25
_lock=threading.Lock();_next=[0.]
def turn(pause=0):
  """One request at a time for all shops together, PACE seconds apart; a shop that says "too many" makes everybody wait."""
  with _lock:
    now=time.time()
    if pause: _next[0]=max(_next[0],now+pause);return
    at=max(now,_next[0]);_next[0]=at+PACE
  time.sleep(max(0,at-now))
def get(u,tries=6):
  for i in range(tries):
    turn()
    try:
      r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (compatible; price-checker)','Accept-Encoding':'gzip'}),timeout=40);b=r.read()
      return json.loads(gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b)
    except Exception as e:
      if i==tries-1 or isinstance(e,urllib.error.HTTPError) and e.code in(401,403,404): raise
      if getattr(e,'code',0)==429:
        w=e.headers.get('Retry-After') or '';n=min(120,int(w) if w.isdigit() else 15*(i+1));print('asked to wait',n,'s by',u.split('/')[2],flush=True);turn(n)
      else: time.sleep(3*(i+1))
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
    if len(P)<200: break      # a full page can be a few short of 250 when the shop hides some items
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
  w=quality.watch(p,h) or quality.leather(p,h)
  if w: return w
  if BRANDS[h][1]=='lot':
    k=shops.kind(p['title'],p['product_type'],False,[]);return ('tech',k) if k else ('home','home')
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
  fakers={p.get('vendor') for p in P if h=='jangomall.com' and copy(p)}      # a seller there with one admitted copy is not trusted with the rest
  for p in P:
    band=quality.strap(p,h);p=band or p
    if not band and h in('leathermanpk.com','jildcraft.com'): continue
    V=p['variants'];A=[v for v in V if v.get('available')]
    if not A: continue
    v=min(A,key=lambda v:float(v['price']));price=round(float(v['price']));was=round(float(v['compare_at_price'] or 0))
    if price<150 or not p['images']: continue
    if NOTYET.search(p['title']+' '+str(p.get('vendor') or '')+' '+str(p.get('tags') or '')): continue
    if was<=price or price/was<.12: was=0          # beyond 88% off is a typing slip in the shop's list
    who,cat=('men','strap') if band else sort_out(p,h)
    if cat=='skip' or cat=='wear' and re.search(r'charg|cable|strap|protector|\bcase\b',p['title'],re.I) or cat=='wear' and not quality.SMART.search(p['title']) and h not in shops.OWN_BRAND: continue      # no-name smart watches are scrap
    if copy(p) or h=='jangomall.com' and p.get('vendor') in fakers: continue
    if h=='stepabove.pk':      # an authorised Skechers dealer, by its own word; its titles leave the maker out
      if p.get('product_type') in('Bags','Socks','Caps','Shoe Care'): continue
      cat='shoes';p={**p,'title':p['title'] if re.search('skechers',p['title'],re.I) else 'Skechers '+p['title']}
    if h=='gomilaintersole.pk':      # made-to-order pairs are no deal, and the single pairs without a description cannot be judged
      tags=' '.join(p['tags'])
      if not was and not re.search(r'\brtw\b',tags,re.I) or not p.get('body_html'): continue
      cat='shoes'
    X={}
    if h=='www.julke.pk' and cat=='other' and p['product_type']=='Comfort': cat='shoes'
    if cat=='other' and h in('www.bata.com.pk','www.hushpuppies.com.pk','jangomall.com') and re.search(r'shoe|footwear|sneaker|skecher|go walk',(p['title']+p['product_type']+' '.join(p['tags'])).lower()): cat='shoes'
    if h=='swag-kicks.com':
      cat='shoes' if cat=='other' and re.search('footwear|sneaker|shoe',' '.join(p['tags']+[p['title']]).lower()) else cat
      m=re.search(r'\bsize (\d\d(?:\.5)?)',p['title'],re.I) or re.search(r'(?<!\S)(3[5-9]|4[0-8])(?!\S)',' '.join(p['tags']));X=dict(cond=condition(p),one=[m[1]] if m else [])
      if m and (who=='all' or 'unisex' in (p['title']+str(p['tags'])).lower()): who='men' if float(m[1])>=41 else 'women' if float(m[1])>=36 else 'kids'
      if X['cond']<8: continue
    if cat=='shoes':
      if h not in GENUINE and price<9000 and FOREIGN.search(p['title']): continue
      if who!='kids' and comfort(p['title']+' '+' '.join(p['tags'] if isinstance(p['tags'],list) else [])+' '+re.sub('<[^>]+>',' ',p.get('body_html') or '')): X['comf']=1
    f=HIDDEN.get(h) or ('clearance' if CLEAR.search(p['title']+' '+' '.join(p['tags'] if isinstance(p['tags'],list) else [])) else None)
    if f: X['f']=f
    k=str(p['id']);H=mem.get(k) or [TODAY,TODAY,price]
    if H[-1]!=price: H+= [TODAY,price]
    H[0]=TODAY
    while len(H)>5 and H[3]<TODAY-WINDOW: del H[1:3]
    mem[k]=H
    at=next((i for i,o in enumerate(p['options']) if 'size' in o['name'].lower()),None)
    size=lambda V:list(dict.fromkeys(str(x[f'option{at+1}']) for x in V if x[f'option{at+1}']!='Default Title')) if at is not None else []
    cheap=[x for x in A if float(x['price'])==float(v['price'])]
    vol=re.compile(r'\b\d+ ?[GT]B\b',re.I);caps=len({x['price'] for x in V})>1 and vol.search(v.get('title') or '')      # several storage sizes in one listing: name the one this price is for
    items.append(dict(k=k,h=h,t=('Casio ' if h=='ecasiocentre.pk' and not band and 'casio' not in p['title'].lower() else '')+re.sub(r'\s+',' ',html.unescape(p['title'])).strip()+(' '+p['product_type'].strip() if cat=='leather' and not quality.lkind(p['title']) else ''),u=p['handle'],img=p['images'][0]['src'],who=who,cat=cat,p=price,was=was,sz=[('US ' if h=='stepabove.pk' else '')+z for z in size(cheap) if z.lower() not in('without','none','n/a')],all=len(size(V)),H=H,same=quality.reference(p['title'],h) if cat=='watch' else None if caps else shops.same(p['title'],cat) if who=='tech' else None,**{q:p[q] for q in('url','stars','reviews','sold','mall','seller') if p.get(q)},**X))
    if caps: items[-1]['t']+=f' ({caps[0]} for this price)'
    if X.get('one'): items[-1]['sz']=X['one']
    if p.get('created_at'): items[-1]['age']=max(0,TODAY-int(calendar.timegm(time.strptime(p['created_at'][:10],'%Y-%m-%d'))//86400))
    Q=[float(x['price']) for x in V if float(x['price'] or 0)>0]
    if Q and max(Q)>1.15*min(Q): items[-1]['mixed']=1      # hand towel and bath towel in one listing: when the small one comes back in stock, nothing got cheaper
    items[-1]['about']=quality.about(p,h) if 'body_html' in p else {}
    if p.get('tags') and h=='gomilaintersole.pk': items[-1]['rtw']=bool(re.search(r'\brtw\b',' '.join(p['tags']),re.I))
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
  for x in items:
    if x.get('f') not in('used','lot'): peers.setdefault((x['who'],x['cat']),[]).append(x)
  rank={g:sorted(x['p'] for x in X) for g,X in peers.items() if len(X)>=40 and len({x['h'] for x in X})>=3 and g[1]!='other' and g[0]!='tech'}
  twins={}
  for x in items:
    if x['same']: twins.setdefault(x['same'],[]).append(x)
  sellers={}
  for x in items:
    if x.get('seller') and x['was']: sellers.setdefault(x['seller'],[]).append(1-x['p']/x['was'])
  def custom(x):
    c=habit[(x['h'],x['cat'])][1] if x['who']=='tech' and len(by[x['h'],x['cat']])>=40 else habit[x['h']][1]
    # A maker whose own shop always sells far below its tags does so everywhere; so does a single seller on Daraz.
    for r,h in() if x['who']!='tech' else (('zero','zerolifestyle.co'),('audionic|dany','www.audionic.co'),('ronin','ronin.pk')):
      if h in habit and re.search(rf'\b({r})\b',x['t'].lower()): c=max(c,habit[h][1])
    if x['h']=='gomilaintersole.pk': return 0      # only its reduced and ready-made pairs are read, so its habit cannot be measured
    if x['h']=='jangomall.com': c=max(c,.55)            # its crossed-out prices are import prices nobody pays
    own=sellers.get(x.get('seller'),[])
    return max(c,statistics.median(own)) if len(own)>=5 else c
  for x in items:
    x['habit']=custom(x)
    seen=None if x.get('mixed') else usual_seen(x['H'],x['p']);x['seen']=seen is not None
    x['usual']=seen or round(x['was']*(1-custom(x))) if (seen or x['was']) else x['p']
    if x.get('f')=='used': x['usual']=x['p'];x['was']=0            # the "old price" of a used pair means nothing
    x['real']=max(0,1-x['p']/x['usual']) if x['usual'] else 0
    r=rank.get((x['who'],x['cat']));x['cheaper']=(len(r)-bisect.bisect_right(r,x['p']))/len(r) if r else None
    if not x['seen'] and x['cat'] in('phone','laptop','tv','appliance','kitchen','camera') and x['real']>.35: x['usual']=x['p'];x['real']=0   # big items are never cut this much; the tag is wrong
    others={}
    for y in twins.get(x['same'],[]) if x['same'] else []:
      if y['h']!=x['h'] and .5<y['p']/x['p']<2 and y['p']<others.get(y['h'],y)['p']+1: others[y['h']]=y
    x['alt']=min(others.values(),key=lambda y:y['p']) if others else None;x['shops']=len(others)+1
    if x['alt']: x['usual']=max(x['p'],x['alt']['p']);x['real']=1-x['p']/x['usual']   # what another shop asks today for the same model says more than any tag
    if x['alt']: x['cheaper']=1. if x['p']<=x['alt']['p'] else 0.
    E=x['H'];x['drop']=1-E[-1]/E[-3] if not x.get('mixed') and len(E)>=5 and E[-2]>=TODAY-3 and E[-1]<E[-3] else 0
    x['low']=x['seen'] and x['p']<=min(E[2::2]) and x['real']>.05
    left=len(x['sz'])/x['all'] if x['all'] else 1
    x['score']=100*(.62*min(1,max(x['real'],x['drop'])/.6)+.23*(x['cheaper'] if x['cheaper'] is not None else .4)+.15*min(1,left*1.5))
    if x['alt'] and x['real']>=.08: x['score']+=12                  # proven against another shop, not only a tag
    if x['who']=='tech' and x['h'] not in shops.OWN_BRAND and not shops.known(x['t']): x['score']*=.8 if x.get('mall') else .65   # no maker's name to trust
    if x['all']>=4 and len(x['sz'])==1: x['score']*=.7
    if x.get('comf') and (x['real']>=.08 or x['drop']): x['score']+=8
    if x.get('f') in('clearance','closing') and x['real']>=.2: x['score']+=5
    if x.get('f')=='used': x['score']=22+{8:8,9:20,10:28}[x['cond']]+(16 if FOREIGN.search(x['t']) else 0)+(14 if x['p']<=2000 else 8 if x['p']<=4000 else 0)+(8 if x.get('comf') else 0)+100*x['drop']
    if x.get('f')=='lot' and x['real']<.08: x['score']=30+(10 if shops.known(x['t']) else 0)
  return habit

def without(items,gone):
  """Judges again without the sold-out goods. The shop's other goods must stay in, or its usual discount would be worked out from its deals alone."""
  items=[x for x in items if x['k'] not in gone];habit=judge(items);quality.picks(items,shops.known)
  return items,habit

def newly(D,hosts,state,today):
  """Marks each deal with N, the days since it came on our list. One that falls another 8% or more counts as new again.
  Goods that leave and return within 30 days are not new. The first run goes by when the shop itself first showed them."""
  first='_new' not in state;N=state.setdefault('_new',{})
  for x in D:
    old=N.get(x['i'])
    if old: day=today if x['p']<=old[2]*.92 else old[0]
    elif first:
      mem=state.get(hosts[x['b']],{});m=mem.get(x['i']);began=min((v[1] for v in mem.values()),default=today)
      day=max(m[1],m[-2] if x.get('d') and len(m)>3 else 0) if m else 0
      if day<=began: day=today-30
    else: day=today
    N[x['i']]=[day,today,x['p'] if day==today or not old else old[2]]
    if today-day<=6: x['N']=today-day
    else: x.pop('N',None)
  for k in [k for k,v in N.items() if today-v[1]>30]: del N[k]

GROUPS={'men':'Men','women':'Women','kids':'Kids','tech':'Gadgets'}
def tell(items,state,status):
  """Phone alerts through ntfy.sh, only when the NTFY_TOPIC secret is set. Each group has its own channel: <topic>-men, -women, -kids, -gadgets.
  At most two a run and four a day for each, never at night in Pakistan, each item once."""
  topic=os.environ.get('NTFY_TOPIC');sent=state.setdefault('_sent',{});new='_told' not in state;state['_told']=1
  want=json.load(open('alerts.json'))
  def good(x):
    if x['k'] in sent or not x['top'] or x['p']>(150000 if x['cat']=='watch' else want['max_price'][x['who']]): return False
    return x['top']>=want['min_quality'][x['who']]
  hour=(time.gmtime().tm_hour+5)%24;days=state.setdefault('_day',{})
  for g,name in GROUPS.items():
    if g not in want['groups']: continue
    best=sorted((x for x in items if x['who']==g and good(x)),key=lambda x:-(x['top']+60*x['drop']+(6 if x['cat']=='shoes' else 0)))
    if new: sent.update({x['k']:TODAY for x in best[2:]})      # the first run learns what is already there, and leaves two to send
    if not topic or not 8<=hour<22: continue
    if days.get(g,[0])[0]!=TODAY: days[g]=[TODAY,0]
    brands=set()
    for x in best[:2] if new else best:
      if len(brands)==2 or days[g][1]>=4: break
      if x['h'] in brands: continue
      why='used, condition %d/10'%x['cond'] if x.get('cond') else f"next shop asks Rs {x['usual']:,}" if x['alt'] else f"usually about Rs {x['usual']:,}"
      m=dict(topic=f'{topic}-{name.lower()}',title=f"{name}: Rs {x['p']:,}, {why}",message=f"{x['t'][:90]} at {BRANDS[x['h']][0]}"+f". {'; '.join(x['why'][:3])}"+(f". Sizes: {', '.join(x['sz'][:6])}" if x['sz'] else ''),click=x.get('url') or f"https://{x['h']}/products/{x['u']}",attach=x['img'],tags=['moneybag'])
      try: urllib.request.urlopen(urllib.request.Request('https://ntfy.sh',json.dumps(m).encode()),timeout=20)
      except Exception as e: print('alert not sent',type(e).__name__);return
      sent[x['k']]=TODAY;brands.add(x['h']);days[g][1]+=1
  for k in [k for k,d in sent.items() if TODAY-d>120]: del sent[k]

def main():
  state_f,out_f=sys.argv[1:3];cache=sys.argv[4] if '--cache' in sys.argv else None
  try: state=json.load(open(state_f))
  except FileNotFoundError: state={}
  def closing(h):
    """Does the shop itself say on its front page that it is closing down?"""
    if cache or h in('www.daraz.pk','priceoye.pk'): return
    try: turn();t=re.sub(r'<(script|style).*?</\1>|<[^>]+>',' ',shops.page(f'https://{h}/',1),flags=re.S);return bool(CLOSING.search(t))
    except Exception: return
  def one(h):
    try:
      P=json.load(open(f'{cache}/{h}.json')) if cache else fetch(h)
      if closing(h): print('CLOSING DOWN?',h);shut.add(h)
      return h,P,''
    except Exception as e: return h,None,f'{type(e).__name__}: {e}'[:160]
  items=[];status={};shut=set()
  try: prev=json.load(open(out_f))
  except (FileNotFoundError,ValueError): prev=None
  with ThreadPoolExecutor(8) as ex:
    for h,P,err in ex.map(one,BRANDS):
      old=state.get(h,{})
      if P is not None:
        X,mem=read(h,P,old)
        if h in shut:
          for x in X: x['f']='closing'
        # A list that suddenly halves in size or whose prices all jump is a fault (or another currency), not a sale.
        both=[x['p']/old[x['k']][-1] for x in X if x['k'] in old];was_live=sum(v[0]>=TODAY-2 for v in old.values())
        if not X or (was_live>50 and len(X)<was_live*.35) or (len(both)>30 and not .3<statistics.median(both)<3): err=f'list looks wrong ({len(X)} items)'
      if err: status[h]=dict(ok=0,why=err);print('SKIPPED',h,err);continue
      state[h]=mem;items+=X;status[h]=dict(ok=1,n=len(X))
  if not items: sys.exit('no brand could be read')
  habit=judge(items);quality.picks(items,shops.known)
  if not cache:
    # PriceOye lists sold-out goods as if they were there, so every one we would show or compare with is opened first.
    alts={x['alt']['k'] for x in items if x['alt']};C=[x for x in items if x['h']=='priceoye.pk' and (x['real']>=.08 or x['top'] or x['drop'] or x['k'] in alts)]
    ok=shops.in_stock(C);print('PriceOye:',len(C),'opened,',len(C)-len(ok),'sold out or unclear')
    items,habit=without(items,{x['k'] for x in C}-ok)
    items=[x for x in items if x['h']!='priceoye.pk' or x['k'] in ok]
  quality.best(items,state.setdefault('_best',{}),TODAY);tell(items,state,status)
  keep=[]
  for h in status:
    X=sorted((x for x in items if x['h']==h and x['real']>=.08 or x['h']==h and (x['drop']>=.08 or x['top'] or x.get('f') in('used','lot') or x.get('comf') and (x['cheaper'] or 0)>=.6)),key=lambda x:(-x['top'],-x['score']));status[h].update(name=BRANDS[h][0],kept=min(len(X),MOST.get(h,PER_BRAND)))
    if h in habit: status[h].update(share=round(habit[h][0],2),usual=round(habit[h][1],2))
    seen={}                                        # the same design in many colours should not fill the list
    for x in X:
      n=re.sub(r'[^a-z ]','',x['t'].lower())[:40],x['p'];seen[n]=seen.get(n,0)+1
      if seen[n]<=2 and status[h].setdefault('_',0)<MOST.get(h,PER_BRAND): keep.append(x);status[h]['_']+=1
    status[h]['kept']=status[h].pop('_',0)
  keep.sort(key=lambda x:-x['score'])
  hs=list(BRANDS)
  D=[dict(i=x['k'],b=hs.index(x['h']),t=x['t'][:90],u=x['u'],g=x['img'].split('?')[0],w=x['who'],c=x['cat'],p=x['p'],o=x['was'],n=x['usual'],r=round(x['real'],2),q=None if x['cheaper'] is None or x['alt'] else round(x['cheaper'],2),z=x['sz'][:14],a=x['all'],s=round(x['score']),**({'d':round(x['drop'],2)} if x['drop'] else {}),**({'T':x['top'],'W':x['why']} if x['top'] else {}),**({'B':x['best'],'P':x['proof']} if x['best'] else {}),**({'v':1} if x['seen'] else {}),**({'f':x['f']} if x.get('f') else {}),**({'y':1} if x.get('comf') else {}),**({'j':1} if x.get('last') else {}),**({'e':x['cond']} if x.get('cond') else {}),**({'l':1} if x['low'] else {}),**({'k':[x['alt']['p'],hs.index(x['alt']['h']),x['shops'],x['alt'].get('url') or 'https://'+x['alt']['h']+'/products/'+x['alt']['u']]} if x['alt'] else {}),**({'L':x['url']} if x.get('url') else {}),**({'m':[x['stars'],x['reviews'],x.get('sold',''),int(bool(x.get('mall'))),x.get('seller','')]} if x.get('stars') else {}),**({'h2':round(x['habit'],2)} if x['who']=='tech' else {})) for x in keep]
  # A shop that could not be read keeps its last good prices for half a day (longer, and things have sold out), marked with their age.
  if prev:
    ph=[b['host'] for b in prev['brands']]
    for b in prev['brands']:
      h=b['host'];at=b.get('asof',prev['at'])
      if h in status and not status[h]['ok'] and b.get('ok') and time.time()-at<43200:
        status[h]={**{k:v for k,v in b.items() if k!='host'},'asof':at,'why':status[h]['why']}
        for x in prev['deals']:
          if ph[x['b']]==h and not('k' in x and ph[x['k'][1]] not in hs):
            x={**x,'b':hs.index(h)}
            if 'k' in x: x['k']=[x['k'][0],hs.index(ph[x['k'][1]]),*x['k'][2:]]
            D.append(x)
    D.sort(key=lambda x:-x['s'])
  newly(D,hs,state,TODAY)
  first=min((v[1] for h,m in state.items() if h[0]!='_' for v in m.values()),default=TODAY)
  json.dump(dict(at=int(time.time()),since=first,total=sum(b.get('n') or 0 for b in status.values()),onsale=round(sum((b.get('n') or 0)*(b.get('share') or 0) for b in status.values())),brands=[dict(host=h,**status[h]) if 'name' in status[h] else dict(host=h,name=BRANDS[h][0],**status[h]) for h in hs],deals=D),open(out_f,'w'),ensure_ascii=False,separators=(',',':'))
  json.dump(state,open(state_f,'w'),separators=(',',':'))
  print(len(items),'in stock;',len(D),'kept;',sum(status[h]['ok'] for h in hs),'of',len(hs),'brands')
if __name__=='__main__': main()
