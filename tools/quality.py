"""Which deals are top picks: first a good thing, then a good price.
A discount alone never makes a pick. The maker, the class of the item (what it usually costs next to others of its kind), the material and the sizes left decide."""
import bisect,re
R=lambda s:re.compile(r'(?<![a-z])(?:'+s+r')(?![a-z])',re.I)
WORLD=R(r"skechers?|clarks|ecco|rockport|new balance|nike|adidas|asics|reebok|puma|timberland|geox|hoka|brooks|saucony|merrell|columbia|cole haan|hush puppies|weinbrenner|camper|aldo|call it spring|steve madden|tommy hilfiger|calvin klein|under armou?r|on cloud|salomon|birkenstock|dr\.? ?martens|lacoste|vans|converse|mizuno")
WALK=R(r"skechers?|clarks|ecco|rockport|new balance|asics|hoka|brooks|saucony|merrell|geox|mizuno|cole haan|nike|adidas|reebok|puma|under armou?r")
SHOE_SHOPS=('www.hushpuppies.com.pk','www.bata.com.pk','www.urbansole.com.pk','www.ndure.com','jangomall.com','breakout.com.pk','outfitters.com.pk')
CLOTH_SHOPS=('outfitters.com.pk','breakout.com.pk','engine.com.pk','www.gulahmedshop.com','www.junaidjamshed.com','www.almirah.com.pk','www.alkaramstudio.com','bonanzasatrangi.com','nishatlinen.com','beechtree.pk','pk.ethnc.com','www.exportleftovers.com')
MAKERS=R(r"samsung|apple|iphone|xiaomi|redmi|poco|oneplus|google|sony|jbl|anker|soundcore|baseus|ugreen|joyroom|amazfit|haylou|soundpeats|edifier|skullcandy|sennheiser|bose|marshall|logitech|razer|hyperx|a4tech|redragon|sandisk|kingston|samsung|seagate|western digital|crucial|adata|lexar|tp-?link|philips|braun|panasonic|kenwood|dawlance|haier|gree|orient|pel|tcl|lg|hisense|dyson|tefal|moulinex|delonghi|black ?(?:&|and|\+) ?decker|bosch|canon|epson|hp|dell|lenovo|asus|acer|msi|aoc|viewsonic|super asia|westpoint|anex|remington|babyliss|oraimo|audionic")
GOODS=R(r"(genuine|real|pure|full[- ]grain|cow|100%) leather|leather upper|upper(?: material)?:? ?(?:genuine )?leather|nubuck|suede");SYNTH=R(r"synthetic|artificial leather|faux|rexine|pu|pvc|vegan leather")
CLOTH=R(r"100% cotton|pure cotton|cotton|wool(?:len)?|cashmere|linen|silk|lawn|khaddar|karandi|cambric|jacquard|denim|fleece|leather")
SOLES=[(R(p),n) for p,n in((r'memory foam|memory impression','memory foam'),(r'ortholite','OrthoLite insole'),(r'arch ?(?:fit|support)','arch support'),(r'go ?walk','Go Walk sole'),(r'slip-?ins','slip-in heel'),(r'fresh foam','Fresh Foam sole'),(r'shock absor\w*','shock-absorbing sole'),(r'bounce','Bounce sole'),(r'cushion(?:ed|ing)','cushioned'),(r'(?:padded|soft) insole','padded insole'))]
NOSHOE=R(r"slides?|slippers?|slipon slipper|flip[- ]?flops?|thongs?|chapp?als?|crocs?|clogs?|cleats?|soccer|football|fg|ag|light-?up|foamies|wedge|rainbow|glitter|softy|paint|custom|bath|sample|heely?s?|basketball|spikes?|track")
NOCLOTH=R(r"shorts?|sando|vests?|caps?|p-cap|socks|ties?|minor fault|dupatta|stole|tights?|leggings?|pajamas?|pyjamas?|sleep|night|inner|tank|crop(?:ped)?|sleeveless|filler|slip")
NOTECH=R(r"cables?|adapters?|clips?|straps?|cleaner|cover|case|holder|stand|filter|jacket|lights?|charger cable|car charger|glass")
OPEN=R(r"sandals?|slippers?|slides?|chapp?als?|peshawari|mules?|flip[- ]?flops?|birken\w*|thongs?")
BED=R(r"bed ?sheets?|bed ?ding|bed ?set|comforters?|quilts?|duvet|blankets?")

def about(p):
  """What the shop's own text says about material and comfort."""
  t=re.sub('<[^>]+>|&nbsp;',' ',p.get('body_html') or '')+' '+' '.join(p['tags'] if isinstance(p.get('tags'),list) else [])+' '+p['title'];g=GOODS.search(t)
  return dict(open=bool(OPEN.search(p['title']+' '+(p.get('product_type') or '')+' '+' '.join(p['tags'] if isinstance(p.get('tags'),list) else []))),leather=bool(g) and not re.search(r'faux|artificial leather|vegan leather|synthetic leather|pu leather',t,re.I),synth=bool(SYNTH.search(t)),sole=[n for r,n in SOLES if r.search(t)][:3],cloth=(CLOTH.search(p['title']+' '+t) or [''])[0].lower())

def picks(items,known):
  """Sets x['top'] (0-100) and x['why'] on the few items worth buying."""
  kind={}
  for x in items:
    if x.get('f') not in('used','lot'): kind.setdefault((x['who'],x['cat']),[]).append(x['usual'])
  for L in kind.values(): L.sort()
  for x in items:
    x['top']=0;t=x['t'];q=x.get('about') or {};L=kind.get((x['who'],x['cat']),[]);cls=bisect.bisect_left(L,x['usual'])/len(L) if len(L)>=30 else .5
    many=len(x['sz'])>=(3 if x['all']>=4 else 1) or not x['all'];save=x['usual']-x['p'];why=[]
    if x['cat']=='shoes':
      if x['who'] not in('men','women','kids') or NOSHOE.search(t): continue
      world=WORLD.search(t) or x['h']=='www.hushpuppies.com.pk'
      if x.get('f')=='used':
        size=float(x['sz'][0]) if x['sz'] and re.fullmatch(r'[\d.]+',x['sz'][0]) else 0
        if x['cond']<9 or not WALK.search(t) or x['p']>6000 or x['who']=='kids' or not(39.5<=size<=47 if x['who']=='men' else 35.5<=size<=41): continue
        m=62+(x['cond']-9)*10+(14 if q.get('sole') or re.search('skecher',t,re.I) else 0)+(8 if x['p']<=2000 else 0)
        why=[WALK.search(t)[0].title()+', a world maker','used, condition %d/10'%x['cond']]
      else:
        if x['h'] not in SHOE_SHOPS or not many: continue
        if x['h'] in('www.urbansole.com.pk','www.ndure.com') and not(q.get('leather') or len(q.get('sole',[]))>=2): continue
        if q.get('synth') and not world and not q.get('leather'): continue
        if x['usual']<(3000 if x['who']=='kids' else 5000) or x['real']<(.25 if world else .3) or x['p']>25000: continue
        m=40+60*min(.6,x['real'])+(16 if world else 0)+(10 if q.get('leather') else 0)+4*len(q.get('sole',[]))-(18 if q.get('open') else 0)      # closed shoes first: they are worn all day
        if world: why.append(('Hush Puppies' if x['h']=='www.hushpuppies.com.pk' else WORLD.search(t)[0].title())+', a world maker')
      if q.get('leather'): why.append('real leather, says the shop')
      why+=q.get('sole',[])
    elif x['who']=='tech':
      if NOTECH.search(t) or not MAKERS.search(t) or x['cat'] in('case','gadget'): continue
      if x['h']=='www.daraz.pk' and not x.get('mall'): continue
      near=x['alt'] is not None and x['real']>=.08
      if not near and x['real']<.25 or save<700: continue
      if x['stars'] <4.2 if x.get('stars') and x.get('reviews',0)>=5 else False: continue
      m=45+60*min(.6,x['real'])+(20 if near else 0)+(8 if x.get('reviews',0)>=20 else 0)+min(8,save/2500);why=[MAKERS.search(t)[0].title()+', a known maker']+(['cheaper than the next shop today'] if near else [])
    elif x['who']=='home':
      if not BED.search(t) or x['h'] not in CLOTH_SHOPS or x['real']<.35 or x['usual']<5000: continue
      m=40+60*min(.6,x['real']);why=['bedding from a known mill']
    elif x['cat'] in('winter','eastern','unstitched','tops','bottoms') and x['who'] in('men','women','kids'):
      if x['h'] not in CLOTH_SHOPS or NOCLOTH.search(t) or not many: continue
      # A better-than-ordinary item of its kind, now at an ordinary price or less.
      if cls<.6 or x['real']<(.3 if x['h']=='www.exportleftovers.com' else .4) or save<(700 if x['who']=='kids' else 1200): continue
      m=36+60*min(.6,x['real'])+22*(cls-.5)*2*.5+(6 if q.get('cloth') and q['cloth'] not in('fleece',) else 0)+(4 if x['cat']=='winter' else 0);why=[f'usually costs more than {round(cls*100)}% of its kind']+([q['cloth']] if q.get('cloth') else [])
    else: continue
    if x['drop']>=.15: m+=10
    if x['all']>=4 and x['sz']: m+=4*min(1,len(x['sz'])/x['all'])
    x['top']=round(min(100,m));x['why']=why[:4]
  # One colour of a design, and no shop may fill a group.
  seen=set();n={}
  for x in sorted(items,key=lambda x:-x['top']):
    if not x['top']: break
    k=(x['h'],re.sub(r'[^a-z ]','',x['t'].lower())[:28].strip(),x['p']);g=(x['h'],x['who'],x['cat'],bool((x.get('about') or {}).get('open')));u=(x['who'],x['cat'])
    if k in seen or n.get(g,0)>=((4 if g[3] else 12) if x['cat']=='shoes' else 6) or n.get(u,0)>=(40 if x['cat']=='shoes' else 20): x['top']=0;continue
    seen.add(k);n[g]=n.get(g,0)+1;n[u]=n.get(u,0)+1
