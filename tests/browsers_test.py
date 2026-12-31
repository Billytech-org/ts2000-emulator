"""The page in other browser engines: Firefox and WebKit (Safari's). Load, boot, keys, sound, menu set, power off, reload.
python3 tests/browsers_test.py UPDATER.zip OUTDIR firefox|webkit|chromium [browser path]      needs `playwright install firefox webkit`; without graphics hardware WebKit draws slowly, so this waits for results instead of fixed times"""
import sys,pathlib,wave,array
from playwright.sync_api import sync_playwright as P
PAGE=(pathlib.Path(__file__).resolve().parent.parent/'dist/ts2000-emulator.html').as_uri(); FW,OUT,ENG=sys.argv[1:4]; R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',ENG,n)
with P() as p:
    kw=dict(firefox=dict(firefox_user_prefs={'media.autoplay.default':0,'media.autoplay.blocking_policy':0}),chromium=dict(args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])).get(ENG,{})
    if len(sys.argv)>4: kw['executable_path']=sys.argv[4]
    b=getattr(p,ENG).launch(**kw); g=b.new_page(viewport={'width':1600,'height':1200},accept_downloads=True); err=[]; g.on('pageerror',lambda e:err.append(str(e)[:200])); print(ENG,b.version)
    def till(js,s=25):
        for _ in range(int(s*5)):
            if g.evaluate(js): return True
            g.wait_for_timeout(200)
        return False
    def click(k):
        x,y=g.evaluate("k=>{const b=[...document.querySelectorAll('.key')].find(x=>x.dataset.k===k).getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}",k); g.mouse.move(x,y); g.mouse.down(); g.wait_for_timeout(70); g.mouse.up(); g.wait_for_timeout(300)
    lit=lambda i:f"!!document.querySelector('#L_{i}').classList.contains('on')"
    g.goto(PAGE); till("typeof window.EMU!=='undefined'",40); g.set_input_files('#pick',FW); ok('reads the updater and switches on',till('EMU.st.on',40)); g.wait_for_timeout(1200)
    for k in 'F;>=F': click(k)
    ok('143.000 typed on the keys',till("[...(EMU.pan[0x3f]||[])].join()==='8,134,1,192'"))
    click('\\'); ok('satellite mode',till('EMU.pan[0x35]?.[0]===3')); click('\\'); till('EMU.pan[0x35]?.[0]!==3')
    click('6'); ok('SEND transmits',till('(EMU.pan[0x51]?.[0]&4)===4')); click('6'); till('!(EMU.pan[0x51]?.[0]&12)')
    click('Q'); ok('menu set A on the display',till(lit('vA'))and not g.evaluate(lit('vB'))); click(']'); ok('A/B key: menu set B',till(lit('vB')) and not g.evaluate(lit('vA'))); click(']'); till(lit('vA')); click('Q')
    g.click('#snd'); g.wait_for_timeout(600); g.evaluate("EMU.catSend('SB0;FA00007025000;MD3;KS020;VX1;SQ0255;ML009;EX01300009;')"); g.wait_for_timeout(800); g.click('#rec'); g.evaluate("EMU.catSend('KY CQ TEST                 ;')"); g.wait_for_timeout(5500)
    with g.expect_download(timeout=20000) as d: g.click('#rec')
    f=f'{OUT}/sound_{ENG}.wav'; d.value.save_as(f); w=wave.open(f); a=array.array('h',w.readframes(w.getnframes()))[0::2]; n=w.getframerate()//50; z=[max(map(abs,a[i:i+n])) for i in range(0,len(a)-n,n)]; m=max(z,default=0); e=sum((z[i]>m/3)!=(z[i-1]>m/3) for i in range(1,len(z))); ok(f'Morse in the sound: {e} edges in {len(a)/w.getframerate():.1f} s',m>1000 and e>=20)
    f=g.evaluate("[...EMU.pan[0x3f]].join()"); click('pwr'); ok('power off',till('!EMU.st.on')); g.wait_for_timeout(1500); g.reload(); till("typeof window.EMU!=='undefined'",40); on=till('EMU.st.on',40); same=till(f"[...(EMU.pan[0x3f]||[])].join()==='{f}'"); ok(f"firmware and frequency survive a reload ({f} -> {g.evaluate('[...(EMU.pan[0x3f]||[])].join()')})",on and same); g.screenshot(path=f'{OUT}/{ENG}.png'); ok(f'no page errors {err}',not err); b.close()
print(f'{sum(R)} of {len(R)}'); sys.exit(0 if all(R) else 1)
