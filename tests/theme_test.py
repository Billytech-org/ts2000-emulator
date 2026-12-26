"""Themes and own colours in Chromium.   python3 tests/theme_test.py OUTDIR [UPDATER.zip] [chromium path]
Without an updater it checks the drawing only; with one it also switches themes while the radio runs."""
import sys,pathlib,io
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright as P
D=pathlib.Path(__file__).resolve().parent.parent/'dist/ts2000-emulator.html'; PAGE=D.as_uri(); S=sys.argv[1]+'/'; FW=sys.argv[2] if len(sys.argv)>2 and sys.argv[2] else None
IDS=['radio','franken','franken-real','night','olive','sand','arctic','hiviz']
R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',n)
def img(b): return Image.open(io.BytesIO(b)).convert('RGB')
def same(a,b): return ImageChops.difference(a,b).getbbox() is None
html=D.read_text()
ok('one offline file: no http(s) source or link in the page',not any(x in html for x in ('src="http','href="http://','@import','url(http')))
ok('CSP allows no network connections',"default-src 'none'" in html and 'connect-src' not in html)
with P() as p:
    b=p.chromium.launch(executable_path=sys.argv[3] if len(sys.argv)>3 else None,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
    ctx=b.new_context(viewport={'width':1600,'height':1050}); g=ctx.new_page(); net=[]
    g.on('request',lambda r: net.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None); g.on('pageerror',lambda e:print('E',str(e)[:300]))
    g.goto(PAGE); g.wait_for_timeout(800)
    props=lambda: g.evaluate("[...document.documentElement.style].filter(n=>n.startsWith('--'))")
    shot=lambda: img(g.locator('#radio').screenshot())
    ok('the theme list has the shared ids, "Like the radio" first',g.evaluate("[...document.querySelectorAll('#theme option')].map(o=>o.value)")==IDS and g.eval_on_selector('#theme','e=>e.value')=='radio')
    ok('the look of the real radio sets no colour variable',props()==[])
    g.select_option('#theme','night'); g.wait_for_timeout(100); ok('a theme with a page colour changes the page background',g.evaluate("getComputedStyle(document.body).backgroundImage").find('rgb(22, 24, 27)')<0); g.select_option('#theme','radio')
    n=g.evaluate("THEME.seen.size"); ok(f'{n} colours of the drawing are variables, each with today\'s colour as fallback',n>=55 and g.evaluate("[...THEME.seen].every(([k,[gr,h]])=>k==='--'+gr+'-'+h.slice(1))"))
    ok('no presentation attribute holds var() (it would not work)',g.evaluate("[...document.querySelectorAll('#radio *')].every(e=>![...e.attributes].some(a=>a.name!=='style'&&a.value.includes('var(')))"))
    g.evaluate("document.getElementById('radio').__mark=1"); base=shot()
    for t in IDS[1:]:
        g.select_option('#theme',t); g.wait_for_timeout(150); s=shot(); s.save(S+f'theme_{t}.png')
        ok(f'theme {t}: colours change, the drawing is not rebuilt',not same(s,base) and len(props())>0 and g.evaluate("document.getElementById('radio').__mark===1"))
    g.select_option('#theme','radio'); g.wait_for_timeout(150)
    ok('back to "Like the radio": no variable left, pixel-identical to before',props()==[] and same(shot(),base))
    ok('Colours panel is hidden until asked for',g.eval_on_selector('#theme-colors','e=>e.hidden'))
    g.click('#theme-edit'); ok('Colours shows one colour per group and a reset',not g.eval_on_selector('#theme-colors','e=>e.hidden') and g.evaluate("document.querySelectorAll('#theme-colors input[type=color]').length")==12 and g.query_selector('#theme-reset'))
    g.select_option('#theme','olive'); g.wait_for_timeout(100)
    g.evaluate("(()=>{const i=document.querySelector('#theme-colors input[data-g=case]'); i.value='#123456'; i.dispatchEvent(new Event('input'))})()"); g.wait_for_timeout(100)
    ok('an own colour applies at once',g.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--case-67686f').trim()")=='#123456')
    g.reload(); g.wait_for_timeout(800)
    ok('theme and own colour survive a reload (localStorage)',g.eval_on_selector('#theme','e=>e.value')=='olive' and g.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--case-67686f').trim()")=='#123456')
    g.click('#theme-edit'); g.click('#theme-reset'); g.wait_for_timeout(100)
    ok('Reset colours returns to the theme\'s own',g.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--case-67686f').trim()")!='#123456' and g.evaluate("JSON.parse(localStorage.getItem('ts2000-theme')).vars")=={})
    g.evaluate("localStorage.setItem('ts2000-theme','{broken')"); g.reload(); g.wait_for_timeout(600); ok('broken stored setting falls back to the real look',g.eval_on_selector('#theme','e=>e.value')=='radio' and props()==[])
    if FW:
        g.set_input_files('#pick',FW); [g.wait_for_timeout(300) for _ in range(120) if not g.evaluate('EMU.st.on')]; g.wait_for_timeout(1500)
        g.evaluate("EMU.catSend('FA00007074000;')"); g.wait_for_timeout(600); f0=g.evaluate("[...EMU.pan[0x3f]]")
        for t in IDS: g.select_option('#theme',t); g.wait_for_timeout(250)
        g.locator('#radio').screenshot(path=S+'theme_running.png'); g.wait_for_timeout(500)
        ok('switching all themes while running leaves the radio on and tuned',g.evaluate('EMU.st.on') and g.evaluate("[...EMU.pan[0x3f]]")==f0 and g.evaluate("EMU.catSend('FA;')") is None)
    ok('no network request was made',net==[]); print(sum(R),'of',len(R)); b.close(); sys.exit(not all(R))
