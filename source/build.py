#!/usr/bin/env python3
"""Construit Le PID démystifié à partir de source/.

    python3 source/build.py

Produit :
- à la racine du dépôt : l'application installable servie par GitHub Pages
  (index.html, sw.js, manifest.webmanifest, version.json, README.md, FB_PID_Pedago.scl)
- source/artifact.html : la même page sans service worker, pour l'artifact claude.ai

La version et les notes viennent de source/release.json : l'incrémenter à chaque publication.
"""
import json, os, shutil, hashlib, re

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(SRC)

rel = json.load(open(os.path.join(SRC, 'release.json'), encoding='utf-8'))
assert re.fullmatch(r'\d+\.\d+\.\d+', rel['version']), 'version attendue au format X.Y.Z'
changelog = [{'version': rel['version'], 'date': rel['date'], 'notes': rel['notes']}] + rel.get('history', [])

page = open(os.path.join(SRC, 'index.src.html'), encoding='utf-8').read()
eng = open(os.path.join(SRC, 'engine.js'), encoding='utf-8').read()
eng = eng.replace("if(typeof module!=='undefined')module.exports={PROC,simulate,metrics};\n", "")
page = page.replace('//@@ENGINE@@', eng)

HEAD_ART = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
            '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@500;600&family=Noto+Sans+Math&display=swap" rel="stylesheet">')

FONTS = [('Geist', 400, 'geist-400'), ('Geist', 500, 'geist-500'), ('Geist', 600, 'geist-600'), ('Geist', 700, 'geist-700'),
         ('Geist Mono', 500, 'geist-mono-500'), ('Geist Mono', 600, 'geist-mono-600'), ('Noto Sans Math', 400, 'noto-sans-math')]
face = ''.join(f'@font-face{{font-family:"{n}";font-style:normal;font-weight:{w};font-display:swap;src:url(fonts/{f}.woff2) format("woff2")}}\n' for n, w, f in FONTS)
HEAD_APP = f'''<meta name="description" content="Simulateur pédagogique de régulation PID : courbes en direct, maths pas à pas, défis et bloc SCL pour TIA Portal.">
<meta name="theme-color" content="#121417">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Le PID">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="preload" href="fonts/geist-400.woff2" as="font" type="font/woff2" crossorigin>
<style>
{face}</style>'''

APPJS = r'''<script>
{
const APP=__APP__,LOG=__LOG__;
const q=s=>document.querySelector(s);
const cmp=(a,b)=>{const x=String(a).split('.').map(Number),y=String(b).split('.').map(Number);for(let i=0;i<3;i++){const d=(x[i]||0)-(y[i]||0);if(d)return d}return 0};
const fd=d=>{try{return new Date(d+'T12:00:00').toLocaleDateString('fr-FR',{day:'numeric',month:'long',year:'numeric'})}catch(e){return d}};
const eh=t=>String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
document.querySelectorAll('img[data-src]').forEach(i=>{i.src=i.dataset.src});
document.querySelectorAll('.app-only').forEach(el=>{el.hidden=false});
q('#verTxt').textContent=APP.version;q('#verTxt2').textContent=APP.version;
q('#abV').textContent='Version '+APP.version+' · '+fd(APP.date);
q('#abN').innerHTML=LOG.map(r=>`<div class="rel"><b>Version ${eh(r.version)}</b><small>${eh(fd(r.date))}</small><ul>${r.notes.map(n=>`<li>${eh(n)}</li>`).join('')}</ul></div>`).join('');

/* installation */
const ib=q('#inst'),hint=q('#ihint');
const standalone=matchMedia('(display-mode: standalone)').matches||navigator.standalone===true;
let dp=null;
if(!standalone)ib.hidden=false;
addEventListener('beforeinstallprompt',e=>{e.preventDefault();dp=e;ib.hidden=false});
ib.addEventListener('click',async()=>{if(dp){dp.prompt();try{await dp.userChoice}catch(e){}dp=null}else hint.hidden=!hint.hidden});
addEventListener('appinstalled',()=>{ib.hidden=true;hint.hidden=true});

/* mises à jour : le service worker télécharge la nouvelle version en arrière-plan,
   puis attend que l'utilisateur appuie sur « Mettre à jour » */
let reg=null,waiting=null,remote=null,updating=false;
const say=t=>{q('#abS').textContent=t};
let later=false;try{later=sessionStorage.getItem('pid-maj-plus-tard')==='1'}catch(e){}
async function fetchRemote(){try{const r=await fetch('version.json?t='+Date.now(),{cache:'no-store'});if(r.ok)remote=await r.json()}catch(e){}}
function offer(){
 if(!waiting)return;
 const v=remote&&cmp(remote.version,APP.version)>0?remote:null;
 q('#updV').textContent=v?'Version '+v.version+' · '+fd(v.date):'Nouvelle version prête';
 q('#updN').innerHTML=(v?v.notes.slice(0,4):['Améliorations et corrections']).map(n=>`<li>${eh(n)}</li>`).join('');
 if(!later)q('#upd').hidden=false;
 q('#verBtn .dot').hidden=false;q('#abGo').hidden=false;
 say(v?'La version '+v.version+' est prête à être installée.':'Une nouvelle version est prête à être installée.');
}
function watch(w){w.addEventListener('statechange',()=>{if(w.state==='installed'&&navigator.serviceWorker.controller){waiting=w;fetchRemote().then(offer)}})}
async function check(manual){
 if(!reg){if(manual)say(standalone?'Service de mise à jour indisponible pour l’instant.':'Les mises à jour se gèrent dans l’application installée (ou en rechargeant la page).');return}
 if(manual)say('Recherche en cours…');
 try{await reg.update()}catch(e){}
 await fetchRemote();
 if(reg.waiting){waiting=reg.waiting;offer();return}
 if(!manual)return;
 if(!remote)say(navigator.onLine===false?'Hors ligne : impossible de vérifier pour l’instant.':'Impossible de joindre le serveur de mises à jour.');
 else if(cmp(remote.version,APP.version)>0)say('Version '+remote.version+' trouvée : téléchargement en cours, le bouton apparaîtra dans un instant.');
 else say('Tu as la dernière version ('+APP.version+').');
}
function apply(){
 updating=true;
 for(const b of [q('#updGo'),q('#abGo')]){b.disabled=true;b.textContent='Installation…'}
 if(waiting)waiting.postMessage('SKIP_WAITING');else location.reload();
 setTimeout(()=>location.reload(),5000);
}
q('#updGo').addEventListener('click',apply);
q('#abGo').addEventListener('click',apply);
q('#updLater').addEventListener('click',()=>{q('#upd').hidden=true;later=true;try{sessionStorage.setItem('pid-maj-plus-tard','1')}catch(e){}});
q('#abCheck').addEventListener('click',()=>check(true));
const dlg=q('#about');
const openAb=()=>{if(dlg.showModal)dlg.showModal();else dlg.setAttribute('open','')};
q('#verBtn').addEventListener('click',openAb);q('#verBtn2').addEventListener('click',openAb);
q('#abClose').addEventListener('click',()=>{if(dlg.close)dlg.close();else dlg.removeAttribute('open')});
if('serviceWorker' in navigator&&(location.protocol==='https:'||location.hostname==='localhost')){
 navigator.serviceWorker.addEventListener('controllerchange',()=>{if(updating)location.reload()});
 navigator.serviceWorker.register('sw.js').then(r=>{
  reg=r;
  if(r.waiting&&navigator.serviceWorker.controller){waiting=r.waiting;fetchRemote().then(offer)}
  r.addEventListener('updatefound',()=>{if(r.installing)watch(r.installing)});
  check(false);
  setInterval(()=>check(false),30*60*1000);
  document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')check(false)});
 }).catch(()=>{});
}
}
</script>'''
APPJS = APPJS.replace('__APP__', json.dumps({'version': rel['version'], 'date': rel['date']}, ensure_ascii=False)) \
             .replace('__LOG__', json.dumps(changelog, ensure_ascii=False))

# --- version artifact (claude.ai) ---
art = page.replace('<!--HEAD-->', HEAD_ART).replace('<!--APPJS-->', '')
open(os.path.join(SRC, 'artifact.html'), 'w', encoding='utf-8').write(art)

# --- application (GitHub Pages) ---
app = page.replace('<!--HEAD-->', HEAD_APP).replace('<!--APPJS-->', APPJS)
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(app)
shutil.copy(os.path.join(SRC, 'FB_PID_Pedago.scl'), os.path.join(OUT, 'FB_PID_Pedago.scl'))
open(os.path.join(OUT, '.nojekyll'), 'w').write('')

manifest = {
    "name": "Le PID démystifié", "short_name": "Le PID",
    "description": "Simulateur pédagogique de régulation PID : courbes en direct, maths pas à pas, défis et bloc SCL pour TIA Portal.",
    "lang": "fr", "id": "/pid-demystifie/", "start_url": "./", "scope": "./", "display": "standalone", "orientation": "any",
    "background_color": "#e9eaec", "theme_color": "#121417", "categories": ["education", "productivity"],
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
        {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
    ]
}
open(os.path.join(OUT, 'manifest.webmanifest'), 'w', encoding='utf-8').write(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
open(os.path.join(OUT, 'version.json'), 'w', encoding='utf-8').write(json.dumps(
    {'version': rel['version'], 'date': rel['date'], 'notes': rel['notes']}, ensure_ascii=False, indent=2) + '\n')

files = ['./', 'index.html', 'manifest.webmanifest', 'FB_PID_Pedago.scl',
         'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png', 'icons/apple-touch-icon.png', 'icons/favicon-32.png'] + \
        [f'fonts/{f}.woff2' for _, _, f in FONTS]
h = hashlib.sha256()
for f in files[1:]:
    h.update(open(os.path.join(OUT, f), 'rb').read())
cache = f"pid-{rel['version']}-{h.hexdigest()[:8]}"
sw = f'''// Service worker du PID démystifié, version {rel['version']}
// Hors ligne : tout est servi depuis le cache de la version installée.
// Mise à jour : la nouvelle version se télécharge en arrière-plan et attend
// que l'utilisateur appuie sur « Mettre à jour » (message SKIP_WAITING).
const CACHE = '{cache}';
const FILES = {json.dumps(files)};
self.addEventListener('install', e => {{
  e.waitUntil((async () => {{
    const c = await caches.open(CACHE);
    await c.addAll(FILES.map(u => new Request(u, {{cache: 'reload'}})));
    // Installations de la 1.0.0 (sans bouton de mise à jour) : on passe directement à cette version.
    const old = await caches.keys();
    if (old.some(k => /^pid-[0-9a-f]{{10}}$/.test(k))) self.skipWaiting();
  }})());
}});
self.addEventListener('activate', e => {{
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('pid-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
}});
self.addEventListener('message', e => {{ if (e.data === 'SKIP_WAITING') self.skipWaiting(); }});
self.addEventListener('fetch', e => {{
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || u.pathname.endsWith('/version.json')) return;
  if (u.pathname.endsWith('/manifest.webmanifest')) {{
    e.respondWith(fetch(r).catch(() => caches.open(CACHE).then(c => c.match(r, {{ignoreSearch: true}}))));
    return;
  }}
  e.respondWith(caches.open(CACHE)
    .then(c => c.match(r, {{ignoreSearch: true}}))
    .then(hit => hit || fetch(r)));
}});
'''
open(os.path.join(OUT, 'sw.js'), 'w', encoding='utf-8').write(sw)

notes = '\n'.join(f'- {n}' for n in rel['notes'])
readme = f'''# Le PID démystifié

Simulateur pédagogique de régulation PID : un four, un automate, trois actions.
Courbes en direct, calcul de l'automate pas à pas, défis, méthodes de réglage
(Ziegler–Nichols, λ) et bloc SCL pour TIA Portal.

**Application :** https://axiomatics-control.github.io/pid-demystifie/
**Version actuelle :** {rel['version']} ({rel['date']})

{notes}

## Installer

- **iPhone, iPad** : ouvrir l'adresse dans Safari → Partager → « Sur l'écran d'accueil ».
- **PC Windows** : ouvrir l'adresse dans Edge ou Chrome → bouton « Installer l'application ».

## Mises à jour

Quand une nouvelle version est publiée, l'application la télécharge en arrière-plan
puis affiche « Mise à jour disponible » avec un bouton **Mettre à jour**.
Le bouton de version (en haut, à droite des chapitres) ouvre les notes de version
et permet de rechercher une mise à jour à la main. La progression est conservée.

## Organisation du dépôt

- racine : l'application publiée par GitHub Pages (générée, ne pas modifier à la main)
- `source/` : les sources et `build.py` ; voir `CLAUDE.md` pour publier une version

Modèles simplifiés à but pédagogique.
'''
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8').write(readme)
print('version', rel['version'], 'cache', cache, '| app', len(app), 'octets | artifact', len(art), 'octets')
