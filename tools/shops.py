"""Electronics: where to read, what kind of item it is, and which listings in different shops are the same product.
Only pages each shop's robots.txt leaves open are read. Shops that put up a robot check are left alone."""
import gzip,html,json,re,time,urllib.request
from concurrent.futures import ThreadPoolExecutor
SHOPIFY={'telemart.pk':'Telemart','alfatah.pk':'Al-Fatah','www.audionic.co':'Audionic','ronin.pk':'Ronin','zerolifestyle.co':'Zero Lifestyle','xiaomisale.com':'XiaomiSale'}
OWN_BRAND=('www.audionic.co','ronin.pk','zerolifestyle.co','xiaomisale.com')
DARAZ={'smartphones':'phone','featurephones':'phone','tablets':'laptop','laptops':'laptop','wireless-earbuds':'audio','headphones-headsets':'audio','portable-speakers':'audio','smart-watches':'wear','mobile-power-banks':'power','phone-tablet-chargers':'power',
 'televisions':'tv','led-tvs':'tv','refrigerators':'appliance','washing-machines':'appliance','air-conditioners':'appliance','water-dispensers':'appliance','heaters':'appliance','fans':'appliance','vacuum-cleaners':'appliance','microwaves':'kitchen','blenders':'kitchen','juicers':'kitchen',
 'hair-dryers':'care','gaming-consoles':'pc','mouse':'pc','monitors':'pc','computer-graphic-cards':'pc','external-hard-drives':'pc','memory-cards':'pc','routers':'pc','security-surveillance':'camera','drones':'camera'}
PRICEOYE={'mobiles':('phone',5),'wireless-earbuds':('audio',5),'smart-watches':('wear',5),'bluetooth-speakers':('audio',3),'power-banks':('power',3),'mobile-chargers':('power',3),'wireless-chargers':('power',1),'tablets':('laptop',2),'laptops':('laptop',3),'led-tv':('tv',2),'ac':('appliance',2),'refrigerators':('appliance',2),'trimmers-shaver':('care',2),'hair-dryers':('care',1),'hair-straightners-curlers':('care',1),'air-purifiers':('appliance',1)}
W=lambda s:re.compile(r'(?<![a-z0-9])(?:'+s+r')(?![a-z])')
NOT=W(r"toys?|dolls?|condoms?|delay|viga|diapers?|serum|cream|shampoo|perfumes?|lipsticks?|mascara|books?|stencil|zipp?ers?|pillows?|dress|thobes?|plush|puzzle|costume|organi[sz]ers?|kids|baby|safes?|faucets?|sinks?|desks?|chairs?|analog|chronograph|air fresheners?|seat covers?|refill|sticker|tyres?|used|refurbished|intimate|lunch|mugs?|thermos|flasks?|games?(?! ?(controller|pad))|jurassic|edition|steel stand|tables?|soap|razors?|eyelash|wall clock|nail|quartz|men'?s watch|ladies watch|drill|cotton|whistling|bamboo|stevia|dish ?wash(er)?|sculpture|lava|cuticle|jumpsuit")
KIND=[(k,W(v)) for k,v in [
 ('case',r"(back |flip |phone |mobile )?(cases?|covers?|pouch)|(screen )?protectors?|straps?|tempered|holders?|car mounts?|selfie sticks?|tripods?|laptop bags?|backpacks?|sleeves?|skins?|(running )?clips?"),
 ('wear',r"smart ?watch(es)?|(redmi|mi|xiaomi|galaxy|amazfit) (watch|band)( \w+)?|(fitness|smart) (band|ring|tracker)s?|smart rings?"),
 ('kitchen',r"air ?fryers?|microwaves?|ovens?|blenders?|grinders?|juicers?|choppers?|toasters?|kettles?|(coffee|sandwich|roti|waffle) (maker|machine)s?|food processors?|mixers?|hobs?|hoods?|cooking ranges?|cookers?|hot ?plates?|air ?wraps?(?! )"),
 ('care',r"hair (dryers?|straighteners?|curlers?|styler|styling)|trimmers?|shavers?|epilators?|clippers?|tooth ?brush(es)?|massagers?|blood pressure|glucose monitor|thermometers?|air wrap"),
 ('appliance',r"refrigerators?|fridges?|freezers?|washing machines?|washers?|dryers?|air conditioners?|inverter ac|(split|portable) ac|ac(?!/)|water (dispensers?|heaters?)|dispensers?|geysers?|heaters?|fans?|air (coolers?|purifiers?)|vacuums?( cleaners?)?|irons?|steamers?|insect killers?|solar|inverters?|ups"),
 ('tv',r"(smart |led |qled |oled |android |google )?(tvs?|televisions?)|smart led|projectors?"),
 ('power',r"power ?banks?|\d+ ?mah|(car |wall |wireless |clip )?chargers?|charging|cables?|adapters?|otg|usb hubs?"),
 ('audio',r"ear ?(buds?|phones?|pods?|cuffs?)|air ?(buds?|pods?|dots?|cuffs?)|buds|tws|head ?(phones?|sets?)|hands ?free|neck ?bands?|(bluetooth |portable |mini |trolley |trolly )?speakers?|sound ?bars?|party ?box|home theat(er|re)|microphones?|mics?"),
 ('camera',r"cameras?|webcams?|cctv|drones?|gimbals?|dash ?cams?|lens|door ?bells?"),
 ('laptop',r"laptops?|macbooks?|chromebooks?|notebooks? (pc|computer)|ipads?|(android|samsung|lenovo|xiaomi|galaxy|redmi|honor|huawei|tcl|kids)[a-z0-9 .+-]* (tablet|tab|pad)s?|galaxy tab|omnibook|thinkpad|ideapad|vivobook|elitebook|probook"),
 ('pc',r"gaming (mouse|keyboard|monitor|console|controller)|playstation|ps[45]|xbox|nintendo|monitors?|mouse|keyboards?|graphics? cards?|rtx ?\d+|ssds?|hard drives?|flash drives?|usb drives?|memory cards?|routers?|wi-?fi (router|extender)s?|controllers?|printers?|processors?|motherboards?|ram"),
 ('phone',r"smart ?phones?|iphones?|(feature|mobile) phones?|galaxy [aszmf]\d+|redmi|poco|infinix|tecno|itel|realme|oppo|vivo|qmobile|dual sim")]]
def kind(title,ptype='',own=False,tags=None):
  """tags is given for shops that sell everything: there an item needs an electronics word, and loose cases and covers are left out."""
  t=title.lower();p=ptype.lower()
  if NOT.search(t) or NOT.search(p): return None
  for s in(t,p):
    for k,r in KIND:
      if r.search(s): return None if k=='case' and tags is not None else k
  return 'gadget' if own else None

UA={'User-Agent':'Mozilla/5.0 (compatible; price-checker)','Accept-Encoding':'gzip'}
def page(u,tries=2):
  for i in range(tries):
    try:
      b=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=25).read()
      return (gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b).decode('utf8','replace')
    except Exception:
      if i==tries-1: raise
      time.sleep(4)
def product(id,title,url,img,price,was,kind,**x): return dict(id=id,title=title,handle='',url=url,images=[dict(src=img)],variants=[dict(available=True,price=price,compare_at_price=was)],options=[],product_type='',vendor='',tags=[],published_at='',kind=kind,**x)
MALL='116115'      # the badge carried by Haier, Dawlance, A4Tech, Logitech and other brand shops on Daraz, and not by ordinary sellers
COPY=re.compile(r"orig[a-z]*nal|100 ?%|air ?po[dt]s?|\bpods?\b|eirpo|\bultra watch|dyson|master copy|branded|imported")
def daraz_items(d,k):
  for x in d['mods'].get('listItems') or []:
    stars=float(x.get('ratingScore') or 0);n=int(re.sub(r'\D','',str(x.get('review') or ''))or 0)
    mall=any(i.get('domClass')==MALL for i in x.get('icons') or [])
    if not x.get('inStock',True) or stars<4.2 or n<(15 if mall else 100) or not x.get('image'): continue      # unknown sellers without a record are not "good deals"
    if not mall and (known(x['name']) or COPY.search(x['name'].lower())): continue      # an "original Samsung charger" for Rs 500 from an ordinary seller is most likely a copy
    if re.search(r'u ?s ?e ?d ',x['name'].lower()[:12]): continue
    what=kind(x['name'])
    if k=='wear' and what not in('wear','case'): continue      # plain wristwatches
    k2='case' if what=='case' and (k!='audio' or re.search('cover|silicone',x['name'].lower())) else k
    yield product('d'+str(x['itemId']),x['name'],'https:'+x['itemUrl'].split('?')[0],x['image'],x['price'],x.get('originalPrice') or 0,k2,stars=round(stars,1),reviews=n,sold=x.get('itemSoldCntShow') or '',seller=x.get('sellerName') or '',mall=mall)
def daraz(pages=4,slugs=None):
  """Two gentle readers. After four refusals in all, Daraz has asked us to stop, and we do."""
  out={};bad=[]
  def read(s):
    for p in range(1,pages+1):
      if len(bad)>=4: return
      try: L=json.loads(page(f'https://www.daraz.pk/{s}/?ajax=true&page={p}'))['mods'].get('listItems') or []
      except Exception as e: bad.append(f'{s} {p} {type(e).__name__}');return
      for x in daraz_items(dict(mods=dict(listItems=L)),DARAZ[s]): out.setdefault(x['id'],x)
      time.sleep(.5)
      if len(L)<40: return
  with ThreadPoolExecutor(2) as ex: list(ex.map(read,slugs or DARAZ))
  if bad: print('Daraz pages not read:',bad,flush=True)
  if len(out)<100 and not slugs: raise RuntimeError('Daraz stopped answering')
  return list(out.values())
def priceoye_items(h,k):
  for b in re.split(r'<div class="productBox',h)[1:]:
    u=re.search(r'href="(https://priceoye\.pk/[^"]+)"',b);t=re.search(r'<h4[^>]*>(.*?)</h4>',b,re.S);pr=re.search(r'price-box[^>]*>.*?</sup>\s*([\d,]+)',b,re.S);was=re.search(r'price-diff-retail[^>]*>.*?</sup>\s*([\d,]+)',b,re.S);im=re.search(r'(https://images\.priceoye\.pk/[^" ]+270x270\.webp)',b)
    if not(u and t and pr and im) or re.search('out of stock|coming soon',b[:5000],re.I): continue
    name=html.unescape(re.sub('<[^>]+>','',t[1])).strip();st=re.search(r'"Rating Star"[^>]*><span class="h6">([\d.]+)</span><span class="p6 space">(\d+)',b)
    yield product('p'+u[1].split('.pk/')[1],name,u[1],im[1],pr[1].replace(',',''),was[1].replace(',','') if was else 0,k,**(dict(stars=float(st[1]),reviews=int(st[2])) if st else {}))
def sold_out(h):
  """A PriceOye item page says "availability":"out of stock"; its list pages do not. A page that says neither is not trusted."""
  A=[re.sub(r'\W','',a).lower() for a in re.findall(r'"availability":"([^"/\\]+)"',h)]
  return 'instock' not in A
def in_stock(items,read=None):
  """Opens the page of each item and returns the ids of those that can really be bought now."""
  def one(x):
    try: h=(read or page)(x['url'])
    except Exception: return None
    if not read: time.sleep(.6)
    return None if sold_out(h) else x['k']
  with ThreadPoolExecutor(3) as ex: return {k for k in ex.map(one,items) if k}
def priceoye(cats=None,limit=9):
  out={}
  for s,(k,n) in (cats or PRICEOYE).items():
    for p in range(1,min(n,limit)+1):
      L=list(priceoye_items(page(f'https://priceoye.pk/{s}'+(f'?page={p}' if p>1 else '')),k));fresh=[x for x in L if x['id'] not in out]
      for x in fresh: out[x['id']]=x
      time.sleep(.5)
      if not fresh: break
  return list(out.values())

MAKERS='haier dawlance pel orient tcl samsung lg gree kenwood philips panasonic westpoint anex geepas black+decker braun delonghi tefal hisense changhong ruba sony toshiba boss gfc royal super asia nasgas canon homage ecostar kenmore beurer sencor cambridge deuron midas aardee westinghouse hitachi sharp bosch electrolux jbl anker hp dell lenovo asus acer logitech'.split()
KNOWN=re.compile(r'(?<![a-z0-9])('+'|'.join(re.escape(w) for w in MAKERS+'samsung apple iphone ipad macbook xiaomi redmi poco infinix tecno itel realme oppo vivo oneplus honor huawei nokia motorola google nothing cmf zte nubia baseus joyroom ugreen aukey oraimo mcdodo ldnio soundpeats edifier skullcandy sennheiser marshall bose beats haylou amazfit kieslect mibro imilab hifuture qcy audionic ronin zero dany faster space sandisk kingston adata seagate transcend lexar crucial tp-link tplink tenda mercusys d-link redragon a4tech bloody razer steelseries corsair hyperx msi aoc viewsonic benq gigabyte zotac intel amd nvidia playstation nintendo xbox epson brother pantum nikon fujifilm gopro dji insta360 godox hikvision dahua ezviz imou kemei vgr wahl babyliss remington dyson midea signature kenwood westpoint nutricook moulinex ninja singer waves multynet ecostar crown inverex ziewnic itel tronsmart belkin spigen rapoo microsoft garmin fitbit'.split())+r'|west point|black (?:and|&) decker|glam gas|super asia)(?![a-z])')
known=lambda title:bool(KNOWN.search(title.lower()))
def same(title,k):
  """A key shared by listings of the very same product, or None when we cannot be sure."""
  t=re.sub(r'[™®“”"]','',title.lower())
  if k=='phone':
    if re.search(r'non.?pta|jv|cpid|used|patch',t): return
    m=re.search(r'(\d+) ?gb? ?(?:ram)?[ +/|,&-]+(\d+) ?(gb|tb)',t)
    if not m: return
    name=re.sub(r'\([^)]*$|smartphone|mobile phone|mobile|official|dual sim|\bnew\b','',t[:m.start()]);name=re.sub(r'[^a-z0-9+ ]',' ',name).split()
    name=[w for w in name if w not in('gb','ram','rom','with','the','xiaomi','apple')]
    if len(name)<2 or not any(re.search(r'\d',w) for w in name) or len(name)>7: return
    return 'phone '+' '.join(name)+f' {m[1]}/{m[2]}{m[3]}'
  if k in('appliance','kitchen','tv','care'):
    mk=next((w for w in MAKERS if re.search(rf'\b{re.escape(w)}\b',t)),None)
    codes=[re.sub(r'[^a-z0-9]','',c) for c in re.findall(r'\b[a-z]{2,}[a-z0-9]*(?:[-/][a-z0-9]+)*\b|\b[a-z]{2,4} \d{3,}[a-z]*\b',t)]
    codes=[c for c in codes if len(c)>=5 and len(re.findall(r'\d',c))>=3 and len(re.findall('[a-z]',c))>=2 and not re.search(r'(watts?|ltrs?|liters?|litres?|hz|btu|mah|kg)$',c)]
    if mk and len(codes)==1: return f'{mk} {codes[0]}'
