# -*- coding: utf-8 -*-
import json
import time

import requests
import streamlit as st
import streamlit.components.v1 as components

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Audio2Sheet · AI 音乐工作台",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+SC:wght@400;500;700&display=swap');
:root { --cyan:#54e7ff; --violet:#9f7cff; --panel:rgba(19,25,42,.78); }
.stApp { background:radial-gradient(circle at 10% -10%,#182c51 0,transparent 34%),radial-gradient(circle at 90% 5%,#321b55 0,transparent 30%),#080c16; color:#edf6ff; }
html,body,[class*="css"] { font-family:Inter,"Noto Sans SC",sans-serif; }
[data-testid="stHeader"] { background:transparent; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#0d1423 0%,#080c16 100%); border-right:1px solid rgba(120,170,255,.14); }
.block-container { padding-top:1.4rem; padding-bottom:2rem; max-width:1500px; }
.hero { padding:1.35rem 1.6rem; border:1px solid rgba(113,194,255,.18); border-radius:22px; background:linear-gradient(120deg,rgba(26,40,68,.88),rgba(28,18,52,.78)); box-shadow:0 18px 55px rgba(0,0,0,.24); margin-bottom:1rem; }
.hero-kicker { color:var(--cyan); letter-spacing:.2em; font-size:.72rem; font-weight:700; }
.hero h1 { margin:.25rem 0 .35rem; font-size:clamp(1.8rem,3vw,3rem); background:linear-gradient(90deg,#fff,#8deeff 45%,#b99cff); -webkit-background-clip:text; color:transparent; }
.hero p { color:#aabbd0; margin:0; max-width:850px; }
.flow { display:grid; grid-template-columns:repeat(3,1fr); gap:.7rem; margin:.8rem 0 1.1rem; }
.flow-card { padding:.75rem 1rem; border-radius:14px; border:1px solid rgba(140,180,255,.13); background:rgba(12,18,32,.62); color:#9fb1c7; }
.flow-card b { color:#f3f8ff; margin-right:.4rem; }
.flow-card.active { border-color:rgba(84,231,255,.48); box-shadow:inset 0 0 24px rgba(84,231,255,.06); }
[data-testid="stMetric"] { background:var(--panel); border:1px solid rgba(130,180,255,.14); padding:.7rem 1rem; border-radius:15px; }
.stTabs [data-baseweb="tab-list"] { gap:.5rem; padding:.35rem; border-radius:15px; background:rgba(9,14,26,.72); position:sticky; top:.4rem; z-index:20; backdrop-filter:blur(18px); }
.stTabs [data-baseweb="tab"] { height:46px; border-radius:11px; padding:0 1.25rem; color:#9dafc4; }
.stTabs [aria-selected="true"] { background:linear-gradient(120deg,rgba(68,211,255,.2),rgba(145,98,255,.2)); color:#fff!important; }
[data-testid="stFileUploader"] { border:1px dashed rgba(84,231,255,.35); border-radius:18px; padding:.35rem; background:rgba(13,22,38,.58); }
[data-testid="stAudio"] { width:100%; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-color:rgba(133,177,255,.14)!important; background:rgba(13,19,34,.63); box-shadow:0 12px 35px rgba(0,0,0,.16); }
.empty { text-align:center; padding:4.5rem 1rem; border:1px dashed rgba(130,180,255,.2); border-radius:20px; color:#8ea1b8; background:rgba(10,15,27,.5); }
.empty .glyph { font-size:3rem; color:#62e5ff; filter:drop-shadow(0 0 18px #25bedd); }
.muted { color:#8fa2b8; font-size:.9rem; }
@media(max-width:800px){.flow{grid-template-columns:1fr}.block-container{padding-left:.7rem;padding-right:.7rem}}
</style>
""", unsafe_allow_html=True)

for key, default in {
    "sep_task_id": None,
    "separated_tracks": {},
    "transcription_results": {},
    "original_audio_url": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def api_json(method, path, **kwargs):
    response = requests.request(method, f"{BACKEND_URL}{path}", timeout=60, **kwargs)
    response.raise_for_status()
    return response.json()


def wait_for_task(kind, task_id, model_name=None):
    bar = st.progress(12)
    message = st.empty()
    while True:
        state = api_json("GET", f"/api/tasks/{kind}/{task_id}")
        status = state["status"]
        if status == "processing":
            label = f"{model_name} 正在解析频谱与声部…" if kind == "separate" else "正在识别音符、量化节奏并组织乐谱…"
            message.caption(label)
            bar.progress(52 if kind == "separate" else 64)
        elif status == "completed":
            bar.progress(100)
            message.caption("处理完成")
            return state
        else:
            raise RuntimeError(state.get("error") or "未知处理错误")
        time.sleep(2)


def render_empty(title, detail, glyph="◌"):
    st.markdown(f'<div class="empty"><div class="glyph">{glyph}</div><h3>{title}</h3><p>{detail}</p></div>',
                unsafe_allow_html=True)


def _render_radial_fountain_legacy(track_map):
    tracks_json = json.dumps(track_map, ensure_ascii=False)
    fountain = r"""
<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:#030611;color:#eafaff;font-family:Inter,system-ui,sans-serif}
.stage{position:relative;height:640px;border:1px solid rgba(110,212,255,.18);border-radius:22px;overflow:hidden;background:radial-gradient(circle at 50% 52%,#10254b 0,#090b22 34%,#030611 72%);box-shadow:inset 0 0 90px #000,0 25px 70px rgba(0,0,0,.35)}
canvas{position:absolute;inset:0;width:100%;height:100%}.hud{position:absolute;inset:18px 18px auto;z-index:3;display:flex;gap:10px;align-items:center;padding:10px 12px;border:1px solid rgba(160,225,255,.16);border-radius:15px;background:rgba(6,12,25,.55);backdrop-filter:blur(18px)}
select,button{height:38px;border-radius:10px;border:1px solid rgba(130,210,255,.22);background:rgba(16,29,50,.82);color:#e9f9ff;padding:0 13px;outline:none}select{min-width:260px}button{cursor:pointer;font-weight:700}button:hover{border-color:#60e8ff;box-shadow:0 0 22px rgba(70,220,255,.18)}
.status{font-size:12px;color:#87a8bc;margin-left:auto}.meters{position:absolute;z-index:3;left:20px;bottom:19px;display:flex;gap:16px;padding:9px 12px;border-radius:12px;background:rgba(5,10,22,.45);backdrop-filter:blur(12px);font-size:10px;letter-spacing:.12em;color:#88aabd}.meter b{display:block;color:#ecfbff;font-size:13px;letter-spacing:0}.hint{position:absolute;right:22px;bottom:22px;z-index:3;color:#6e8ca3;font-size:11px}.seek{width:130px;accent-color:#5be8ff}
@media(max-width:700px){.stage{height:560px}.hud{flex-wrap:wrap}select{min-width:180px;max-width:100%}.status{display:none}.hint{display:none}}
</style></head><body><div class="stage" id="stage"><canvas id="c"></canvas><div class="hud"><select id="track"></select><button id="play">▶ PLAY</button><input class="seek" id="seek" type="range" min="0" max="1000" value="0"><button id="full">⛶</button><span class="status" id="status">READY · 等待声波注入</span></div><div class="meters"><div class="meter">低频<b id="bass">00</b></div><div class="meter">质感<b id="mid">00</b></div><div class="meter">空气<b id="air">00</b></div></div><div class="hint">SPACE 播放 / 双击进入全屏</div><audio id="audio" crossorigin="anonymous"></audio></div>
<script>
const tracks=__TRACKS__,stage=document.getElementById('stage'),canvas=document.getElementById('c'),ctx=canvas.getContext('2d'),audio=document.getElementById('audio'),select=document.getElementById('track'),play=document.getElementById('play'),seek=document.getElementById('seek'),status=document.getElementById('status');
Object.entries(tracks).forEach(([name,url])=>{const o=document.createElement('option');o.textContent=name;o.value=url;select.appendChild(o)});audio.src=select.value;
let ac,analyser,freq,timeData,W=0,H=0,dpr=1,particles=[],pulses=[],stars=[],bassEMA=.08,lastBeat=0,hue=190;
function resize(){const r=stage.getBoundingClientRect();dpr=Math.min(devicePixelRatio||1,2);W=r.width;H=r.height;canvas.width=W*dpr;canvas.height=H*dpr;ctx.setTransform(dpr,0,0,dpr,0,0);stars=Array.from({length:110},()=>({x:Math.random()*W,y:Math.random()*H,a:Math.random()*.5+.08,s:Math.random()*1.3+.2}))}addEventListener('resize',resize);resize();
function init(){if(ac)return;ac=new(AudioContext||webkitAudioContext)();analyser=ac.createAnalyser();analyser.fftSize=512;analyser.smoothingTimeConstant=.82;freq=new Uint8Array(analyser.frequencyBinCount);timeData=new Uint8Array(analyser.fftSize);const src=ac.createMediaElementSource(audio);src.connect(analyser);analyser.connect(ac.destination)}
function avg(a,b){let s=0;for(let i=a;i<b;i++)s+=freq[i]||0;return s/Math.max(1,b-a)/255}function spawn(cx,cy,power){for(let i=0;i<Math.floor(8+power*26);i++){const a=Math.random()*Math.PI*2,sp=.4+Math.random()*(2.4+power*4);particles.push({x:cx,y:cy,vx:Math.cos(a)*sp,vy:Math.sin(a)*sp,life:1,size:.7+Math.random()*2.6,h:hue+Math.random()*50-25})}if(particles.length>420)particles.splice(0,particles.length-420)}
function bg(){ctx.fillStyle='rgba(3,6,17,.20)';ctx.fillRect(0,0,W,H);for(const s of stars){ctx.fillStyle=`rgba(160,225,255,${s.a})`;ctx.beginPath();ctx.arc(s.x,s.y,s.s,0,7);ctx.fill()}}
function frame(t){requestAnimationFrame(frame);bg();const live=analyser&&!audio.paused;if(live){analyser.getByteFrequencyData(freq);analyser.getByteTimeDomainData(timeData)}else{freq?.fill(8);timeData?.fill(128)}const bass=live?avg(1,12):.03,mid=live?avg(12,80):.025,air=live?avg(80,220):.02,energy=(bass*1.35+mid+air*.65)/3;hue=184+mid*72+air*28;bassEMA=bassEMA*.94+bass*.06;const cx=W/2,cy=H*.53,base=Math.min(W,H)*.13;if(live&&bass>bassEMA*1.3&&bass>.2&&t-lastBeat>190){lastBeat=t;pulses.push({r:base,a:.85,w:3+bass*8});spawn(cx,cy,bass)}
for(let r=0;r<7;r++){const rr=base+r*15+energy*24;ctx.beginPath();for(let i=0;i<=160;i++){const a=i/160*Math.PI*2,bin=Math.floor(i/160*freq.length),f=(freq?.[bin]||0)/255,wave=Math.sin(a*(3+r%3)+t*.0015*(r+1))*f*(8+r*1.4),rad=rr+wave;const x=cx+Math.cos(a)*rad,y=cy+Math.sin(a)*rad*.78;i?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.strokeStyle=`hsla(${hue+r*7},95%,68%,${.13+r*.035+energy*.3})`;ctx.lineWidth=1+r*.12;ctx.shadowBlur=12+energy*30;ctx.shadowColor=`hsla(${hue},100%,60%,.65)`;ctx.stroke()}
const bars=150;for(let i=0;i<bars;i++){const a=i/bars*Math.PI*2-Math.PI/2,bin=Math.floor(i/bars*(freq?.length||1)*.82),v=(freq?.[bin]||0)/255,len=8+v*(45+bass*75),r0=base+116;ctx.beginPath();ctx.moveTo(cx+Math.cos(a)*r0,cy+Math.sin(a)*r0*.78);ctx.lineTo(cx+Math.cos(a)*(r0+len),cy+Math.sin(a)*(r0+len)*.78);ctx.strokeStyle=`hsla(${hue+i/bars*85},100%,${62+v*24}%,${.18+v*.8})`;ctx.lineWidth=1+v*2.5;ctx.stroke()}
ctx.beginPath();for(let i=0;i<(timeData?.length||0);i+=2){const a=i/timeData.length*Math.PI*2-Math.PI/2,amp=(timeData[i]-128)/128,rr=base*.72+amp*(18+energy*45),x=cx+Math.cos(a)*rr,y=cy+Math.sin(a)*rr;i?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.closePath();ctx.strokeStyle=`hsla(${hue+35},100%,82%,${.35+energy})`;ctx.lineWidth=1.4;ctx.stroke();
for(let i=pulses.length-1;i>=0;i--){const p=pulses[i];p.r+=2.5+bass*5;p.a-=.018;ctx.beginPath();ctx.ellipse(cx,cy,p.r,p.r*.78,0,0,7);ctx.strokeStyle=`hsla(${hue},100%,72%,${p.a})`;ctx.lineWidth=p.w*p.a;ctx.stroke();if(p.a<=0)pulses.splice(i,1)}for(let i=particles.length-1;i>=0;i--){const p=particles[i];p.x+=p.vx;p.y+=p.vy;p.vx*=.99;p.vy*=.99;p.life-=.012;ctx.fillStyle=`hsla(${p.h},100%,75%,${p.life})`;ctx.shadowBlur=12;ctx.shadowColor=`hsla(${p.h},100%,60%,.8)`;ctx.beginPath();ctx.arc(p.x,p.y,p.size*(.4+p.life),0,7);ctx.fill();if(p.life<=0)particles.splice(i,1)}
const g=ctx.createRadialGradient(cx,cy,2,cx,cy,base*.72);g.addColorStop(0,'rgba(255,255,255,.96)');g.addColorStop(.12,`hsla(${hue},100%,76%,.9)`);g.addColorStop(.48,`hsla(${hue+38},95%,52%,${.32+energy*.55})`);g.addColorStop(1,'rgba(10,20,50,0)');ctx.fillStyle=g;ctx.beginPath();ctx.arc(cx,cy,base*(.52+energy*.34),0,7);ctx.fill();document.getElementById('bass').textContent=String(Math.round(bass*99)).padStart(2,'0');document.getElementById('mid').textContent=String(Math.round(mid*99)).padStart(2,'0');document.getElementById('air').textContent=String(Math.round(air*99)).padStart(2,'0');if(audio.duration)seek.value=audio.currentTime/audio.duration*1000}
async function toggle(){init();if(ac.state==='suspended')await ac.resume();if(audio.paused){await audio.play();play.textContent='Ⅱ PAUSE';status.textContent='LIVE · 声音正在显形'}else{audio.pause();play.textContent='▶ PLAY';status.textContent='PAUSED · 余波仍在扩散'}}play.onclick=()=>toggle().catch(e=>status.textContent='ERROR · '+e.message);select.onchange=()=>{const was=!audio.paused;audio.src=select.value;audio.load();if(was)toggle()};seek.oninput=()=>{if(audio.duration)audio.currentTime=audio.duration*seek.value/1000};document.getElementById('full').onclick=()=>stage.requestFullscreen?.();stage.ondblclick=()=>stage.requestFullscreen?.();addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();toggle()}});audio.onerror=()=>status.textContent='ERROR · 音频加载失败';requestAnimationFrame(frame);
</script></body></html>
""".replace("__TRACKS__", tracks_json)
    components.html(fountain, height=660, scrolling=False)


def render_fountain(track_map):
    tracks_json = json.dumps(track_map, ensure_ascii=False)
    fountain = r"""
<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:#020611;color:#eafaff;font-family:Inter,system-ui,sans-serif}
.stage{position:relative;height:640px;border:1px solid rgba(110,212,255,.18);border-radius:22px;overflow:hidden;background:#020611;box-shadow:inset 0 0 100px #000,0 25px 70px rgba(0,0,0,.38)}
canvas{position:absolute;inset:0;width:100%;height:100%}.hud{position:absolute;inset:18px 18px auto;z-index:3;display:flex;gap:10px;align-items:center;padding:10px 12px;border:1px solid rgba(160,225,255,.16);border-radius:15px;background:rgba(4,11,25,.58);backdrop-filter:blur(18px)}
select,button{height:38px;border-radius:10px;border:1px solid rgba(130,210,255,.22);background:rgba(16,29,50,.82);color:#e9f9ff;padding:0 13px;outline:none}select{min-width:260px}button{cursor:pointer;font-weight:700}button:hover{border-color:#60e8ff;box-shadow:0 0 22px rgba(70,220,255,.18)}
.status{font-size:12px;color:#87a8bc;margin-left:auto}.meters{position:absolute;z-index:3;left:20px;bottom:19px;display:flex;gap:16px;padding:9px 12px;border-radius:12px;background:rgba(5,10,22,.45);backdrop-filter:blur(12px);font-size:10px;letter-spacing:.12em;color:#88aabd}.meter b{display:block;color:#ecfbff;font-size:13px;letter-spacing:0}.hint{position:absolute;right:22px;bottom:22px;z-index:3;color:#7899ad;font-size:11px}.seek{width:130px;accent-color:#5be8ff}
.view-tag{position:absolute;z-index:2;top:88px;left:22px;font-size:10px;letter-spacing:.2em;color:rgba(177,229,255,.55);writing-mode:vertical-rl}
@media(max-width:700px){.stage{height:560px}.hud{flex-wrap:wrap}select{min-width:180px;max-width:100%}.status{display:none}.hint,.view-tag{display:none}}
</style></head><body><div class="stage" id="stage"><canvas id="c"></canvas><div class="hud"><select id="track"></select><button id="play">▶ PLAY</button><input class="seek" id="seek" type="range" min="0" max="1000" value="0"><button id="full">⛶</button><span class="status" id="status">READY · 等待潮汐苏醒</span></div><div class="view-tag">FRONTAL TIDE FIELD</div><div class="meters"><div class="meter">潮汐<b id="bass">00</b></div><div class="meter">浪形<b id="mid">00</b></div><div class="meter">水雾<b id="air">00</b></div></div><div class="hint">SPACE 播放 / 双击进入全屏</div><audio id="audio" crossorigin="anonymous"></audio></div>
<script>
const tracks=__TRACKS__,stage=document.getElementById('stage'),canvas=document.getElementById('c'),ctx=canvas.getContext('2d'),audio=document.getElementById('audio'),select=document.getElementById('track'),play=document.getElementById('play'),seek=document.getElementById('seek'),status=document.getElementById('status');
Object.entries(tracks).forEach(([name,url])=>{const o=document.createElement('option');o.textContent=name;o.value=url;select.appendChild(o)});audio.src=select.value;
let ac,analyser,freq,timeData,W=0,H=0,dpr=1,droplets=[],surges=[],stars=[],bassEMA=.06,lastBeat=0,hue=190;
function resize(){const r=stage.getBoundingClientRect();dpr=Math.min(devicePixelRatio||1,2);W=r.width;H=r.height;canvas.width=W*dpr;canvas.height=H*dpr;ctx.setTransform(dpr,0,0,dpr,0,0);stars=Array.from({length:95},()=>({x:Math.random()*W,y:75+Math.random()*H*.32,a:Math.random()*.55+.1,s:Math.random()*1.25+.25,p:Math.random()*6.28}))}addEventListener('resize',resize);resize();
function init(){if(ac)return;ac=new(AudioContext||webkitAudioContext)();analyser=ac.createAnalyser();analyser.fftSize=1024;analyser.smoothingTimeConstant=.8;freq=new Uint8Array(analyser.frequencyBinCount);timeData=new Uint8Array(analyser.fftSize);const src=ac.createMediaElementSource(audio);src.connect(analyser);analyser.connect(ac.destination)}
function avg(a,b){let s=0;for(let i=a;i<b;i++)s+=freq[i]||0;return s/Math.max(1,b-a)/255}
function spawnSpray(power,air){const horizon=H*.47,count=Math.floor(10+power*34+air*24);for(let i=0;i<count;i++){const spread=W*(.08+power*.24),x=W*.5+(Math.random()-.5)*spread,sp=1.5+Math.random()*(3+power*6);droplets.push({x,y:horizon+4,vx:(Math.random()-.5)*(1.2+air*4),vy:-sp,life:1,size:.5+Math.random()*2.2,h:hue+Math.random()*45-20})}if(droplets.length>520)droplets.splice(0,droplets.length-520)}
function drawSky(t,energy,air){const horizon=H*.47,sky=ctx.createLinearGradient(0,0,0,horizon+15);sky.addColorStop(0,'#020611');sky.addColorStop(.48,`hsla(${hue+36},58%,13%,1)`);sky.addColorStop(1,`hsla(${hue-8},72%,27%,1)`);ctx.fillStyle=sky;ctx.fillRect(0,0,W,horizon+15);for(const s of stars){const twinkle=s.a*(.55+.45*Math.sin(t*.0018+s.p));ctx.fillStyle=`rgba(190,237,255,${twinkle*(.5+air)})`;ctx.beginPath();ctx.arc(s.x,s.y,s.s*(1+air),0,7);ctx.fill()}ctx.save();ctx.globalCompositeOperation='screen';for(let ribbon=0;ribbon<3;ribbon++){ctx.beginPath();for(let x=-30;x<=W+30;x+=18){const y=H*(.22+ribbon*.045)+Math.sin(x*.009+t*.00035*(ribbon+1)+ribbon)*H*(.018+energy*.025);x<0?ctx.moveTo(x,y):ctx.lineTo(x,y)}ctx.strokeStyle=`hsla(${hue+45+ribbon*28},90%,63%,${.035+energy*.13})`;ctx.lineWidth=24+ribbon*11;ctx.shadowBlur=35;ctx.shadowColor=ctx.strokeStyle;ctx.stroke()}ctx.restore();const glow=ctx.createLinearGradient(0,horizon-30,0,horizon+35);glow.addColorStop(0,'rgba(80,220,255,0)');glow.addColorStop(.52,`hsla(${hue},100%,75%,${.2+energy*.32})`);glow.addColorStop(1,'rgba(40,130,200,0)');ctx.fillStyle=glow;ctx.fillRect(0,horizon-35,W,75)}
function wavePoint(x,layer,t,bass,mid){const horizon=H*.47,p=(layer+1)/8,base=horizon+(H-horizon)*Math.pow(p,1.55),bin=Math.min(freq.length-1,Math.floor((x/W)*150+layer*5)),f=(freq[bin]||0)/255,near=.22+p*.95,amp=2+p*p*(11+bass*34)+mid*9;return base+Math.sin(x*(.014-p*.006)-t*.0011*(.35+p*1.8)+layer*.9)*amp+Math.sin(x*.031+t*.0007+layer)*amp*.28+(f-mid)*12*near}
function drawSea(t,bass,mid,air){const horizon=H*.47,sea=ctx.createLinearGradient(0,horizon,0,H);sea.addColorStop(0,`hsla(${hue+8},78%,17%,1)`);sea.addColorStop(.55,`hsla(${hue-15},82%,9%,1)`);sea.addColorStop(1,'#02050c');ctx.fillStyle=sea;ctx.fillRect(0,horizon,W,H-horizon);for(let layer=0;layer<8;layer++){const p=(layer+1)/8;ctx.beginPath();for(let x=-8;x<=W+8;x+=7){const y=wavePoint(x,layer,t,bass,mid);x<0?ctx.moveTo(x,y):ctx.lineTo(x,y)}ctx.lineTo(W+8,H+5);ctx.lineTo(-8,H+5);ctx.closePath();const fill=ctx.createLinearGradient(0,horizon,0,H);fill.addColorStop(0,`hsla(${hue+layer*4},92%,42%,${.018+p*.025+mid*.035})`);fill.addColorStop(1,`hsla(${hue-25},78%,7%,${.14+p*.06})`);ctx.fillStyle=fill;ctx.fill();ctx.beginPath();for(let x=-8;x<=W+8;x+=7){const y=wavePoint(x,layer,t,bass,mid);x<0?ctx.moveTo(x,y):ctx.lineTo(x,y)}ctx.strokeStyle=`hsla(${hue+16+layer*4},100%,${64+air*17}%,${.10+p*.17+mid*.25})`;ctx.lineWidth=.7+p*1.45;ctx.shadowBlur=4+p*13+air*14;ctx.shadowColor=`hsla(${hue+20},100%,68%,.55)`;ctx.stroke();ctx.shadowBlur=0}}
function drawHorizonJets(t,bass,mid,air){const horizon=H*.47,count=46;ctx.save();ctx.globalCompositeOperation='screen';for(let i=0;i<count;i++){const x=(i+.5)/count*W,bin=5+Math.floor(i/count*125),v=(freq[bin]||0)/255,center=1-Math.abs(i-count/2)/(count/2),height=5+v*(32+mid*70)+bass*34*center,lean=Math.sin(i*1.7+t*.0012)*height*.12;ctx.beginPath();ctx.moveTo(x,horizon+3);ctx.quadraticCurveTo(x+lean,height>45?horizon-height:horizon-height*.8,x+lean*.35,horizon+2);ctx.strokeStyle=`hsla(${hue+i*.9},100%,${67+v*20}%,${.08+v*.62})`;ctx.lineWidth=.7+v*2.1;ctx.shadowBlur=7+v*20;ctx.shadowColor=ctx.strokeStyle;ctx.stroke()}ctx.restore();if(timeData){ctx.beginPath();for(let x=0;x<=W;x+=4){const i=Math.floor(x/W*(timeData.length-1)),y=horizon+(timeData[i]-128)/128*(3+mid*9);x?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.strokeStyle=`hsla(${hue+48},100%,85%,${.3+air*.55})`;ctx.lineWidth=1.15;ctx.shadowBlur=13;ctx.shadowColor=ctx.strokeStyle;ctx.stroke();ctx.shadowBlur=0}}
function drawSurges(bass){for(let i=surges.length-1;i>=0;i--){const s=surges[i];s.life-=.012;s.progress+=.011+s.power*.008;const e=1-Math.pow(1-Math.min(1,s.progress),2),y=H*.47+e*(H*.48),half=W*(.08+e*.58),lift=8+e*32;ctx.beginPath();ctx.moveTo(W/2-half,y+lift);ctx.quadraticCurveTo(W/2,y-lift*(.5+s.power),W/2+half,y+lift);ctx.strokeStyle=`hsla(${hue+18},100%,78%,${Math.max(0,s.life)*(.25+s.power*.55)})`;ctx.lineWidth=1.5+s.power*5*(1-e*.55);ctx.shadowBlur=18+s.power*28;ctx.shadowColor=ctx.strokeStyle;ctx.stroke();ctx.shadowBlur=0;if(s.life<=0||s.progress>=1.05)surges.splice(i,1)}}
function drawDroplets(){ctx.save();ctx.globalCompositeOperation='screen';for(let i=droplets.length-1;i>=0;i--){const p=droplets[i];p.x+=p.vx;p.y+=p.vy;p.vy+=.075;p.vx*=.995;p.life-=.012;ctx.fillStyle=`hsla(${p.h},100%,82%,${Math.max(0,p.life)})`;ctx.shadowBlur=9;ctx.shadowColor=ctx.fillStyle;ctx.beginPath();ctx.ellipse(p.x,p.y,p.size*.55,p.size*(1.2+Math.abs(p.vy)*.1),0,0,7);ctx.fill();if(p.life<=0||p.y>H)droplets.splice(i,1)}ctx.restore();ctx.shadowBlur=0}
function frame(t){requestAnimationFrame(frame);const live=analyser&&!audio.paused;if(live){analyser.getByteFrequencyData(freq);analyser.getByteTimeDomainData(timeData)}else{if(!freq)freq=new Uint8Array(512);if(!timeData)timeData=new Uint8Array(1024);freq.fill(7);timeData.fill(128)}const bass=live?avg(1,22):.025,mid=live?avg(22,150):.02,air=live?avg(150,420):.015,energy=(bass*1.45+mid+air*.6)/3;hue=184+mid*54+air*34;bassEMA=bassEMA*.94+bass*.06;if(live&&bass>bassEMA*1.27&&bass>.17&&t-lastBeat>180){lastBeat=t;surges.push({life:1,progress:0,power:bass});spawnSpray(bass,air)}ctx.clearRect(0,0,W,H);drawSky(t,energy,air);drawSea(t,bass,mid,air);drawSurges(bass);drawHorizonJets(t,bass,mid,air);drawDroplets();document.getElementById('bass').textContent=String(Math.round(bass*99)).padStart(2,'0');document.getElementById('mid').textContent=String(Math.round(mid*99)).padStart(2,'0');document.getElementById('air').textContent=String(Math.round(air*99)).padStart(2,'0');if(audio.duration)seek.value=audio.currentTime/audio.duration*1000}
async function toggle(){init();if(ac.state==='suspended')await ac.resume();if(audio.paused){await audio.play();play.textContent='Ⅱ PAUSE';status.textContent='LIVE · 潮汐正在逼近'}else{audio.pause();play.textContent='▶ PLAY';status.textContent='PAUSED · 海面保留余波'}}play.onclick=()=>toggle().catch(e=>status.textContent='ERROR · '+e.message);select.onchange=async()=>{const was=!audio.paused;audio.pause();audio.src=select.value;audio.load();if(was){try{await toggle()}catch(e){status.textContent='ERROR · '+e.message}}};seek.oninput=()=>{if(audio.duration)audio.currentTime=audio.duration*seek.value/1000};document.getElementById('full').onclick=()=>stage.requestFullscreen?.();stage.ondblclick=()=>stage.requestFullscreen?.();addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();toggle()}});audio.onerror=()=>status.textContent='ERROR · 音频加载失败';requestAnimationFrame(frame);
</script></body></html>
""".replace("__TRACKS__", tracks_json)
    components.html(fountain, height=660, scrolling=False)


def render_score(track, url):
    safe_id = "score-" + "".join(ch if ch.isalnum() else "-" for ch in track)
    html = r"""<!doctype html><html><head><meta charset="utf-8"><script src="https://cdn.jsdelivr.net/npm/opensheetmusicdisplay@1.8.8/build/opensheetmusicdisplay.min.js"></script><style>body{margin:0;padding:18px;background:#fff;font-family:system-ui}#ROOT{min-height:650px}</style></head><body><div id="ROOT"></div><script>const osmd=new opensheetmusicdisplay.OpenSheetMusicDisplay("ROOT",{autoResize:true,backend:"svg",drawTitle:true});fetch("URL").then(r=>{if(!r.ok)throw Error(r.status);return r.text()}).then(x=>osmd.load(x)).then(()=>osmd.render()).catch(e=>document.getElementById("ROOT").innerHTML='<p style="color:#b91c1c">乐谱加载失败：'+e+'</p>');</script></body></html>""".replace(
        "ROOT", safe_id).replace("URL", url)
    components.html(html, height=760, scrolling=True)


st.markdown(
    """<section class="hero"><div class="hero-kicker">AUDIO → STEMS → SCORE</div><h1>Audio2Sheet AI 音乐工作台</h1><p>把混音拆成可听见的声部，把频谱变成可感知的空间，再把旋律整理成可演奏的乐谱。</p></section>""",
    unsafe_allow_html=True)

has_stems = bool(st.session_state.separated_tracks)
has_scores = bool(st.session_state.transcription_results)
phase = 3 if has_scores else 2 if has_stems else 1
st.markdown(
    f"""<div class="flow"><div class="flow-card {'active' if phase == 1 else ''}"><b>01</b> 上传与分离</div><div class="flow-card {'active' if phase == 2 else ''}"><b>02</b> 试听与感知</div><div class="flow-card {'active' if phase == 3 else ''}"><b>03</b> 转谱与导出</div></div>""",
    unsafe_allow_html=True)

scenario_options = {
    "HTDemucs FT · 均衡高质量": {"engine": "demucs", "model": "htdemucs_ft", "desc": "四轨精调模型，适合大多数歌曲。"},
    "HTDemucs 6S · 钢琴/吉他": {"engine": "demucs", "model": "htdemucs_6s",
                                "desc": "额外输出 piano 与 guitar，钢琴可能存在串音。"},
    "BS-RoFormer SW · 高质量六轨": {"engine": "bs_roformer", "model": "bs_roformer_6s",
                                    "desc": "高质量六轨模型，CPU 推理较慢。"},
    "BS-RoFormer 53S · 实验性乐器分离": {"engine": "bs_roformer", "model": "bs_roformer_53s",
                                         "desc": "需要约 16GB NVIDIA 显存；CPU 默认禁止。"},
    "Spleeter 5S · CPU 极速": {"engine": "spleeter", "model": "5stems", "desc": "速度优先，适合无显卡快速预览。"},
}

with st.sidebar:
    st.markdown("### 控制台")
    selected_scenario = st.selectbox("分离方案", list(scenario_options), index=0)
    cfg = scenario_options[selected_scenario]
    st.caption(cfg["desc"])
    transcription_engine = st.selectbox("转谱模型", ["basic_pitch", "yourmt3"], format_func=lambda
        x: "Basic Pitch · 单音轨" if x == "basic_pitch" else "YourMT3 · 多乐器混音")
    adapt_to_violin = st.toggle("改编为小提琴谱", value=False)
    with st.expander("高级识别参数", expanded=False):
        try:
            params_schema = api_json("GET", "/api/transcribe/default-settings?lang=zh")["data"]
        except Exception:
            params_schema = [
                {"key": "onset_threshold", "display_name": "起始音阈值", "ui_type": "slider", "value": .3, "min": 0.,
                 "max": 1., "step": .05},
                {"key": "frame_threshold", "display_name": "持续音阈值", "ui_type": "slider", "value": .25, "min": 0.,
                 "max": 1., "step": .05},
                {"key": "minimum_note_length", "display_name": "最短音符(ms)", "ui_type": "input_number", "value": 100,
                 "min": 0, "max": 1000, "step": 10},
                {"key": "auto_transpose", "display_name": "自动音域适配", "ui_type": "switch", "value": True},
            ]
        submitted_params = {}
        for p in params_schema:
            if p["ui_type"] == "slider":
                submitted_params[p["key"]] = st.slider(p["display_name"], p["min"], p["max"], p["value"], p["step"])
            elif p["ui_type"] == "input_number":
                submitted_params[p["key"]] = st.number_input(p["display_name"], p["min"], p["max"], p["value"],
                                                             p["step"])
            else:
                submitted_params[p["key"]] = st.checkbox(p["display_name"], p["value"],
                                                         disabled=p["key"] == "auto_transpose" and not adapt_to_violin)

m1, m2, m3, m4 = st.columns(4)
m1.metric("项目状态", "乐谱已生成" if has_scores else "分轨就绪" if has_stems else "等待音频")
m2.metric("可用声部", len(st.session_state.separated_tracks))
m3.metric("已生成乐谱", len(st.session_state.transcription_results))
m4.metric("转谱引擎", "YourMT3" if transcription_engine == "yourmt3" else "Basic Pitch")

tab_stems, tab_visual, tab_score = st.tabs(["◉ 分离与试听", "✦ 沉浸音乐喷泉", "𝄞 转谱与乐谱"])

with tab_stems:
    left, right = st.columns([1.15, .85], gap="large")
    with left:
        st.subheader("导入混音")
        uploaded = st.file_uploader("拖入 WAV 或 MP3", type=["wav", "mp3"], label_visibility="collapsed")
        st.caption(f"当前方案 · {selected_scenario}")
        if st.button("开始 AI 声部分离", type="primary", use_container_width=True, disabled=uploaded is None):
            st.session_state.transcription_results = {}
            try:
                result = api_json("POST", "/api/audio/separate",
                                  files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
                                  data={"engine_name": cfg["engine"], "model_name": cfg["model"]})
                st.session_state.sep_task_id = result["task_id"]
                state = wait_for_task("separate", result["task_id"], cfg["model"])
                st.session_state.separated_tracks = state["output_tracks"]
                st.session_state.original_audio_url = BACKEND_URL + state["original_audio"]
                st.success("声部分离完成")
                st.rerun()
            except Exception as exc:
                st.error(f"分离失败：{exc}")
    with right:
        st.subheader("当前项目")
        if has_stems:
            st.audio(st.session_state.original_audio_url)
            st.caption(f"任务 ID · {st.session_state.sep_task_id}")
            if st.button("删除当前项目", use_container_width=True):
                try:
                    api_json("DELETE", f"/api/audio/projects/{st.session_state.sep_task_id}")
                    for k, v in {"sep_task_id": None, "separated_tracks": {}, "transcription_results": {},
                                 "original_audio_url": None}.items(): st.session_state[k] = v
                    st.rerun()
                except Exception as exc:
                    st.error(f"删除失败：{exc}")
        else:
            render_empty("还没有活动项目", "上传音频后，原曲和分离结果会集中显示在这里。")
    if has_stems:
        st.divider();
        st.subheader("Stem 试听台")
        stems = list(st.session_state.separated_tracks)
        cols = st.columns(min(3, len(stems)))
        for i, stem in enumerate(stems):
            with cols[i % len(cols)]:
                with st.container(border=True):
                    st.markdown(f"**{stem.upper()}**")
                    st.audio(BACKEND_URL + st.session_state.separated_tracks[stem], format="audio/wav")

with tab_visual:
    if has_stems:
        st.subheader("通感场 · 看见声音的重量、质地与空气")
        st.caption("低频驱动冲击波与粒子爆发，中频改变水膜形态，高频点亮空间尘埃。支持空格播放与双击全屏。")
        tracks = {"原始混音": st.session_state.original_audio_url}
        tracks.update(
            {f"{s.upper()} · 独立声部": BACKEND_URL + u for s, u in st.session_state.separated_tracks.items()})
        render_fountain(tracks)
    else:
        render_empty("等待声波注入", "完成一次音源分离后，这里会打开沉浸式音乐喷泉。", "✦")

with tab_score:
    if not has_stems:
        render_empty("尚无可转录音轨", "请先在“分离与试听”中完成音源分离。", "𝄞")
    else:
        stems = list(st.session_state.separated_tracks)
        choices = (["original_mix"] + stems) if transcription_engine == "yourmt3" else stems
        c1, c2 = st.columns([1.25, .75], gap="large")
        with c1:
            selected_track = st.selectbox("转录来源", choices, format_func=lambda
                x: "原始混音 · YourMT3 多乐器识别" if x == "original_mix" else x.upper())
        with c2:
            st.markdown('<div class="muted">输出策略</div>', unsafe_allow_html=True)
            st.write("小提琴单声部改编" if adapt_to_violin else "保留目标乐器结构")
        label = "生成小提琴改编谱" if adapt_to_violin else "开始 AI 转谱"
        if st.button(label, type="primary", use_container_width=True):
            payload = {"parent_task_id": st.session_state.sep_task_id, "track_name": selected_track,
                       "adapt_to_violin": adapt_to_violin, "transcription_engine": transcription_engine,
                       "use_original_mix": selected_track == "original_mix", **submitted_params}
            try:
                task = api_json("POST", "/api/audio/transcribe", json=payload)["task_id"]
                state = wait_for_task("transcribe", task)
                st.session_state.transcription_results[selected_track] = BACKEND_URL + state["output_files"]["musicxml"]
                st.success("乐谱已生成")
                st.rerun()
            except Exception as exc:
                st.error(f"转谱失败：{exc}")
        if st.session_state.transcription_results:
            st.divider();
            st.subheader("乐谱画廊")
            names = list(st.session_state.transcription_results)
            score_tabs = st.tabs([name.upper() for name in names])
            for pane, name in zip(score_tabs, names):
                with pane:
                    url = st.session_state.transcription_results[name]
                    st.link_button("下载 MusicXML", url)
                    render_score(name, url)
        else:
            st.markdown("<br>", unsafe_allow_html=True)
            render_empty("乐谱画布尚未点亮", "选择音轨与模型后开始转谱，结果会在当前页签直接展开。", "𝄞")
