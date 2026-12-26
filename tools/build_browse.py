"""Build browse.html: one searchable page over all catalog/*.json. Plain Python, no Blender needed.

Run from anywhere: python tools/build_browse.py
Export scripts call this at the end, so it normally does not need to be run by hand.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Chinese labels for the English "Group/Kind" categories of all asset types, shown on the page (the catalog keeps
# the English ones). A word missing here shows in English: add it when a new category appears.
CATEGORY_ZH = {
    # Top-level groups
    'Animation': '动画', 'Building': '建筑', 'Character': '角色', 'Gameplay': '玩法',
    'Graphic': '平面图', 'Icon': '图标', 'Lighting': '光照', 'Nature': '自然', 'Prop': '道具', 'UI': '界面', 'VFX': '特效',
    # Building
    'Facility': '设施', 'House': '房屋', 'Structure': '构筑物',
    # Nature
    'Bone': '骨头', 'Bush': '灌木', 'Crystal': '水晶', 'Flower': '花', 'Grass': '草',
    'Mushroom': '蘑菇', 'Plant': '植物', 'Rock': '岩石', 'Sea': '海洋生物',
    'Terrain': '地形', 'Tree': '树木', 'Wood': '木头',
    # Prop
    'Container': '容器', 'Decor': '装饰', 'Fence': '栅栏', 'Food': '食物', 'Furniture': '家具',
    'Market': '集市', 'Tool': '工具', 'Training': '训练', 'Vehicle': '载具', 'Weapon': '武器',
    # Gameplay
    'Interactive': '交互', 'Obstacle': '障碍', 'Pickup': '收集物',
    # Character
    'Accessory': '饰品', 'Creature': '生物', 'NPC': '角色', 'Pet': '宠物',
    # Lighting
    'Day': '白天', 'Fantasy': '奇幻', 'Night': '夜晚', 'Sunset': '日出黄昏', 'Weather': '天气',
    # Image: Icon / UI / Graphic
    'Background': '背景', 'Banner': '标题横幅', 'Bar': '进度滑条', 'Button': '按钮',
    'Clothing': '服饰装备', 'Currency': '货币宝石', 'Decal': '贴花', 'Flag': '旗帜标识',
    'Frame': '边框底板', 'General': '游戏功能', 'Glow': '光效装饰', 'Holiday': '节日装饰',
    'Illustration': '角色场景', 'Item': '物品道具', 'Material': '制作材料', 'Music': '乐器',
    'Overlay': '叠加层', 'Panel': '弹窗面板', 'Player': '角色动作', 'Shape': '几何形状',
    'Sport': '体育健身', 'Tech': '电子设备', 'Text': '提示文字', 'Town': '城镇设施',
    'Transport': '交通移动',
    # VFX
    'Area': '范围', 'Beam': '光束', 'Environment': '环境', 'Point': '点状',
    # Animation (reserved & active)
    'Combat': '战斗', 'Emote': '表情', 'Interaction': '交互', 'Locomotion': '移动',
}
# words that mean something else under a group
CATEGORY_ZH_IN = {
    ('Icon', 'Tool'): '生活工具',
    ('Icon', 'Weapon'): '武器防具',
    ('Icon', 'UI'): '界面操作',
    ('UI', 'Decor'): '界面装饰',
}


def category_label(category):
    parts = category.split('/')
    return '/'.join(CATEGORY_ZH_IN.get((parts[0], w), CATEGORY_ZH.get(w, w)) if i else CATEGORY_ZH.get(w, w)
                    for i, w in enumerate(parts))


def group_label(group):
    return CATEGORY_ZH.get(group, group)


def sub_label(category):
    parts = category.split('/')
    if len(parts) < 2:
        return CATEGORY_ZH.get(parts[0], parts[0])
    return CATEGORY_ZH_IN.get((parts[0], parts[1]), CATEGORY_ZH.get(parts[1], parts[1]))


def build():
    assets = []
    packs = []
    # assets "deleted" in the page: only left out of it (see tools/serve_browse.py)
    hidden_path = ROOT / 'tools/browse_hidden.json'
    hidden = set(json.loads(hidden_path.read_text(encoding='utf-8'))['hidden']) if hidden_path.exists() else set()
    for path in sorted((ROOT / 'catalog').glob('*.json')):
        catalog = json.loads(path.read_text(encoding='utf-8'))
        kind = catalog.get('kind', 'model')
        shown = [a for a in catalog['assets'] if a['asset_id'] not in hidden]
        packs.append({'pack': catalog['pack'], 'source': catalog['source'], 'count': len(shown), 'kind': kind})
        for a in shown:
            # Only what the page shows, to keep the embedded data small.
            grp = a['category'].split('/', 1)[0]
            assets.append({k: a[k] for k in ('asset_id', 'name', 'display_name', 'category', 'source', 'preview',
                                             'output', 'output_vc', 'icon', 'dimensions', 'triangles', 'parts', 'bones',
                                             'animations', 'blend', 'components', 'notes', 'length', 'loop', 'keyframes',
                                             'held', 'rig', 'companions', 'scene', 'keywords', 'style', 'style_name',
                                             'slice_center', 'roblox_settings', 'time_of_day', 'lighting', 'sky',
                                             'atmosphere', 'effects') if k in a}
                          | {'pack': catalog['pack'], 'kind': kind, 'group': grp, 'group_label': group_label(grp),
                             'sub_label': sub_label(a['category']), 'category_label': category_label(a['category'])})
    assets.sort(key=lambda a: (a['category'], a['name']))
    # Data is embedded so the page works from file:// without a server.
    data = json.dumps({'assets': assets, 'packs': packs}, ensure_ascii=False).replace('</', '<\\/')
    page = TEMPLATE.replace('__DATA__', data)
    (ROOT / 'browse.html').write_text(page, encoding='utf-8')
    print('BROWSE', len(assets), 'assets from', len(packs), 'packs')

TEMPLATE = '''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>资源浏览</title>
<style>
:root{--ink:#18312e;--muted:#61736d;--line:#dce5df;--green:#176b51;--chip:#e7f1ea}*{box-sizing:border-box}body{margin:0;background:#f4f6f2;color:var(--ink);font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif}header{position:sticky;top:0;z-index:1;background:#f4f6f2ee;backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}.bar,main{max-width:1280px;margin:auto;padding:16px 24px}h1{font-size:22px;margin:0 8px 0 0}.top{display:flex;flex-wrap:wrap;align-items:center;gap:12px}.top a{color:var(--green);font-size:14px}input,select{font:inherit;padding:8px 12px;border:1px solid var(--line);border-radius:8px;background:white;color:var(--ink)}input{flex:1;min-width:200px}.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:12px}.chips button{font:inherit;font-size:13px;padding:3px 10px;border:1px solid var(--line);border-radius:14px;background:white;color:var(--muted);cursor:pointer}.chips button.on{background:var(--green);border-color:var(--green);color:white}.count{color:var(--muted);font-size:14px;margin:4px 0 14px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}article{background:white;border:1px solid var(--line);border-radius:12px;padding:10px;display:flex;flex-direction:column}article img{width:100%;aspect-ratio:1;object-fit:cover;border-radius:8px;background:#e9eee9}h2{font-size:16px;margin:8px 0 0}.meta{font-size:12px;color:var(--muted);overflow-wrap:anywhere}.tag{display:inline-block;font-size:12px;background:var(--chip);color:var(--green);border-radius:4px;padding:0 6px;margin:4px 4px 0 0}.links{margin-top:auto;padding-top:8px;font-size:13px;display:flex;gap:10px}.links a{color:var(--green)}.links button{font:inherit;font-size:13px;padding:0;border:0;background:none;color:var(--green);text-decoration:underline;cursor:pointer}.links button.del{margin-left:auto;color:#b3261e}.tag.warn{background:#fff3dc;color:#8a5a00}.nopreview{aspect-ratio:1;border-radius:8px;background:#e9eee9;color:var(--muted);display:flex;align-items:center;justify-content:center;font-size:13px}#droppack{font:inherit;font-size:14px;padding:7px 12px;border:1px solid #b3261e;border-radius:8px;background:white;color:#b3261e;cursor:pointer}.chips button b{font-weight:600;color:inherit;margin-left:2px}.kinds button{font-size:14px;padding:4px 14px;border-radius:8px}.chips button.none{opacity:.45}.empty button{font:inherit;margin-left:8px;padding:4px 12px;border:1px solid var(--green);border-radius:14px;background:white;color:var(--green);cursor:pointer}.empty{color:var(--muted);padding:40px 0;text-align:center}@media(max-width:600px){.bar,main{padding:12px 16px}.grid{grid-template-columns:repeat(2,1fr);gap:10px}}
</style>
<style>article.image img{object-fit:contain;padding:12px;background-color:#eef0ec;background-image:linear-gradient(45deg,#dce2dc 25%,transparent 25%),linear-gradient(-45deg,#dce2dc 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#dce2dc 75%),linear-gradient(-45deg,transparent 75%,#dce2dc 75%);background-size:20px 20px;background-position:0 0,0 10px,10px -10px,-10px 0}</style>
<style>.links{flex-wrap:wrap}article.lighting img{aspect-ratio:4/3}article img.item-icon{width:56px;height:56px;aspect-ratio:auto;object-fit:contain;background:#3b4741;border-radius:6px;margin-top:6px}.darkicons article.image img{background-color:#35433d;background-image:linear-gradient(45deg,#27342e 25%,transparent 25%),linear-gradient(-45deg,#27342e 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#27342e 75%),linear-gradient(-45deg,transparent 75%,#27342e 75%)}.chips.sub{margin-top:8px;padding-top:8px;border-top:1px dashed var(--line)}.chips[hidden]{display:none}</style>
</head>
<body>
<header><div class="bar"><div class="top"><h1>资源浏览</h1><input id="q" type="search" placeholder="搜索名称、颜色、用途；多个词以空格分隔"><select id="pack" aria-label="素材包"><option value="">全部素材包</option></select><select id="style" aria-label="风格"><option value="">全部风格</option></select><button id="droppack" hidden title="真正删除整个素材包：原始文件、导出结果、导出记录和导出脚本，移到回收站">删除整包</button><a href="index.html">使用说明</a></div><div class="chips kinds" id="kinds"></div><div class="chips" id="groups"></div><div class="chips sub" id="cats"></div></div></header>
<main><label>图片底色 <select id="previewbg"><option value="light">浅色棋盘格</option><option value="dark">深色棋盘格</option></select></label><p class="count" id="count"></p><div class="grid" id="grid"></div><div class="empty" id="empty" hidden></div><div class="chips"><button id="more" hidden>显示更多</button></div></main>
<script>
const DATA=__DATA__;
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'})[c]);
let kind='',grp='',cat='',limit=120,signature='';
// asset types: one tab each, in this order; a type without a label here still gets a tab under its own name
const KIND_LABEL={model:'模型',image:'图片',vfx:'特效',lighting:'光照',animation:'动画',texture:'贴图',audio:'音效'};
const kinds=[...new Set(DATA.assets.map(a=>a.kind))].sort((a,b)=>{const o=Object.keys(KIND_LABEL);return (o.indexOf(a)+1||99)-(o.indexOf(b)+1||99)||a.localeCompare(b)});
// the pack and style lists and the category chips follow the chosen type
function fillSelect(id,first,items){const v=$(id).value;$(id).innerHTML=`<option value="">${first}</option>`;for(const [value,label] of items){const o=document.createElement('option');o.value=value;o.textContent=label;$(id).append(o)}$(id).value=items.some(([x])=>x===v)?v:''}
function fillLists(){fillSelect('pack','全部素材包',DATA.packs.filter(p=>!kind||p.kind===kind).map(p=>[p.pack,`${p.pack}（${p.count}）`]));
 fillSelect('style','全部风格',[...new Map(DATA.assets.filter(a=>a.style&&(!kind||a.kind===kind)).map(a=>[a.style,a.style_name||a.style]))].sort());
 $('style').hidden=$('style').options.length<2}
const GRP_LABEL=Object.fromEntries(DATA.assets.map(a=>[a.group,a.group_label||a.group]));
const SUB_LABEL=Object.fromEntries(DATA.assets.map(a=>[a.category,a.sub_label||a.category_label||a.category]));
function groupChips(groups,counts){$('groups').innerHTML=['',...groups].map(g=>{const n=counts?(g?counts[g]||0:counts['']):null;return `<button class="${g===grp?'on':''}${n===0?' none':''}" data-g="${esc(g)}">${g?esc(GRP_LABEL[g]||g):'全部大类'}${n!==null?` <b>${n}</b>`:''}</button>`}).join('')}
function catChips(cats,counts){$('cats').innerHTML=['',...cats].map(c=>{const n=counts?(c?counts[c]||0:counts['']):null;return `<button class="${c===cat?'on':''}${n===0?' none':''}" data-c="${esc(c)}">${c?esc(SUB_LABEL[c]||c):'全部分类'}${n!==null?` <b>${n}</b>`:''}</button>`}).join('')}
function kindChips(counts){$('kinds').innerHTML=['',...kinds].map(k=>`<button class="${k===kind?'on':''}${counts[k]?'':' none'}" data-k="${esc(k)}">${k?esc(KIND_LABEL[k]||k):'全部类型'} <b>${counts[k]||0}</b></button>`).join('')}
$('kinds').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;kind=b.dataset.k;grp='';cat='';fillLists();render()});
$('groups').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;grp=b.dataset.g;cat='';render()});
$('cats').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;cat=b.dataset.c;render()});
$('empty').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.hasAttribute('data-all-kinds')){kind='';grp='';fillLists()}else if(b.hasAttribute('data-all-groups')){grp=''}cat='';render()});
// delete (= hide) and RBXM downloads (made on demand) need tools/serve_browse.py behind the page;
// opened as a file the page has neither
const SERVED=location.protocol.startsWith('http');
const PLAYER_HEIGHT=5.719;  // reference player in tools/model/reference.blend, also shown in every model preview
function card(a){
 let info;
 if(a.kind==='vfx'){const c=a.components||{};const parts=[c.particles&&`粒子 ${c.particles}`,c.beams&&`Beam ${c.beams}`,c.trails&&`Trail ${c.trails}`,c.meshes&&`网格 ${c.meshes}`].filter(Boolean);
  info=`<div class="meta">${parts.join(' · ')||'无粒子组件'}</div>${a.blend==='additive'?`<span class="tag warn" title="所有发射器 LightEmission = 1；复用其贴图时也要设 LightEmission = 1，否则黑底贴图显示成黑方块">加色</span>`:a.blend==='mixed'?`<span class="tag warn" title="部分发射器 LightEmission = 1；复用贴图时按原发射器设置">部分加色</span>`:''}${(a.notes||[]).map(n=>`<span class="tag${n==='单层'||n==='带示范角色'||n==='爆发型'?'':' warn'}">${esc(n)}</span>`).join('')}<div class="meta" title="${esc(a.source)}">rbxl：${esc(a.source.split('/').slice(-2).join('/'))}</div><div class="links">${SERVED?`<a class="dl" href="api/rbxm?pack=${encodeURIComponent(a.pack)}&name=${encodeURIComponent(a.name)}" data-file="${esc(a.name)}.rbxm" title="从源文件现场生成">RBXM</a>`:''}<button class="copy" data-copy="${esc(a.source)}">复制路径</button><a href="${esc(a.preview)}">动图</a>${SERVED?`<button class="del" data-pack="${esc(a.pack)}" data-name="${esc(a.name)}">删除</button>`:''}</div>`}
 else if(a.kind==='animation'){
  info=`<div class="meta">${esc(a.rig||'')} · ${a.length>0?a.length.toFixed(2)+' 秒':'单帧'} · ${a.keyframes} 个关键帧 · ${a.loop?'循环':'不循环'}</div>${(a.notes||[]).map(n=>`<span class="tag warn">${esc(n)}</span>`).join('')}<div class="meta" title="${esc(a.source)}">源：${esc(a.source.split('#').pop().split('/').pop())}</div><div class="links"><a href="${esc(a.output)}" download>RBXM</a><a href="${esc(a.preview)}">动图</a>${SERVED?`<button class="del" data-pack="${esc(a.pack)}" data-name="${esc(a.name)}">删除</button>`:''}</div>`}
 else if(a.kind==='lighting'){
  const L=a.lighting||{};const efx=(a.effects||[]).filter(e=>e.enabled!==false).map(e=>e.type.replace('Effect',''));
  const bits=[L.ClockTime!=null&&`时间 ${Number(L.ClockTime).toFixed(1)}`,L.Brightness!=null&&`亮度 ${Number(L.Brightness).toFixed(2)}`,a.atmosphere&&`大气雾 ${Number(a.atmosphere.Density||0).toFixed(2)}`].filter(Boolean);
  const cfg={lighting:a.lighting,sky:a.sky,atmosphere:a.atmosphere,effects:a.effects};
  info=`<div class="meta">${bits.join(' · ')}</div><div>${a.sky?'<span class="tag">天空盒</span>':''}${efx.map(n=>`<span class="tag">${esc(n)}</span>`).join('')}${(a.notes||[]).map(n=>`<span class="tag warn">${esc(n)}</span>`).join('')}</div><div class="meta" title="${esc(a.source)}">源：${esc(a.source.split('#').pop())}</div><div class="links"><a href="${esc(a.output)}" download>RBXM</a><button class="copy" data-copy="${esc(JSON.stringify(cfg,null,2))}">复制参数</button><a href="${esc(a.preview)}">预览图</a>${SERVED?`<button class="del" data-pack="${esc(a.pack)}" data-name="${esc(a.name)}">删除</button>`:''}</div>`}
 else if(a.kind==='image'){
  info=`<div class="meta">${a.dimensions.join(' × ')} px · PNG${a.slice_center?' · 九宫格拉伸预览':''}</div>${a.slice_center?`<div class="meta">SliceCenter: ${a.slice_center.map(v=>Number(v.toFixed(2))).join(', ')}</div>`:''}<div class="links"><a href="${esc(a.output)}" download="${esc(a.name)}.png">PNG</a><a href="${esc(a.preview)}">预览图</a>${a.roblox_settings?`<button class="copy" data-copy="${esc(JSON.stringify(a.roblox_settings))}">复制参数</button>`:''}${SERVED?`<button class="del" data-pack="${esc(a.pack)}" data-name="${esc(a.name)}">删除</button>`:''}</div>`}
 else{const size=a.dimensions.map(v=>v.toFixed(1)).join(' × ');const h=a.dimensions[2]/PLAYER_HEIGHT;
  const anims=a.animations||[];
  const thumbs=(a.icon?`<img class="item-icon" src="${esc(a.icon)}" loading="lazy" alt="图标" title="物品图标（同名 _icon.png）">`:'')+anims.filter(x=>x.preview).map(x=>`<img class="item-icon" src="${esc(x.preview)}" loading="lazy" alt="${esc(x.display_name||x.name)}" title="配套动画预览：${esc(x.display_name||x.name)}（${x.length?x.length+'s':''} ${x.loop?'循环':''}）">`).join('');
  const animTags=anims.map(x=>`<span class="tag">${esc(x.display_name||x.name)}${x.length?` ${x.length}s`:''}</span>`).join('');
  const animLinks=anims.map(x=>`<a href="${esc(x.output)}" download title="配套骨架动画 FBX（在 Studio Animation Editor 用 Import From FBX Animation 导入）">动画（${esc(x.display_name||x.name)}）</a>${x.preview?`<a href="${esc(x.preview)}">动图</a>`:''}`).join('');
  info=`${thumbs?`<div class="links" style="margin-top:6px">${thumbs}</div>`:''}<div class="meta"><strong>约 ${h<1?h.toFixed(2):h.toFixed(1)} 个人高</strong></div><div class="meta">${size} · ${a.triangles!=null?a.triangles+' 面':''}${a.parts!=null?(a.triangles!=null?' · ':'')+a.parts+' 个部件':''}${Array.isArray(a.bones)?' · '+a.bones.length+' 骨骼':typeof a.bones==='number'?' · '+a.bones+' 骨骼':''}</div>${animTags?`<div>${animTags}</div>`:''}<div class="meta" title="${esc(a.source)}">源：${esc(a.source.split('/').pop())}</div><div class="links">${a.output_vc?`<a href="${esc(a.output)}" title="带 UV 和调色板贴图">FBX（贴图）</a><a href="${esc(a.output_vc)}" title="颜色烘焙进顶点色，不带材质和贴图">FBX（顶点色）</a>`:`<a href="${esc(a.output)}"${a.output.endsWith('.rbxm')?' download':''}>${a.output.split('.').pop().toUpperCase()}</a>`}${animLinks}${a.icon?`<a href="${esc(a.icon)}" download>图标</a>`:''}${(a.companions||[]).map(c=>`<a href="${esc(c)}" download title="不绑在模型上，由游戏程序叠加">配套贴图</a>`).join('')}<a href="${esc(a.preview)}">预览图</a>${SERVED?`<button class="del" data-pack="${esc(a.pack)}" data-name="${esc(a.name)}">删除</button>`:''}</div>`}
 return `<article class="${a.kind==='image'?'image':a.kind==='lighting'?'lighting':''}">${a.preview?`<img src="${esc(a.preview)}" loading="lazy" alt="">`:'<div class="nopreview">暂无预览</div>'}<h2>${esc(a.display_name)}</h2><div class="meta">${esc(a.name)}</div><div><span class="tag" title="${esc(a.category)}">${esc(a.category_label||a.category)}</span><span class="tag">${esc(a.pack)}</span>${a.style_name?`<span class="tag">${esc(a.style_name)}</span>`:''}</div>${info}</article>`}
// made on demand: fetch first, so a refusal (e.g. the source changed since the build) shows its reason
$('grid').addEventListener('click',async e=>{const l=e.target.closest('.dl');if(!l)return;e.preventDefault();
 const old=l.textContent;l.textContent='生成中…';
 const r=await fetch(l.href).catch(()=>null);l.textContent=old;
 if(!r||!r.ok){alert('无法下载：'+(r?await r.text():'服务未运行'));return}
 const u=URL.createObjectURL(await r.blob());const t=document.createElement('a');t.href=u;t.download=l.dataset.file;t.click();setTimeout(()=>URL.revokeObjectURL(u),1000)});
$('grid').addEventListener('click',async e=>{const d=e.target.closest('.del');if(!d)return;
 const a=DATA.assets.find(x=>x.pack===d.dataset.pack&&x.name===d.dataset.name);
 if(!confirm(`从浏览页删除 ${a.display_name}（${a.name}）？\n只是不再显示，文件和导出记录都保留；在 tools/browse_hidden.json 中去掉它即可恢复。`))return;
 d.disabled=true;d.textContent='删除中…';
 const r=await fetch('api/remove',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pack:a.pack,name:a.name})}).catch(()=>null);
 if(!r||!r.ok){d.disabled=false;d.textContent='删除';alert('删除失败：'+(r?await r.text():'服务未运行'));return}
 DATA.assets.splice(DATA.assets.indexOf(a),1);render()});
$('grid').addEventListener('click',e=>{const b=e.target.closest('.copy');if(!b)return;const old=b.textContent;if(!navigator.clipboard){prompt('复制内容',b.dataset.copy);return}navigator.clipboard.writeText(b.dataset.copy).then(()=>{b.textContent='已复制';setTimeout(()=>b.textContent=old,1200)},()=>prompt('复制内容',b.dataset.copy))});
function render(){const q=$('q').value.trim().toLowerCase(),pack=$('pack').value,style=$('style').value;
 const sig=JSON.stringify([q,kind,pack,style,grp,cat]);if(sig!==signature){limit=120;signature=sig}
 // search first, so the type tabs and group/category chips can say where the matches are
 const found=DATA.assets.filter(a=>(!pack||a.pack===pack)&&(!style||a.style===style)&&(!q||q.split(/\s+/).every(term=>[a.display_name,(a.keywords||[]).join(' '),a.name,a.category,a.category_label||'',a.group_label||'',a.pack,a.asset_id,a.source,a.style_name||'',a.style||''].join(' ').toLowerCase().includes(term))));
 const kindCounts={'':found.length};for(const a of found)kindCounts[a.kind]=(kindCounts[a.kind]||0)+1;
 kindChips(kindCounts);
 const inKind=DATA.assets.filter(a=>(!kind||a.kind===kind)&&(!pack||a.pack===pack));
 const groups=[...new Set(inKind.map(a=>a.group))].sort((x,y)=>(GRP_LABEL[x]||x).localeCompare(GRP_LABEL[y]||y,'zh'));
 if(grp&&!groups.includes(grp)){grp='';cat=''}
 const hits=found.filter(a=>!kind||a.kind===kind);
 const grpCounts={'':hits.length};for(const a of hits)grpCounts[a.group]=(grpCounts[a.group]||0)+1;
 const showGroups=groups.length>1;
 $('groups').hidden=!showGroups;
 if(showGroups)groupChips(groups,q?grpCounts:null);
 const activeGrp=grp||(groups.length===1?groups[0]:'');
 const inGroup=activeGrp?inKind.filter(a=>a.group===activeGrp):[];
 const cats=[...new Set(inGroup.map(a=>a.category))].sort((x,y)=>(SUB_LABEL[x]||x).localeCompare(SUB_LABEL[y]||y,'zh'));
 if(cat&&!cats.includes(cat))cat='';
 const inGrpHits=grp?hits.filter(a=>a.group===grp):hits;
 const catCounts={'':inGrpHits.length};for(const a of inGrpHits)catCounts[a.category]=(catCounts[a.category]||0)+1;
 const showCats=Boolean(activeGrp)&&cats.length>1;
 $('cats').hidden=!showCats;
 if(showCats)catChips(cats,q?catCounts:null);
 const list=inGrpHits.filter(a=>!cat||a.category===cat);
 $('grid').innerHTML=list.slice(0,limit).map(card).join('');$('count').textContent=`${list.length} / ${DATA.assets.length} 件 · 已显示 ${Math.min(limit,list.length)} 件`;
 $('more').hidden=list.length<=limit;
 $('empty').hidden=list.length>0;
 $('empty').innerHTML=cat&&inGrpHits.length?`当前小类没有匹配，同大类中有 ${inGrpHits.length} 件 <button>查看全部小类</button>`:grp&&hits.length?`当前大类没有匹配，其他大类中有 ${hits.length} 件 <button data-all-groups>查看全部大类</button>`:kind&&found.length?`当前类型没有匹配，其他类型中有 ${found.length} 件 <button data-all-kinds>查看全部类型</button>`:'没有匹配的资源'}
$('q').addEventListener('input',render);$('pack').addEventListener('change',()=>{$('style').value='';grp='';cat='';render()});
// delete (= hide) a whole pack: only with tools/serve_browse.py behind the page, like single deletes
function packButton(){$('droppack').hidden=!SERVED||!$('pack').value}
$('pack').addEventListener('change',packButton);
$('droppack').addEventListener('click',async()=>{const pack=$('pack').value;if(!pack)return;
 const r0=await fetch('api/pack_files?pack='+encodeURIComponent(pack)).catch(()=>null);
 if(!r0||!r0.ok){alert('无法删除：'+(r0?await r0.text():'服务未运行'));return}
 const files=await r0.json();const n=DATA.assets.filter(a=>a.pack===pack).length;
 const typed=prompt(`真正删除素材包 ${pack}（${n} 件）？以下文件和文件夹会移到回收站，其他素材包不受影响：\\n\\n${files.join('\\n')}\\n\\n确认删除请输入包名：`);
 if(typed===null)return;if(typed.trim()!==pack){alert('包名不对，没有删除');return}
 const b=$('droppack');b.disabled=true;b.textContent='删除中…';
 const r=await fetch('api/remove_pack',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pack})}).catch(()=>null);
 b.disabled=false;b.textContent='删除整包';
 if(!r||!r.ok){alert('删除失败：'+(r?await r.text():'服务未运行'));return}
 const res=await r.json();
 for(let i=DATA.assets.length-1;i>=0;i--)if(DATA.assets[i].pack===pack)DATA.assets.splice(i,1);
 DATA.packs=DATA.packs.filter(p=>p.pack!==pack);$('pack').value='';fillLists();packButton();render();
 alert(`已删除 ${pack}，文件在回收站里，需要时可以还原。`+(res.notes.length?'\\n\\n'+res.notes.join('\\n'):'')+'\\n\\n记得提交这次删除。')});$('style').addEventListener('change',render);$('more').addEventListener('click',()=>{limit+=120;render()});
$('previewbg').addEventListener('change',()=>document.body.classList.toggle('darkicons',$('previewbg').value==='dark'));
fillLists();render();
</script>
</body>
</html>
'''

if __name__ == '__main__':
    build()
