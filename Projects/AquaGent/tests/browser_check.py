"""Run against a fresh local server: python tests/browser_check.py."""
import os
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
def open_app(page):
    if os.getenv("BROWSER_DIRECT")=="1":
        page.goto(base); return
    client=httpx.Client(base_url=base)
    def bridge(source,path,method,body):
        r=client.request(method,path,json=body if body is not None else None); return {"status":r.status_code,"body":r.text}
    page.expose_binding("localApi",bridge)
    page.set_content((ROOT/"web/index.html").read_text().replace('<link rel="stylesheet" href="/style.css">','').replace('<script defer src="/app.js"></script>',''))
    page.add_style_tag(path=str(ROOT/"web/style.css"))
    page.evaluate('() => {window.fetch=async (path, options={})=>{const r=await window.localApi(path,options.method||"GET",options.body?JSON.parse(options.body):null);return new Response(r.body,{status:r.status,headers:{"Content-Type":"application/json"}})} }')
    page.add_script_tag(path=str(ROOT/"web/app.js"))

from playwright.sync_api import sync_playwright, expect
base=os.getenv('AQUAGENT_URL','http://127.0.0.1:8765'); evidence=Path(__file__).resolve().parents[1]/'evidence'; evidence.mkdir(exist_ok=True)
roles={'operator':[2,3,4,5],'engineer':[6,7],'technician':[8],'admin':[1,9],'manager':[7,10]}; errors=[]; checks=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
 for role,ucs in roles.items():
  page=browser.new_page(viewport={'width':1440,'height':950});page.on('pageerror',lambda e: errors.append(str(e)));open_app(page);expect(page.get_by_role('heading',name='Welcome back')).to_be_visible()
  if role=='operator':
   page.screenshot(path=str(evidence/'01-login.png'),full_page=True);page.locator('input[name=email]').fill('operator@aquagent.demo');page.locator('input[name=password]').fill('wrong');page.get_by_role('button',name='Sign in →').click();expect(page.locator('#loginError')).to_contain_text('Invalid')
  page.locator('#demo').select_option(role);page.get_by_role('button',name='Sign in →').click();expect(page.get_by_role('heading',name='Overview',exact=True)).to_be_visible();assert page.locator('[data-nav]').count()==len(ucs)+1
  for uc in ucs:
   page.locator(f'[data-nav="{uc}"]').click();expect(page.locator('#content .panel').first).to_be_visible();assert 'Loading' not in page.locator('#content').inner_text();checks.append(f'{role}: UC-{uc:02} rendered')
   if uc==2:
    page.locator('[data-mode=normal]').click();expect(page.locator('#notice')).to_contain_text('Simulation updated');page.screenshot(path=str(evidence/'02-monitoring.png'),full_page=True)
   if uc==3:
    page.get_by_role('button',name='Generate plan').click();expect(page.locator('#approve')).to_be_visible();page.screenshot(path=str(evidence/'03-planning.png'),full_page=True)
    page.locator('[data-nav="2"]').click();page.locator('[data-mode=threshold]').click();expect(page.locator('#notice')).to_contain_text('Simulation updated');page.locator('[data-nav="3"]').click();expect(page.locator('#approve')).to_be_disabled();checks.append('unsafe approval disabled in UI');page.locator('#reject').click();expect(page.locator('#notice')).to_contain_text('Rejected')
    page.locator('[data-nav="2"]').click();page.locator('[data-mode=normal]').click();expect(page.locator('#notice')).to_contain_text('Simulation updated');page.locator('[data-nav="3"]').click();page.get_by_role('button',name='Generate plan').click();expect(page.locator('#approve')).to_be_enabled();page.locator('#approve').click();expect(page.locator('#notice')).to_contain_text('Approved')
   if uc==6:
    expect(page.locator('#reportout')).to_contain_text('Water production');expect(page.locator('#forecastbox')).to_contain_text('Same-window forecasts');page.screenshot(path=str(evidence/'04-engineer.png'),full_page=True)
   if uc==8:
    expect(page.locator('#verify')).to_be_visible();alarm=page.locator('#verify select[name=alarm_id] option').nth(1).get_attribute('value');assert alarm
    expect(page.locator('[data-resolve]').first).to_be_disabled();page.locator('#verify select[name=alarm_id]').select_option(alarm);page.locator('#verify select[name=result]').select_option('Pass');page.locator('#verify button').click();expect(page.locator('[data-resolve]').first).to_be_enabled();page.locator('[data-resolve]').first.click();expect(page.locator('#notice')).to_contain_text('Alarm resolved');page.screenshot(path=str(evidence/'07-maintenance.png'),full_page=True);checks.append('maintenance verification and guarded resolution')
   if uc==1:
    page.locator('#createuser input[name=name]').fill('Browser QA');page.locator('#createuser input[name=email]').fill('browserqa@aquagent.demo');page.locator('#createuser input[name=password]').fill('BrowserQA!2026');page.locator('#createuser select[name=role]').select_option('manager');page.locator('#createuser button').click();expect(page.locator('#notice')).to_contain_text('Account created');expect(page.get_by_text('browserqa@aquagent.demo')).to_be_visible();page.screenshot(path=str(evidence/'05-admin.png'),full_page=True)
   if uc==9:
    expect(page.locator('#auditout')).to_contain_text('login');page.locator('#policyform input').fill('45');page.locator('#policyform button').click();expect(page.locator('#notice')).to_contain_text('Policy applied')
   if uc==10:
    expect(page.locator('#servicealerts')).to_be_visible();page.screenshot(path=str(evidence/'08-manager.png'),full_page=True)
   page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'),f'overflow {role} {uc}';page.set_viewport_size({'width':1440,'height':950})
  page.get_by_role('button',name='Sign out').click();expect(page.get_by_role('heading',name='Welcome back')).to_be_visible();page.close()
 page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True);page.on('pageerror',lambda e:errors.append(str(e)));open_app(page);page.locator('#demo').select_option('operator');page.get_by_role('button',name='Sign in →').click();page.locator('[data-nav="2"]').click();expect(page.locator('#content .panel').first).to_be_visible();assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth');page.screenshot(path=str(evidence/'06-mobile.png'),full_page=True);checks.append('390 px mobile: no page overflow');browser.close()
assert not errors,errors
print('\n'.join(checks));print('Browser checks passed; no uncaught JavaScript errors.')
