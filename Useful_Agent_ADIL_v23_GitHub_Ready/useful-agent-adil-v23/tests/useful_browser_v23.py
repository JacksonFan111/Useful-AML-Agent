"""Browser UI integration. Bridge mode forwards real HTTP calls when Chromium loopback is blocked."""
import os,sys,tempfile,subprocess,time,socket,urllib.request
from urllib.error import HTTPError
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def main():
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        env={**os.environ,'ADIL_DB':tmp+'/db.sqlite','ADIL_REVIEW_TOKEN':'browser-secret'}
        server=subprocess.Popen([sys.executable,'-m','uvicorn','apps.useful_api:app','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        url=f'http://127.0.0.1:{port}'
        try:
            for _ in range(60):
                try:
                    with urllib.request.urlopen(url+'/api/health',timeout=.5):break
                except OSError:time.sleep(.1)
            else:raise RuntimeError('API unavailable')
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
                page=browser.new_page(viewport={'width':1180,'height':970})
                if os.getenv('ADIL_BROWSER_IN_MEMORY')=='1':
                    def bridge(path,options):
                        assert path.startswith('/api/')
                        req=urllib.request.Request(url+path,data=options.get('body','').encode() if options.get('method')=='POST' else None,method=options.get('method','GET'),headers=options.get('headers',{}))
                        try:res=urllib.request.urlopen(req,timeout=30)
                        except HTTPError as e:res=e
                        with res:return {'status':res.code,'body':res.read().decode()}
                    page.expose_function('nativeTestApi',bridge)
                    html=(ROOT/'frontend/offline/useful.html').read_text();markup,js=html.split('<script>',1);js=js.split('</script>',1)[0];page.set_content(markup+'</body></html>');page.evaluate("()=>{window.fetch=async(path,options={})=>{const r=await window.nativeTestApi(path,options);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}");page.add_script_tag(content=js)
                else:page.goto(url+'/',wait_until='domcontentloaded',timeout=10000)
                page.locator('#demo').click();page.wait_for_function("document.querySelector('#source').textContent.includes('6 offers')")
                page.locator('#run').click();page.wait_for_function("document.querySelector('#result').textContent.includes('$11.50')")
                page.locator('#confirm').check();page.locator('#save').click();page.wait_for_function("document.querySelector('#memory').textContent.includes('Corner Market')")
                page.locator('#run').click();page.wait_for_function("document.querySelector('#result').textContent.includes('$13.00')")
                if os.getenv('ADIL_DEMO_SCREENSHOT'):page.screenshot(path=os.environ['ADIL_DEMO_SCREENSHOT'],full_page=True)
                page.on('dialog',lambda dialog:dialog.accept());page.locator('#forget').click();page.wait_for_function("document.querySelector('#memory').textContent.includes('No active preference')")
                page.locator('#run').click();page.wait_for_function("!document.querySelector('#result').textContent.includes('$13.00')")
                page.set_viewport_size({'width':390,'height':820});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');browser.close()
            print('PASS: load prices, calculate, remember preference, rerun, withdraw, narrow viewport; transport='+('bridge' if os.getenv('ADIL_BROWSER_IN_MEMORY')=='1' else 'direct'))
        finally:server.terminate();server.wait(timeout=10)
if __name__=='__main__':main()
