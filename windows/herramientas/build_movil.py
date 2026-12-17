# Arma la carpeta "movil" (app instalable para el celular) a partir de web/index.html
import glob, json, os, re, shutil
from PIL import Image, ImageDraw, ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=ROOT+'/movil'
VER=re.search(r"VERSION = '([^']+)'",open(ROOT+'/app.py',encoding='utf-8').read()).group(1)
shutil.rmtree(OUT,ignore_errors=True); os.makedirs(OUT)
html=open(ROOT+'/web/index.html',encoding='utf-8').read().replace('@@VERSION@@',VER)
assert '@@TOKEN@@' in html
open(OUT+'/index.html','w',encoding='utf-8').write(html)
fonts=glob.glob('/usr/share/fonts/**/*Bold*.ttf',recursive=True)
def icon(size,margin=0.0):
    im=Image.new('RGBA',(size,size),(8,12,20,255)); d=ImageDraw.Draw(im)
    m=int(size*margin); s=size-2*m; w=max(2,s//14)
    d.rounded_rectangle([m+w//2,m+w//2,m+s-1-w//2,m+s-1-w//2],radius=s//5,outline=(47,123,255,255),width=w)
    f=ImageFont.truetype(fonts[0],int(s*0.36)) if fonts else ImageFont.load_default()
    b=d.textbbox((0,0),'IBD',font=f); d.text((m+(s-(b[2]-b[0]))/2-b[0],m+(s-(b[3]-b[1]))/2-b[1]),'IBD',font=f,fill=(91,155,255,255))
    return im
icon(192).save(OUT+'/icon-192.png'); icon(512).save(OUT+'/icon-512.png'); icon(512,0.16).save(OUT+'/icon-maskable-512.png')
shutil.copy(ROOT+'/web/favicon.ico',OUT+'/favicon.ico')
json.dump({"name":"IBD-TECH Gestión de Ventas","short_name":"IBD-TECH","description":"Gestión de ventas, stock y ganancias","start_url":"./","scope":"./","display":"standalone","orientation":"portrait","background_color":"#080c14","theme_color":"#080c14","lang":"es",
 "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png","purpose":"any"},{"src":"icon-512.png","sizes":"512x512","type":"image/png","purpose":"any"},{"src":"icon-maskable-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]},
 open(OUT+'/manifest.webmanifest','w',encoding='utf-8'),ensure_ascii=False,indent=2)
open(OUT+'/sw.js','w',encoding='utf-8').write('''// Guarda la aplicación en el celular para que abra sin Internet. Con Internet siempre usa la versión más nueva.
const CACHE='ibd-tech-'''+VER+'''';
const BASE=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./favicon.ico'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(BASE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  if(new URL(r.url).origin!==location.origin)return;
  if(new URL(r.url).pathname.endsWith('version.json'))return;
  e.respondWith(fetch(r,{cache:'no-cache'}).then(res=>{const cp=res.clone();caches.open(CACHE).then(c=>c.put(r,cp));return res})
    .catch(()=>caches.match(r).then(m=>m||caches.match('./index.html'))));
});
''')
nov=json.load(open(ROOT+'/novedades.json',encoding='utf-8'))
json.dump({"version":VER,"fecha":nov.get('fecha',''),"obligatoria":bool(nov.get('obligatoria',False)),"novedades":nov.get('novedades',[]),
 "descarga":"https://github.com/ibdtech-py/ibdtech-py.github.io/releases/latest"},open(OUT+'/version.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
print(sorted(os.listdir(OUT)),'versión',VER)
