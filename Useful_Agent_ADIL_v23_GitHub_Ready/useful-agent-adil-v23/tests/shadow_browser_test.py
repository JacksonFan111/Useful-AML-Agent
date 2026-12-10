"""Actual local Chromium + FastAPI browser smoke test using user-supplied inputs.
No screenshots or private files are retained by default."""
import os,sys,tempfile,subprocess,time,socket,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def main():
    pdf,xlsx=sys.argv[1:3]
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env={**os.environ,'ADIL_DB':str(Path(tmp)/'db.sqlite'),'ADIL_REVIEW_TOKEN':'browser-test-secret'}
        server=subprocess.Popen([sys.executable,'-m','uvicorn','apps.api.main:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        url=f'http://127.0.0.1:{port}'
        try:
            for i in range(50):
                try:
                    with urllib.request.urlopen(url+'/api/health',timeout=.5):break
                except OSError:time.sleep(.1)
            else:raise RuntimeError('Local API inaccessible')
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page(viewport={'width':1100,'height':850})
                if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1':
                    from urllib.error import HTTPError
                    def bridge(path,options):
                        assert path.startswith('/api/shadow/')
                        req=urllib.request.Request(url+path,data=options.get('body','').encode() if options.get('method')=='POST' else None,method=options.get('method','GET'),headers=options.get('headers',{}))
                        try:res=urllib.request.urlopen(req,timeout=30)
                        except HTTPError as e:res=e
                        with res:return {'status':res.code,'body':res.read().decode()}
                    page.expose_function('shadowTestApi',bridge)
                    html=(ROOT/'frontend/offline/shadow.html').read_text();markup,js=html.split('<script>',1);js=js.split('</script>',1)[0]
                    page.set_content(markup+'</body></html>');page.evaluate("()=>{window.fetch=async(path,options={})=>{const r=await window.shadowTestApi(path,options);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}");page.add_script_tag(content=js)
                else:page.goto(url+'/shadow',wait_until='domcontentloaded',timeout=10000)
                page.locator('#pdf').set_input_files(pdf);page.locator('#xlsx').set_input_files(xlsx);page.locator('#run').click();page.locator('#out').wait_for(state='visible',timeout=30000)
                assert '128' in page.locator('#metrics').inner_text();assert 'parity_only_review_required' in page.locator('#status').inner_text()
                page.locator('#queue button').first.click();page.locator('#reviewer').fill('Synthetic reviewer');page.locator('#note').fill('Browser smoke check only');page.locator('#token').fill('browser-test-secret');page.locator('#review').click();page.wait_for_function("document.querySelector('#reviewStatus').textContent.includes('Recorded')")
                page.wait_for_function("document.querySelector('#queue').textContent.includes('acknowledged')");page.set_viewport_size({'width':390,'height':800});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');browser.close()
            print('PASS: Chromium real PDF/XLSX upload, comparison, acknowledgement, mobile viewport. Inspect mode only. Transport='+('bridge' if os.environ.get('ADIL_BROWSER_IN_MEMORY')=='1' else 'direct'))
        finally:server.terminate();server.wait(timeout=10)
if __name__=='__main__':main()
