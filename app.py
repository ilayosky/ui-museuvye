import base64
from pathlib import Path
import streamlit.components.v1 as components

def _find_asset(keyword: str, exts: tuple[str, ...]) -> Path | None:
    for p in sorted(Path(".").iterdir()):
        if p.is_file() and keyword.lower() in p.name.lower() and p.suffix.lower() in exts:
            return p
    return None

def _file_to_uri(p: Path | None) -> str:
    if not p or not p.exists():
        return ""
    ext = p.suffix.lower().lstrip(".")
    mime = f"image/{'jpeg' if ext in ('jpg', 'jpeg') else ext}" if ext in ("png", "jpg", "jpeg", "webp") else f"audio/{'mp4' if ext == 'm4a' else ext}"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"

HERO_URI = _file_to_uri(_find_asset("hero", (".png", ".jpg", ".jpeg", ".webp")) or _find_asset("mundu", (".png", ".jpg", ".jpeg", ".webp")))
TUNE_URI = _file_to_uri(_find_asset("tune", (".mp3", ".m4a", ".wav", ".ogg")) or _find_asset("music", (".mp3", ".m4a", ".wav", ".ogg")))
WARN_URI = _file_to_uri(_find_asset("warn", (".mp3", ".m4a", ".wav", ".ogg")) or _find_asset("mountain", (".mp3", ".m4a", ".wav", ".ogg")))

def render_game():
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box;font-family:system-ui,sans-serif}}
    body{{margin:0;background:#0f172a;color:#f8fafc;display:flex;flex-direction:column;align-items:center}}
    #hud{{width:100%;max-width:860px;display:flex;justify-content:space-between;align-items:center;padding:8px 12px;background:#1e293b;border-bottom:2px solid #eab308;flex-wrap:wrap;gap:6px}}
    button{{cursor:pointer;font-weight:700;border-radius:18px;border:1px solid #eab308;padding:6px 12px;background:#0f172a;color:#fef08a}}
    canvas{{width:100%;max-width:860px;height:330px;background:linear-gradient(#38bdf8,#bae6fd 66%,#15803d 66%);display:block}}
    #qb{{width:100%;max-width:860px;background:#1e293b;padding:12px;text-align:center;border-top:2px solid #eab308}}
    #ch{{display:flex;justify-content:center;gap:10px;flex-wrap:wrap;margin-top:8px}}
    .cb{{background:#fef08a;color:#0f172a;font-size:16px;padding:8px 18px}}
    </style></head><body>
    <div id="hud">
      <div>⭐ <span id="sc">0</span> | 🔥 <span id="sk">0</span></div>
      <button id="sp" onclick="cy()">Speed: Beginner</button>
      <button id="mu" onclick="tgM()">🎵 ON</button>
      <div style="color:#fde047;font-weight:800">Ũĩ Mũseũvye</div>
      <button onclick="stG()">▶ Start / Jump (Space)</button>
    </div>
    <canvas id="cv" width="860" height="330"></canvas>
    <div id="qb">
      <div id="qt" style="font-size:18px;font-weight:700;color:#fef08a">Tap Start or press Space to jump over wheelbarrows & answer Kĩkamba words!</div>
      <div id="ch"></div>
    </div>
    <script>
    const IM_HR="{HERO_URI}",hImg=new Image();if(IM_HR)hImg.src=IM_HR;
    const AU_TN="{TUNE_URI}",bgm=AU_TN?new Audio(AU_TN):null;if(bgm){{bgm.loop=true;bgm.volume=0.22;}}
    const AU_WN="{WARN_URI}";
    let mOn=true;
    function plM(){{if(bgm&&mOn)bgm.play().catch(()=>{{}});}}
    function stM(){{if(bgm)bgm.pause();}}
    function tgM(){{mOn=!mOn;document.getElementById("mu").innerText=mOn?"🎵 ON":"🔇 OFF";if(mOn&&rn)plM();else stM();}}
    function sayW(txt){{
      if(AU_WN){{const a=new Audio(AU_WN);a.play().catch(()=>{{}});return;}}
      if("speechSynthesis"in window){{const u=new SpeechSynthesisUtterance(txt);u.lang="en-KE";speechSynthesis.speak(u);}}
    }}
    const bk=[
      ["Peace","Mũuo",["Mũuo","Mũsumbĩ","Kĩw'ũ"]],
      ["Friend","Mũnyanyawa",["Mũnyanyawa","Ndũũ","Mũlata"]],
      ["Close Friend","Ndũũ",["Ndũũ","Mũgeni","Ngũkũ"]],
      ["Companion / Friend","Mũlata",["Mũlata","Mũsumbĩ","Mbũĩ"]],
      ["King / Leader","Mũsumbĩ",["Mũsumbĩ","Mũnyanyawa","Mbũĩ"]],
      ["Wisdom","Ũĩ",["Ũĩ","Ũtũmi","Kĩĩma"]],
      ["Truth","Ũw'o",["Ũw'o","Ũvũngũ","Mũkate"]],
      ["Respect","Ndaĩa",["Ndaĩa","Mũtĩ","Ũsĩ"]],
      ["Love","Wendo",["Wendo","Mbua","Syũa"]],
      ["Lion","Mũnyambũ",["Mũnyambũ","Nzou","Ngũkũ"]],
      ["Elephant","Nzou",["Nzou","Mũnyambũ","Mbũĩ"]],
      ["Mountain / Hill","Kĩĩma",["Kĩĩma","Ũsĩ","Mũtĩ"]],
      ["River","Ũsĩ",["Ũsĩ","Kĩĩma","Nyũmba"]],
      ["Tree","Mũtĩ",["Mũtĩ","Nyũmba","Itimũ"]],
      ["Sun","Syũa",["Syũa","Mwei","Ndata"]],
      ["Moon","Mwei",["Mwei","Syũa","Mbua"]],
      ["Rain","Mbua",["Mbua","Syũa","Kĩseve"]],
      ["Water","Kĩw'ũ",["Kĩw'ũ","Ĩia","Mũkate"]],
      ["Home / House","Nyũmba",["Nyũmba","Mũtĩ","Ũsĩ"]],
      ["Thank you","Nĩ mũvea",["Nĩ mũvea","Mũuo","Nĩ mũseo"]],
      ["One (1)","Ĩmwe",["Ĩmwe","Ilĩ","Itatũ"]],
      ["Two (2)","Ilĩ",["Ilĩ","Ĩmwe","Inya"]],
      ["Three (3)","Itatũ",["Itatũ","Ĩkũmi","Ilĩ"]],
      ["Four (4)","Inya",["Inya","Itano","Itatũ"]],
      ["Five (5)","Itano",["Itano","Inya","Ĩkũmi"]],
      ["Ten (10)","Ĩkũmi",["Ĩkũmi","Itatũ","Ĩmwe"]],
      ["Teacher","Mũmanyĩsya",["Mũmanyĩsya","Mũmanyĩw'a","Mũgeni"]],
      ["Student","Mũmanyĩw'a",["Mũmanyĩw'a","Mũmanyĩsya","Mũsumbĩ"]],
      ["Child","Mwana",["Mwana","Mũndũũme","Mũndũ mũka"]],
      ["Mother","Mwaitũ",["Mwaitũ","Nau","Sũsũ"]],
      ["Father","Nau",["Nau","Mwaitũ","Umau"]],
      ["Grandmother","Sũsũ",["Sũsũ","Umau","Mwana"]],
      ["Grandfather","Umau",["Umau","Sũsũ","Mũnyanyawa"]],
      ["Goat","Mbũĩ",["Mbũĩ","Ng'ombe","Ngũkũ"]],
      ["Cow","Ng'ombe",["Ng'ombe","Mbũĩ","Nzou"]],
      ["Chicken","Ngũkũ",["Ngũkũ","Mbũĩ","Nyũnyi"]],
      ["Maize","Mbemba",["Mbemba","Mboso","Mũkate"]],
      ["Beans","Mboso",["Mboso","Mbemba","Ĩia"]],
      ["Milk","Ĩia",["Ĩia","Kĩw'ũ","Ũkĩ"]],
      ["Honey","Ũkĩ",["Ũkĩ","Ĩia","Mũkate"]],
      ["Bread","Mũkate",["Mũkate","Mbemba","Kĩw'ũ"]],
      ["Fire","Mwaki",["Mwaki","Kĩw'ũ","Kĩseve"]],
      ["Wind","Kĩseve",["Kĩseve","Mwaki","Mbua"]],
      ["Star","Ndata",["Ndata","Mwei","Syũa"]],
      ["Earth / Land","Nthĩ",["Nthĩ","Ĩtu","Ũsĩ"]],
      ["Sky / Heaven","Ĩtu",["Ĩtu","Nthĩ","Kĩĩma"]],
      ["Strength","Vinya",["Vinya","Mũuo","Wendo"]],
      ["Joy / Happiness","Ũtanu",["Ũtanu","Kĩmeto","Mũuo"]],
      ["Guest / Visitor","Mũgeni",["Mũgeni","Mũnyanyawa","Mũsumbĩ"]],
      ["Spear","Itimũ",["Itimũ","Ngao","Mũkate"]],
      ["Shield","Ngao",["Ngao","Itimũ","Kĩĩma"]],
      ["Bird","Nyũnyi",["Nyũnyi","Ngũkũ","Nzou"]],
      ["Good / Fine","Nĩ mũseo",["Nĩ mũseo","Ũvũngũ","Kĩmeto"]],
      ["Work","Wĩa",["Wĩa","Mũuo","Syũa"]]
    ];
    const sps=[{{l:"Speed: Beginner",v:1.4,s:175}},{{l:"Speed: Slow",v:2.3,s:115}},{{l:"Speed: Normal",v:3.5,s:85}},{{l:"Speed: Fast",v:5.0,s:65}}];
    const cls=["#dc2626","#eab308","#0284c7","#ea580c","#1d4ed8"];
    let si=0,rn=false,sc=0,sk=0,ob=[],fc=0,dk=[],lastW="",msg="";
    const p={{x:70,y:178,w:64,h:74,vy:0,g:0.65,jp:-12.8,gr:true}};
    const cv=document.getElementById("cv"),c=cv.getContext("2d");
    function shf(a){{for(let i=a.length-1;i>0;i--){{const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}}return a;}}
    function cy(){{si=(si+1)%sps.length;document.getElementById("sp").innerText=sps[si].l;ob.forEach(o=>o.s=sps[si].v);}}
    function nQ(){{if(!dk.length){{dk=shf([...bk]);if(dk[dk.length-1][0]===lastW)[dk[0],dk[dk.length-1]]=[dk[dk.length-1],dk[0]];}}const q=dk.pop();lastW=q[0];return q;}}
    function lQ(){{const it=nQ();document.getElementById("qt").innerText="What is "+it[0]+" in Kĩkamba?";const d=document.getElementById("ch");d.innerHTML="";shf([...it[2]]).forEach(o=>{{const b=document.createElement("button");b.className="cb";b.innerText=o;b.onclick=()=>{{if(o===it[1]){{sc+=10;sk+=1;msg="Nĩ mũseo! +10";}}else{{sk=0;msg="Try again: "+it[1];}}upH();lQ();}};d.appendChild(b);}});}}
    function upH(){{document.getElementById("sc").innerText=sc;document.getElementById("sk").innerText=sk;}}
    function jmp(){{if(!rn){{stG();return;}}if(p.gr){{p.vy=p.jp;p.gr=false;}}}}
    window.addEventListener("keydown",e=>{{if(e.code==="Space"){{e.preventDefault();jmp();}}}});
    cv.addEventListener("pointerdown",jmp);
    function drawWheelbarrow(x,y,cl){{
      // Ground shadow
      c.fillStyle="rgba(0,0,0,0.22)";
      c.beginPath();c.ellipse(x+32,y+35,28,4,0,0,Math.PI*2);c.fill();
      // Steel frame & rear handle (facing left: front wheel at x+10, handle at x+66)
      c.strokeStyle="#334155";c.lineWidth=3.2;c.lineCap="round";c.lineJoin="round";
      c.beginPath();
      c.moveTo(x+10,y+26); // front axle
      c.lineTo(x+64,y+11); // main shaft to rear handle
      c.moveTo(x+38,y+19); // support leg top
      c.lineTo(x+44,y+34); // support leg foot
      c.lineTo(x+50,y+34); // foot skid
      c.lineTo(x+48,y+16); // rear brace
      c.stroke();
      // Black rubber handle grip at rear right
      c.strokeStyle="#0f172a";c.lineWidth=5;
      c.beginPath();c.moveTo(x+58,y+12.5);c.lineTo(x+67,y+10);c.stroke();
      // Realistic sloped steel tray/bucket facing forward (left)
      const g=c.createLinearGradient(x+8,y+2,x+52,y+22);
      g.addColorStop(0,cl);g.addColorStop(1,"#1e293b");
      c.fillStyle=g;
      c.beginPath();
      c.moveTo(x+6,y+6);   // front nose lip
      c.lineTo(x+52,y+3);  // top rear edge
      c.lineTo(x+46,y+20); // bottom rear corner
      c.lineTo(x+16,y+22); // bottom front corner
      c.closePath();c.fill();
      // Rolled metallic rim along top of tray
      c.strokeStyle="#e2e8f0";c.lineWidth=2;
      c.beginPath();c.moveTo(x+5,y+6);c.lineTo(x+53,y+3);c.stroke();
      // Realistic front rubber tire + steel rim + hub bolt (on the left/front!)
      c.fillStyle="#0f172a";
      c.beginPath();c.arc(x+10,y+26,9.5,0,Math.PI*2);c.fill();
      c.fillStyle="#cbd5e1";
      c.beginPath();c.arc(x+10,y+26,4.8,0,Math.PI*2);c.fill();
      c.fillStyle="#334155";
      c.beginPath();c.arc(x+10,y+26,2,0,Math.PI*2);c.fill();
    }}
    function stG(){{sc=0;sk=0;ob=[];fc=0;msg="";p.y=178;p.vy=0;p.gr=true;rn=true;upH();lQ();plM();requestAnimationFrame(lp);}}
    function lp(){{
      if(!rn)return;
      fc++;c.clearRect(0,0,860,330);
      // Clean horizon grass & road strip (no mountain)
