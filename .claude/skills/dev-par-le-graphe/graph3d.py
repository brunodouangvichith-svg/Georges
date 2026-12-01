#!/usr/bin/env python3
"""Régénère graphify-out/graph3d.html à partir de graphify-out/graph.json.

Usage (depuis la racine du projet) : python3 ~/.claude/skills/dev-par-le-graphe/graph3d.py
La bibliothèque 3d-force-graph est intégrée au HTML pour qu'il marche hors ligne ;
elle est téléchargée une fois (version figée) puis gardée en cache dans graphify-out/.
"""
import collections, json, os, sys, urllib.request
from pathlib import Path

OUT = Path('graphify-out')
PROJECT = Path.cwd().name
HUBS = 10
LIB_VERSION = '1.73.4'
LIB_URL = f'https://cdn.jsdelivr.net/npm/3d-force-graph@{LIB_VERSION}/dist/3d-force-graph.min.js'
LIB_CACHE = OUT / f'.3d-force-graph-{LIB_VERSION}.js'
PAL = ['#4e79a7', '#f28e2b', '#e15759', '#76b7b2', '#59a14f', '#edc948', '#b07aa1', '#ff9da7', '#9c755f', '#bab0ac',
       '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#17becf', '#bcbd22', '#aec7e8']
GREY = '#555c66'

graph_path = OUT / 'graph.json'
if not graph_path.exists():
    sys.exit('graphify-out/graph.json introuvable : lancer d\'abord `graphify update .`')
d = json.loads(graph_path.read_text(encoding='utf-8'))

if not LIB_CACHE.exists():
    with urllib.request.urlopen(LIB_URL, timeout=30) as r:
        LIB_CACHE.write_bytes(r.read())
lib = LIB_CACHE.read_text(encoding='utf-8').replace('</script>', '<\\/script>')

deg = collections.Counter()
for l in d['links']:
    deg[l['source']] += 1
    deg[l['target']] += 1

# Chaque communauté prend le nom de ses deux fichiers dominants ; les plus grandes ont une couleur.
by = collections.defaultdict(list)
for n in d['nodes']:
    by[n.get('community', -1)].append(n)
comms = []
for i, c in enumerate(sorted(by, key=lambda c: -len(by[c]))):
    files = collections.Counter(os.path.splitext(n['source_file'])[0] for n in by[c] if n.get('source_file'))
    name = ' + '.join(f for f, _ in files.most_common(2)) or f'communauté {c}'
    comms.append({'id': c, 'name': name, 'n': len(by[c]), 'color': PAL[i] if i < len(PAL) else GREY})

nodes = [{'id': n['id'], 'name': n['label'], 'c': n.get('community', -1), 'f': n.get('source_file', ''),
          'v': deg[n['id']] or 1} for n in d['nodes']]
links = [{'source': l['source'], 'target': l['target'], 'r': l.get('relation', '')} for l in d['links']]
assert len(nodes) == len(d['nodes']) and sum(c['n'] for c in comms) == len(nodes)
data = json.dumps({'nodes': nodes, 'links': links, 'comms': comms}, ensure_ascii=False).replace('</', '<\\/')

html = '''<!doctype html><html lang="fr"><meta charset=utf-8><title>__P__ — graphe 3D</title>
<style>
body{margin:0;background:#0b0d12;color:#d7dae0;font:13px system-ui,sans-serif;overflow:hidden}
#leg{position:fixed;z-index:10;top:10px;left:10px;max-height:calc(100vh - 20px);overflow:auto;background:#141821e6;border:1px solid #2a2f3a;border-radius:8px;padding:10px 12px;width:280px}
#leg h1{font-size:14px;margin:0 0 4px}#leg p{margin:0 0 8px;color:#8b93a1;font-size:12px}
#leg button{display:flex;align-items:center;gap:8px;width:100%;background:none;border:0;color:inherit;font:inherit;text-align:left;padding:3px 4px;border-radius:4px;cursor:pointer}
#leg button:hover,#leg button:focus-visible{background:#232937;outline:none}
#leg button[aria-pressed=true]{background:#2c3446}
#leg i{width:12px;height:12px;border-radius:50%;flex:none}#leg small{margin-left:auto;color:#8b93a1}
</style>
<nav id=leg aria-label="Communautés"><h1>__P__ — __N__ symboles</h1><p>Couleur = communauté. Taille = nombre de liens. Cliquer une communauté pour l'isoler, un nœud pour zoomer.</p><div id=list></div></nav>
<div id=g></div>
<script>__LIB__</script>
<script>
const D=__DATA__;
const C=Object.fromEntries(D.comms.map(c=>[c.id,c]));
const col=c=>(C[c]||{}).color||'#555c66';
let focus=null;
const vis=n=>focus===null||n.c===focus;
const G=ForceGraph3D()(document.getElementById('g'))
 .graphData({nodes:D.nodes,links:D.links})
 .backgroundColor('#0b0d12')
 .nodeLabel(n=>`<b>${n.name}</b><br>${n.f}<br>${n.v} liens · ${(C[n.c]||{}).name||''}`)
 .nodeColor(n=>vis(n)?col(n.c):'#22262e')
 .nodeVal(n=>Math.sqrt(n.v)*1.8)
 .nodeOpacity(.95)
 .linkColor(l=>{const sc=l.source.c??l.source,tc=l.target.c??l.target;if(focus!==null&&sc!==focus&&tc!==focus)return'#15181e';return sc===tc?col(sc):'#6b7280'})
 .linkOpacity(.35)
 .linkWidth(l=>((l.source.c??0)===(l.target.c??1))?0.6:0.2)
 .linkDirectionalParticles(l=>l.r==='calls'&&focus!==null&&l.source.c===focus?2:0)
 .linkDirectionalParticleWidth(1.5)
 .onNodeClick(n=>{const k=1+120/Math.hypot(n.x,n.y,n.z);G.cameraPosition({x:n.x*k,y:n.y*k,z:n.z*k},n,1200)});
const list=document.getElementById('list');
D.comms.filter(c=>c.n>=3).forEach(c=>{const b=document.createElement('button');b.setAttribute('aria-pressed','false');
 b.innerHTML=`<i style="background:${c.color}"></i><span>${c.name}</span><small>${c.n}</small>`;
 b.onclick=()=>{focus=focus===c.id?null:c.id;list.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b&&focus!==null)));
  G.nodeColor(G.nodeColor()).linkColor(G.linkColor()).linkDirectionalParticles(G.linkDirectionalParticles())};
 list.appendChild(b)});
</script></html>'''
project = PROJECT.replace('&', '&amp;').replace('<', '&lt;')
# Données et bibliothèque en dernier : leur contenu ne doit pas être relu comme un marqueur.
html = html.replace('__P__', project).replace('__N__', str(len(nodes))).replace('__DATA__', data).replace('__LIB__', lib)
(OUT / 'graph3d.html').write_text(html, encoding='utf-8')
print(f'graph3d.html ({PROJECT}) : {len(nodes)} nœuds, {len(links)} liens, {len(comms)} communautés')
print('Points centraux (symboles les plus reliés) :')
for n in sorted(nodes, key=lambda n: -n['v'])[:HUBS]:
    print(f"  {n['v']:>4}  {n['name']}  ({n['f']})")
