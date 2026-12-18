"""Take the README screenshots: runs the app locally with sample data and saves docs/screen-*.png.
Used by .github/workflows/docs.yml (needs: pip install playwright pillow && playwright install chromium)."""
import asyncio,json,datetime as dt,subprocess,time,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
from playwright.async_api import async_playwright
T=dt.date.today();D=lambda n:(T+dt.timedelta(days=n)).isoformat()
lw=D(-7);P=[]
def pr(k,n,d,p,u,q,v):P.append(dict(id=k+d+v,k=k,n=n,d=d,p=p,u=u,q=q,v=v,t=1))
for k,n,a,b,u,q in [('tomato','Tomato',30,40,'kg',1),('okra','Ladies finger',60,50,'kg',.25),('shallot','Small onion',80,70,'kg',.5),('brinjal','Brinjal',40,40,'kg',.5),('banana','Banana',6,6,'pc',6),('carrot','Carrot',60,55,'kg',.5)]:
    pr(k,n,lw,a,u,q,'Murugan anna');pr(k,n,D(0),b,u,q,'Murugan anna')
pr('tomato','Tomato',D(-3),35,'kg',1,'Lakshmi amma')
S=dict(vendors=['Murugan anna','Lakshmi amma'],custom=[],prices=P,
 basket=[dict(k=k,n=n,q=q,u=u) for k,n,q,u in [('tomato','Tomato',1,'kg'),('onion','Onion',1,'kg'),('curry','Curry leaves',1,'bunch'),('banana','Banana',6,'pc'),('carrot','Carrot',.5,'kg')]],
 list=[dict(id='a',k='brinjal',n='Brinjal',q=.5,u='kg',done=False,t=1),dict(id='b',k='okra',n='Ladies finger',q=.25,u='kg',done=False,t=2),dict(id='c',k='cauli',n='Cauliflower',q=1,u='pc',done=False,t=3),
  dict(id='d',k='tomato',n='Tomato',q=1,u='kg',done=True,dt=2,pr=40,v='Murugan anna',pid='x'),dict(id='e',k='carrot',n='Carrot',q=.5,u='kg',done=True,dt=1,pr=55,v='Lakshmi amma',pid='y')],
 home=[dict(id='h1',k='arai',n='Arai keerai',q=1,u='bunch',b=D(-3),p='F',e=D(0),s='a'),dict(id='h5',k='mango',n='Mango',q=1,u='kg',b=D(-3),p='R',e=D(1),s='a'),
  dict(id='h2',k='potato',n='Potato',q=1,u='kg',b=D(-3),p='R',e=D(18),s='a'),dict(id='h3',k='cabbage',n='Cabbage',q=1,u='pc',b=D(-3),p='F',e=D(11),s='a'),dict(id='h4',k='onion',n='Onion',q=1,u='kg',b=D(-3),p='R',e=D(27),s='a')])
async def main():
    srv=subprocess.Popen([sys.executable,'-m','http.server','8770'],cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    (ROOT/'docs').mkdir(exist_ok=True)
    async with async_playwright() as p:
        b=await p.chromium.launch();pg=await b.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
        await pg.goto('http://localhost:8770/index.html');await pg.evaluate("s=>localStorage.setItem('santhai.v1',s)",json.dumps(S))
        for t in ['add','list','home','price']:
            await pg.goto(f'http://localhost:8770/index.html#{t}');await pg.reload();await pg.wait_for_timeout(900)
            out=ROOT/'docs'/f'screen-{t}.png'
            await pg.screenshot(path=str(out))
            Image.open(out).convert('RGB').resize((390,844),Image.LANCZOS).save(out,optimize=True)
            print('saved',out.name)
        await b.close()
    srv.terminate()
asyncio.run(main())
