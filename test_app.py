import tempfile, unittest, time
from pathlib import Path
import app

class SaharaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'test.db'; app.init()
    def tearDown(self):
        app.DB=self.old; self.tmp.cleanup()
    def test_multilingual_intents(self):
        for text,cat in [('I need free food','food'),('मुझे खाना चाहिए','food'),('எனக்கு வேலை வேண்டும்','work'),('Mujhe kaam chahiye','work'),('I need shelter and food','shelter')]:
            self.assertIn(cat,app.interpret(text,'Vellore','en-IN')['categories'])
        self.assertEqual(app.interpret('food in Chennai','Vellore','en-IN')['area'],'Chennai')
        self.assertTrue(app.interpret('cannot breathe','Vellore','en-IN')['emergency'])
    def test_quantity(self):
        for s,n in [('25 meals',25),('पचास खाना',50),('௨௫ உணவு',25),('twenty meals',20),('nothing here',None)]:self.assertEqual(app.parse_quantity(s),n)
    def test_resource_lifecycle(self):
        app.action('/api/resource/update',{'id':1,'available':2,'ttl':1}); app.action('/api/request',{'kind':'help','target':1}); r=app.state()['requests'][0]
        app.action('/api/request/status',{'id':r['id'],'status':'accepted'}); self.assertEqual(app.state()['resources'][0]['available'],1)
        app.action('/api/request/status',{'id':r['id'],'status':'fulfilled'}); self.assertEqual(app.state()['requests'][0]['status'],'fulfilled')
        with self.assertRaises(ValueError):app.action('/api/request/status',{'id':r['id'],'status':'fulfilled'})
    def test_job_and_pledge(self):
        app.action('/api/job/create',{'title':'Pack books','provider':'Demo shop','area':'Vellore','locality':'Katpadi','skills':'Counting','pay':400,'duration':'3 hours','schedule':'Tomorrow','slots':1})
        j=app.state()['jobs'][-1]; app.action('/api/request',{'kind':'job','target':j['id']}); r=app.state()['requests'][0]
        app.action('/api/request/status',{'id':r['id'],'status':'accepted'});self.assertEqual(app.state()['jobs'][-1]['slots'],0)
        app.action('/api/request/status',{'id':r['id'],'status':'cancelled'}); self.assertEqual(app.state()['jobs'][-1]['slots'],1)
        app.action('/api/pledge',{'category':'food','quantity':5,'area':'Vellore','note':'Demo meals'}); p=app.state()['pledges'][0]
        app.action('/api/pledge/status',{'id':p['id']});self.assertEqual(app.state()['pledges'][0]['status'],'received')
    def test_validation_expiry(self):
        with self.assertRaises(ValueError):app.action('/api/resource/update',{'id':1,'available':-1,'ttl':1})
        with app.db() as c:c.execute('UPDATE resources SET expires=? WHERE id=1',(int(time.time())-1,))
        with self.assertRaises(ValueError):app.action('/api/request',{'kind':'help','target':1})
    def test_capacity(self):
        app.action('/api/resource/update',{'id':1,'available':1,'ttl':1})
        app.action('/api/request',{'kind':'help','target':1});app.action('/api/request',{'kind':'help','target':1});a,b=app.state()['requests']
        app.action('/api/request/status',{'id':a['id'],'status':'accepted'})
        with self.assertRaises(ValueError):app.action('/api/request/status',{'id':b['id'],'status':'accepted'})
if __name__=='__main__':unittest.main()
