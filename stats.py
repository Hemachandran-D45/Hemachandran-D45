import json,os,urllib.request,html,collections
from pathlib import Path
def card(repos,days,current,longest,langs=None,tag='Last 12 months'):
 s='<svg xmlns="http://www.w3.org/2000/svg" width="880" height="186" viewBox="0 0 880 186" font-family="Liberation Sans,Arial,sans-serif">'
 def text(x,y,t,size=15,c='#e8edff',anchor='start'):
  return f'<text x="{x}" y="{y}" font-weight="600" fill="{c}" font-size="{size}" text-anchor="{anchor}">{html.escape(str(t))}</text>'
 for x,w in [(1,466),(481,398)]:
  s+=f'<rect x="{x}" y="1" width="{w}" height="184" rx="14" fill="#121a30" stroke="#323c63"/>'
 s+=text(21,31,'GitHub Stats',19)+text(446,30,tag,13,'#acb8d5','end')
 for i,(a,b) in enumerate([(repos,'Public repositories'),(days,'Contributions'),(current,'Current streak'),(longest,'Longest streak')]):
  x=25+222*(i%2);y=81+65*(i//2)
  s+=text(x,y,a,33,['#72dbff','#ba99ff','#75edd8','#ffbd78'][i])+text(x+68,y-5,b,14)
 s+=text(503,31,'Top Languages',19)
 if not langs:
  s+=text(503,99,'Awaiting first analytics refresh',16,'#b9c9ee')
 else:
  s+=text(857,29,langs[0],12,'#b6bee5','end')
  start=0
  for i,(name,n) in enumerate(langs[1]):
   color=['#69d9ff','#aa92ff','#fbc878','#6be6c6','#fa8fc8'][i]
   s+=f'<circle cx="566" cy="108" r="47" fill="none" stroke="{color}" stroke-width="15" stroke-dasharray="{n*2.9531} 296" stroke-dashoffset="{-start*2.9531}" transform="rotate(-90 566 108)"/>'
   start+=n
   y=62+i*25
   s+=f'<circle cx="655" cy="{y-5}" r="5" fill="{color}"/>'+text(669,y,name[:17],14)+text(856,y,f'{n:.1f}%',14,color,'end')
 return s+'</svg>'
def update():
 query="""query($login:String!,$cursor:String){user(login:$login){
 contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}
 repositories(first:100,after:$cursor,privacy:PUBLIC,ownerAffiliations:[OWNER]){
 totalCount pageInfo{hasNextPage endCursor} nodes{isFork primaryLanguage{name}}}}}"""
 cursor=None
 counts=collections.Counter()
 while True:
  body=json.dumps(dict(query=query,variables=dict(login=os.environ['GITHUB_REPOSITORY_OWNER'],cursor=cursor))).encode()
  req=urllib.request.Request('https://api.github.com/graphql',body,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=30) as response:
   result=json.load(response)
  if result.get('errors'):raise RuntimeError(result['errors'])
  u=result['data']['user']
  repos=u['repositories']
  for repo in repos['nodes']:
   if not repo['isFork'] and repo['primaryLanguage']:counts[repo['primaryLanguage']['name']]+=1
  if not repos['pageInfo']['hasNextPage']:break
  cursor=repos['pageInfo']['endCursor']
 days=[d['contributionCount'] for w in u['contributionsCollection']['contributionCalendar']['weeks'] for d in w['contributionDays']]
 if not days or not counts:raise ValueError('Incomplete data')
 run=best=0
 for value in (days if days[-1] else days[:-1]):
  run=run+1 if value else 0
  best=max(best,run)
 top=counts.most_common(4)
 total=sum(counts.values())
 if len(counts)>4:top.append(('Other',total-sum(v for _,v in top)))
 langs=('By primary language · non-forks',[(k,v*100/total) for k,v in top])
 Path('assets/analytics.svg').write_text(card(repos['totalCount'],sum(days),run,best,langs))
if __name__=='__main__':update()
