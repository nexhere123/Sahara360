"""Sahara360: key-free, self-contained demonstration server (Python standard library)."""
import json, os, re, sqlite3, time, unicodedata, uuid
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('SAHARA_DB', str(ROOT / 'data' / 'sahara.sqlite3')))
PORT = int(os.environ.get('PORT', '8000'))
CATEGORIES = {'food':'Free food','shelter':'Temporary shelter','health':'Healthcare','education':'Education','legal':'Legal aid','essentials':'Essentials','work':'Paid work'}
AREAS = ['Vellore','Chennai','Chengalpattu']
WORDS = {
'food': ['food','meal','hungry','rice','langar','lunch','dinner','khana','khaana','bhook','bhojan','खाना','भोजन','भूख','राशन','உணவு','சாப்பாடு','பசி'],
'shelter':['shelter','homeless','sleep','stay','roof','rehne','rehna','raat','आश्रय','रहने','छत','सोने','தங்க','தங்குமிடம்'],
'health':['doctor','clinic','health','medicine','hospital','dawai','dava','इलाज','दवा','डॉक्टर','अस्पताल','மருத்துவ','மருந்து','மருத்துவர்'],
'education':['education','school','study','tuition','scholarship','padhai','पढ़ाई','शिक्षा','स्कूल','கல்வி','பள்ளி'],
'legal':['legal','lawyer','law','vakil','वकील','कानूनी','சட்ட','வழக்கறிஞர்'],
'essentials':['clothes','clothing','blanket','supplies','kapde','कपड़े','कंबल','कपड़ा','உடை','ஆடை','போர்வை'],
'work':['work','job','employment','earn','salary','paid','kaam','kamai','naukri','rozgar','काम','नौकरी','रोजगार','कमाई','வேலை','சம்பளம்','ஊதியம்']}
AREA_WORDS={'Vellore':['vellore','वेल्लोर','வேலூர்'],'Chennai':['chennai','चेन्नई','சென்னை'],'Chengalpattu':['chengalpattu','chengalpet','चेंगलपट्टू','செங்கல்பட்டு']}
# Explicitly fictional, geographically approximate neighbourhood labels only.
SEEDS=[('Sunrise Community Kitchen','food','Vellore','Katpadi',45,'meals','Everyone; no documents','11:00–20:00',1.2),('Hope Meal Collective','food','Vellore','Gandhi Nagar',20,'meals','Anyone needing a meal','12:00–19:00',3.1),('Rest & Rise Shelter','shelter','Vellore','Sathuvachari',6,'beds','Adults; confirm intake','18:00–09:00',4.2),('Community Wellness Desk','health','Vellore','Katpadi',8,'appointments','Routine non-emergency help','09:00–17:00',2.4),('Open Learning Circle','education','Vellore','Gandhi Nagar',12,'places','Students; contact first','16:00–19:00',2.8),('Rights & Guidance Desk','legal','Vellore','Sathuvachari',4,'appointments','Initial legal guidance','10:00–16:00',4.0),('Essentials Exchange','essentials','Vellore','Katpadi',15,'kits','Anyone in need','10:00–18:00',1.8),('Harbour Meal Centre','food','Chennai','T Nagar',32,'meals','Everyone; no documents','11:00–20:00',2.1),('City Night Shelter','shelter','Chennai','Egmore',5,'beds','Adults; confirm intake','18:00–09:00',3.5),('Neighbourhood Care Desk','health','Chennai','T Nagar',7,'appointments','Routine non-emergency help','09:00–17:00',2.8),('Lake Community Kitchen','food','Chengalpattu','Town centre',25,'meals','Everyone; no documents','11:00–19:00',1.4),('Community Supply Hub','essentials','Chengalpattu','Town centre',10,'kits','Anyone in need','10:00–17:00',2.0)]
JOBS=[('Pack stationery orders','Demo stationery shop','Vellore','Katpadi','Basic counting and packing',350,'3 hours','Today, 15:00–18:00',2,1.6),('Help with shop inventory','Demo grocery shop','Vellore','Gandhi Nagar','Basic reading and counting',450,'4 hours','Tomorrow, 10:00–14:00',1,2.9),('Tutor basic mathematics','Demo learning centre','Vellore','Katpadi','Class 10 mathematics',300,'2 hours','Today, 16:00–18:00',1,1.9),('Sort library books','Demo reading room','Chennai','T Nagar','Reading and sorting',400,'4 hours','Tomorrow, 10:00–14:00',2,2.4),('Pack shop supplies','Demo local shop','Chengalpattu','Town centre','Basic counting',350,'3 hours','Tomorrow, 09:00–12:00',1,1.5)]

@contextmanager
def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con=sqlite3.connect(DB, timeout=10); con.row_factory=sqlite3.Row
    try:
        with con: yield con
    finally: con.close()

def init():
    with db() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS resources(id INTEGER PRIMARY KEY, name TEXT, category TEXT, area TEXT, locality TEXT, available INTEGER, unit TEXT, eligibility TEXT, hours TEXT, distance REAL, updated INTEGER, expires INTEGER);
        CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, title TEXT, provider TEXT, area TEXT, locality TEXT, skills TEXT, pay INTEGER, duration TEXT, schedule TEXT, slots INTEGER, distance REAL, updated INTEGER, expires INTEGER);
        CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY, kind TEXT, target INTEGER, area TEXT, status TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS pledges(id TEXT PRIMARY KEY, category TEXT, quantity INTEGER, area TEXT, note TEXT, status TEXT, created INTEGER);
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY);''')
        if not c.execute("SELECT 1 FROM meta WHERE key='seeded'").fetchone():
            now=int(time.time())
            c.executemany('INSERT INTO resources(name,category,area,locality,available,unit,eligibility,hours,distance,updated,expires) VALUES(?,?,?,?,?,?,?,?,?,?,?)',[(*r,now,now+86400) for r in SEEDS])
            c.executemany('INSERT INTO jobs(title,provider,area,locality,skills,pay,duration,schedule,slots,distance,updated,expires) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',[(*j,now,now+86400) for j in JOBS])
            c.execute("INSERT INTO meta VALUES('seeded')")

def norm(s):return unicodedata.normalize('NFKC',s).lower().strip()
def matches(text, word):
    if word.isascii():return bool(re.search(r'(?<![a-z])'+re.escape(word)+r'(?![a-z])',text))
    return word in text

def interpret(text, area, language):
    t=norm(text); cats=[k for k,v in WORDS.items() if any(matches(t,w) for w in v)]
    for a,words in AREA_WORDS.items():
        if any(matches(t,w) for w in words): area=a; break
    emergency=any(matches(t,w) for w in ['emergency','heart attack','cannot breathe','unconscious','fire','suicide','आपातकाल','सांस नहीं','बेहोश','அவசரம்','மயக்கம்'])
    if emergency: return {'categories':[],'area':area,'emergency':True,'message':{'hi-IN':'आपात स्थिति में 112 पर कॉल करें। यह सेवा आपातकालीन सहायता नहीं है।','ta-IN':'அவசர நிலையில் 112 அழைக்கவும். இது அவசர சேவை அல்ல.'}.get(language,'If this is an emergency, call 112. Sahara360 is not an emergency service.')}
    if not cats: return {'categories':[],'area':area,'emergency':False,'message':{'hi-IN':'आपको खाना, आश्रय, इलाज या काम चाहिए? अपनी ज़रूरत बताइए।','ta-IN':'உணவு, தங்குமிடம், மருத்துவ உதவி அல்லது வேலை வேண்டுமா? உங்கள் தேவையை சொல்லுங்கள்.'}.get(language,'Do you need food, shelter, healthcare, paid work or another kind of help? Please describe your need.')}
    labels=', '.join(CATEGORIES[k] for k in cats)
    msg={'hi-IN':f'{area} में आपकी ज़रूरत के अनुसार विकल्प नीचे हैं। उपलब्धता और शर्तें जाँच लें।','ta-IN':f'{area} பகுதியில் பொருத்தமான உதவி கீழே உள்ளது. கிடைக்கும் எண்ணிக்கையையும் விதிகளையும் சரிபார்க்கவும்.'}.get(language,f'Here are {labels.lower()} options in {area}. Review the reported availability and conditions.')
    return {'categories':cats,'area':area,'emergency':False,'message':msg}

def parse_quantity(text):
    t=norm(text); nums=re.findall(r'\d+',t)
    if nums: return int(nums[0])
    words={'zero':0,'one':1,'two':2,'three':3,'four':4,'five':5,'six':6,'seven':7,'eight':8,'nine':9,'ten':10,'twenty':20,'thirty':30,'forty':40,'fifty':50,'hundred':100,'पाँच':5,'पांच':5,'दस':10,'बीस':20,'तीस':30,'चालीस':40,'पचास':50,'सौ':100,'ஐந்து':5,'பத்து':10,'இருபது':20,'முப்பது':30,'நாற்பது':40,'ஐம்பது':50,'நூறு':100}
    for w,v in words.items():
        if matches(t,w): return v
    return None

def clean(value, name, limit=160):
    if not isinstance(value,str) or not value.strip() or len(value)>limit: raise ValueError(f'Enter a valid {name} (max {limit} characters).')
    return value.strip()
def integer(value,name,lo=0,hi=10000):
    if isinstance(value,bool):raise ValueError(f'Invalid {name}.')
    try: n=int(value)
    except (TypeError,ValueError):raise ValueError(f'Enter a whole number for {name}.')
    if str(value).strip()!=str(n) or not lo<=n<=hi:raise ValueError(f'{name} must be between {lo} and {hi}.')
    return n

def area_value(v):
    if v not in AREAS:raise ValueError('Select a supported demonstration city.')
    return v

def state():
    with db() as c:
        return {k:[dict(r) for r in c.execute(f'SELECT * FROM {k} ORDER BY '+('created DESC' if k in ('requests','pledges') else 'id'))] for k in ('resources','jobs','requests','pledges')}

def action(path,p):
    now=int(time.time())
    if path=='/api/interpret':return interpret(clean(p.get('text'),'message',1000),area_value(p.get('area')),p.get('language','en-IN'))
    if path=='/api/quantity':return {'quantity':parse_quantity(clean(p.get('text'),'spoken update',300))}
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        if path=='/api/resource/update':
            rid=integer(p.get('id'),'resource',1); qty=integer(p.get('available'),'availability'); ttl=integer(p.get('ttl',8),'valid hours',1,24)
            if not c.execute('UPDATE resources SET available=?, updated=?,expires=? WHERE id=?',(qty,now,now+ttl*3600,rid)).rowcount:raise ValueError('Resource not found.')
        elif path=='/api/resource/create':
            cat=p.get('category');
            if cat not in CATEGORIES or cat=='work':raise ValueError('Choose an assistance category.')
            c.execute('INSERT INTO resources(name,category,area,locality,available,unit,eligibility,hours,distance,updated,expires) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(clean(p.get('name'),'organisation'),cat,area_value(p.get('area')),clean(p.get('locality'),'locality'),integer(p.get('available'),'availability'),clean(p.get('unit'),'unit',40),clean(p.get('eligibility'),'eligibility'),clean(p.get('hours'),'hours'),5.0,now,now+8*3600))
        elif path=='/api/job/create':
            c.execute('INSERT INTO jobs(title,provider,area,locality,skills,pay,duration,schedule,slots,distance,updated,expires) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(clean(p.get('title'),'job title'),clean(p.get('provider'),'provider'),area_value(p.get('area')),clean(p.get('locality'),'locality'),clean(p.get('skills'),'skills'),integer(p.get('pay'),'total pay',1,100000),clean(p.get('duration'),'duration'),clean(p.get('schedule'),'schedule'),integer(p.get('slots'),'openings',1,50),5.0,now,now+24*3600))
        elif path=='/api/pledge':
            cat=p.get('category');
            if cat not in ('food','essentials','education','volunteer'):raise ValueError('Choose a donation category.')
            c.execute('INSERT INTO pledges VALUES(?,?,?,?,?,?,?)',(uuid.uuid4().hex[:10],cat,integer(p.get('quantity'),'quantity',1),area_value(p.get('area')),clean(p.get('note'),'pledge details',240),'pledged',now))
        elif path=='/api/request':
            kind=p.get('kind'); target=integer(p.get('target'),'listing',1)
            if kind not in ('help','job'):raise ValueError('Invalid request type.')
            table,field=('resources','available') if kind=='help' else ('jobs','slots')
            row=c.execute(f'SELECT * FROM {table} WHERE id=?',(target,)).fetchone()
            if not row or row[field]<=0 or row['expires']<=now:raise ValueError('This listing is no longer available. Refresh and choose another.')
            c.execute('INSERT INTO requests VALUES(?,?,?,?,?,?)',(uuid.uuid4().hex[:10],kind,target,row['area'],'requested',now))
        elif path=='/api/request/status':
            rid=clean(p.get('id'),'request ID',40); new=p.get('status'); r=c.execute('SELECT * FROM requests WHERE id=?',(rid,)).fetchone()
            if not r:raise ValueError('Request not found.')
            old=r['status']; allowed={'requested':['accepted','declined','cancelled'],'accepted':['fulfilled','cancelled'],'fulfilled':[],'declined':[],'cancelled':[]}
            if new not in allowed[old]:raise ValueError('This status transition is not permitted.')
            table,field=('resources','available') if r['kind']=='help' else ('jobs','slots')
            if new=='accepted':
                cur=c.execute(f'UPDATE {table} SET {field}={field}-1 WHERE id=? AND {field}>0 AND expires>?',(r['target'],now))
                if not cur.rowcount:raise ValueError('Availability has changed; decline or cancel this request.')
            if old=='accepted' and new=='cancelled':
                c.execute(f'UPDATE {table} SET {field}={field}+1 WHERE id=?',(r['target'],))
            c.execute('UPDATE requests SET status=? WHERE id=?',(new,rid))
        elif path=='/api/pledge/status':
            rid=clean(p.get('id'),'pledge ID',40)
            if not c.execute("UPDATE pledges SET status='received' WHERE id=? AND status='pledged'",(rid,)).rowcount:raise ValueError('Pledge not found or already received.')
        else:raise ValueError('Unknown endpoint.')
    return {'ok':True}

class Handler(BaseHTTPRequestHandler):
    def response(self,obj,status=200):
        data=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/api/state':return self.response(state())
        if path=='/api/health':return self.response({'status':'ok'})
        files={'/':'index.html','/index.html':'index.html','/style.css':'style.css','/app.js':'app.js','/favicon.svg':'favicon.svg'}
        if path not in files:return self.send_error(404)
        f=ROOT/'static'/files[path]; data=f.read_bytes();typ={'.html':'text/html','.css':'text/css','.js':'application/javascript','.svg':'image/svg+xml'}[f.suffix]
        self.send_response(200);self.send_header('Content-Type',typ+'; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_POST(self):
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=20000:raise ValueError('Invalid request size.')
            p=json.loads(self.rfile.read(length));
            if not isinstance(p,dict):raise ValueError('Expected a JSON object.')
            self.response(action(urlparse(self.path).path,p))
        except (ValueError,TypeError,KeyError) as e:self.response({'error':str(e)},400)
        except sqlite3.Error:self.response({'error':'Database temporarily unavailable.'},503)

if __name__=='__main__':
    init(); print(f'Sahara360 running on http://localhost:{PORT}',flush=True); ThreadingHTTPServer(('0.0.0.0',PORT),Handler).serve_forever()
