"""Run from the repository root: python tests/regression.py chromium firefox webkit"""
import os
import sys
from functools import partial
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(tempfile.gettempdir()) / 'NovaSkill-v5' / 'results'
OUT.mkdir(exist_ok=True, parents=True)
SIZES = [
    (320,568),(360,800),(375,667),(390,844),(393,852),(412,915),(430,932),
    (568,320),(667,375),(800,360),(844,390),(915,412),(932,430),
    (768,1024),(820,1180),(1024,768),(1180,820),
    (1280,720),(1366,768),(1440,900),(1536,864),(1920,1080),(2560,1440),(3840,2160),
] + [(w,800) for w in (699,700,701,939,940,941,1099,1100,1101)]
IDS = 'overview flow speed funnel team calc peak'.split()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run(browser, name, url):
    page = browser.new_page(reduced_motion='reduce')
    page.set_default_timeout(10000 if os.getenv('NOVASKILL_URL') else 3000)
    errors = []
    failures = []
    count = 0

    def check(label, ok):
        nonlocal count
        count += 1
        if not ok:
            failures.append(label)
            print('FAIL', label, flush=True)

    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('requestfailed', lambda r: errors.append((r.url, r.failure)))
    page.on('response', lambda r: errors.append((r.url, r.status)) if r.status >= 400 else None)
    js = page.evaluate
    loc = page.locator
    click = page.click
    key = page.keyboard.press
    page.goto(url)
    js('document.fonts.ready.then(()=>true)')
    check('fonts', js("""[...document.fonts].filter(f=>f.status==='loaded').length===2 &&
        document.querySelector('h1').innerText.includes('Свой отдел продаж')"""))

    def valid(target):
        return js("""id=>{
          const el=document.getElementById(id), top=el.getBoundingClientRect().top;
          return location.hash==='#'+id && document.querySelector('nav [aria-current]')?.hash===location.hash &&
            document.querySelectorAll('.section-highlight').length===1 && el.matches('.section-highlight') &&
            top>=document.querySelector('header').offsetHeight-1 && top<innerHeight &&
            document.getElementById('menu').getAttribute('aria-expanded')==='false'
        }""", target)

    def resize(w,h):
        page.set_viewport_size(dict(width=w,height=h))
        page.wait_for_timeout(60)

    for w,h in SIZES:
        resize(w,h)
        before = len(failures)
        click('.logo')
        issues = js("""()=>{
          const issues=[];
          if(document.documentElement.scrollWidth>document.documentElement.clientWidth) issues.push('page');
          for(const el of document.querySelectorAll('section,article,button,h1,h2,td,th,.tabs,.stage div,.metrics,.plot,.month,.row,.column b')){
            if(el.clientWidth && el.scrollWidth>el.clientWidth+2) issues.push(el.id||el.className||el.tagName);
            if(el.matches('button') && el.offsetWidth && Math.min(el.offsetWidth,el.offsetHeight)<24) issues.push('target');
          }
          for(const el of document.querySelectorAll('.plot,.tabs,.row,.cards,.stage,.metrics,.split,nav,tr,.charts')){
            const boxes=[...el.children].map(c=>c.getBoundingClientRect());
            if(boxes.some((a,i)=>boxes.slice(i+1).some(b=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>1 &&
               Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1))) issues.push('overlap '+el.className);
          }
          return issues
        }""")
        check((w,'layout',issues), not issues)
        if name=='chromium' and w in (390,768,1920):
            page.wait_for_timeout(1850)
            page.screenshot(path=OUT/f'{w}.png',full_page=True)
        for target in IDS:
            if w<=940:
                click('#menu')
                check((w,'menu',target),js("""()=>{
                  const nav=document.querySelector('nav'),r=nav.getBoundingClientRect();
                  return r.top>=document.querySelector('header').offsetHeight-1 && r.bottom<=innerHeight &&
                    r.height>0 && nav.scrollWidth<=nav.clientWidth
                }"""))
            click(f'nav a[href="#{target}"]')
            check((w,target),valid(target))
        click('.logo')
        click('#show')
        check((w,'modal'),js("""()=>{
          let d=document.querySelector('dialog'),r=d.getBoundingClientRect();
          return d.open && r.top>=0 && r.bottom<=innerHeight+1 && d.scrollWidth<=d.clientWidth
        }"""))
        key('Escape')
        check((w,'escape'),not loc('dialog').is_visible())
        print(name,w,h,'failures',len(failures)-before,flush=True)

    # An unknown unit makes @supports false and reproduces the invalid
    # computed value of an unguarded calc() containing var(--header).
    stylesheet = loc('link[rel="stylesheet"]')
    css = js("fetch(document.querySelector('link[rel=stylesheet]').href).then(r => r.text())")
    # Exercise the hosting overlay in CI as well as on the public URL.
    if not os.getenv('NOVASKILL_URL'):
        js("""()=>{
            const badge=document.createElement('div')
            badge.id='nl-badge-frame'
            badge.style.cssText='position:fixed;bottom:0;right:0;width:197px;height:64px;z-index:100'
            document.body.append(badge)
        }""")
    for mode in ('native', 'no-dvh'):
        if mode == 'no-dvh':
            stylesheet.evaluate('(link) => link.disabled = true')
            fallback = page.add_style_tag(content=css.replace('dvh', 'unsupportedvh'))
        for w,h in SIZES[7:13]:
            resize(w,h)
            click('.logo')
            click('#menu')
            metrics = loc('nav').evaluate('''nav => {
                const before = nav.scrollTop;
                nav.scrollTop = nav.scrollHeight;
                const last = nav.lastElementChild.getBoundingClientRect();
                const box = nav.getBoundingClientRect();
                const x = last.left + last.width / 2, y = last.top + last.height / 2;
                return {
                    x, y, fitted: box.bottom <= innerHeight && last.bottom <= box.bottom &&
                        last.top >= box.top && getComputedStyle(nav).maxHeight !== 'none',
                    scrolled: nav.scrollHeight <= nav.clientHeight || nav.scrollTop > before,
                    hit: document.elementFromPoint(x,y) === nav.lastElementChild
                };
            }''')
            check((mode,w,'fit'),metrics['fitted'])
            check((mode,w,'inner scroll'),metrics['scrolled'])
            if w==800 and name=='chromium':
                page.screenshot(path=OUT/f'menu-800-{mode}.png')
            # Click the visible coordinates without Playwright auto-scrolling.
            page.mouse.click(metrics['x'],metrics['y'])
            check((mode,w,'peak'),metrics['hit'] and valid('peak'))
            if loc('nav.open').count():
                key('Escape')
        if mode == 'no-dvh':
            fallback.evaluate('(style) => style.remove()')
            stylesheet.evaluate('(link) => link.disabled = false')

    if not os.getenv('NOVASKILL_URL'):
        js("document.getElementById('nl-badge-frame').remove()")
    resize(360,800)
    click('#menu')
    for w,h in [(800,360),(360,800),(800,360)]:
        resize(w,h)
        check(('rotate',w),loc('nav').is_visible() and js("document.querySelector('nav').getBoundingClientRect().bottom<=innerHeight"))
    page.mouse.click(10,120)
    check('outside menu',not loc('nav').is_visible())
    click('#menu')
    key('Escape')
    check('escape menu',not loc('nav').is_visible())
    key('Enter')
    for _ in range(6):
        key('ArrowDown')
    key('Enter')
    check('keyboard menu',valid('peak'))
    click('#menu')
    key('ArrowUp')
    check('reverse keyboard',js("document.activeElement.hash==='#peak'"))
    key('Escape')
    resize(1920,1080)
    # Use viewport coordinates so Playwright does not re-center the sticky header.
    def header_click(target):
        box=loc(f'nav a[href="#{target}"]').bounding_box()
        page.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)

    page.emulate_media(reduced_motion='no-preference')
    for target in IDS:
        header_click(target)
        page.wait_for_timeout(850)
        check(('smooth',target),valid(target))
        header_click(target)
        check(('repeat',target),valid(target))
    for target in ('flow','speed','peak','calc'):
        header_click(target)
    page.wait_for_timeout(900)
    check('rapid',valid('calc'))
    page.emulate_media(reduced_motion='reduce')
    page.go_back()
    page.wait_for_timeout(150)
    check('back',valid('peak'))
    page.go_forward()
    page.wait_for_timeout(150)
    check('forward',valid('calc'))
    key('Home')
    page.wait_for_timeout(500)
    check('manual',js("document.querySelector('nav [aria-current]').hash==='#overview'"))
    for target in IDS:
        page.goto(url+'&direct='+target+'#'+target)
        page.wait_for_timeout(160)
        check(('direct',target),valid(target))
        page.reload()
        page.wait_for_timeout(160)
        check(('reload',target),valid(target))
    click('.logo')
    for i,(warm,hot,hour) in enumerate([(92,9,'14,72'),(127,14,'20,32'),(176,18,'28,16')]):
        for group in ['#months','.warm .plot','.hot .plot']:
            button=loc(group+' button').nth(i)
            button.click()
            check((i,group),loc('#warm').inner_text()==str(warm) and loc('#hot').inner_text()==str(hot)
                  and hour in loc('#estimate').inner_text())
            if group!='#months':
                button.hover()
                tip=button.locator('.tip')
                check(('tip',group,i),tip.is_visible() and str(warm) in tip.inner_text() and str(hot) in tip.inner_text())
        for series,expected in [('warm',[[],['+38%'],['+38,6%','+91,3%']]),
                                ('hot',[[],['+55,6%'],['+28,6%','+100%']])]:
            check(('growth',series,i),loc('#'+series+'Delta b').all_text_contents()==expected[i])

    for i,values in enumerate([[100,64,18,7],[100,82,61,43]]):
        loc('#leads button').nth(i).click()
        rows=js("""[...document.querySelectorAll('.stage:not(.headings)')].map(e=>
          [...e.children].slice(2).map(c=>parseFloat(c.lastChild.textContent.replace(',','.'))||null))""")
        expected=[[v,v,round(100*v/values[j-1],1) if j else None,
                   v-values[j+1] if j<3 else None] for j,v in enumerate(values)]
        check(('funnel',i,rows),rows==expected)

    loc('#count').focus()
    key('Home')
    for n in range(4,15):
        if n>4:
            loc('#count').press('ArrowRight')
        for i in range(3):
            loc('#reserve button').nth(i).click()
            data=js("""['num','six','five','total','percent','load','hours'].map(id=>
               parseFloat(document.getElementById(id).textContent.replace(',','.')))""")
            five=(7*n+4)//5
            check(('staff',n,i,data),data==[n,(7*n+5)//6,five,(five*(11+i)+9)//10,
                                              round(4800/(7*n),1),round(48/n,2),7*n])
        check(('limits',n),loc('#minus').is_disabled()==(n==4) and loc('#plus').is_disabled()==(n==14))
    for button,n in [('reset',7),('minus',6),('plus',7)]:
        click('#'+button)
        check(button,loc('#num').inner_text()==str(n) and (button!='reset' or loc('#total').inner_text()=='12'))
    for opened in [True,False]:
        click('summary')
        check(('details',opened),js("document.querySelector('details').open")==opened)
    click('#show')
    click('#close')
    check('cross',not loc('dialog').is_visible())
    click('#show')
    page.mouse.click(2,2)
    check('backdrop',not loc('dialog').is_visible())
    if name=='chromium':
        js("window.addEventListener('beforeprint',()=>window.didPrint=true)")
        click('#print')
        check('beforeprint',js('!!window.didPrint'))
        pdf=page.pdf(path=OUT/'report.pdf',print_background=True)
        check('pdf',pdf.startswith(b'%PDF'))
    page.add_init_script("""delete Array.prototype.at; delete Element.prototype.animate;
                          delete Element.prototype.ariaExpanded""")
    resize(800,360)
    page.reload()
    click('#menu')
    click('nav a[href="#calc"]')
    check('limited APIs',valid('calc') and loc('#total').inner_text()=='12')
    check(('console/network',errors),not errors)
    print(name,browser.version,'passed',count-len(failures),'failed',len(failures),flush=True)
    return not failures


if __name__=='__main__':
    url = os.getenv('NOVASKILL_URL', '').rstrip('/')
    handler = partial(QuietHandler, directory=os.getenv('NOVASKILL_ROOT', '.'))
    with ThreadingHTTPServer(('127.0.0.1',0),handler) as server, sync_playwright() as pw:
        if not url:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            url = f'http://127.0.0.1:{server.server_port}'
        ok=True
        for engine in sys.argv[1:] or ['chromium']:
            if engine in ('chrome','msedge'):
                instance = pw.chromium.launch(channel=engine)
            else:
                instance = getattr(pw,engine).launch()
            try:
                ok &= run(instance,engine,url+'/?v=5')
            finally:
                instance.close()
        if not os.getenv('NOVASKILL_URL'):
            server.shutdown()
        sys.exit(0 if ok else 1)
