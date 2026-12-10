"""Chromium component test with real HTTP API bridge; direct browser transport optional."""
import os, subprocess, tempfile, time, urllib.request, sys
from urllib.error import HTTPError
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    server=subprocess.Popen([sys.executable,'-m','uvicorn','apps.api.main:app','--host','127.0.0.1','--port','4573'],cwd=root,env={**os.environ,'ADIL_DB':str(Path(temp)/'db.sqlite3')},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:urllib.request.urlopen('http://127.0.0.1:4573/api/health',timeout=1).close();break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('Server startup failed')
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1050});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1':
                def bridge(path,options):
                    assert path.startswith('/api/') and not path.startswith('//')
                    req=urllib.request.Request('http://127.0.0.1:4573'+path,data=options.get('body','').encode() if options.get('method')=='POST' else None,method=options.get('method','GET'),headers=options.get('headers',{}))
                    try:res=urllib.request.urlopen(req,timeout=30)
                    except HTTPError as e:res=e
                    with res:return {'status':res.code,'body':res.read().decode()}
                page.expose_function('adilTestApi',bridge)
                html=(root/'frontend/offline/learn.html').read_text().replace('<script src="/learn.js" defer></script>','').replace('<link rel="stylesheet" href="/guided.css">','')
                page.set_content(html);page.evaluate("()=>{window.fetch=async(path,options={})=>{const r=await window.adilTestApi(path,options);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}")
                page.add_style_tag(content=(root/'frontend/offline/guided.css').read_text());page.add_script_tag(content=(root/'frontend/offline/learn.js').read_text())
            else:page.goto('http://127.0.0.1:4573/learn',timeout=8000)
            expect(page.locator('#domain option')).to_have_count(6)
            for d in ['aml','insurance','investment','reporting','risk','tax']:
                page.locator('#domain').select_option(d);page.locator('#sample').click();expect(page.locator('#out h2')).to_have_text('Draft knowledge ready');page.locator('#work').click();expect(page.locator('#workout h2')).to_have_text('Shadow result: 0 → 1 evidence matches')
            page.locator('#domain').select_option('aml');page.locator('#files').set_input_files({'name':'fictional-policy.txt','mimeType':'text/plain','buffer':b'The term UBO certificate means beneficial ownership record.'});page.locator('#learn').click();expect(page.locator('#out h2')).to_have_text('Draft knowledge ready');page.locator('#label').fill('UBO certificate');page.locator('#work').click();expect(page.locator('#workout h2')).to_have_text('Shadow result: 0 → 1 evidence matches');page.locator('#match').click();expect(page.locator('#feedback')).to_contain_text('Independent domain review');page.screenshot(path=str(root/'docs/learning-final.png'),full_page=True);page.locator('#refine').click();expect(page.locator('#feedback')).to_contain_text('expectation already matches')
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');assert not errors,errors;print('Learning browser: six domain samples, actual file upload, shadow work, feedback and mobile width passed. Transport='+('bridge' if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1' else 'direct'));browser.close()
    finally:server.terminate();server.wait(timeout=10)
