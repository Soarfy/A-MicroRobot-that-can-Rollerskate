import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from playwright.sync_api import sync_playwright

out=Path(__file__).resolve().parents[1]/'logs/studio'
out.mkdir(parents=True,exist_ok=True)
BASE='http://127.0.0.1:8766'
def call(path,body=None,headers=None):
    req=urllib.request.Request(BASE+'/api/'+path,data=None if body is None else json.dumps(body).encode(),headers=headers or {'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=15) as response:return json.load(response)
def until_done(timeout=100):
    deadline=time.monotonic()+timeout
    frames=[]
    while time.monotonic()<deadline:
        s=call('state');frames.append(s['sim'])
        if s['program']['status'] not in ('running','stopping'):
            assert s['program']['status']=='done',s['program']
            return s,frames
        time.sleep(.12)
    raise AssertionError('Program timed out')
results={}
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1536,'height':1000},device_scale_factor=1)
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(BASE,wait_until='domcontentloaded');page.wait_for_selector('#runBtn:enabled',timeout=60000)
    page.locator('#runBtn').click()
    state,frames=until_done()
    assert any('height =' in x['text'] for x in state['program']['logs'])
    shoulder=[s['joints']['right_shoulder_pitch'] for s in frames if 'joints' in s]
    assert max(shoulder)-min(shoulder)>.03,(min(shoulder),max(shoulder))
    results['hello']={'status':state['program']['status'],'shoulder_range':max(shoulder)-min(shoulder)}
    page.locator('#pythonTab').click()
    with page.expect_download() as d:page.locator('#exportPython').click()
    d.value.save_as(str(out/'exported_program.py'))
    compile((out/'exported_program.py').read_text(encoding='utf-8'),'exported_program.py','exec')
    page.locator('#blocksTab').click()
    with page.expect_download() as d:page.locator('#saveBtn').click()
    d.value.save_as(str(out/'exported_project.json'))
    exported=json.loads((out/'exported_project.json').read_text(encoding='utf-8'))
    assert exported['format']=='xiaoxiaobai-studio'
    page.locator('#projectName').fill('Temporary name')
    page.locator('#importFile').set_input_files(str(out/'exported_project.json'))
    page.wait_for_timeout(600)
    assert page.locator('#projectName').input_value()==exported['name']
    results['exports']='JSON roundtrip and Python syntax passed'
    page.locator('#examplesBtn').click();page.locator('[data-example="sense"]').click()
    page.locator('#runBtn').click();state,_=until_done()
    assert any('条件判断' in x['text'] for x in state['program']['logs'])
    results['conditional']='passed'
    page.locator('#examplesBtn').click();page.locator('[data-example="walk"]').click()
    page.locator('#runBtn').click();page.wait_for_timeout(600);page.locator('#stopBtn').click()
    page.wait_for_function("document.querySelector('#executionStatus').textContent==='已停止'",timeout=15000)
    assert call('state')['program']['status']=='stopped'
    results['stop']='passed'
    page.locator('#capabilitiesBtn').click();page.locator('#capSearch').fill('起身')
    assert page.locator('.cap-row:visible').count()>=1
    page.screenshot(path=str(out/'capabilities.png'))
    page.locator('#closeDialog').click()
    page.locator('#tutorialBtn').click();page.screenshot(path=str(out/'tutorial.png'));page.locator('#closeDialog').click()
    page.locator('#helloExample').click()
    # Actual drag from the category flyout into the program canvas, then undo.
    before=page.evaluate('Blockly.getMainWorkspace().getAllBlocks(false).length')
    page.get_by_role('treeitem',name='控制',exact=True).click()
    palette=page.locator('.blocklyFlyout .blocklyDraggable').first
    box=palette.bounding_box();canvas=page.locator('#blockly').bounding_box()
    page.mouse.move(box['x']+35,box['y']+18);page.mouse.down();page.mouse.move(canvas['x']+canvas['width']*.72,canvas['y']+120,steps=15);page.mouse.up();page.wait_for_timeout(300)
    after=page.evaluate('Blockly.getMainWorkspace().getAllBlocks(false).length')
    assert after>before,(before,after)
    page.locator('#undoBtn').click();page.wait_for_timeout(300)
    assert page.evaluate('Blockly.getMainWorkspace().getAllBlocks(false).length')==before
    results['drag_and_undo']='passed'
    page.locator('#fitBtn').click();page.wait_for_timeout(1000)
    page.screenshot(path=str(out/'studio-verified.png'),full_page=True)
    page.set_viewport_size({'width':1280,'height':800});page.wait_for_timeout(700);page.screenshot(path=str(out/'studio-1280.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(700);page.screenshot(path=str(out/'studio-mobile.png'),full_page=True)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    results['browser_errors']=errors
    assert not errors,errors
    browser.close()
for action in ['chill_chair','skate_glide','propup','reset']:
    call('run',{'version':1,'steps':[{'op':'action','action':action,'seconds':1}]})
    state,frames=until_done()
    assert any(f.get('ack',0)>0 and f.get('phase')=='running' for f in frames)
    results[action]={'status':state['program']['status'],'scene':state['sim']['scene'],'props':len(state['sim']['props'])}
for bad in [{'op':'action','action':'getup','seconds':1},{'op':'hardware','capability':'voice'}]:
    previous=call('state')['program']['job']
    try:call('run',{'version':1,'steps':[bad]});raise AssertionError('Unsupported accepted')
    except urllib.error.HTTPError as e:assert e.code==400
    assert call('state')['program']['job']==previous
results['unsupported_preflight']='passed'
try:call('stop',{}, {'Content-Type':'application/json','Origin':'https://example.org'});raise AssertionError('Foreign origin accepted')
except urllib.error.HTTPError as e:assert e.code==403
results['origin_guard']='passed'
(out/'verification.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(results,ensure_ascii=True))
