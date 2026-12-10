"""Exercise the default guided UI against a real local FastAPI process."""
import os, subprocess, tempfile, time, urllib.request, sys
from urllib.error import HTTPError
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    server=subprocess.Popen([sys.executable,'-m','uvicorn','apps.api.main:app','--host','127.0.0.1','--port','4571'],cwd=root,env={**os.environ,'ADIL_DB':str(Path(temp)/'db.sqlite3')},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:urllib.request.urlopen('http://127.0.0.1:4571/api/health',timeout=1);break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('Server startup failed')
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1':
                def bridge(path,options):
                    assert path.startswith('/api/') and not path.startswith('//')
                    req=urllib.request.Request('http://127.0.0.1:4571'+path,data=options.get('body','').encode() if options.get('method')=='POST' else None,method=options.get('method','GET'),headers=options.get('headers',{}))
                    try:res=urllib.request.urlopen(req,timeout=30)
                    except HTTPError as e:res=e
                    with res:return {'status':res.code,'body':res.read().decode()}
                page.expose_function('adilTestApi',bridge)
                html=(root/'frontend/offline/index.html').read_text().replace('<script src="/guided.js" defer></script>','').replace('<link rel="stylesheet" href="/guided.css">','')
                page.set_content(html);page.evaluate("()=>{window.fetch=async(path,options={})=>{const r=await window.adilTestApi(path,options);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}")
                page.add_style_tag(content=(root/'frontend/offline/guided.css').read_text());page.add_script_tag(content=(root/'frontend/offline/guided.js').read_text())
            else:page.goto('http://127.0.0.1:4571/',timeout=8000)
            expect(page.locator('#domain option')).to_have_count(6)
            for domain in ['aml','insurance','investment','reporting','risk','tax']:
                page.locator('#domain').select_option(domain);page.locator('#run').click();expect(page.locator('#out h2')).to_have_text('Investigation ready for human review',timeout=25000);expect(page.locator('.metric strong')).to_have_text(['0','1'])
            page.locator('#domain').select_option('aml');page.locator('#run').click();expect(page.locator('.metric strong')).to_have_text(['0','1'],timeout=25000)
            page.get_by_text('Why? View cited definitions').click();expect(page.locator('#out details').first).to_contain_text('ubo certificate',ignore_case=True);page.get_by_text('Why? View cited definitions').click()
            page.get_by_role('button',name='Should match',exact=True).click();expect(page.locator('#feedback-status')).to_contain_text('no rule changed')
            page.screenshot(path=str(root/'docs/guided-workspace-v07.png'),full_page=True)
            page.get_by_label('Try my own synthetic evidence').check();page.locator('#run').click();expect(page.get_by_role('alert')).to_contain_text('Enter both');page.locator('#etype').fill('Unknown fictional label');page.locator('#etext').fill('Synthetic test');page.locator('#run').click();expect(page.locator('.next')).to_contain_text('domain steward',timeout=25000);expect(page.locator('.metric strong')).to_have_text(['0','0']);page.get_by_role('button',name='Should match',exact=True).click();expect(page.locator('#feedback-status')).to_contain_text('independently labelled')
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');page.screenshot(path=str(root/'docs/guided-mobile-v07.png'),full_page=True)
            assert not errors,errors;print('Guided browser: 6 domains, cited evidence, feedback, custom input, validation, narrow viewport passed; transport='+('bridge' if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1' else 'direct'));browser.close()
    finally:server.terminate();server.wait(timeout=10)
