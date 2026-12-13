"""Trakeasy enquiry server. Standard-library only; Python 3.10+."""
import os, json, re, sqlite3, smtplib, ssl, uuid, time, threading, urllib.request, mimetypes
from email.message import EmailMessage
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1]
DB=Path(os.environ.get('ENQUIRY_DB',str(ROOT/'backend'/'private'/'enquiries.sqlite3')))
def envfile():
    p=ROOT/'backend'/'.env'
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip() and not line.lstrip().startswith('#') and '=' in line:
                k,v=line.split('=',1);os.environ.setdefault(k.strip(),v.strip())
envfile()
DB=Path(os.environ.get('ENQUIRY_DB',str(DB)))
def db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10)
    c.execute('CREATE TABLE IF NOT EXISTS enquiries (id TEXT PRIMARY KEY, reference TEXT NOT NULL, created INTEGER NOT NULL, payload TEXT NOT NULL, email TEXT NOT NULL, whatsapp TEXT NOT NULL)')
    return c
def validate(d):
    if not isinstance(d,dict):raise ValueError('Invalid data.')
    result={}
    for k,limit in [('name',100),('email',160),('phone',20),('message',1500)]:
        v=d.get(k)
        if not isinstance(v,str) or not v.strip() or len(v.strip())>limit:raise ValueError('Please complete all fields correctly.')
        result[k]=v.strip()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',result['email']) or not re.fullmatch(r'[+0-9 ()-]{7,20}',result['phone']) or len(re.sub(r'\D','',result['phone']))<7:raise ValueError('Enter a valid email and phone.')
    if d.get('consent')!='on':raise ValueError('Please accept the enquiry consent.')
    try: rid=str(uuid.UUID(d.get('requestId','')))
    except (ValueError,TypeError,AttributeError):raise ValueError('Invalid request reference.')
    return rid,result
def required(*keys):
    values=[os.environ[k] for k in keys]
    if not all(values):raise ValueError('Incomplete configuration')
    return values
def deliver_email(ref,d):
    host,user,password,sender=required('SMTP_HOST','SMTP_USER','SMTP_PASSWORD','SMTP_FROM')
    msg=EmailMessage();msg['Subject']='Trakeasy enquiry '+ref;msg['From']=sender;msg['To']=os.getenv('ENQUIRY_EMAIL','info@trakeasy.in');msg['Reply-To']=d['email']
    msg.set_content(f"Reference: {ref}\nName: {d['name']}\nEmail: {d['email']}\nPhone: {d['phone']}\nRequirements: {d['message']}")
    ctx=ssl.create_default_context()
    if os.getenv('SMTP_SSL','false').lower()=='true':
        with smtplib.SMTP_SSL(host,int(os.getenv('SMTP_PORT','465')),timeout=15,context=ctx) as s:s.login(user,password);s.send_message(msg)
    else:
        with smtplib.SMTP(host,int(os.getenv('SMTP_PORT','587')),timeout=15) as s:s.starttls(context=ctx);s.login(user,password);s.send_message(msg)
def deliver_whatsapp(ref,d):
    token,phone,version,template,to=required('WA_TOKEN','WA_PHONE_NUMBER_ID','WA_GRAPH_VERSION','WA_TEMPLATE','WA_RECIPIENT')
    if not re.fullmatch(r'\d+',phone) or not re.fullmatch(r'v\d+\.\d+',version) or not re.fullmatch(r'\d{8,15}',to):raise ValueError('Invalid WhatsApp configuration')
    vals=[ref,d['name'],d['email'],d['phone'],d['message']]
    payload={'messaging_product':'whatsapp','to':to,'type':'template','template':{'name':template,'language':{'code':os.getenv('WA_LANGUAGE','en')},'components':[{'type':'body','parameters':[{'type':'text','text':' '.join(v.split())[:1000]} for v in vals]}]}}
    req=urllib.request.Request(f'https://graph.facebook.com/{version}/{phone}/messages',json.dumps(payload).encode(),{'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=15) as response:
        result=json.load(response)
        if not result.get('messages') or not result['messages'][0].get('id'):raise RuntimeError('Provider did not accept message')
def notification(fn,ref,d):
    try:fn(ref,d);return 'accepted'
    except Exception:return 'not_confirmed'
def accept(d):
    rid,data=validate(d);payload=json.dumps(data,sort_keys=True,ensure_ascii=False)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        old=c.execute('SELECT reference,payload,email,whatsapp FROM enquiries WHERE id=?',(rid,)).fetchone()
        if old:
            if old[1]!=payload:raise ValueError('Request reference already used.')
            return {'accepted':True,'reference':old[0],'notifications':{'email':old[2],'whatsapp':old[3]}}
        ref='TRK-'+uuid.uuid4().hex[:12].upper()
        c.execute('INSERT INTO enquiries VALUES (?,?,?,?,?,?)',(rid,ref,int(time.time()),payload,'pending','pending'))
    # Persist first; notification failures do not lose the enquiry. No blind retry to avoid double sends.
    def send(channel,fn):
        state=notification(fn,ref,data)
        with db() as c:c.execute('UPDATE enquiries SET '+channel+'=? WHERE id=?',(state,rid))
    a=threading.Thread(target=send,args=('email',deliver_email));b=threading.Thread(target=send,args=('whatsapp',deliver_whatsapp));a.start();b.start();a.join();b.join()
    with db() as c:states=c.execute('SELECT email,whatsapp FROM enquiries WHERE id=?',(rid,)).fetchone()
    return {'accepted':True,'reference':ref,'notifications':dict(zip(('email','whatsapp'),states))}
RATE={};LOCK=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,data):
        raw=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_POST(self):
        if self.path!='/api/enquiries':return self.reply(404,{'message':'Not found'})
        if self.headers.get_content_type()!='application/json':return self.reply(415,{'message':'JSON required'})
        origin=self.headers.get('Origin')
        allowed=os.getenv('SITE_ORIGIN','')
        if origin and origin not in (allowed,'http://'+self.headers.get('Host','')):return self.reply(403,{'message':'Origin not allowed'})
        now=time.monotonic()
        with LOCK:
            for k in list(RATE):
                RATE[k]=[x for x in RATE[k] if now-x<60]
                if not RATE[k]:del RATE[k]
            key=self.client_address[0];hits=RATE.setdefault(key,[])
            if len(hits)>=8:return self.reply(429,{'message':'Too many requests. Please wait a minute.'})
            hits.append(now)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=16384:return self.reply(413,{'message':'Request too large'})
            data=json.loads(self.rfile.read(size));result=accept(data)
            self.reply(200,result)
        except (ValueError,TypeError):self.reply(400,{'message':'Please check the enquiry fields and try again.'})
        except Exception:self.reply(500,{'message':'Could not save enquiry. Please retry.'})
    def do_GET(self):
        from urllib.parse import urlsplit,unquote
        path=unquote(urlsplit(self.path).path)
        if path=='/':path='/index.html'
        allowed={'/index.html'}|{'/pages/'+p.name for p in (ROOT/'pages').glob('*.html')}|{'/assets/'+p.name for p in (ROOT/'assets').iterdir() if p.is_file()}
        if path not in allowed:return self.send_error(404)
        file=ROOT/path.lstrip('/');raw=file.read_bytes()
        self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(file)[0] or 'application/octet-stream');self.send_header('Content-Length',str(len(raw)));self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
if __name__=='__main__':
    with db():pass
    host=os.getenv('HOST','127.0.0.1');port=int(os.getenv('PORT','8080'))
    print(f'Trakeasy running at http://{host}:{port}',flush=True)
    ThreadingHTTPServer((host,port),Handler).serve_forever()
