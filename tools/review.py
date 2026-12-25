"""Writes a plain text report of the live list, for a person or another AI to review: review.py <deals.json> <out.txt>"""
import json,sys,time
from collections import Counter
d=json.load(open(sys.argv[1]));B=d['brands'];T=sorted((x for x in d['deals'] if x.get('T')),key=lambda x:-x['T']);G={}
rs=lambda n:f'Rs {n:,}'
def line(x,why=True):
  s=f"- {x['t']} | {B[x['b']]['name']} | {rs(x['p'])}"
  if x['n']>x['p']: s+=f" | {'next shop asks' if x.get('k') and x['n']==x['k'][0] else 'usual price, estimated'} {rs(x['n'])}"
  if x['z']: s+=' | sizes '+', '.join(x['z'][:8])
  return s+(' | '+'; '.join(([x['P']] if x.get('P') else [])+x.get('W',[])) if why else '')
o=[f"ASLI DEAL: REPORT FOR REVIEW ({time.strftime('%d %B %Y, %H:%M',time.gmtime(d['at']+18000))} Pakistan time)",'',
'WHAT IT IS','A free, private web app that finds good things at unusually low prices in Pakistani online shops. It reads public price lists every 3 hours. It sells nothing and buys nothing.','',
'HOW IT CHOOSES',
'1. The "before" price of a shop is not trusted. The real discount is the price against the shop\'s usual discount level, against another shop with the same model number (electronics count only with such proof), or, after 14 days of watching, against the remembered usual price. Price memory began on 25 December 2026.',
'2. Top picks need a good maker or material first: known shoe makers or real leather with several sizes left; watchmakers such as Seiko, Citizen, Casio, Orient, Tissot; real leather goods priced against the middle price of six leather shops; known electronics makers; last sizes of good shoes; brand clothes that normally cost more than half of their kind and are at least 30% off.',
'3. Thrown out: goods the shop itself calls a replica, no-name watches, sold-out and pre-order goods, clothes older than about 13 months, ordinary shoes older than 18 months, export pieces with faults.',
'4. "Today\'s best" is at most 15 finds, at most 2 for each shop, and each has a stated reason. "Below the shop\'s own full price" means just that: the shop\'s claim, not yet proven by our price memory. What was shown for days makes room.',
'5. Used shoes only at condition 9 or 10 out of 10, as rated by the shop, in a group of their own and never in "Today\'s best".','',
'LIMITS','Only public websites with a readable price list. No Facebook, Instagram, WhatsApp or OLX, no log-in, no getting around blocks. Running it must stay free. Authenticity is what the shop says; it cannot be proven from a price list.','',
f"SHOPS READ ({len(B)})",', '.join(b['name'] for b in B),'',
f"TODAY'S BEST"]+[line(x) for x in sorted((x for x in d['deals'] if x.get('B')),key=lambda x:x['B'])]+['',
f"TOP PICKS: {len(T)} in all. The strongest of each group:"]
W={'men':'Men','women':'Women','kids':'Kids','tech':'Electronics','home':'Home'}
for x in T: G.setdefault((x['w'],x['c']),[]).append(x)
for (w,c),L in sorted(G.items(),key=lambda z:-len(z[1])):
  o+=['',f"{W.get(w,w)}, {c} ({len(L)} picks)"]+[line(x) for x in L[:8]]
open(sys.argv[2],'w').write('\n'.join(o)+'\n')
