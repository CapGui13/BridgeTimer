"""Actual click/reload test. Run with candidate served locally. No native device needed."""
import json, sys
from playwright.sync_api import sync_playwright
URL=sys.argv[1]
def state(p): return p.evaluate("""() => ({remaining: st.running ? (st.endAt-performance.now())/1000 : st.remaining, running: st.running, pos:st.pos,phase:st.phase})""")
def saved(p):return p.evaluate("""() => JSON.parse(localStorage.getItem('bridgeTimerV2.activeSession')).state""")
def click(p,id):p.locator('#'+id).click(timeout=4000)
def setup(p,long=False):
 p.goto(URL,wait_until='domcontentloaded');p.evaluate('localStorage.clear()');p.reload(wait_until='domcontentloaded');p.wait_for_function('recoveryArmed')
 # Use production settings UI.
 for k,v in [('hours',12 if long else 0),('minutes',59 if long else 5),('seconds',59 if long else 0)]:
  p.locator('#'+k).fill(str(v));p.locator('#'+k).dispatch_event('change')
 click(p,'fresh');assert state(p)['running']
def assert_reload(p,expected):
 snap=saved(p); assert abs(snap['remaining']-expected['remaining']) <.8,(snap,expected)
 assert snap['phase']==expected['phase'] and snap['pos']==expected['pos'] and snap['running']==expected['running']
 p.reload(wait_until='domcontentloaded');p.wait_for_selector('#recoveryOverlay',state='visible');click(p,'recoveryResume')
 actual=state(p)
 # Restored running countdown resumes paused by design; compare remaining, phase and position.
 assert abs(actual['remaining']-expected['remaining'])<2,(expected,actual)
 assert not actual['running'] and actual['phase']==expected['phase'] and actual['pos']==expected['pos'],(expected,actual)
def exercise(p,name):
 setup(p,long=name=='long')
 if name in ('paused plus','paused minus','long'):click(p,'pause')
 if name=='restart':
  p.wait_for_timeout(6200);old=state(p);click(p,'resetRound');expected=state(p);assert expected['remaining']>old['remaining']+4,(old,expected)
 elif name=='long':
  assert 46797<state(p)['remaining']<=46800,state(p);click(p,'plus');expected=state(p);assert expected['remaining']>46850
 else:
  old=state(p);click(p,'plus' if 'plus' in name else 'minus');expected=state(p);assert abs(expected['remaining']-old['remaining']-(60 if 'plus' in name else -60))<1
 assert_reload(p,expected)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
 failures=0
 for w,h in [(1920,1080),(390,844),(320,568)]:
  ctx=b.new_context(viewport={'width':w,'height':h},has_touch=w<=390,service_workers='block');p=ctx.new_page()
  errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('dialog',lambda d:d.dismiss())
  for name in (sys.argv[2:] or ['paused plus','paused minus','running plus','running minus','restart','long']):
   try: exercise(p,name); print(json.dumps({'size':[w,h],'case':name,'ok':True}),flush=True)
   except Exception as e: failures+=1;print(json.dumps({'size':[w,h],'case':name,'ok':False,'error':str(e)[:800]}),flush=True)
  assert not errs,errs;ctx.close()
 b.close()
 sys.exit(bool(failures))
