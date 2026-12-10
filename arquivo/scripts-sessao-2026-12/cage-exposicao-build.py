import json

d = json.load(open("/home/claude/work/pudding/data.json"))
g = json.load(open("heat_grey.json"))
DATA = json.dumps({k: v for k, v in d.items() if k in ("wave_be", "wave_ai", "lufs_be", "lufs_ai", "events")})

html = r"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Remasterizando o silêncio com IA</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Crimson+Text:ital@0;1&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--wall:#ffffff;--ink:#151515;--mid:#6b6862;--rule:#cfcbc2;--ia:#d8341c}
*{box-sizing:border-box;margin:0;padding:0}
body{max-width:560px;margin:0 auto;background:var(--wall);color:var(--ink);font-family:'Inter',sans-serif;-webkit-font-smoothing:antialiased}
section{padding:44px 24px 40px;position:relative}
html{background:var(--wall)}
button.ag{background:none;cursor:pointer;font-family:inherit;color:inherit}
.mini{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.mini button{font:600 12px Inter,sans-serif;letter-spacing:.04em;border:1px solid var(--ink);color:var(--ink);background:none;border-radius:999px;padding:6px 12px;min-height:32px;cursor:pointer}
.mini button i{font-style:normal;display:inline-block;width:1.4em}
.mini button.ia{border-color:var(--ia);color:var(--ia)}
.mini button.on{background:var(--ink);color:#fff}
.mini button.ia.on{background:var(--ia);color:#fff}
.ag.on b{background:var(--ia)}
.ag .tm{font-weight:400;color:var(--mid);min-width:2.6em}
.ag{padding:6px 12px 6px 8px !important}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}
.tags span{font-size:11.5px;letter-spacing:.02em;color:var(--mid);border:1px solid var(--rule);border-radius:999px;padding:3px 10px}
.listen{margin-top:18px;padding-top:10px;border-top:1px solid var(--rule)}
.room{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:var(--mid);display:flex;justify-content:space-between;border-top:1px solid var(--ink);padding-top:10px}
h1{font-family:'Inter';font-weight:600;font-size:40px;line-height:1.04;letter-spacing:-.025em}
h2{font-family:'Inter';font-weight:600;font-size:27px;line-height:1.12;letter-spacing:-.015em;margin-top:28px}
.wt{font-size:15.5px;line-height:1.6;margin-top:16px;color:#26241f}
.wt+.wt{margin-top:12px}
.label{border-left:1px solid var(--ink);padding:2px 0 2px 12px;margin-top:18px;font-size:12.5px;line-height:1.5;color:#2c2a26}
.label .who{font-weight:600;color:var(--ink)}
.label .ttl{font-family:'Crimson Text';font-style:italic;font-size:17px;color:var(--ink)}
.label .cat{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--mid);margin-top:4px}
.ag{display:inline-flex;align-items:center;gap:6px;font-size:11px;font-weight:600;letter-spacing:.06em;border:1px solid var(--ink);border-radius:999px;padding:3px 9px 3px 7px;margin-top:8px}
.ag b{display:inline-flex;width:14px;height:14px;border-radius:50%;background:var(--ink);color:var(--wall);font-size:8px;align-items:center;justify-content:center}
.plinth{background:#fff;padding:18px 14px 14px;margin-top:22px;border:1px solid var(--rule)}
.small{font-size:11px;color:var(--mid);letter-spacing:.02em}
.plan{margin-top:26px;border:1px solid var(--ink)}
.plan div{display:flex;justify-content:space-between;align-items:baseline;padding:10px 12px;border-top:1px solid var(--ink);font-size:14px}
.plan div:first-child{border-top:none}
.plan span{font-size:11px;letter-spacing:.1em;color:var(--mid);text-transform:uppercase}
</style></head><body>

<section id="s1">
  <h1 style="margin-top:24px">Remasterizando o silêncio com IA</h1>
  <div class="tags"><span>John Cage</span><span>Filarmônica de Berlim</span><span>IA</span><span>Suno</span></div>
  <p class="wt" style="margin-top:28px">Há um vídeo no YouTube da Filarmônica de Berlim tocando <i>4'33"</i>, de John Cage, em 31 de outubro de 2020, dias antes de a sala fechar por causa da pandemia. Durante a peça ninguém toca nada; o que fica gravado é o som da sala.</p>
  <p class="wt">Eu peguei essa gravação, coloquei no Suno e pedi um remaster (com a opção "Subtle"). Nesta página estão algumas comparações entre o original e a versão do Suno, com comentários do Claude sobre o que mudou.</p>
  <p class="wt">Dá para ouvir tudo pelos botões. Use fones e ajuste o volume uma vez só: a diferença de volume entre as duas versões é uma das coisas comparadas aqui.</p>
</section>

<section id="s2">
  <div class="room"><span>1</span></div>
  <h2>As duas gravações</h2>
  <p class="wt">Mesma duração, mesmas pausas, mesmos aplausos. O que muda é o som.</p>
  <div class="plinth">
    <svg id="wb" viewBox="0 0 356 40" width="100%"></svg>
    <div class="small" style="margin:4px 0 12px">Original</div>
    <svg id="wa" viewBox="0 0 356 40" width="100%"></svg>
    <div class="small" style="margin-top:4px;color:var(--ia)">Suno</div>
  </div>
  <div class="label">
    <div class="who">Original</div>
    <div>Filarmônica de Berlim, regência de Kirill Petrenko, 31/10/2020. Áudio do vídeo (MP3), 3'42".</div>
    <button class="ag" data-file="audio/berlim.mp3"><b>▶</b>Ouvir <span class="tm"></span></button>
  </div>
  <div class="label" style="border-color:var(--ia)">
    <div class="who">Remaster</div>
    <div>Suno, 2026. 3'42".</div>
    <button class="ag" data-file="audio/ia.mp3"><b>▶</b>Ouvir <span class="tm"></span></button>
  </div>
  <p class="wt" style="margin-top:22px">A peça se chama <i>4'33"</i>, mas nesta apresentação o silêncio dura 3'19".</p>
</section>

<section id="s3">
  <div class="room"><span>2</span></div>
  <h2>Volume</h2>
  <p class="wt">A versão do Suno ficou bem mais alta. No silêncio, a diferença é de 13 LU. LU é a unidade de volume percebido, e como regra prática 10 a mais já soa mais ou menos como o dobro. Nos aplausos, a diferença é de 7 LU.</p>
  <div class="plinth">
    <svg id="lufs" viewBox="0 0 356 230" width="100%"></svg>
    <div class="small" style="margin-top:6px">Volume percebido ao longo da gravação. Preto: original. <span style="color:var(--ia)">Vermelho: Suno.</span></div>
  </div>
  <div class="listen"><div class="small">Ouça o silêncio · 1'40"–1'50"</div><div class="mini"><button data-file="audio/silencio-berlim.mp3"><i>▶</i> Original</button><button class="ia" data-file="audio/silencio-ia.mp3"><i>▶</i> Suno</button></div></div>
  <div class="listen"><div class="small">Ouça o fim do silêncio e o começo dos aplausos · 3'23"–3'35"</div><div class="mini"><button data-file="audio/aplausos-berlim.mp3"><i>▶</i> Original</button><button class="ia" data-file="audio/aplausos-ia.mp3"><i>▶</i> Suno</button></div></div>
  <p class="small" style="margin-top:18px">Medição: padrão ITU-R BS.1770, de 10 s a 205 s. Original −54,0 LUFS; Suno −40,7 LUFS.</p>
</section>

<section id="s4">
  <div class="room"><span>3</span></div>
  <h2>Barulhinhos</h2>
  <p class="wt">Mesmo sem ninguém tocar, uma sala de concerto faz barulho: estalos, cliques, alguém se mexendo. Comparei três momentos. Alguns sons do original sumiram no remaster, e apareceram outros que não estavam lá.</p>
  <p class="wt">Cada gráfico mostra 0,7 s em volta do momento, e cada barra é o quanto o som se destaca do fundo. O áudio tem 3 s, com o momento no meio.</p>
  <div id="frags"></div>
</section>

<section id="s5">
  <div class="room"><span>4</span></div>
  <h2>Agudos</h2>
  <p class="wt">Aqui o Suno acrescentou uma coisa que faltava no original.</p>
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:22px">
    <div><div style="background:#fff;padding:8px;border:1px solid var(--rule)"><img src="img/espectro-berlim.png" alt="Espectrograma do original, de 1 a 2 minutos" style="width:100%;display:block"></div>
      <div class="small" style="margin-top:6px">Original</div></div>
    <div><div style="background:#fff;padding:8px;border:1px solid var(--rule)"><img src="img/espectro-ia.png" alt="Espectrograma da versão do Suno, de 1 a 2 minutos" style="width:100%;display:block"></div>
      <div class="small" style="margin-top:6px;color:var(--ia)">Suno</div></div>
  </div>
  <p class="small" style="margin-top:8px">De 1'00" a 2'00". Grave embaixo, agudo em cima; quanto mais escuro, mais som.</p>
  <p class="wt" style="margin-top:20px">As partes brancas no original são agudos que o MP3 jogou fora para economizar espaço, em 47% do trecho de silêncio. A versão do Suno tem som em toda essa faixa, até 20 kHz.</p>
  <div class="listen"><div class="small">Ouça só os agudos: acima de 7,5 kHz, de 1'00" a 1'15", com o mesmo aumento de volume nas duas</div><div class="mini"><button data-file="audio/agudos-berlim.mp3"><i>▶</i> Original</button><button class="ia" data-file="audio/agudos-ia.mp3"><i>▶</i> Suno</button></div></div>
  <p class="wt">O Suno recebeu exatamente este MP3. Então esses agudos não vieram de uma cópia melhor: onde o arquivo não tinha nada, o Suno criou som.</p>
  <p class="small" style="margin-top:28px;border-top:1px solid var(--rule);padding-top:10px">John Cage, <i>4'33"</i> (1952) © Edition Peters · Filarmônica de Berlim, Kirill Petrenko (2020) · Remaster: Suno · Comentários e análise: Claude (Anthropic) · Feito por [seu nome]</p>
</section>

<script>
const D = DATAJSON;
const NS='http://www.w3.org/2000/svg';
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);p.appendChild(e);return e}
function wave(id,arr,col){const s=document.getElementById(id),W=356,H=40,n=arr.length,step=2,m=Math.floor(n/step);
 for(let i=0;i<m;i++){const v=Math.max(arr[i*step],arr[i*step+1]||0),h=Math.max(.8,v*H);el('rect',{x:i*W/m,y:(H-h)/2,width:W/m*0.6,height:h,fill:col},s)}}
wave('wb',D.wave_be,'#151515');wave('wa',D.wave_ai,'#d8341c');
(()=>{const s=document.getElementById('lufs'),W=356,H=230,x0=28,y0=6,x1=W-4,y1=H-18;const X=t=>x0+(x1-x0)*t/223,Y=v=>y0+(y1-y0)*(-Math.max(v,-70))/70;
 for(const v of [0,-20,-40,-60]){el('line',{x1:x0,x2:x1,y1:Y(v),y2:Y(v),stroke:'#e6e2da'},s);el('text',{x:x0-5,y:Y(v)+3,'text-anchor':'end','font-family':'Inter','font-size':9,fill:'#6b6862'},s).textContent=v}
 const path=(arr,col)=>{el('path',{d:arr.filter(p=>p[0]>3).map((p,i)=>(i?'L':'M')+X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)).join(' '),fill:'none',stroke:col,'stroke-width':1.4},s)};
 path(D.lufs_be,'#151515');path(D.lufs_ai,'#d8341c');
 el('line',{x1:X(150),x2:X(150),y1:Y(-41.8),y2:Y(-53.2),stroke:'#151515','stroke-width':.8},s);
 el('text',{x:X(153),y:Y(-48.5),'font-family':'Inter','font-size':10,'font-weight':600,fill:'#151515'},s).textContent='+13 LU';
 for(const t of [0,60,120,180])el('text',{x:X(t),y:H-4,'font-family':'Inter','font-size':9,fill:'#6b6862','text-anchor':'middle'},s).textContent=Math.floor(t/60)+"'00\"";
})();
(()=>{const box=document.getElementById('frags');
 const items=[['57.05','','57,0 s','Um estalo bem claro no original, 14 dB acima do fundo. No Suno, ele se perde no chiado.','57'],
              ['94.95','','95,0 s','Nada no original. No Suno aparece um clique curtinho, de uns 10 milissegundos.','95'],
              ['52.87','','52,9 s','Quase nada no original. No Suno, um pico.','53']];
 items.forEach(([k,cat,t,txt,f],j)=>{const w=document.createElement('div');w.style.marginTop='20px';
  w.innerHTML=`<div style="display:flex;gap:12px;align-items:stretch"><div style="background:#fff;padding:8px;flex:0 0 150px;border:1px solid var(--rule)"><svg viewBox="0 0 150 90" width="100%"></svg></div><div class="label" style="margin-top:0;flex:1"><div class="ttl" style="font-size:16px">${t}</div><div>${txt}</div><div class="mini"><button data-file="audio/acidente-${f}-berlim.mp3"><i>▶</i> Original</button><button class="ia" data-file="audio/acidente-${f}-ia.mp3"><i>▶</i> Suno</button></div></div></div>`;
  box.appendChild(w);const s=w.querySelector('svg'),e=D.events[k],W=150,H=90,n=e.be.length,bw=W/n,half=H/2-4;
  [[e.be,'#151515',0],[e.ai,'#d8341c',H/2]].forEach(([arr,col,top])=>{const base=top+half+2;el('line',{x1:0,x2:W,y1:base,y2:base,stroke:'#e6e2da','stroke-width':.6},s);
   arr.forEach((v,i)=>{const h=Math.min(v,15)/15*half;el('rect',{x:i*bw,y:base-h,width:bw*0.75,height:h,fill:col},s)})})});})();

// Um player para a página toda: um botão toca, outro clique pausa; trocar de botão troca o som.
(()=>{const a=new Audio();a.preload='none';let cur=null;
 const fmt=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
 const set=(b,on,clear)=>{b.classList.toggle('on',on);const ic=b.querySelector('b,i');if(ic)ic.textContent=on?'❚❚':'▶';const t=b.querySelector('.tm');if(t&&clear)t.textContent=''};
 a.addEventListener('ended',()=>{if(cur)set(cur,false,true);cur=null});
 a.addEventListener('timeupdate',()=>{const t=cur&&cur.querySelector('.tm');if(t)t.textContent=fmt(a.currentTime)});
 document.addEventListener('click',ev=>{const b=ev.target.closest('button[data-file]');if(!b)return;
  if(cur===b){if(a.paused){a.play();set(b,true)}else{a.pause();set(b,false)}return}
  if(cur)set(cur,false,true);cur=b;a.src=b.dataset.file;set(b,true);
  a.play().catch(()=>{set(b,false,true);cur=null})});})();
</script></body></html>"""
html = html.replace("DATAJSON", DATA)
open("/home/claude/music-lab/estudos/o-que-a-ia-ouviu-no-silencio/index.html", "w").write(html)
print("ok")
