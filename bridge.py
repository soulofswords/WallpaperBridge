from pathlib import Path
import sys, socket, secrets, threading, subprocess, json, io, re, functools, ipaddress
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from PIL import Image,ImageTk
import tkinter as tk
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'vendor'))
import qrcode
import os

def steamapps():
    if os.getenv('WALLPAPER_STEAMAPPS'):
        return Path(os.environ['WALLPAPER_STEAMAPPS'])
    default=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam/steamapps'
    for folder in [default]+[Path(f'{drive}:/SteamLibrary/steamapps') for drive in 'CDEFGHIJKLMNOPQRSTUVWXYZ']:
        if (folder/'common/wallpaper_engine').is_dir():
            return folder
    return default

STEAM=steamapps()
ROOTS=[STEAM/'workshop/content/431960',STEAM/'common/wallpaper_engine/projects/myprojects',STEAM/'common/wallpaper_engine/projects/defaultprojects',BASE/'Imports']
items=[]
done=False
key='/'+secrets.token_urlsafe(24)+'/'
slots=threading.BoundedSemaphore(2)

def scan():
    global done
    try:
        for root in ROOTS:
            if not root.exists(): continue
            for folder in sorted(root.iterdir(),reverse=True):
                try:
                    if folder.resolve().parent!=root.resolve(): continue
                    if root==ROOTS[-1]:
                        if folder.suffix.lower() in ('.mp4','.mov','.jpeg','.jpg','.png') and folder.is_file():
                            items.append((folder.stem,folder,folder))
                        continue
                    def asset(name,extensions):
                        if not isinstance(name,str) or not name or any(x in name for x in '/\\:'): return
                        f=folder/name
                        if f.suffix.lower() in extensions and f.resolve().parent==folder.resolve() and f.is_file(): return f
                    meta=asset('project.json',['.json'])
                    if not meta: continue
                    data=json.loads(meta.read_text(encoding='utf-8-sig'))
                    preview=asset(data.get('preview'),['.gif','.jpg','.png','.jpeg'])
                    source=asset(data.get('file'),['.mp4','.mov','.jpg','.jpeg','.png'])
                    if preview or source: items.append((str(data.get('title') or folder.name)[:150],preview or source,source))
                except (OSError,ValueError,AttributeError,RuntimeError): continue
    finally: done=True

def movie(f): return f and f.suffix.lower() in ('.mp4','.mov')
def kind(f): return 'Video' if movie(f) else 'Photo' if f else 'Preview'
def ff(f,args):
    return subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file','-f','mov','-i',str(f),*args,'pipe:1'],capture_output=True,check=True,timeout=90,creationflags=subprocess.CREATE_NO_WINDOW).stdout

@functools.lru_cache(120)
def still(i,mode,pos):
    _,preview,source=items[i]
    f=preview if mode=='thumb' else source or preview
    im=Image.open(io.BytesIO(ff(f,['-frames:v','1','-f','image2pipe','-c:v','mjpeg','-q:v','2'])) if movie(f) else f)
    with im:
        if mode=='thumb': im.thumbnail((420,420))
        elif mode=='portrait':
            w,h=im.size
            cw,ch=min(w,round(h*9/19.5)),min(h,round(w*19.5/9))
            x,y=round((w-cw)*pos/100),(h-ch)//2
            im=im.crop((x,y,x+cw,y+ch))
        buf=io.BytesIO()
        im.convert('RGB').save(buf,'JPEG',quality=94)
        return buf.getvalue()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,data,t,download=False):
        self.send_response(200)
        self.send_header('Content-Type',t)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        if download: self.send_header('Content-Disposition','attachment; filename="wallpaper.mp4"')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if not ipaddress.ip_address(self.client_address[0]).is_private or not self.path.startswith(key): return self.send_error(404)
        path=self.path[len(key):]
        try:
            if not path: return self.send((BASE/'gallery.html').read_bytes(),'text/html; charset=utf-8')
            if path=='list':
                complete=done
                return self.send(json.dumps([complete,[(n,kind(s)) for n,p,s in items.copy()]]).encode(),'application/json')
            match=re.fullmatch(r'(thumb|full|portrait|clip)/(\d{1,6})/(\d{1,3})',path)
            if not match: return self.send_error(404)
            mode,num,pos=match.groups()
            i=int(num)
            if i>=len(items) or int(pos)>100: return self.send_error(404)
            with slots:
                if mode=='clip':
                    f=items[i][2]
                    if not movie(f): return self.send_error(404)
                    vf=f"crop='min(iw,ih*6/13)':'min(ih,iw*13/6)':(iw-ow)*{pos}/100:(ih-oh)/2,scale=828:1794,setsar=1,fps=30"
                    data=ff(f,['-t','3','-vf',vf,'-an','-c:v','libx264','-threads','4','-preset','veryfast','-pix_fmt','yuv420p','-movflags','frag_keyframe+empty_moov','-f','mp4'])
                else: data=still(i,mode,int(pos))
            if not data: return self.send_error(422)
            self.send(data,'video/mp4' if mode=='clip' else 'image/jpeg',mode=='clip')
        except ConnectionError: pass
        except (OSError,ValueError,subprocess.SubprocessError): self.send_error(422,'Could not convert this wallpaper')

def start():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.connect(('192.168.1.1',80))
        ip=s.getsockname()[0]
    if not ipaddress.ip_address(ip).is_private: raise RuntimeError('Private LAN required')
    server=ThreadingHTTPServer((ip,0),Handler)
    url=f'http://{ip}:{server.server_port}{key}'
    threading.Thread(target=scan,daemon=True).start()
    threading.Thread(target=server.serve_forever,daemon=True).start()
    win=tk.Tk()
    win.title('Wallpaper Bridge')
    win.configure(bg='white')
    def label(t,size=11):
        a=tk.Label(win,text=t,bg='white',fg='#182738',font=('Segoe UI',size))
        a.pack(padx=20,pady=5)
        return a
    label('Scan with iPhone Camera',17)
    label('Use the same trusted network as this PC.')
    qr=ImageTk.PhotoImage(qrcode.make(url,box_size=7).get_image())
    tk.Label(win,image=qr,bg='white').pack()
    status=label('')
    def refresh():
        status.config(text=f'{len(items)} wallpapers  ·  '+('Ready' if done else 'Scanning…'))
        win.after(1000,refresh)
    refresh()
    def copy():
        win.clipboard_clear()
        win.clipboard_append(url)
    tk.Button(win,text='Copy private link',command=copy).pack(pady=6)
    label('Anyone with this link on your LAN can view the gallery.\nLocal HTTP · Close this window to stop sharing.',10)
    tk.Button(win,text='Stop sharing',command=win.destroy).pack(pady=12)
    win.mainloop()
    server.shutdown()
    server.server_close()
if __name__=='__main__': start()
