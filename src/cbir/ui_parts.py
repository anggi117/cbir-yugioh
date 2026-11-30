"""Potongan HTML untuk UI (murni, tanpa Streamlit): ikon subtipe Spell/Trap dan baris identitas kartu."""
import html
import json

E = html.escape

FRAME_COLOR = {
    "normal": "#e3b437", "effect": "#e58a3c", "ritual": "#4f7fe0", "fusion": "#9b5de5", "synchro": "#b8bfcc",
    "xyz": "#2c2d36", "link": "#1a64cf", "spell": "#1faa8b", "trap": "#c0398f", "token": "#9aa0ab", "skill": "#7a5cff",
}
ATTRIBUTE = {  # kanji & warna lencana atribut seperti di kartu
    "DARK": ("闇", "#6b2fa0"), "LIGHT": ("光", "#d9a400"), "EARTH": ("地", "#8a5a2b"), "WATER": ("水", "#2a7de1"),
    "FIRE": ("炎", "#bf3a20"), "WIND": ("風", "#2fa35a"), "DIVINE": ("神", "#c9a227"),
}

_S = 'viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
# Ikon subtipe Spell/Trap (sama seperti simbol kecil di kartu asli). "Normal" sengaja tanpa ikon.
SUBTYPE_ICON = {
    "Quick-Play": f'<svg {_S} fill="currentColor" stroke="none"><path d="M13.5 2 5 13.5h6L10 22l9-12h-6z"/></svg>',
    "Continuous": f'<svg {_S}><path d="M12 12c-1.8-3-3.3-4-5-4a4 4 0 1 0 0 8c1.7 0 3.2-1 5-4Zm0 0c1.8 3 3.3 4 5 4a4 4 0 1 0 0-8c-1.7 0-3.2 1-5 4Z"/></svg>',
    "Equip": f'<svg {_S} stroke-width="3.2"><path d="M12 4v16M4 12h16"/></svg>',
    "Field": f'<svg {_S} fill="currentColor" stroke="none"><path d="m12 2.5 2.4 7.1L21.5 12l-7.1 2.4L12 21.5l-2.4-7.1L2.5 12l7.1-2.4z"/></svg>',
    "Ritual": f'<svg {_S} fill="currentColor" stroke="none"><path d="M12 2.5c.6 3.2 4.6 4.7 4.6 9.3a4.6 4.6 0 0 1-9.2 0c0-1.9.9-3.1 1.8-4.2C10.2 6.4 11.7 5.2 12 2.5Z"/></svg>',
    "Counter": f'<svg {_S}><path d="M4 12a8 8 0 0 1 14-5.3M20 12a8 8 0 0 1-14 5.3"/><path d="m18.5 3 .2 3.9-3.9.2M5.5 21l-.2-3.9 3.9-.2"/></svg>',
}


def subtype_chip(kind: str, color: str) -> str:
    """Chip subtipe (ikon + nama) untuk Spell/Trap; string kosong bila Normal atau tidak dikenal."""
    icon = SUBTYPE_ICON.get(kind)
    if not icon:
        return ""
    return f'<span class="stype" style="--c:{color}"><i>{icon}</i>{E(kind)}</span>'


def facts_html(f: dict) -> str:
    """Baris identitas bergaya kartu: lencana atribut, level/rank/link, tipe, ATK/DEF."""
    if not f:
        return ""
    frame = (f.get("frameType") or "").split("_")[0]
    parts = []
    if frame in ("spell", "trap"):
        kanji, color = ("魔", FRAME_COLOR["spell"]) if frame == "spell" else ("罠", FRAME_COLOR["trap"])
        parts.append(f'<span class="attr" style="--c:{color}">{kanji}</span>')
        parts.append(f'<span class="tline">{"Spell Card" if frame == "spell" else "Trap Card"}</span>')
        parts.append(subtype_chip(f.get("race") or "", color))
        return f'<div class="facts">{"".join(parts)}</div>'
    kanji, color = ATTRIBUTE.get((f.get("attribute") or "").upper(), ("?", "#9aa0ab"))
    parts.append(f'<span class="attr" style="--c:{color}">{kanji}</span>')
    if frame == "link" and f.get("linkval"):
        parts.append(f'<span class="linkv">LINK-{int(f["linkval"])}</span>')
    elif f.get("level"):
        lv = int(f["level"])
        parts.append(f'<span class="lvl{" rank" if frame == "xyz" else ""}" title="{"Rank" if frame == "xyz" else "Level"} {lv}">'
                     f'{"★" * min(lv, 13)}</span>')
    kinds = [w for w in (f.get("type") or "").replace("Monster", "").split() if w]
    kinds = ["Xyz" if w == "XYZ" else w for w in kinds]
    parts.append(f'<span class="tline">[{E(" / ".join([f.get("race") or ""] + kinds))}]</span>')
    stats = []
    if f.get("atk") is not None:
        stats.append(f'<span><b>ATK</b>{int(f["atk"])}</span>')
    if f.get("def") is not None and frame != "link":
        stats.append(f'<span><b>DEF</b>{int(f["def"])}</span>')
    if stats:
        parts.append(f'<div class="ad">{"".join(stats)}</div>')
    return f'<div class="facts">{"".join(parts)}</div>'


# ---------------------------------------------------------------- karusel versi artwork
# Streamlit membuang <script> dari st.html, jadi skrip disuntikkan ke halaman utama lewat iframe kecil tak terlihat
# (components.html): iframe membuat <script> di dokumen induk sehingga skripnya tetap hidup walau iframe dibuang.
# Fungsinya: seret mouse + geser sentuh (scroll-snap), tombol panah, titik penanda, sinkron dengan pil versi di panel
# meta (menggeser gambar memilih versi, memilih versi memutar gambar), dan otomatis mengaktifkan karusel baru.
REFCAR_JS = r"""(function(){
 if(window.__refcar)return;
 var G=window.__refcar={};
 G.pills=function(card){var p=document.querySelector('div[class*="st-key-metapanel_'+card+'"]');
  return p?[].slice.call(p.querySelectorAll('[data-testid="stButtonGroup"] button')):[];};
 G.idx=function(t){return Math.round(t.scrollLeft/(t.clientWidth||1));};
 G.dots=function(c,k){var d=c.querySelectorAll('.dots i');for(var j=0;j<d.length;j++)d[j].className=j===k?'on':'';};
 G.go=function(c,k,smooth){var t=c.querySelector('.track');k=Math.max(0,Math.min(k,(+c.dataset.n)-1));
  t.style.scrollBehavior=smooth?'smooth':'auto';t.scrollTo({left:k*t.clientWidth});};
 G.commit=function(c){var k=G.idx(c.querySelector('.track'));if(String(k)===c.dataset.cur)return;
  c.dataset.cur=String(k);G.dots(c,k);var b=G.pills(c.dataset.card)[k];
  if(b&&b.getAttribute('aria-pressed')!=='true'&&b.getAttribute('aria-checked')!=='true')b.click();};
 G.init=function(c){
  if(c.dataset.ready)return;c.dataset.ready='1';
  var t=c.querySelector('.track'),start=+c.dataset.start||0,tries=0;
  c.dataset.cur=String(start);G.dots(c,start);
  (function place(){if(t.clientWidth>0||tries++>30){G.go(c,start,false);}else{requestAnimationFrame(place);}})();
  var timer;t.addEventListener('scroll',function(){clearTimeout(timer);timer=setTimeout(function(){G.commit(c);},140);});
  var down=false,x0=0,s0=0,dx=0;
  t.addEventListener('pointerdown',function(e){if(e.pointerType!=='mouse'||e.button!==0)return;down=true;x0=e.clientX;s0=t.scrollLeft;dx=0;
   t.style.scrollSnapType='none';t.style.scrollBehavior='auto';t.setPointerCapture(e.pointerId);t.classList.add('drag');});
  t.addEventListener('pointermove',function(e){if(!down)return;dx=e.clientX-x0;t.scrollLeft=s0-dx;});
  var end=function(){if(!down)return;down=false;t.classList.remove('drag');t.style.scrollSnapType='';
   var w=t.clientWidth||1,k=Math.round(s0/w);if(Math.abs(dx)>w*0.18)k+=dx<0?1:-1;G.go(c,k,true);};
  t.addEventListener('pointerup',end);t.addEventListener('pointercancel',end);
  var pv=c.querySelector('.nav.prev'),nx=c.querySelector('.nav.next');
  if(pv)pv.addEventListener('click',function(){G.go(c,G.idx(t)-1,true);});
  if(nx)nx.addEventListener('click',function(){G.go(c,G.idx(t)+1,true);});
 };
 G.scan=function(){var a=document.querySelectorAll('.refcar');for(var i=0;i<a.length;i++)G.init(a[i]);};
 document.addEventListener('click',function(e){
  var b=e.target.closest&&e.target.closest('div[class*="st-key-metapanel_"] [data-testid="stButtonGroup"] button');if(!b)return;
  var panel=b.closest('div[class*="st-key-metapanel_"]'),m=panel&&panel.className.match(/st-key-metapanel_(\d+)/);if(!m)return;
  var k=G.pills(m[1]).indexOf(b),c=document.querySelector('.refcar[data-card="'+m[1]+'"]');if(!c||k<0)return;
  c.dataset.cur=String(k);G.dots(c,k);G.go(c,k,true);},true);
 var pending;new MutationObserver(function(){clearTimeout(pending);pending=setTimeout(G.scan,60);})
  .observe(document.body,{childList:true,subtree:true});
 G.scan();
})();"""


def refcar_bootstrap() -> str:
    """HTML untuk components.html(height=0): menyuntikkan REFCAR_JS ke dokumen induk satu kali."""
    return ("<script>(function(){try{var P=window.parent,D=P.document;if(P.__refcar||D.getElementById('refcar-js'))return;"
            "var s=D.createElement('script');s.id='refcar-js';s.textContent=" + json.dumps(REFCAR_JS) + ";D.head.appendChild(s);}"
            "catch(e){}})();</script>")


# Pil "Hasil" melayang (mobile): tampil selama bagian hasil masih di bawah layar. Streamlit menggulir di wadah dalam,
# bukan window, jadi scroll didengarkan lewat capture di document. Auto-scroll hanya untuk pindaian yang baru selesai.
#
# PAGE_JS disuntikkan ke dokumen induk satu kali (seperti REFCAR_JS). Penangan klik TIDAK boleh dibuat dari iframe
# components.html: iframe itu diganti pada rerun berikutnya, dan penangan miliknya ikut mati (kartu tak bisa dipilih).
PAGE_JS = r"""(function(){
 if(window.__pagebind)return;window.__pagebind=1;
 var D=document;
 var hid=function(){var a=D.querySelectorAll('[data-testid="stIconMaterial"]:not([aria-hidden])');
  for(var i=0;i<a.length;i++)a[i].setAttribute('aria-hidden','true');};hid();
 var pick=function(e){var t=e.target.closest&&e.target.closest('[data-pick]');if(!t||t.classList.contains('sel'))return;
  var c=D.querySelector('.st-key-pk_'+t.getAttribute('data-pick'));if(!c)return;
  var b=c.querySelectorAll('[data-testid="stButtonGroup"] button')[+t.getAttribute('data-i')];if(b)b.click();};
 D.addEventListener('click',pick);
 D.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){var t=e.target.closest&&e.target.closest('[data-pick]');if(t){e.preventDefault();pick(e);}}});
 var upd=function(){var e=D.getElementById('hasil'),b=D.querySelector('.hasilpill');if(!e||!b)return;
  b.classList.toggle('gone',e.getBoundingClientRect().top<window.innerHeight*0.45);};
 var raf;D.addEventListener('scroll',function(){cancelAnimationFrame(raf);raf=requestAnimationFrame(upd);},true);
 new MutationObserver(function(){hid();cancelAnimationFrame(raf);raf=requestAnimationFrame(upd);}).observe(D.body,{childList:true,subtree:true});
})();"""

HASIL_JS = r"""(function(){
 var P=window.parent,D=P.document;
 if(!D.getElementById('page-js')){var s=D.createElement('script');s.id='page-js';s.textContent=%s;D.head.appendChild(s);}
 var go=%s;
 var tries=0;(function w(){var e=D.getElementById('hasil');
  if(!e){if(tries++<40)P.setTimeout(w,100);return;}
  if(go&&P.innerWidth<1200)P.setTimeout(function(){e.scrollIntoView({behavior:'smooth',block:'start'});},650);})();
})();"""


def hasil_bootstrap(scroll: bool, nonce: str = "") -> str:
    """HTML untuk components.html(height=0): pil 'Hasil' + (opsional) gulir otomatis ke hasil pindai."""
    js = HASIL_JS % (json.dumps(PAGE_JS), "true" if scroll else "false")
    return "<script>try{" + js + "}catch(e){}</script><!--" + nonce + "-->"


def scroll_top_html(nonce: str = "") -> str:
    """HTML for components.html(height=0): jump the main scroll area to the top (used when the page switches between landing and console).
    Runs twice (now and after the new layout settles) from the parent window so it survives the iframe being replaced."""
    return ("<script>try{var P=window.parent,f=function(){var m=P.document.querySelector('[data-testid=stMain]');if(m)m.scrollTo(0,0);};"
            "f();P.setTimeout(f,350);}catch(e){}</script><!--" + nonce + "-->")


def carousel_html(slides: list[tuple[str, str]], start: int, card: int) -> str:
    """Karusel gambar versi artwork. slides: [(url_gambar, label)]. Satu slide -> gambar biasa tanpa titik/panah."""
    n = len(slides)
    start = max(0, min(start, n - 1))
    many = n > 1
    body = "".join(f'<div class="slide"><img src="{E(src)}" alt="{E(label)}" draggable="false"></div>' for src, label in slides)
    nav = ('<button class="nav prev" aria-label="Previous">‹</button><button class="nav next" aria-label="Next">›</button>'
           if many else "")
    dots = ('<div class="dots">' + "".join(f'<i class="{"on" if k == start else ""}"></i>' for k in range(n)) + "</div>"
            if many else "")
    return (f'<div class="refcar" data-card="{card}" data-n="{n}" data-start="{start}">'
            f'<div class="track">{body}</div>{nav}{dots}</div>')
