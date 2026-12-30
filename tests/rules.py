"""Rule checks: python3 -B tests/rules.py  (every line must say PASS)"""
import os,tempfile
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));TMP=tempfile.mkdtemp()
open(TMP+'/alerts.json','w').write('{"groups": ["men", "women", "kids", "tech"], "max_price": {"men": 25000, "women": 25000, "kids": 8000, "tech": 150000}, "min_quality": {"men": 78, "women": 78, "kids": 80, "tech": 78}}')
os.chdir(TMP)
# Checks of the judging rules with made-up price lists
import sys,types;sys.path.insert(0,ROOT+'/tools');sys.dont_write_bytecode=True;import check as c
T=c.TODAY;ok=lambda n,v:print('PASS' if v else 'FAIL',n)
def P(i,pr,was=0,av=True,t='Men Jacket'): return dict(id=i,title=t,handle='x',product_type='',vendor='',tags=[],options=[dict(name='Size')],images=[dict(src='a')],published_at='2026-01-01',variants=[dict(available=av,price=str(pr),compare_at_price=str(was) if was else None,option1='M')])
h='www.ndure.com'
X,m=c.read(h,[P(1,5000,10000),P(2,5000,10000),P(3,5000,10000),P(4,3000,10000),P(5,9,0),P(6,500,0,False)],{});c.judge(X)
ok('blanket 50% is no deal',X[0]['real']==0);ok('beyond the blanket is',abs(X[3]['real']-.4)<.01);ok('sold out and junk left out',len(X)==4)
old={'1':[T-1,T-40,5000]};X,m=c.read(h,[P(1,3500,10000)],old);c.judge(X);x=X[0]
ok('watched price wins over the tag',x['seen'] and x['usual']==5000 and abs(x['real']-.3)<.01);ok('drop noticed, lowest noticed',abs(x['drop']-.3)<.01 and x['low'])
X,_=c.read(h,[P(1,5000,20000)],{'1':[T-1,T-40,5000]});c.judge(X);ok('raised tag, same price: no deal',X[0]['real']==0)
X,_=c.read(h,[P(1,5000,9000)],{'1':[T-1,T-60,5000,T-3,9000]});c.judge(X);ok('price raised then cut back: no deal',X[0]['real']==0 and not X[0]['low'])
X,_=c.read(h,[P(1,3000)],{'1':[T-1,T-5,5000]});c.judge(X);ok('watched 5 days: still an estimate',not X[0]['seen'] and X[0]['drop']>.3)
for t,e in[("Women's Crop Bra",('women','socks')),('Boys Hoodie',('kids','winter')),('Men Slides',('men','shoes')),('3 Piece Unstitched Suit Women',('women','unstitched'))]: ok(t,c.sort_out(P(1,1,t=t),h)==e)
sent=[];c.urllib.request.urlopen=lambda r,data=None,timeout=0:sent.append(r.data);c.os.environ['NTFY_TOPIC']='t';c.time=types.SimpleNamespace(time=lambda:0,gmtime=lambda:types.SimpleNamespace(tm_hour=7))
import shops as sh
def T(h,i,t,pr,was=0): p=P(i,pr,was,t=t);p['options']=[];p['tags']=['Electronics'];return c.read(h,[p],{})[0]
a=T('telemart.pk',1,'Anex AG-649 Deluxe Grinder',10000,20000)+T('alfatah.pk',2,'ANEX GRINDER AG-649',8000)+T('telemart.pk',3,'Anex AG-650 Deluxe Grinder',5000);c.judge(a)
ok('same model: dearer shop is no deal',a[0]['real']==0 and a[0]['alt']['k']=='2');ok('same model: cheaper shop is',abs(a[1]['real']-.2)<1e-9);ok('other model left alone',a[2]['alt'] is None)
for x,y,e in[('Samsung Galaxy A07 4GB+64GB - PTA APPROVED','Samsung Galaxy A07 (4GB/64GB) Dual Sim',1),('Samsung Galaxy A07 4GB+64GB','Samsung Galaxy A07 6GB+128GB',0),('Infinix Hot 60 Pro 8GB/256GB','Infinix Hot 60 8GB/256GB',0),('Redmi 15C 4GB 128GB Non PTA','Redmi 15C 4GB 128GB',0),('Redmi Note 15 5G 8GB/256GB','Redmi Note 15 8GB/256GB',0)]: ok('phones '+x+' | '+y,(sh.same(x,'phone')==sh.same(y,'phone')!=None)==bool(e))
ok('adult and junk items out',all(sh.kind(t,'',False,[]) is None for t in['Durex Condom 3Pcs','Femfresh Daily Intimate Wash','Toko D3 Delay Cream','Fossil Mens Quartz Watch','Minnie Mouse Lunch Bag']))
def Z(t,r='4.8',n='200',mall=0): return len(list(sh.daraz_items(dict(mods=dict(listItems=[dict(name=t,itemId=1,itemUrl='//www.daraz.pk/products/a-i1.html?x',image='i',price='900',originalPrice='1800',ratingScore=r,review=n,icons=[dict(domClass=sh.MALL)] if mall else [])])),'audio')))
ok('Daraz: unbranded, well rated: in',Z('Neckband bass')==1);ok('Daraz: poor rating out',Z('Neckband','3.9')==0);ok('Daraz: few ratings out',Z('Neckband','5','20')==0)
ok('Daraz: likely copies out',all(Z(t)==0 for t in['100% Original Samsung 45W Charger','Logitech G304 Mouse','Orignal TWS Air pod','Xiaomi 20000mAh Power Bank','M10 Airpods Pro']));ok('Daraz: official shop in',Z('A4Tech OP-330S Wired Mouse',mall=1)==1)
z=T('telemart.pk',1,'Zero Nova Earbuds',4000,10000)+T('telemart.pk',2,'Anker Cable',9000,10000)+T('telemart.pk',4,'Anker Cable B',9000,10000)+T('zerolifestyle.co',3,'Nova Earbuds',4000,10000);c.judge(z);ok('maker habit follows its goods to other shops',z[0]['real']==0)

import os,json as J
os.chdir(TMP)
def R(h,i,t,pr,was=0,tags=(),body=''): p=P(i,pr,was,t=t);p['tags']=list(tags);p['body_html']=body;return c.read(h,[p],{})[0]
ok('cheap new Skechers at an ordinary shop is out (copy)',R('chasevalue.pk',1,"Men's Skechers Shoes",3299)==[]);ok('Skechers at Bata stays',len(R('www.bata.com.pk',1,'Skechers - Men Shoes',16999,33999))==1)
u=R('swag-kicks.com',1,'Skechers Go Walk Sneaker',1250,4500,['10/10','42','Footwear','Unisex']);ok('used: group by size, comfort, condition',u[0]['who']=='men' and u[0]['comf'] and u[0]['cond']==10 and u[0]['sz']==['42']);c.judge(u);ok('used: no invented discount',u[0]['real']==0)
ok('used below 8/10 is out',R('swag-kicks.com',1,'Nike Sneaker',1250,0,['07/10','42','Footwear'])==[])
ok('word comfort alone is not enough',not c.comfort('great comfort and comfortable') and c.comfort('memory foam sole') and c.comfort('cushioned sole, padded insole'))
ok('closing words',bool(c.CLOSING.search('We are closing down, everything must go')) and not c.CLOSING.search('Free delivery. Store closing time 10pm. Close menu'))
sentto=[];real=c.urllib.request.urlopen;c.urllib.request.urlopen=lambda r,data=None,timeout=0:sentto.append(J.loads(r.data));gm=c.time.gmtime
class G: tm_hour=7
c.time.gmtime=lambda *a:G;os.environ['NTFY_TOPIC']='x'
def I(k,w,h,sc=95,**q): return dict(dict(k=k,who=w,h=h,cat='tops',p=1000,usual=3000,real=.6,drop=0,score=sc,all=0,sz=[],t='Xiaomi thing',u='u',img='i',alt=None,top=90,why=['good']),**q)
L=[I(f'{w}{n}',w,h) for w in('men','women','kids','tech') for n,h in enumerate(('stylo.pk','www.bata.com.pk','www.ndure.com','www.servis.pk'))]
st={};c.tell(L,st,{});t=[m['topic'] for m in sentto];ok('separate channels, two each',sorted(t)==sorted(['x-men','x-women','x-kids','x-gadgets']*2));n=len(sentto)
c.tell(L,st,{});ok('never the same twice',len(sentto)==n);c.tell(L+[I(f'n{i}','men',h) for i,h in enumerate(('stylo.pk','www.bata.com.pk','www.ndure.com'))],st,{});ok('new ones are sent',len(sentto)==n+2)
c.tell(L+[I(f'm{i}','men',h) for i,h in enumerate(('stylo.pk','www.bata.com.pk'))],st,{});ok('four a day at most',len(sentto)==n+2);G.tm_hour=20;c.tell([I('z','women','stylo.pk')],st,{});ok('quiet at night',len(sentto)==n+2);c.time.gmtime=gm

import quality as q
def K(h,i,t,pr,was,tags=(),body='',sizes=('40','41','42','43','44')):
  p=P(i,pr,was,t=t);v=p['variants'][0];p['options']=[dict(name='Size')];p['variants']=[dict(v,option1=z) for z in sizes];p['tags']=list(tags);p['body_html']=body;return c.read(h,[p],{})[0]
def top(*L):
  X=sum(L,[]);
  for x in X: x.update(usual=x['was'] or x['p'],real=1-x['p']/x['was'] if x['was'] else 0,alt=None,drop=0)
  q.picks(X,None);return [x['top'] for x in X]
ok('leather office shoe is a pick',top(K('www.hushpuppies.com.pk',1,'Men Oxford Shoes',5399,8999,body='real leather, cushioned'))[0]>=90)
ok('cheap slipper, cap, cushion are never picks',top(K('stylo.pk',1,'Women Formal Slipper',999,3160),K('chasevalue.pk',2,"Men's P-Cap",199,499),K('www.gulahmedshop.com',3,'Velvet Cushion Cover',708,1416),K('www.calza.com.pk',4,'Men Sneakers Shoes',1889,6000))==[0]*4)
ok('synthetic no-name shoe is no pick',top(K('www.urbansole.com.pk',1,'Men Shoes X',3000,8000,body='synthetic upper, cushioned, padded insole'))==[0])
ok('last size of a good leather shoe is a pick',top([dict(K('www.hushpuppies.com.pk',1,'Men Oxford Shoes',5399,8999,body='real leather')[0],sz=['44'],all=6)])[0]>0)
ok('last size of a plain shoe is not',top([dict(K('www.urbansole.com.pk',1,'Men Shoes X',3000,8000,body='cushioned, padded insole')[0],sz=['44'],all=6)])==[0])
ok('Bata Skechers count as shoes',K('www.bata.com.pk',1,'Skechers - Men',16999,33999,['Skechers'])[0]['cat']=='shoes' and top(K('www.bata.com.pk',1,'Skechers - Men',16999,33999,['Skechers']))[0]>=78)

def W(h,t,pr,was,i=1): r=K(h,i,t,pr,was,sizes=('Default Title',)); return r[0] if r else None
ok('cheap and copy watches are thrown out',not any((W('chasevalue.pk',"Men's Tissot PRX Watch",1499,None),W('stylo.pk','Women Watch',999,2000),W('telemart.pk','Naviforce NF 8074 Men Watch',8229,9999),W('watchclubpakistan.pk','Seiko Nautilus mod Automatic',58500,68500))))
ok('real watch kept',W('timeporium.com',"Citizen AU1060-51E Eco-Drive Men's Watch",64000,71000)['cat']=='watch')
ok('model numbers match across dealers',q.reference('Casio MTP-1303SG-7A Men','timeporium.com')==q.reference('MTP-1303SG-7AVDF','ecasiocentre.pk')=='watch MTP1303SG7A')
ok('a pair or a pre-owned one is not compared',q.reference('Casio MTP-1303D-1A & LTP-1303D-1A His & Hers','ecasiocentre.pk') is None and q.reference('Omega Seamaster 210.30.42.20.01.001 (Pre-owned)','watchclubpakistan.pk') is None)
ok('automatic calendar is not automatic','automatic' not in q.about(dict(title='Casio AQ-230A',body_html='Automatic calendar'))['feat'] and 'automatic' in q.about(dict(title='Orient Bambino Automatic'))['feat'])

L=lambda h,t,pr,was=None,body='genuine leather',ty='':q.leather(dict(P(1,pr,was,t=t),body_html=body,product_type=ty),h)
ok('leather jacket and backpack are found',L('idreesleather.com','Bomber Leather Jacket',16300)==('men','leather') and L('www.houseofleather.pk','Full-Grain Leather Travel Backpack',15572)==('men','leather'))
ok('fake leather and small cases are not',L('breakout.com.pk','Leather Jacket',9000,body='faux leather')!=('men','leather') and L('www.houseofleather.pk','Leather Key Pouch',2133)==('','skip') and L('www.thejacketmaker.pk','Custom Alfie Leather Coat x 8',37200)==('','skip'))
ok('lot shops with high prices are gone','imports.pk' not in c.BRANDS and 'galaxiee.com' not in c.BRANDS)
ok('faulty or printed leftovers are no picks',q.leftover_pick(dict(t="Men's Minor Fault Zipper Jacket",cat='winter',p=1399,sz=['S','M','L'],below=.8)) is None and q.leftover_pick(dict(t="Men's Quilted Puffer Jacket",cat='winter',p=3399,sz=['S','M','L'],below=.6))[0]>=80)

import json
ok('notifications are off in the real settings',json.load(open(ROOT+'/alerts.json'))['groups']==[] and 'NTFY' not in open(ROOT+'/.github/workflows/check.yml').read())

many=sum((K('www.hushpuppies.com.pk',i,'Men Oxford Shoes '+'abcdefghijklmnopqrstuvwxyz'[i%26]*3+'xyz'[i//26],5399,8999,body='real leather, cushioned') for i in range(50)),[])
ok('good shoes are not hidden by a small limit',sum(t>0 for t in top(*[[x] for x in many]))==50)

ok('copy Jordans are thrown out',K('jangomall.com',1,'Nike Air Jordan By Saledi Fashion Shoes',5999,18000)==[] and len(K('jangomall.com',1,'New Balance 471 Shoes',20680,82860))==1)
import shops as sh
H=lambda u:{'po0.html':'"availability":"in stock" "availability":"http:\\/\\/schema.org\\/InStock"','po1.html':'"availability":"out of stock" "availability":"http:\\/\\/schema.org\\/InStock"'}[u]
ok('sold-out PriceOye items are found',sh.in_stock([dict(k='a',url='po0.html'),dict(k='b',url='po1.html'),dict(k='c',url='missing.html')],H)=={'a'})
ok('pre-orders are not shown',K('ecasiocentre.pk',1,'Casio AE-1200WHL-5AV Watch',9000,12000,['pre-order'])==[])

from collections import Counter
pp=[dict(sh.product(f'p{i}',f'Baseus Power Bank {i}',f'https://priceoye.pk/x{i}','i',5000 if i<10 else 9900,10000,'power')) for i in range(60)]
it=c.read('priceoye.pk',pp,{})[0];c.judge(it);r0={x['k']:x['real'] for x in it}
left,_=c.without(it,{'p0'})
ok('removing a sold-out item does not change the other discounts',len(left)==59 and all(abs(x['real']-r0[x['k']])<.02 for x in left) and r0['p1']>.4)

ok('a shop saying "not a replica" is believed, "replica" is thrown out',not c.copy(dict(title='Nike Flex',body_html='Not a fake / Not a first copy / Not a replica. 100% Original')) and c.copy(dict(title='Arch fit Slipins-232356',body_html='Breathable Premium Replica')) and c.copy(dict(title='Loafers',body_html='Grade 1:1 Premium Quality')))
def Y(k,top,**w): return dict(dict(k=k,h='h'+k,t='Thing '+k,cat='winter',who='men',top=top,usual=9000,p=5000,real=.44,drop=0,alt=None,why=[],age=50,about={}),**w)
b=q.best([Y('a',95),Y('b',70),Y('c',90,real=.2),Y('d',85,drop=.3)],{},100)
ok('today’s best needs quality and proof',[x['k'] for x in b]==['d','a'])
ok('no shop fills today’s best',len(q.best([Y(str(i),90,h='one') for i in range(9)],{},100))==1)
sh_={'a':90};b=q.best([Y('a',90),Y('n',89)],sh_,100);ok('old finds make room for new ones',b[0]['k']=='n')
old=K('www.gulahmedshop.com',1,'Men Wool Coat',4000,9000);old[0]['age']=700;ok('last year’s fashion is no pick',top(old)==[0])

ok('a fashion shop’s suede is a look, not leather',not q.about(dict(title='PLEATED SUEDE TOTE BAG',body_html='soft suede finish'),'breakout.com.pk')['leather'] and q.about(dict(title='Loafers',body_html='genuine leather upper'),'breakout.com.pk')['leather'])
ok('"wear it with denim" makes no denim T-shirt',q.about(dict(title='Men T Shirt',body_html='Pair it with denim.'))['cloth']!='denim')
ok('dear watches only from watch dealers',q.watch_pick(dict(h='telemart.pk',t='Tissot PRX Watch',p=89999,usual=105000,real=.14,alt={},about={})) is None and q.watch_pick(dict(h='timeporium.com',t='Tissot PRX Watch',p=89999,usual=105000,real=.14,alt={},about={})) is not None)
SA=K('stepabove.pk',1,'Go Walk 6',13628,27256,['gender:men','tech:go-walk'],body='original Skechers')
ok('Skechers dealer: maker named, men, sizes marked US',SA[0]['t']=='Skechers Go Walk 6' and SA[0]['who']=='men' and SA[0]['cat']=='shoes' and all(z.startswith('US ') for z in SA[0]['sz']) and top(SA)[0]>=80)
ok('made-to-order shoes are left out',K('gomilaintersole.pk',1,"Kabe - Men's Tan Calf Leather Oxford Shoe",26500,0,['Made to order'],body='calf leather')==[])
ub=dict(h='h',who='men',f='used',t='Skechers');ok('used pairs stay out of today’s best',q.best([Y('u',99,f='used',cat='shoes')],{},100)==[])
tk=K('telemart.pk',1,'SanDisk Ultra Flair USB Flash Drive',2499,8000);ok('a crossed-out price alone is no proof for electronics',top(tk) in([0],[]))

def tw(prices,hist):
  p=dict(id=1,title='Plain Towel',handle='t',vendor='Gul Ahmed',product_type='Towels',tags=['home'],options=[dict(name='Size')],images=[dict(src='https://x/i.jpg')],body_html='',variants=[dict(title=f's{i}',option1=f's{i}',option2=None,option3=None,price=str(a),compare_at_price='4000',available=True) for i,a in enumerate(prices)])
  X=c.read('www.gulahmedshop.com',[p],{'1':[c.TODAY-1,c.TODAY-3,hist]})[0];c.judge(X);return X[0]['drop']
ok('a small size back in stock is no price drop',tw([990,2670],2670)==0)
ok('a real price drop is still seen',tw([990,990],2670)>.6)

def st(t,opts,h='leathermanpk.com',pr=1800,body='Handcrafted from Italian vegetable leather. Hand stitched.'):
  p=dict(id=1,title=t,handle='s',vendor='',product_type='',tags=[],options=[dict(name='SIZE'),dict(name='WRIST SIZE')],images=[dict(src='https://x/i.jpg')],body_html=body,variants=[dict(title=o,option1=o,option2='Small 115/75mm',option3=None,price=str(pr),compare_at_price=None,available=a) for o,a in opts])
  X=c.read(h,[p],{})[0];c.judge(X);q.picks(X,lambda t:0);return X
a=st('TAN RALLY LEATHER WATCH STRAPS',[('18MM',True),('20MM',True),('22MM',False)])
ok('strap: widths in stock are its sizes',a[0]['cat']=='strap' and a[0]['sz']==['18 mm','20 mm'] and a[0]['top']>=80 and a[0]['t']=='Tan Rally Leather Watch Straps')
ok('strap: smart-watch bands, snake skin and fake leather out',not st('BLUE APPLE WATCH STRAPS',[('38MM',True)]) and not st('PYTHON SKIN WATCH STRAPS',[('20MM',True)]) and not st('TAN STRAP',[('20MM',True)],body='PU leather'))
ok('strap: a sold-out width or a dear one is no pick',not st('TAN LEATHER STRAP',[('20MM',False)]) and st('TAN LEATHER STRAP',[('20MM',True)],pr=9500)[0]['top']==0)
ok('strap: not renamed Casio',st('Genuine Leather Watch Strap',[('18mm',True)],h='ecasiocentre.pk')[0]['t']=='Genuine Leather Watch Strap')
ok('strap shops: nothing but straps',not st('PHONE CASE LEATHER',[('20MM',True)]))

def nw(steps):
  S={'h':{'1':[100,90,1000]}};out=[]
  for day,price in steps:
    D=[] if price is None else [dict(i='1',b=0,p=price)]
    c.newly(D,['h'],S,day);out.append(D[0].get('N') if D else None)
  return out
def nw2(steps):
  S={'_new':{}};out=[]
  for day,price in steps:
    D=[] if price is None else [dict(i='1',b=0,p=price)]
    c.newly(D,['h'],S,day);out.append(D[0].get('N') if D else None)
  return out
ok('new: counts days, ends after a week',nw2([(100,1000),(101,1000),(106,1000),(107,1000)])==[0,1,6,None])
ok('new: a real price fall is news, a small one is not',nw2([(100,1000),(110,950),(111,900),(112,900)])==[0,None,0,1])
ok('new: gone and back within a month is not new',nw2([(100,1000),(101,None),(120,1000)])==[0,None,None])
ok('new: what was there from the start is not new',nw([(100,1000)])==[None])
