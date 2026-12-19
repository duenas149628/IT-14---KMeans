import app, threading, secrets, mysql.connector, os, logging, io, json
from pathlib import Path
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
import pandas as pd
import numpy as np
from werkzeug.security import generate_password_hash
logging.getLogger("werkzeug").setLevel(logging.ERROR)
with mysql.connector.connect(host="127.0.0.1",user="it14_backend",database="it14_analytics",password=(Path(os.environ["LOCALAPPDATA"])/"IT14Analytics"/"db.key").read_text()) as db:
 lock=threading.Lock()
 def transaction(sql,args=(),insert=False):
  with lock,db.cursor(dictionary=True) as cur:
   cur.execute("SET time_zone = '+00:00'")
   cur.execute(sql,args)
   return cur.lastrowid if insert else cur.fetchall()
 app.query=transaction
 server=make_server('127.0.0.1',0,app.app,threaded=True)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 base='http://127.0.0.1:'+str(server.server_port)
 try:
  with sync_playwright() as pw:
   b=pw.chromium.launch(channel="msedge")
   p=b.new_page(viewport=dict(width=1366,height=900))
   p.set_default_timeout(12000)
   errors=[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   def fill(**values):
    for k,v in values.items():p.fill('input[name='+k+']',str(v))
   p.goto(base)
   p.wait_for_selector('#rules td')
   assert not p.is_visible('#train')
   p.select_option('#runs','2')
   p.wait_for_selector('#rules td')
   p.click('#technical summary')
   p.wait_for_selector('#candidate td')
   assert p.locator('#configuration option').count()==14
   p.select_option('#configuration','Standardized-3')
   assert p.locator('#candidate tr').count()==4
   p.wait_for_selector('#heat .heatmaplayer image',state='attached')
   assert p.locator('#spread tr').count()==7
   before=p.inner_text('#scores')
   df=pd.read_csv(app.dataset)
   points=np.array(p.evaluate('data.points'))
   for g in range(6):
    p.select_option('#group',str(g))
    sub=df if not g else df[points[:,6]==g]
    cards=p.locator('#metrics strong').all_inner_texts()
    nums=[float(x.replace(',','').replace('%','')) for x in cards]
    np.testing.assert_allclose(nums,[len(sub),*sub.mean().tolist()[1:]],atol=.0051)
    assert p.evaluate("document.querySelector('#sizes').data[0].y.reduce((a,b)=>a+b,0)")==len(sub)
    assert p.locator('#insights p').count()==2
   p.fill('#min','101')
   p.press('#min','Tab')
   assert p.is_visible('#empty') and not p.is_visible('#selection')
   p.click('#empty button')
   p.click('#reset')
   assert before==p.inner_text('#scores')
   p.select_option('#indicator','1')
   p.fill('#max','28')
   p.press('#max','Tab')
   assert p.evaluate("document.querySelector('#hist').data[0].x.length")==int((df.active_learning_days<=28).sum())
   p.click('#reset')
   p.set_viewport_size(dict(width=390,height=844))
   p.wait_for_timeout(700)
   print('Mobile',p.evaluate('document.body.scrollWidth'),flush=True)
   assert p.evaluate('document.body.scrollWidth')==390
   print('Guest dashboard passed',flush=True)
   p.goto(base+'/assessment')
   fill(period='Phase 11',attempts=0)
   p.click('#continue')
   p.click('#openCalc')
   for field,value in [('weeks','16'),('weekly','3'),('daily','10')]:p.fill('#'+field,value)
   p.click('#calculator button:last-child')
   p.click('#continue')
   fill(score=87.5,required=10,submitted=8,ontime=6)
   p.click('#continue')
   p.wait_for_selector('.report-body')
   original=p.inner_text('.story')
   assert 'Approximate profile' in p.inner_text('.report-meta')
   p.click('.result-actions a[href="/register"]')
   password=secrets.token_urlsafe(18)
   fill(email=secrets.token_hex(9)+'@example.org',password=password)
   p.click('.account button')
   p.get_by_text('Save to history',exact=True).click()
   p.wait_for_selector('.report-body')
   p.click('.breakdown summary')
   assert p.locator('.breakdown tr').nth(5).locator('td').nth(1).inner_text()=='80.0'
   assert p.locator('.breakdown tr').nth(6).locator('td').nth(1).inner_text()=='75.0'
   assert original==p.inner_text('.story')
   assert p.locator('.report-body tr').count()==7
   with p.expect_download() as dl:p.click('a[href="?download=1"]')
   content=dl.value.path().read_text(encoding='utf8')
   assert '8 / 10' in content and '6 / 8' in content and p.locator('.plan p').first.inner_text().splitlines()[0] in content
   p.emulate_media(media='print')
   assert not p.is_visible('header')
   p.emulate_media(media='screen')
   assert p.request.post(base+'/api/runs',headers={'X-IT14':'train'}).status==403
   p.goto(base+'/history')
   assert 'Phase 11' in p.inner_text('main')
   p.click('nav button')
   print('Guest to saved report passed',flush=True)
   admin=secrets.token_hex(9)+'@example.org'
   transaction("INSERT INTO users(email,password_hash,role) VALUES (%s,%s,'admin')",(admin,generate_password_hash(password)),True)
   p.goto(base+'/sign-in')
   fill(email=admin,password=password)
   p.click('.account button')
   p.wait_for_selector('#rules td')
   p.select_option('#source',label='Upload CSV')
   assert p.is_disabled('#run')
   def upload(raw):
    p.set_input_files('#file',dict(name='phase11.csv',mimeType='text/csv',buffer=raw))
    p.click('#run')
   upload(b'wrong\n1')
   p.wait_for_selector('#problem:not(:empty)')
   assert 'missing columns' in p.inner_text('#problem')
   sample=df.sample(180,random_state=11).copy()
   sample['final_result']='excluded'
   for algo in ('Apriori','FP-Growth'):
    p.select_option('#algo',algo)
    upload(sample.to_csv(index=False).encode())
    p.wait_for_function("document.querySelector('#next').hidden===false && document.querySelector('#run').disabled===false")
    assert p.locator('#metrics strong').first.inner_text()=='180'
    assert p.evaluate('data.algorithm')==algo and p.evaluate('data.n_records')==180
    assert p.evaluate('r.features.length')==6
    print('Upload passed',algo,flush=True)
   print('Browser errors',errors)
   assert not errors
   b.close()
 finally:
  server.shutdown()
  db.rollback()
  print("Transaction rolled back")
