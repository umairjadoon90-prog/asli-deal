"""Which deals are top picks: first a good thing, then a good price.
A discount alone never makes a pick. The maker, the class of the item (what it usually costs next to others of its kind), the material and the sizes left decide."""
import bisect,re
R=lambda s:re.compile(r'(?<![a-z])(?:'+s+r')(?![a-z])',re.I)
WORLD=R(r"skechers?|clarks|ecco|rockport|new balance|nike|adidas|asics|reebok|puma|timberland|geox|hoka|brooks|saucony|merrell|columbia|cole haan|hush puppies|weinbrenner|camper|aldo|steve madden|tommy hilfiger|calvin klein|under armou?r|on cloud|salomon|birkenstock|dr\.? ?martens|lacoste|vans|converse|mizuno")
WALK=R(r"skechers?|clarks|ecco|rockport|new balance|asics|hoka|brooks|saucony|merrell|geox|mizuno|cole haan|nike|adidas|reebok|puma|under armou?r")
SHOE_SHOPS=('www.hushpuppies.com.pk','www.bata.com.pk','www.urbansole.com.pk','www.ndure.com','jangomall.com','breakout.com.pk','outfitters.com.pk','www.julke.pk','paylessfactoryoutlet.com','stepabove.pk','gomilaintersole.pk')
CLOTH_SHOPS=('outfitters.com.pk','breakout.com.pk','engine.com.pk','www.gulahmedshop.com','www.junaidjamshed.com','www.almirah.com.pk','www.alkaramstudio.com','bonanzasatrangi.com','nishatlinen.com','beechtree.pk','pk.ethnc.com','www.exportleftovers.com')
MAKERS=R(r"samsung|apple|iphone|xiaomi|redmi|poco|oneplus|google|sony|jbl|anker|soundcore|baseus|ugreen|joyroom|amazfit|haylou|soundpeats|edifier|skullcandy|sennheiser|bose|marshall|logitech|razer|hyperx|a4tech|redragon|sandisk|kingston|samsung|seagate|western digital|crucial|adata|lexar|tp-?link|philips|braun|panasonic|kenwood|dawlance|haier|gree|orient|pel|tcl|lg|hisense|dyson|tefal|moulinex|delonghi|black ?(?:&|and|\+) ?decker|bosch|canon|epson|hp|dell|lenovo|asus|acer|msi|aoc|viewsonic|super asia|westpoint|anex|remington|babyliss|oraimo|audionic")
GOODS=R(r"(genuine|real|pure|full[- ]grain|cow|100%) leather|leather upper|upper(?: material)?:? ?(?:genuine )?leather|nubuck|suede");SYNTH=R(r"synthetic|artificial leather|faux|rexine|pu|pvc|vegan leather")
CLOTH=R(r"100% cotton|pure cotton|cotton|wool(?:len)?|cashmere|linen|silk|lawn|khaddar|karandi|cambric|jacquard|denim|fleece|leather")
SOLES=[(R(p),n) for p,n in((r'memory foam|memory impression','memory foam'),(r'ortholite','OrthoLite insole'),(r'arch ?(?:fit|support)','arch support'),(r'go ?walk','Go Walk sole'),(r'slip-?ins','slip-in heel'),(r'fresh foam','Fresh Foam sole'),(r'shock absor\w*','shock-absorbing sole'),(r'bounce','Bounce sole'),(r'cushion(?:ed|ing)','cushioned'),(r'(?:padded|soft) insole','padded insole'))]
NOSHOE=R(r"slides?|slippers?|slipon slipper|flip[- ]?flops?|thongs?|chapp?als?|crocs?|clogs?|cleats?|soccer|football|fg|ag|light-?up|foamies|wedge|rainbow|glitter|softy|paint|custom|bath|sample|heely?s?|basketball|spikes?|track")
NOCLOTH=R(r"shorts?|sando|vests?|caps?|p-cap|socks|ties?|minor fault|dupatta|stole|tights?|leggings?|pajamas?|pyjamas?|sleep|night|inner|tank|crop(?:ped)?|synthetic|sleeveless|filler|slip")
NOTECH=R(r"cables?|adapters?|clips?|straps?|cleaner|cover|case|holder|stand|filter|jacket|lights?|charger cable|car charger|glass|airmars|xkt.*")
OPEN=R(r"sandals?|slippers?|slides?|chapp?als?|peshawari|mules?|flip[- ]?flops?|birken\w*|thongs?")
BED=R(r"bed ?sheets?|bed ?ding|bed ?set|comforters?|quilts?|duvet|blankets?")

PLAIN=R(r'(?:genuine|real|pure|100%|full[- ]grain|top[- ]grain|cow|calf|sheep|goat) ?(?:hide )?(?:leather|suede)|cow ?hide|calfskin|sheepskin')
def about(p,h=None):
  """What the shop's own text says about material and comfort."""
  t=re.sub('<[^>]+>|&nbsp;',' ',p.get('body_html') or '')+' '+' '.join(p['tags'] if isinstance(p.get('tags'),list) else [])+' '+p['title'];g=(PLAIN if h in('breakout.com.pk','outfitters.com.pk') else GOODS).search(t) or h=='gomilaintersole.pk' and re.search(r'\b(?:calf|grain|suede|patent) ?(?:leather)?',t,re.I)      # a fashion shop's "suede" is a look, not a material
  flat=p.get('vendor','').lower().startswith('julk') and p.get('product_type') in('Flats','Comfort')      # mostly open sandals there
  return dict(sewn=bool(re.search(r'hand[- ](?:saddle[- ])?stitch',t,re.I)),tan=bool(re.search(r'italian',t,re.I)),quick=bool(re.search(r'quick[- ](?:release|pins?)',t,re.I)),office=bool(re.search(r'\boffice\b|\bformal\b|dress shoe|oxford|derby|brogue|loafer',t,re.I)),grain=next((n for r,n in((r'full[- ]grain','full-grain leather'),(r'top[- ]grain','top-grain leather'),(r'sheep ?skin|lamb ?skin|sheep leather|lamb leather','soft sheep leather'),(r'cow ?hide|cow leather','cow leather')) if re.search(r,t,re.I)),''),feat=[n for r,n in FEAT if r.search(t)][:3],open=flat or bool(OPEN.search(p['title']+' '+(p.get('product_type') or '')+' '+' '.join(p['tags'] if isinstance(p.get('tags'),list) else []))),leather=bool(g) and not re.search(r'faux|artificial leather|vegan leather|synthetic leather|pu leather',t,re.I),synth=bool(SYNTH.search(t)),sole=[n for r,n in SOLES if r.search(t)][:3],cloth=(CLOTH.search(p['title']+' '+re.sub(r'\b(?:denim|leather)\b','',t,flags=re.I)) or [''])[0].lower(),plastic=bool(re.search(r'\b(?:acrylic|polyester|nylon)\b',t,re.I)) and not re.search(r'cotton|wool|linen',t,re.I))      # "wear it with denim" does not make a T-shirt denim


def piece(t):
  return next((n for n,r in(('jacket',r'jacket|coat|puffer'),('knit',r'sweater|cardigan|knit|pullover'),('denim',r'jeans?|denim')) if re.search(rf'\b({r})',t,re.I)),'')
def picks(items,known):
  """Sets x['top'] (0-100) and x['why'] on the few items worth buying."""
  kind={}
  for x in items:
    if x.get('f') not in('used','lot'): kind.setdefault((x['who'],x['cat']),[]).append(x['usual'])
  for L in kind.values(): L.sort()
  market=leather_market(items);main={}
  LS=sorted(x['p'] for x in items if x['cat']=='shoes' and x['who']=='men' and x['h'] in SHOE_SHOPS and x['h'] not in('paylessfactoryoutlet.com','jangomall.com') and (x.get('about') or {}).get('leather') and not x['about'].get('open') and not x.get('f'));lshoe=LS[len(LS)//2] if len(LS)>=15 else None
  for x in items:
    if x['h'] in CLOTH_SHOPS and x.get('f')!='leftover' and x['who'] in('men','women','kids'): main.setdefault((x['who'],x['cat'],piece(x['t'])),[]).append(x['p'])
  for x in items:
    x['top']=0;t=x['t'];q=x.get('about') or {};L=kind.get((x['who'],x['cat']),[]);cls=bisect.bisect_left(L,x['usual'])/len(L) if len(L)>=30 else .5
    many=len(x['sz'])>=(3 if x['all']>=4 else 1) or not x['all'];save=x['usual']-x['p'];why=[];n_=len(x['sz']);x['last']=x['all']>=5 and 1<=n_<=max(2,.35*x['all'])
    if x['cat'] in('watch','strap'):
      r=(watch_pick if x['cat']=='watch' else strap_pick)(x)
      if not r: continue
      m,why=r
    elif x['cat']=='leather' or x.get('f')=='leftover':
      M=sorted(main.get((x['who'],x['cat'],piece(x['t'])),[]));x['below']=1-x['p']/M[len(M)//2] if len(M)>=8 else None
      r=leather_pick(x,market) if x['cat']=='leather' else leftover_pick(x)
      if not r: continue
      m,why=r
    elif x['cat']=='shoes':
      if x['who'] not in('men','women','kids') or NOSHOE.search(t): continue
      world=WORLD.search(t) or x['h']=='www.hushpuppies.com.pk'
      if x.get('f')=='used':
        size=float(x['sz'][0]) if x['sz'] and re.fullmatch(r'[\d.]+',x['sz'][0]) else 0
        if x['cond']<9 or not WALK.search(t) or x['p']>6000 or x['who']=='kids' or not(39.5<=size<=47 if x['who']=='men' else 35.5<=size<=41): continue
        m=62+(x['cond']-9)*10+(14 if q.get('sole') or re.search('skecher',t,re.I) else 0)+(8 if x['p']<=2000 else 0)
        why=[WALK.search(t)[0].title()+', a world maker','used, condition %d/10'%x['cond']]
      else:
        if x['h'] not in SHOE_SHOPS or not many and not(x['last'] and (world or q.get('leather'))): continue      # the last sizes of a good shoe are often the best price of all
        if x['h'] in('www.urbansole.com.pk','www.ndure.com','www.julke.pk') and not(q.get('leather') or len(q.get('sole',[]))>=2): continue
        if x['h']=='paylessfactoryoutlet.com':      # its sneakers are mostly copies; its leather office shoes are the find, judged against other shops and not its own "before" price
          c=1-x['p']/lshoe if lshoe else 0
          if not q.get('leather') or q.get('synth') or q.get('open') or c<.2 or x['p']<3500 or not re.search(r'loafer|oxford|formal|dress|derby|brogue|lace|boot|office|moc|leather shoe|penny|tassel',t,re.I): continue
          x['below']=c;x['top']=round(min(92,60+50*c+3*len(q.get('sole',[]))+(4 if re.search('full[- ]grain',q.get('grain') or '',re.I) else 0)));x['why']=['real leather, says the shop',f'{round(c*100)}% below what other shops ask for leather shoes','brand name not proven'];continue
        if x['h']=='gomilaintersole.pk' and x['real']<.25:      # ready-made pairs of a maker whose shoes are normally made to order
          continue
        if x.get('age',0)>(1100 if q.get('leather') else 540): continue
        if q.get('synth') and not world and not q.get('leather'): continue
        if x['usual']<(3000 if x['who']=='kids' else 5000) or x['real']<(.25 if world else .3) or x['p']>25000: continue
        if x['h']=='jangomall.com' and not q.get('leather') and not WALK.search(t): continue      # plastic fashion shoes at import prices
        m=40+60*min(.6,x['real'])+(16 if world else 0)+(10 if q.get('leather') else 0)+4*len(q.get('sole',[]))-(18 if q.get('open') else 0)      # closed shoes first: they are worn all day
        if world: why.append(('Hush Puppies' if x['h']=='www.hushpuppies.com.pk' else WORLD.search(t)[0].title())+', a world maker')
      if q.get('leather'): why.append('real leather, says the shop')
      why+=q.get('sole',[])
    elif x['who']=='tech':
      if NOTECH.search(t) or not MAKERS.search(t) or x['cat'] in('case','gadget'): continue
      if x['h']=='www.daraz.pk' and not x.get('mall'): continue
      near=x['alt'] is not None and x['real']>=.08
      proven=near or x.get('seen') and x['real']>=.12 or x['drop']>=.1
      if not proven or save<600: continue      # a shop's own crossed-out price proves nothing for electronics
      if x['stars'] <4.2 if x.get('stars') and x.get('reviews',0)>=5 else False: continue
      m=45+60*min(.6,x['real'])+(20 if near else 0)+(8 if x.get('reviews',0)>=20 else 0)+min(8,save/2500);why=[MAKERS.search(t)[0].title()+', a known maker']+(['cheaper than the next shop today'] if near else ['below the price we saw before'])
    elif x['who']=='home':
      if not BED.search(t) or x['h'] not in CLOTH_SHOPS or x['real']<.35 or x['usual']<5000: continue
      m=40+60*min(.6,x['real']);why=['bedding from a known mill']
    elif x['cat'] in('winter','eastern','unstitched','tops','bottoms') and x['who'] in('men','women','kids'):
      if x['h'] not in CLOTH_SHOPS or NOCLOTH.search(t) or not many and not(x['last'] and x['real']>=.4) or x.get('age',0)>400: continue      # last year's fashion
      # A better-than-ordinary item of its kind, now at an ordinary price or less.
      if cls<.5 or x['real']<.3 or save<(600 if x['who']=='kids' else 900): continue
      m=36+60*min(.6,x['real'])+22*(cls-.5)*2*.5+(6 if q.get('cloth') and q['cloth'] not in('fleece',) else 0)+(4 if x['cat']=='winter' else 0);why=[f'usually costs more than {round(cls*100)}% of its kind']+([q['cloth']] if q.get('cloth') else [])
    else: continue
    if x['drop']>=.15: m+=10
    if x['cat'] not in('leather','watch') and x.get('f')!='used': m+=4 if x.get('age',999)<60 else -5 if 240<x.get('age',0)<9999 else 0
    if x['all']>=4 and x['sz']: m+=4*min(1,len(x['sz'])/x['all'])
    x['top']=round(min(100,m));x['why']=why[:4]
  # One colour of a design, and no shop may fill a group.
  seen=set();n={}
  for x in sorted(items,key=lambda x:-x['top']):
    if not x['top']: break
    k=(x['h'],x['same'] or re.sub(r'[^a-z ]','',x['t'].lower())[:28].strip(),x['p']);g=(x['h'],x['who'],x['cat'],bool((x.get('about') or {}).get('open')),lkind(x['t']) if x['cat']=='leather' else '');u=(x['who'],x['cat'],g[4]);w=(x['who'],x['why'][0]) if x['cat']=='watch' else None      # no maker may fill the watches
    if x['cat']=='strap':      # one of each colour, and a few colours of each price, or one maker's cheapest line would be the whole section
      col=x['t'].split(' - ')[-1] if re.match(r'\W*E\d',x['t']) else re.split(r' (?:rally|minimal|full|parallel|hollow|hand)\b',x['t'],flags=re.I)[0];k=(x['h'],col.lower(),x['p']);w=(x['h'],'strap',x['p'])
    if k in seen or w and n.get(w,0)>=(8 if x['cat']=='strap' else 20) or n.get(g,0)>=((12 if g[3] else 60) if x['cat']=='shoes' else 30 if x['cat'] in('watch','strap') else 20) or n.get(u,0)>=(200 if x['cat']=='shoes' else 90 if x['cat']=='watch' else 12 if g[4] in('belt','wallet') else 60): x['top']=0;continue
    seen.add(k);n[g]=n.get(g,0)+1;n[u]=n.get(u,0)+1
    if w: n[w]=n.get(w,0)+1

WATCH_SHOPS=('timeporium.com','nizamwatch.com','shopows.pk','ecasiocentre.pk','watchclubpakistan.pk')
FINE=R(r"orient|seiko|citizen|casio|edifice|g-?shock|pro ?trek|tissot|omega|longines|rado|hamilton|certina|bulova|movado|mido|oris|tag heuer|roamer|timex")      # watchmakers
FASHION=R(r"fossil|skagen|emporio armani|armani|michael kors|festina|burberry|swatch|festina|maserati|guess|tommy hilfiger")                                 # good names, but you pay for the name
SMART=R(r"amazfit|haylou|mibro|kieslect|huawei|honor|garmin|fitbit|samsung|galaxy|apple|xiaomi|redmi|mi|oneplus|nothing|cmf|realme|zepp|infinix|soundpeats|imilab")
FEAT=[(R(p),n) for p,n in((r'swiss[- ]made','Swiss made'),(r'automatic(?! (?:calendar|date|led|light|day))|self[- ]winding','automatic'),(r'eco-?drive|tough solar|solar','runs on light'),(r'sapphire','sapphire glass'),(r'titanium','titanium'),(r'(?:100|200) ?m(?:eters?|etres?)?|(?:10|20) ?(?:bar|atm)','100 m water resistant'),(r'10[- ]year battery','10-year battery'))]
def watch(p,h):
  """(who, 'watch') for a wristwatch by a real maker, ('', 'skip') for scrap, copies and straps, None when it is no watch."""
  t=p['title'];all_=h in WATCH_SHOPS;looks=re.search(r'\bwatch(es)?\b|chronograph|\bedifice\b|g-?shock',t+' '+(p.get('product_type') or ''),re.I)
  if not all_ and not looks: return None
  if re.search(r'smart|\b(?:mi|redmi|fitness|samsung) band\b|\bfit\b|\bgps\b|watch faces',t,re.I) and not re.search(r'hybrid',t,re.I): return ('','skip') if all_ else None
  cost=min(float(v['price']) for v in p['variants'])
  part=r'\b(strap|box|bracelet|battery|tool)\b'      # a watch may come 'with box and strap'; a strap alone is cheap
  if re.search(part,t,re.I) and (not all_ or cost<10000): return ('','skip') if all_ or re.search('watch',t,re.I) else None
  if re.search(r'\b(winder|necklace|earrings?|ring|pen|pencil|ballpoint|rollerball|clock|stopwatch|jewel\w*|wallet|perfume|charger|cable|stand|case for|toy|kids?|calculator|repair)\b',t+' '+(p.get('product_type') or ''),re.I): return ('','skip') if all_ or re.search('watch',t,re.I) else None
  if re.search(r'\bmod(ded|ified|s)?\b|homage|replica|\bcopy\b|\bcustom|master quality',t,re.I): return '','skip'      # altered or imitation
  own='casio ' if h=='ecasiocentre.pk' else '';m=FINE.search(own+t+' '+(p.get('vendor') or '')) or FASHION.search(t)
  price=min(float(v['price']) for v in p['variants'])
  if not m or price<(2500 if re.search('casio|edifice|shock',m[0],re.I) else 12000) or not all_ and h not in('telemart.pk','alfatah.pk'): return '','skip'
  tags=' '.join(p['tags'] if isinstance(p.get('tags'),list) else []);s=t+' '+(p.get('product_type') or '')+' '+tags
  w=re.search(r"\bwom[ae]n'?s?\b|\blad(y|ies)\b|women’s",t+' '+(p.get('product_type') or ''),re.I) or re.search(r"\b(LTP|LA|LQ|LRW|BGA|BGD|SHE|LW|MSG|BA)-?\d",t) or not re.search(r"\b(men|mens|gents|male)\b",s,re.I) and re.search(r'\b(women|ladies)\b',tags,re.I)
  return ('women' if w else 'men'),'watch'
PREOWNED=R(r'pre-?owned?|pre-?own|used|second ?hand')
def reference(title,h):
  """The maker's model number, written the same way for every shop."""
  t=title.upper()
  if PREOWNED.search(title): return      # never compared with new ones
  if re.search(r'\bPAIR\b|\bCOUPLE|\bHIS\b.*\bHERS?\b|MTP.*LTP|LTP.*MTP',t): return      # two watches for one price
  for c in sorted(re.findall(r'\b[A-Z0-9]+(?:[-./][A-Z0-9]+)*\b',t),key=len,reverse=True):
    n=re.sub(r'[^A-Z0-9]','',c)
    if len(n)<6 or not re.search(r'\d{3}',n) or not re.search('[A-Z]',n) and not re.search(r'\.',c): continue
    if h=='alfatah.pk': n=re.sub(r'^CA(?=[A-Z]{2,3}[A-Z]?\d)','',n)
    if re.search('-',c) and re.match(r'(?:CA)?[A-Z]{1,3}[A-Z]?\d',n): n=re.sub(r'(?:DF|DR|UDF|CR|EF)$','',n);n=re.sub(r'VU?$','',n)
    return 'watch '+n
def watch_pick(x):
  m=FINE.search(x['t'])
  if not m or x['h'] not in WATCH_SHOPS and x['p']>=35000: return      # dear watches only from watch dealers
  near=x['alt'] is not None and x['real']>=.07;save=x['usual']-x['p']
  if not near and x['real']<.1 or save<1500: return
  if x['p']>(1500000 if re.search('omega',m[0],re.I) else 400000): return
  f=(x.get('about') or {}).get('feat',[])
  return min(100,round(62+80*min(.3,x['real'])+(10 if near else 0)+4*len(f)+(4 if re.search('orient|seiko|citizen|tissot|omega|longines|hamilton',m[0],re.I) else 0))),[m[0].title().replace('G-Shock','Casio G-Shock').replace('Edifice','Casio Edifice')+', a real watchmaker']+(['cheaper than the next dealer today'] if near else [])+(['pre-owned: see it in person first'] if PREOWNED.search(x['t']) else [])+f[:2]

STRAP_SHOPS=('leathermanpk.com','jildcraft.com','ecasiocentre.pk')
def strap(p,h):
  """A leather strap for an ordinary watch, with the widths in stock as its sizes; None for anything else. A strap is chosen by the gap between the lugs, so one without a width is no use."""
  t=p['title']
  if h not in STRAP_SHOPS or not re.search(r'\bstraps?\b',t,re.I) or re.search(r'apple|samsung|galaxy|fitbit|cuff|python|ostrich|fish|crocodile|alligator|camera|key ?chain|bag\b',t,re.I): return
  body=re.sub('<[^>]+>|&nbsp;',' ',p.get('body_html') or '')
  if FAKE.search(t+' '+body) or not re.search('leather',t+' '+body,re.I): return
  V=[]
  for v in p['variants']:
    m=re.match(r'\s*(1[6-9]|2[0-6]) ?mm\b',next((o for o in (v.get('option1'),v.get('option2'),v.get('option3')) if o and re.match(r'\s*\d\d ?mm\b',o,re.I)),''),re.I) or re.search(r'\b(1[6-9]|2[0-6]) ?mm\b',t,re.I)
    if m: V.append({**v,'option1':m[1]+' mm','option2':None,'option3':None})
  V.sort(key=lambda v:v['option1'])
  if not any(v.get('available') and v['option1'][:2] in('18','19','20','21','22') for v in V): return
  return {**p,'title':re.sub('Musatrd','Mustard',t.title()) if t.isupper() else t,'options':[dict(name='Size')],'variants':V}
def strap_pick(x):
  """Judged by leather, handwork and price together; a strap above Rs 6,000 is a luxury and no find."""
  q=x.get('about') or {}
  if x['p']>6000: return
  m=66+(9 if q.get('sewn') else 0)+(9 if q.get('tan') else 0)+(8 if x['p']<=2500 else 4 if x['p']<=3500 else -6)+(4 if re.search(r'black|brown|\btan\b|burgundy|natural|navy|blue',x['t'],re.I) else 0)-(14 if re.search('engraved',x['t'],re.I) else 0)+20*min(.3,x['real'])      # a plain strap goes with every watch, a cut pattern with few
  return min(100,round(m)),['real leather, says the shop']+(['Italian leather'] if q.get('tan') else [])+(['stitched by hand'] if q.get('sewn') else [])+(['quick to change, no tool needed'] if q.get('quick') else [])

LEATHER_SHOPS=('idreesleather.com','kordovanleather.com','www.thejacketmaker.pk','www.houseofleather.pk','hussainleathers.store','www.julke.pk')
FAKE=re.compile(r'faux|artificial leather|vegan leather|synthetic leather|\bpu\b|pu[- ]leather|leatherette|rexine|bonded',re.I)
KINDS=[('jacket',r'jackets?|coats?|blazers?|vests?|bombers?|shearling',11000),('small case',r'passport|sleeves?|pouch|key ?(?:case|holder|pouch|chain)s?|toiletry|make ?up|organi[sz]er|airpods?|travel accessories|money clip|watch',1e9),('belt',r'belts?',1500),('wallet',r'wallets?|card ?holders?|bi-?fold|purses?',1500),('backpack',r'back ?packs?|rucksack',8000),
 ('office bag',r'laptop|briefcases?|office|document|messenger|file ?bag|portfolio',8000),('travel bag',r'duff(?:le|el)|weekender|trolley|travel ?bags?|gym bag',9000),('bag',r'totes?|hand ?bags?|cross ?body|sling|shoulder bags?|clutch(?:es)?|satchel|bags?',4000)]
def leather(p,h):
  """(who, 'leather') for real leather jackets, bags, wallets and belts; ('', 'skip') for made-to-order payments and the like; None when it is something else."""
  t=p['title'];ty=p.get('product_type') or '';own=h in LEATHER_SHOPS
  if own and re.search(r'\bcustom\b|payment|instal?ment|embroidery|deposit|add[- ]on|\bpatch|x ?\d+\b|sample|swatch|gift|bundle|optical|glasses|canvas',t,re.I): return '','skip'
  body=re.sub('<[^>]+>|&nbsp;',' ',p.get('body_html') or '')
  k=lkind(t) or lkind(ty)
  if not own and h not in('www.hushpuppies.com.pk','breakout.com.pk') or h=='breakout.com.pk' and not PLAIN.search(t+' '+body): return None
  if not k or re.search(r'shoes?|boots?|loafers?|sneakers?|sandals?|gloves?|hat\b',t+' '+ty,re.I): return None
  if h=='www.julke.pk' and k=='jacket': return None
  if FAKE.search(t+' '+body) or not (GOODS.search(t+' '+body) or own and re.search(r'leather|suede|shearling|cowhide|sheepskin',t+' '+ty+' '+body,re.I)): return None
  if min(float(v['price']) for v in p['variants'])<next(f for n,_,f in KINDS if n==k): return ('','skip') if own else None
  w=re.search(r"\bwom[ae]n'?s?\b|women’s|\blad(?:y|ies)\b|\bgirls?\b|\btote|clutch",t+' '+ty,re.I) or (h=='www.julke.pk' and 'women' in str(p.get('tags')).lower())
  return ('women' if w else 'men'),'leather'
def lkind(t): return next((n for n,r,_ in KINDS if re.search(rf'\b(?:{r})\b',t,re.I)),None)
def leather_market(items):
  """What a real leather jacket, backpack… usually costs: the middle of the leather shops' own middle prices."""
  import statistics as st
  by={}
  for x in items:
    if x['cat']=='leather' and x['h'] in LEATHER_SHOPS: by.setdefault(lkind(x['t']),{}).setdefault(x['h'],[]).append(x['p'])
  return {k:st.median([st.median(L) for L in H.values() if len(L)>=2]) for k,H in by.items() if sum(len(L)>=2 for L in H.values())>=3}
def leather_pick(x,market):
  k=lkind(x['t']);m=market.get(k)
  if not m or x['p']>45000 or x['all']>=4 and len(x['sz'])<3 and k=='jacket': return
  c=1-x['p']/m
  if not (c>=.2 or x['real']>=.2 and c>=-.05): return
  g=(x.get('about') or {}).get('grain');soft=g=='soft sheep leather' and k in('backpack','office bag','travel bag')      # thin for a heavy load
  return min(100,round(62+45*min(.5,max(c,0))+45*min(.5,x['real'])+(5 if g else 0)-(12 if k in('belt','wallet') else 0)-(12 if soft else 0))),['real leather, says the shop']+([f'{round(c*100)}% below the usual price of a leather {k}'] if c>=.1 else [])+(['soft sheep leather: not for heavy loads'] if soft else [g] if g else [])
def leftover_pick(x):
  """Export leftovers are bought for the make, so: warm, knitted or denim pieces without faults, at less than half of what the big brands ask."""
  t=x['t']
  if x['cat'] not in('winter','bottoms') or not re.search(r'jacket|coat|puffer|sweater|cardigan|jeans|denim|\bknit',t,re.I) or re.search(r'fault|printed|activewear|fleece|cap\b',t,re.I): return
  if (x.get('about') or {}).get('plastic') and not re.search('puffer|jacket|coat',t,re.I): return
  c=x.get('below')
  if c is None or c<.3 or x['p']<1200: return
  return min(100,round(58+50*min(.6,c)+(4 if len(x['sz'])>=3 else 0))),['export leftover, made for a foreign brand',f"{round(c*100)}% below what big brands ask for the same kind"]

def f_used(x): return x.get('f')=='used'
def best(items,shown,today,n=15):
  """The few finds of the day. Each needs proof that the price is unusual, not only a sale sign; no shop or kind may fill the list, and what was shown for days makes room."""
  L=[]
  for x in items:
    x['best']=0
    if x['top']<78: continue
    if f_used(x) or x['h']=='jangomall.com' or x['cat'] in('kitchen','appliance') or x['cat']=='watch' and (x['h'] not in WATCH_SHOPS or re.search(r'\b[ML]TP-?(?:V|1[0-3])',x['t'])): continue      # used pairs, washing machines and the simplest watches are not finds
    q=x.get('about') or {};w=x['why'];full="normal price" if x.get('seen') else "shop's own full price";save=x['usual']-x['p'];s=x['top'];f=x.get('f');c=x['cat']
    if x['drop']>=.15: s+=25;proof=f"price fell {round(x['drop']*100)}% in the last days"
    elif x['alt'] and x['real']>=.12: s+=12+40*min(.3,x['real']);proof=f"Rs {save:,} less than the next shop"
    elif c=='leather':
      if lkind(x['t']) in('belt','wallet') or not x['real']>=.19 or (q.get('grain')=='soft sheep leather' and lkind(x['t'])!='jacket'): continue
      s+=8+20*x['real'];proof=f"Rs {save:,} below the {full}"
    elif f=='leftover':
      if (x.get('below') or 0)<.5: continue
      s+=4;proof='export piece at less than half of big-brand prices'
    elif x['h']=='paylessfactoryoutlet.com':
      if x.get('below',0)<.35: continue
      s+=2;proof=f"{round(x['below']*100)}% below what other shops ask for leather shoes"
    elif c=='shoes':
      if x['real']<.38 or q.get('open') or x['last'] or not(q.get('leather') or len(q.get('sole',[]))>=2 or WALK.search(x['t'])): continue
      s+=6+(10 if re.search('skechers',x['t'],re.I) else 0)+(12 if q.get('office') and x['who']=='men' else 0)+(6 if x['p']<=15000 else 0);proof=f"Rs {save:,} below the {full}"
    elif c=='watch' and x['real']>=.25: s+=4;proof=f"about Rs {save:,} below the {full}"
    elif x['who']=='tech' and x['real']>=.4 and save>=2500 and (x.get('stars') or 5)>=4.3: s+=2;proof=f"about Rs {save:,} below the {full}"
    elif c in('winter','eastern') and x['real']>=.4 and save>=2500 and x.get('age',999)<300: proof=f"Rs {save:,} below the {full}"
    else: continue
    days=today-shown.get(x['k'],today);L.append((s-6*max(0,days-2),x,proof))
  C={};out=[];limit=lambda k,m:C.get(k,0)<m
  for s,x,proof in sorted(L,key=lambda z:-z[0]):
    kind=(x['who'],x['cat'],x.get('f')=='used',lkind(x['t']) if x['cat']=='leather' else '');a,b,c=('h',x['h'],x['who']),('k',kind),('c',x['cat'])
    if len(out)>=n or not(limit(a,1) and limit(('s',x['h']),2) and limit(b,1 if x['who']=='tech' else 3 if x['cat']=='shoes' else 2) and limit(c,4)): continue
    for k in(a,b,c,('s',x['h'])): C[k]=C.get(k,0)+1
    x['best']=len(out)+1;x['proof']=proof;out.append(x)
  now={x['k'] for x in out}
  for k in list(shown):
    if k not in now and today-shown[k]>30: del shown[k]
  for k in now: shown.setdefault(k,today)
  return out
