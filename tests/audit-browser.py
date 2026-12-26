"""Actual BridgeTimer UI audit, isolated local sessions. Run: python tests/slow_server.py index.html (separate process); then python tests/audit-browser.py http://127.0.0.1:19462/ . Install playwright and its Chromium, or set CHROMIUM to a local binary. Optional quick second argument limits to 2 formats."""
import json,sys,time,os
from playwright.sync_api import sync_playwright
url=sys.argv[1]
def state(p):return p.evaluate("""() => ({started:st.started,running:st.running,phase:st.phase,pos:st.pos,remaining:st.remaining,exit:q1d(),closing:exitClosing,recovery:recoveryDecisionOpen,focus:document.activeElement?.id,screen:document.querySelector('#timer').classList.contains('hidden')?'settings':'timer',storage:!!localStorage.getItem('bridgeTimerV2.activeSession')})""")
def same(a,b,tolerance=.3):assert all(a[k]==b[k] for k in ['started','running','phase','pos','screen']), (a,b);assert abs(a['remaining']-b['remaining'])<tolerance,(a,b)
def click(p,id):p.locator('#'+id).click(timeout=4000)
def vis(p,id):assert p.locator('#'+id).is_visible(),id
def hide(p,id):assert not p.locator('#'+id).is_visible(),id
def value(p,id):return p.locator('#'+id).input_value()
def fill(p,id,v):p.locator('#'+id).fill(v);p.locator('#'+id).dispatch_event('change')
def run_case(p,name,cases,f):
 try:f();cases.append({'name':name,'ok':True})
 except Exception as e:cases.append({'name':name,'ok':False,'error':str(e)[:800]});print('FAIL',name,str(e)[:600],file=sys.stderr,flush=True)
def reset(p):
 p.evaluate("localStorage.clear()");p.reload(wait_until='domcontentloaded');p.wait_for_function('recoveryArmed');p.wait_for_timeout(80)
def dismiss_exit(p):
 if p.locator('#exitConfirmOverlay').is_visible():p.keyboard.press('Escape')
def start(p):click(p,'fresh');vis(p,'timer');assert state(p)['running']
def pause(p):click(p,'pause');assert not state(p)['running']
def focus_id(p):return p.evaluate('document.activeElement.id')
def modal_cycle(p):
 p.keyboard.press('Escape');vis(p,'exitConfirmOverlay');assert focus_id(p)=='exitNoBtn'
 for k in ['Tab','Tab','Shift+Tab','Shift+Tab']:
  p.keyboard.press(k);assert focus_id(p) in ('exitNoBtn','exitYesBtn'),focus_id(p)
 click(p,'exitNoBtn');hide(p,'exitConfirmOverlay')
def exit_focus(p):
 p.locator('#fresh').focus();p.keyboard.press('Escape');vis(p,'exitConfirmOverlay');click(p,'exitNoBtn');hide(p,'exitConfirmOverlay');assert focus_id(p)=='fresh',focus_id(p)
 p.locator('#fresh').evaluate('(e)=>e.blur()');p.keyboard.press('Escape');click(p,'exitNoBtn');assert focus_id(p)!='exitNoBtn',focus_id(p)
 p.keyboard.press('Escape');vis(p,'exitConfirmOverlay');p.keyboard.press('Escape');hide(p,'exitConfirmOverlay')
 p.keyboard.press('Escape');vis(p,'exitConfirmOverlay');p.mouse.click(2,2);hide(p,'exitConfirmOverlay')
def exit_live(p):
 start(p);old=state(p);p.keyboard.press('Escape');vis(p,'exitConfirmOverlay');time.sleep(.2);click(p,'exitNoBtn');hide(p,'exitConfirmOverlay');new=state(p)
 assert new['started'] and new['running'] and new['pos']==old['pos'] and 0<=old['remaining']-new['remaining']<3,(old,new);assert new['storage']
 pause(p);old=state(p);p.keyboard.press('Escape');click(p,'exitNoBtn');same(old,state(p));p.keyboard.press('Escape');p.keyboard.press('Escape');same(old,state(p));assert state(p)['storage']
def controls(p):
 start(p);pause(p);hide(p,'undoBtn');a=state(p);click(p,'plus');b=state(p);assert abs(b['remaining']-a['remaining']-60)<.1
 click(p,'minus');same(a,state(p));p.locator('#timer').evaluate("(e)=>{document.activeElement.blur()}");p.keyboard.press('Space');assert state(p)['running'];p.locator('#timer').evaluate("(e)=>{document.activeElement.blur()}");p.keyboard.press('Space');assert not state(p)['running']
 a=state(p);click(p,'next');assert state(p)['pos']==a['pos']+1;click(p,'undoBtn');same(a,state(p));hide(p,'undoBtn')
 click(p,'resetRound');assert state(p)['running'];click(p,'undoBtn');same(a,state(p))
 p.keyboard.press('F9');vis(p,'settings');same({**a,'screen':'settings'},state(p));click(p,'drawerClose');same(a,state(p))
 p.keyboard.press('F1');assert p.locator('#hint').evaluate("(e)=>e.classList.contains('hintVisible')");p.keyboard.press('F1');assert not p.locator('#hint').evaluate("(e)=>e.classList.contains('hintVisible')")
def editors(p):
 start(p);pause(p);a=state(p)
 click(p,'messageBtn');vis(p,'tempMessageOverlay');fill(p,'tempMessageInput','Test non validé');click(p,'tempMessageCancel');hide(p,'tempMessageOverlay');same(a,state(p))
 click(p,'messageBtn');fill(p,'tempMessageInput','Annonce de test');click(p,'tempMessageSubmit');hide(p,'tempMessageOverlay');assert p.evaluate('s.quickMessage')=='Annonce de test';same(a,state(p))
 click(p,'resumeBtn');vis(p,'resumeOverlay');fill(p,'resumeInput','18:45');click(p,'resumeCancel');hide(p,'resumeOverlay');assert p.evaluate('s.resumeTime')!='18:45';same(a,state(p))
 click(p,'resumeBtn');fill(p,'resumeInput','18:45');click(p,'resumeConfirm');hide(p,'resumeOverlay');assert p.evaluate('s.resumeTime')=='18:45';same(a,state(p))
def recovery(p):
 start(p);pause(p);click(p,'next');a=state(p);assert state(p)['storage'];p.reload(wait_until='domcontentloaded');vis(p,'recoveryOverlay');click(p,'recoveryResume');hide(p,'recoveryOverlay');same(a,state(p));assert not state(p)['running']
 p.reload(wait_until='domcontentloaded');vis(p,'recoveryOverlay');p.keyboard.press('Escape');vis(p,'recoveryOverlay');click(p,'recoveryNew');hide(p,'recoveryOverlay');assert not state(p)['started'];assert not state(p)['storage']
def pairs(p):
 p.locator('#mode').select_option('2');p.wait_for_timeout(100);fill(p,'between','10');vis(p,'betweenMsgBtn');click(p,'betweenMsgBtn');vis(p,'betweenMsgOverlay');old=value(p,'betweenSplashTitleSetting');fill(p,'betweenSplashTitleSetting','Ne pas enregistrer');click(p,'betweenMsgCancel');hide(p,'betweenMsgOverlay');assert value(p,'betweenSplashTitleSetting')==old
 click(p,'betweenMsgBtn');fill(p,'betweenSplashTitleSetting','Changement test');click(p,'betweenMsgConfirm');hide(p,'betweenMsgOverlay');assert p.evaluate('s.betweenSplashTitleSetting')=='Changement test'
 # Debug facilitates the jump editor even for an odd movement configuration.
 click(p,'debugBtn');vis(p,'jumpMsgBtn');click(p,'jumpMsgBtn');vis(p,'jumpMsgOverlay');old=value(p,'jumpSplashTitleSetting');fill(p,'jumpSplashTitleSetting','Ne pas conserver');click(p,'jumpMsgCancel');hide(p,'jumpMsgOverlay');assert value(p,'jumpSplashTitleSetting')==old
 click(p,'debugBtn');start(p);pause(p);click(p,'next');assert state(p)['phase'] in ['break','jump','round'];click(p,'undoBtn');assert state(p)['pos']==1 and state(p)['phase']=='round'
def fullscreen(p):
 start(p);pause(p);a=state(p);click(p,'fsBtn');p.wait_for_timeout(400);assert p.evaluate("document.body.classList.contains('fs')||!!document.fullscreenElement");same(a,state(p));p.keyboard.press('Escape');p.wait_for_timeout(400);assert not p.evaluate("document.body.classList.contains('fs')||!!document.fullscreenElement");same(a,state(p));click(p,'settingsBtn');vis(p,'settings');click(p,'settingsFullscreenBtn');p.wait_for_timeout(400);assert p.evaluate("document.body.classList.contains('fs')||!!document.fullscreenElement");p.keyboard.press('Escape');p.wait_for_timeout(400);assert not p.evaluate("document.body.classList.contains('fs')||!!document.fullscreenElement");click(p,'drawerClose');same(a,state(p))
def diagnostics(p):
 start(p);pause(p);a=state(p);p.keyboard.press('Control+Shift+D');vis(p,'diagOverlay');assert 'BridgeTimer diagnostic' in value(p,'diagText');p.keyboard.press('Space');same(a,state(p));
 with p.expect_download(timeout=4000) as export:click(p,'diagExport')
 assert export.value.suggested_filename=='BridgeTimer-diagnostic.txt';click(p,'diagClose');hide(p,'diagOverlay');same(a,state(p))
def slow_network(p):
 # The HTTP fixture delivers the real HTML markup first and delays inline JS.
 p.goto(url+'?slow=1',wait_until='commit')
 p.wait_for_selector('#timerStartupStatus',state='visible',timeout=2000)
 assert p.locator('#settings').get_attribute('inert') is not None
 box=p.locator('#fresh').bounding_box()
 if box:p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
 assert not p.locator('#timer').is_visible()
 p.wait_for_function('typeof recoveryArmed!=="undefined"&&recoveryArmed')
 hide(p,'timerStartupStatus');assert p.locator('#settings').get_attribute('inert') is None;assert not state(p)['started'];start(p)
def slow(p):
 # Native integration absent on website; exercise promise held during boot only as a regression fixture.
 p.context.add_init_script("window.nativeStateReadAll=()=>new Promise(r=>setTimeout(()=>r({}),650));")
 p.reload(wait_until='domcontentloaded');p.wait_for_timeout(100)
 # A running session must not begin before checkpoint resolution.
 assert not state(p)['started']
 button=p.locator('#fresh')
 # Real pointer attempt while native load promise is pending.
 box=button.bounding_box()
 if box:p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
 assert not state(p)['started'],'started before recovery decision'
 p.wait_for_function('recoveryArmed');assert not state(p)['started'];start(p)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or ('/tmp/chromium' if os.path.exists('/tmp/chromium') else None),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
 results=[]
 sizes=[(1920,1080),(1440,900),(768,1024),(390,844),(320,568),(568,320)] if len(sys.argv)<3 else [(1920,1080),(320,568)]
 for w,h in sizes:
  ctx=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1,has_touch=w<=768,service_workers='block',accept_downloads=True)
  p=ctx.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('dialog',lambda d:d.dismiss());p.goto(url,wait_until='domcontentloaded');p.wait_for_function('recoveryArmed')
  cases=[]
  for name,fn in [('focus/Tab modal',modal_cycle),('fermeture/focus/Échap/fond',exit_focus),('annulation séance active et pause',exit_live),('contrôles et undo',controls),('éditeurs message/reprise',editors),('récupération',recovery),('paires CHGT/saut/undo',pairs),('plein écran',fullscreen),('diagnostic',diagnostics)]:
   reset(p);run_case(p,name,cases,lambda:fn(p))
  if w==1920:
   reset(p);run_case(p,'réseau lent HTML/JS',cases,lambda:slow_network(p));reset(p);run_case(p,'initialisation native lente (mock)',cases,lambda:slow(p))
  results.append({'size':[w,h],'cases':cases,'errors':errors});print(json.dumps(results[-1],ensure_ascii=False),flush=True);print('SIZE',w,h,sum(x['ok'] for x in cases),len(cases),file=sys.stderr,flush=True);ctx.close()
 b.close()


if any(not c['ok'] for x in results for c in x['cases']) or any(x['errors'] for x in results):sys.exit(1)
