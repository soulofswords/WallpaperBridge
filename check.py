import bridge as b,threading,urllib.request as u,collections,json
s=b.ThreadingHTTPServer(('127.0.0.1',0),b.Handler)
threading.Thread(target=s.serve_forever,daemon=True).start()
base='http://127.0.0.1:'+str(s.server_port)
def get(p):return u.urlopen(base+b.key+p).read()
b.scan()
done,rows=json.loads(get('list'))
print(done,collections.Counter(t for _,t in rows),flush=True)
for path in ['/list',b.key+'../bridge.py',b.key+'portrait/0/101']:
 try: u.urlopen(base+path);raise AssertionError
 except u.HTTPError as e: assert e.code==404
for k in ['Video','Preview']:
 i=next(i for i,(_,t) in enumerate(rows) if t==k)
 for m in ['thumb','full','portrait']+(['clip'] if k=='Video' else []):
  data=get(f'{m}/{i}/50')
  if m=='clip':
   assert b'ftyp' in data[:16]
   print(b.subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,duration','pipe:0'],input=data,capture_output=True,check=True).stdout)
  else: print(k,m,b.Image.open(b.io.BytesIO(data)).size)
print('OK')
