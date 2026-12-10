"""Optional headless browser integration test; requires Playwright and Chromium."""
import os, subprocess, tempfile, time, urllib.request, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    env={**os.environ,'ADIL_STORE':str(Path(temp)/'cases.json'),'ADIL_WORKFLOWS':str(Path(temp)/'workflows'),'ADIL_CORPUS':str(Path(temp)/'corpus'),'PORT':'4569','ADIL_REVIEW_TOKEN':'synthetic-review-token-123','ADIL_DB':str(Path(temp)/'adil.sqlite3')}
    server=subprocess.Popen([sys.executable,'-m','uvicorn','apps.api.main:app','--host','127.0.0.1','--port','4569'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen('http://127.0.0.1:4569/api/health',timeout=1);break
            except OSError: time.sleep(.1)
        else: raise RuntimeError('Server failed to start')
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox']);page=browser.new_page(viewport={'width':1920,'height':1050}); errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
            if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1':
                # In-memory component integration: actual API calls via the test process,
                # without asking Chromium to navigate a restricted local URL.
                from urllib.error import HTTPError
                def api_bridge(path,options):
                    assert path.startswith('/api/') and not path.startswith('//')
                    req=urllib.request.Request('http://127.0.0.1:4569'+path,data=options.get('body','').encode() if options.get('method')=='POST' else None,method=options.get('method','GET'),headers=options.get('headers',{'Content-Type':'application/json'}))
                    try: response=urllib.request.urlopen(req,timeout=5)
                    except HTTPError as e: response=e
                    with response: return {'status':response.code,'body':response.read().decode()}
                page.expose_function('adilTestApi',api_bridge)
                page.set_content('<html><body><div id="root"></div></body></html>')
                page.evaluate("()=>{window.fetch=async(path,options={})=>{const r=await window.adilTestApi(path,options);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}")
                for asset in ['vendor/react.js','vendor/react-dom.js','app.js']: page.add_script_tag(content=(root/'frontend'/'offline'/asset).read_text())
                page.add_style_tag(content=(root/'frontend'/'offline'/'style.css').read_text())
            else: page.goto('http://127.0.0.1:4569/studio')
            expect(page.locator('.graphNode')).to_have_count(10)
            for i in range(6):
                page.locator('.nav').nth(i).click()
                expect(page.locator('.graphNode')).to_have_count(10)
                page.get_by_role('button',name='Run workflow').click()
                expect(page.get_by_test_id('workflow-status')).to_have_text('succeeded · 10 nodes',timeout=20000)
            page.locator('.nav').first.click()
            expect(page.locator('.graphNode')).to_have_count(10)
            page.get_by_test_id('node-n1').click()
            page.get_by_role('button',name='Disconnect input').click()
            page.get_by_role('button',name='Run workflow').click()
            expect(page.get_by_role('alert')).to_contain_text('Every non-trigger node needs an input')
            page.get_by_role('button',name='Output n0').click()
            page.get_by_role('button',name='Input n1').click()
            page.get_by_role('combobox',name='Node type').select_option('refresh')
            page.get_by_role('button',name='Add node').click()
            expect(page.locator('.graphNode')).to_have_count(11)
            new=page.locator('.graphNode').last.get_attribute('data-testid').replace('node-','')
            page.get_by_role('button',name='Output n0').click()
            page.get_by_role('button',name='Input '+new).click()
            # Drag a real node and confirm graph coordinates change before saving.
            n=page.get_by_test_id('node-n1');n.scroll_into_view_if_needed();old=n.evaluate('(e)=>e.offsetTop')
            box=n.locator('.nodeTitle').bounding_box();page.mouse.move(box['x']+40,box['y']+10);page.mouse.down();page.mouse.move(box['x']+60,box['y']+55,steps=5);page.mouse.up()
            assert n.evaluate('(e)=>e.offsetTop')==old+45
            # Add then remove a temporary node; restore a valid 11-node graph.
            page.get_by_role('button',name='Add node').click();expect(page.locator('.graphNode')).to_have_count(12)
            page.get_by_role('button',name='Delete node').click();expect(page.locator('.graphNode')).to_have_count(11)
            page.get_by_role('button',name='Save workflow').click()
            expect(page.get_by_text('Workflow saved on server.')).to_be_visible()
            page.get_by_role('button',name='Reload').click()
            expect(page.locator('.graphNode')).to_have_count(11)
            page.get_by_role('button',name='Run workflow').click()
            expect(page.get_by_test_id('workflow-status')).to_have_text('succeeded · 11 nodes',timeout=20000)
            page.get_by_test_id('node-n4').click()
            expect(page.locator('.inspector pre')).to_contain_text('candidate_ready_for_human_review')
            page.screenshot(path=str(root/'docs'/'canvas-python-demo.png'))
            page.get_by_role('button',name='Domain studio').click()
            expect(page.get_by_test_id('preview-matches')).to_have_text('0 matching evidence records')
            page.get_by_label('Reviewer',exact=True).fill('Demo reviewer')
            page.get_by_label('Review reason').fill('Synthetic validation')
            page.get_by_label('Reviewer token').fill('synthetic-review-token-123')
            page.get_by_role('button',name='Publish synthetic preview').click()
            expect(page.get_by_test_id('preview-matches')).to_have_text('1 matching evidence records')
            page.screenshot(path=str(root/'docs'/'release-studio-demo.png'))
            page.get_by_label('Reviewer token').fill('synthetic-review-token-123')
            page.get_by_role('button',name='Rollback to baseline').click()
            expect(page.get_by_test_id('preview-matches')).to_have_text('0 matching evidence records')
            page.get_by_role('button',name='Execution journal').click()
            page.get_by_label('Journal run').select_option(index=1)
            page.get_by_role('button',name='Inspect artifact').first.click()
            expect(page.get_by_test_id('journal-artifact')).to_contain_text('nodes')
            page.screenshot(path=str(root/'docs'/'journal-studio-demo.png'))
            assert not errors, errors
            print('Canvas integration: six templates, reconnect, add/delete MCP node, drag, save/reload, execute and inspect; release/rollback and journal inspection passed')
            browser.close()
    finally:
        server.terminate();server.wait(timeout=10)
