"""Duel Scanner: Yu-Gi-Oh! card recognizer based on CBIR (Image Processing course project).

Run: uv run streamlit run app/app.py
Design: see DESIGN.md ("The Dark Console", Lapis and gold). With no photo yet the page is a landing; once a photo is chosen it
becomes a three-pane console (input | match | meta). Responsive: three panes from 1200px, stacked below.
Demo/testing: ?contoh=<file in data/samples> preselects a sample photo.
"""
import base64
import hashlib
import html
import json
import time
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
import streamlit.components.v1 as components

from cbir.config import DATA, IMG_FULL, RAW_YGOPRO, RAW_YGORES_CARD
from cbir.db import connect
from cbir.meta import deck_icon, meta_for_card, stats_version, thumbnail
from cbir.preprocess import find_card_quads_v2
from cbir.pricing import google_url, tcgcorner_url, yuyutei_url
from cbir.recognize import Recognizer
from cbir.ui_parts import FRAME_COLOR, carousel_html, facts_html, hasil_bootstrap, refcar_bootstrap, scroll_top_html

E = html.escape
REGION_FILTER = {"All": ("ja", "ae"), "JP": ("ja",), "AE": ("ae",)}
REGION_NAME = {"ja": ("JP", "OCG"), "ae": ("AE", "Asian-English")}
SAMPLE_EXTS = {".webp", ".png", ".jpg", ".jpeg"}
SOURCES = ["Upload", "Camera", "Sample"]
DECK_CHIPS = 8
CODE_ROWS = 4
# status -> (kelas CSS, label, jumlah bintang emas)
st.set_page_config(page_title="Duel Scanner", page_icon=str(Path(__file__).parent / "icon.png"), layout="wide", initial_sidebar_state="collapsed")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700&family=Inter:wght@400;500&family=JetBrains+Mono:wght@400;500&display=swap');
:root{--void:#050a18;--panel:#080f22;--card:#0b1430;--raise:#14224a;--ring:inset 0 0 0 1px rgba(150,175,255,.13);--ring2:inset 0 0 0 1px rgba(150,175,255,.24);
--tx:#eaf0ff;--tx2:#9fb0d8;--tx3:#7f93c4;--gold:#d9a520;--ok:#46c562;--info:#2fb7c9;--bad:#ff6b5e;--bar:48px;--gutter:clamp(12px,2vw,20px);
--ui:Inter,"Segoe UI",system-ui,-apple-system,sans-serif;--card-font:Cinzel,"Palatino Linotype",Georgia,serif;--mono:"JetBrains Mono",ui-monospace,Consolas,monospace;}
.stApp,.stMarkdown,button,label,input,textarea,[data-baseweb]{font-family:var(--ui);}
.stApp{background:var(--void);color:var(--tx);-webkit-font-smoothing:antialiased;}
header[data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],
[data-testid="stToolbar"],[data-testid="stDecoration"]{display:none!important;}
.block-container{max-width:1680px!important;padding:var(--bar) 0 0!important;}
[data-testid="stVerticalBlock"]{gap:.75rem;}
a{color:inherit;}
::selection{background:var(--gold);color:#0a1020;}
:focus-visible{outline:2px solid var(--gold);outline-offset:2px;}
[data-testid="stMain"]{overflow-anchor:none;}

/* ================= top bar ================= */
.topbar{position:fixed;top:0;left:0;right:0;height:var(--bar);z-index:1000;background:var(--void);box-shadow:inset 0 -1px 0 rgba(150,175,255,.13);
 display:flex;align-items:center;justify-content:space-between;padding:0 var(--gutter);}
.topbar .brand{display:flex;align-items:center;gap:10px;font:700 15px var(--card-font);letter-spacing:.06em;color:var(--tx);}
.topbar .logo{width:24px;height:24px;display:block;}
.topbar .links{display:flex;gap:4px;font-size:13px;font-weight:500;}
.topbar .links a{color:var(--tx2);text-decoration:none!important;min-height:42px;padding:0 12px;display:inline-flex;align-items:center;border-radius:6px;}
.topbar .links a:hover{color:var(--tx);background:var(--card);}

/* ================= three panes ================= */
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-leftpane){gap:0!important;align-items:stretch;}
[data-testid="stColumn"]:has(> div > [data-testid="stVerticalBlock"] > .st-key-leftpane),[data-testid="stColumn"]:has(.st-key-leftpane){background:var(--panel);box-shadow:inset -1px 0 0 rgba(150,175,255,.13);}
[data-testid="stColumn"]:has(.st-key-rightpane){background:var(--panel);box-shadow:inset 1px 0 0 rgba(150,175,255,.13);}
.st-key-leftpane,.st-key-rightpane{padding:16px!important;}
.st-key-centerpane{padding:16px clamp(16px,2vw,28px)!important;}
@media (min-width:1200px){
 [data-testid="stColumn"]:has(.st-key-leftpane),[data-testid="stColumn"]:has(.st-key-rightpane){position:sticky;top:var(--bar);align-self:flex-start;
  max-height:calc(100vh - var(--bar));overflow-y:auto;scrollbar-width:thin;scrollbar-color:var(--raise) transparent;min-height:calc(100vh - var(--bar));}}
@media (max-width:1199px){
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-leftpane){flex-wrap:wrap!important;}
 [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-leftpane) > [data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:100%!important;}
 [data-testid="stColumn"]:has(.st-key-leftpane){box-shadow:inset 0 -1px 0 rgba(150,175,255,.13);}
 [data-testid="stColumn"]:has(.st-key-rightpane){box-shadow:inset 0 1px 0 rgba(150,175,255,.13);}
 .st-key-leftpane [data-testid="stImage"] img{max-height:300px;}}
.cap{font:500 11px var(--ui);letter-spacing:.08em;text-transform:uppercase;color:var(--tx3);margin:10px 0 2px;}
.st-key-leftpane [data-testid="stImage"] img{border-radius:6px;display:block;margin:0 auto;box-shadow:var(--ring);}
.file{display:flex;justify-content:space-between;align-items:center;font:400 12px var(--mono);color:var(--tx2);}

/* rows: detected list and other matches */
.row{display:flex;gap:10px;align-items:center;padding:8px;border-radius:8px;background:var(--card);box-shadow:var(--ring);cursor:pointer;transition:box-shadow .12s ease;}
.row:hover{box-shadow:var(--ring2);}
.row.sel{box-shadow:inset 0 0 0 1px var(--gold);cursor:default;}
.row img{width:34px;height:50px;border-radius:3px;object-fit:cover;flex:none;}
.row b{font-weight:500;font-size:13px;display:block;margin-bottom:5px;overflow-wrap:anywhere;}
.row .n{font:500 11px var(--mono);color:var(--tx3);margin-left:auto;}
.mtr{display:inline-flex;gap:3px;align-items:center;height:10px;vertical-align:middle;}
.mtr i{width:11px;height:5px;border-radius:2px;background:#22305c;}
.mtr.hi i.on{background:var(--ok);} .mtr.mid i.on{background:var(--info);} .mtr.low i.on{background:var(--bad);}
div[class*="st-key-pk_"]{display:none;}

/* ================= center ================= */
.hd{display:flex;justify-content:space-between;align-items:center;color:var(--tx2);font-size:13px;margin-bottom:6px;scroll-margin-top:60px;}
.hd .l{display:flex;gap:10px;align-items:center;}
.hd .t{font:400 12px var(--mono);}
.seal{width:22px;height:22px;display:block;}
.seal path{stroke-linecap:round;stroke-linejoin:round;}
div[class*="st-key-pair_"] [data-testid="stImageContainer"]{position:relative;overflow:hidden;padding:6px;background:var(--card);box-shadow:var(--ring2);border-radius:8px;}
div[class*="st-key-pair_"] [data-testid="stImageContainer"]::before,div[class*="st-key-pair_"] [data-testid="stImageContainer"]::after,.refcar::after{
 content:"";position:absolute;inset:-40%;pointer-events:none;z-index:2;
 background:linear-gradient(115deg,transparent 38%,rgba(255,255,255,.22) 47%,rgba(255,255,255,.05) 53%,transparent 62%);transform:translateX(-70%);}
div[class*="st-key-pair_"] [data-testid="stImageContainer"]::before{animation:sleeve 1.3s .4s cubic-bezier(.16,1,.3,1) 1 both;}
div[class*="st-key-pair_"] [data-testid="stImageContainer"]::after,.refcar::after{transition:transform .9s cubic-bezier(.16,1,.3,1);}
div[class*="st-key-pair_"] [data-testid="stImageContainer"]:hover::after,.refcar:hover::after{transform:translateX(70%);}
@keyframes sleeve{from{transform:translateX(-70%)}to{transform:translateX(70%)}}
[data-testid="stImage"] img{border-radius:4px;box-shadow:none;}
[data-testid="stElementContainer"]:has(> iframe[height="0"]),iframe[height="0"]{position:absolute;width:0;height:0;margin:0;border:0;overflow:hidden;}
div[class*="st-key-verpick_"]{display:none;}
.refcap{text-align:center;color:var(--tx3);font-size:12px;margin-top:2px;}
.refcar{position:relative;border-radius:8px;overflow:hidden;background:var(--card);box-shadow:var(--ring2);padding:6px;}
.refcar .track{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;overscroll-behavior-x:contain;border-radius:4px;
 -webkit-overflow-scrolling:touch;cursor:grab;touch-action:pan-x pan-y;}
.refcar .track.drag{cursor:grabbing;}
.refcar .track::-webkit-scrollbar{display:none;}
.refcar .slide{position:relative;flex:0 0 100%;scroll-snap-align:center;scroll-snap-stop:always;}
.refcar img{display:block;width:100%;aspect-ratio:59/86;object-fit:cover;user-select:none;-webkit-user-drag:none;pointer-events:none;}
.refcar .dots{position:absolute;left:0;right:0;bottom:14px;display:flex;justify-content:center;gap:5px;pointer-events:none;z-index:3;}
.refcar .dots i{width:6px;height:6px;border-radius:9999px;background:rgba(255,255,255,.55);box-shadow:0 0 0 1px rgba(0,0,0,.4);transition:background .2s ease;}
.refcar .dots i.on{width:16px;background:#fff;}
.refcar .nav{position:absolute;top:50%;transform:translateY(-50%);width:42px;height:42px;border-radius:50%;cursor:pointer;z-index:3;border:0;box-shadow:var(--ring2);
 background:rgba(5,10,24,.88);color:var(--tx);font-size:26px;line-height:1;display:grid;place-items:center;padding:0 0 4px;opacity:0;transition:opacity .2s ease;}
.refcar .nav.prev{left:12px;} .refcar .nav.next{right:12px;}
.refcar:hover .nav{opacity:1;}
@media (hover:none){.refcar .nav{display:none;}}
[data-testid="stImageCaption"],[data-testid="caption"]{color:var(--tx3)!important;font-size:12px!important;}
.vers{display:flex;gap:6px;justify-content:center;margin-top:6px;}
.vers span{font-size:11px;padding:2px 8px;border-radius:4px;color:var(--tx2);box-shadow:var(--ring);}
.vers .on{color:var(--tx);box-shadow:inset 0 0 0 1px var(--gold);}
.kicker{font-size:12px;font-weight:500;color:var(--tx2);margin-bottom:8px;display:flex;align-items:center;gap:8px;}
.kicker .sw{width:10px;height:10px;border-radius:3px;}
.cardname{font-family:var(--card-font);font-size:clamp(26px,2.5vw,36px);font-weight:700;line-height:1.1;letter-spacing:.01em;color:var(--tx);margin:0 0 4px;overflow-wrap:anywhere;}
.cardja{font-size:15px;color:var(--tx2);margin-bottom:14px;}
.facts{display:flex;flex-wrap:wrap;align-items:center;gap:10px;background:var(--card);box-shadow:var(--ring);border-radius:8px;padding:10px 12px;margin-bottom:10px;font-size:13px;}
.attr{width:28px;height:28px;flex:0 0 28px;border-radius:50%;display:grid;place-items:center;color:#fff;font-weight:700;font-size:15px;background:var(--c);box-shadow:inset 0 0 0 2px rgba(255,255,255,.3);}
.lvl{color:#f2b705;letter-spacing:1px;font-size:14px;} .lvl.rank{color:#c9ccd6;}
.linkv{font-weight:700;font-size:12px;color:#fff;background:#1a64cf;padding:3px 8px;border-radius:4px;}
.tline{font-size:13px;font-weight:500;color:var(--tx);}
.stype{display:inline-flex;align-items:center;gap:7px;font-size:12px;font-weight:500;color:var(--tx);padding:2px 10px 2px 3px;border-radius:9999px;background:color-mix(in srgb,var(--c) 26%,var(--card));}
.stype i{width:22px;height:22px;border-radius:50%;display:grid;place-items:center;background:var(--c);color:#fff;}
.ad{margin-left:auto;display:flex;gap:6px;}
.ad span{font:500 12px var(--mono);background:var(--raise);padding:4px 8px;border-radius:5px;}
.ad span b{font-weight:400;color:var(--tx3);margin-right:5px;font-family:var(--ui);}
@media (max-width:640px){.ad{margin-left:0;width:100%;}.ad span{flex:1;text-align:center;}}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:6px;}
.chip{display:inline-block;font:400 12px var(--mono);color:var(--tx2);background:var(--raise);padding:3px 8px;border-radius:5px;}
.label{font:500 11px var(--ui);letter-spacing:.08em;text-transform:uppercase;color:var(--tx3);margin:20px 0 8px;display:flex;align-items:center;gap:10px;}
.hint{font-size:13px;line-height:1.5;color:var(--tx2);}
table.codes{width:100%;border-collapse:collapse;font-size:13px;}
table.codes td{padding:9px 10px;box-shadow:inset 0 -1px 0 rgba(150,175,255,.1);}
table.codes td.code{font:500 13px var(--mono);}
table.codes td.d{font:400 12px var(--mono);color:var(--tx2);text-align:right;}
.reg{font:600 10px var(--ui);padding:2px 6px;border-radius:4px;color:#fff;}
.reg.ja{background:#c23232;} .reg.ae{background:#1a64cf;}
.cands{display:flex;gap:10px;flex-wrap:wrap;}
.cand{width:84px;cursor:pointer;}
.cand .im{border-radius:6px;padding:4px;background:var(--card);box-shadow:var(--ring);transition:box-shadow .12s ease;}
.cand:hover .im{box-shadow:var(--ring2);}
.cand.sel{cursor:default;} .cand.sel .im{box-shadow:inset 0 0 0 1px var(--gold);}
.cand img{display:block;width:100%;aspect-ratio:59/86;object-fit:cover;border-radius:3px;}
.cand .mtr{margin-top:6px;}
.cand .t{font-size:11px;color:var(--tx2);margin-top:4px;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;}
@media (max-width:640px){.cands{flex-wrap:nowrap;overflow-x:auto;scroll-snap-type:x mandatory;padding:2px 36px 6px 2px;scrollbar-width:none;
 -webkit-mask-image:linear-gradient(to right,#000 calc(100% - 32px),transparent);mask-image:linear-gradient(to right,#000 calc(100% - 32px),transparent);}
 .cands::-webkit-scrollbar{display:none;} .cand{flex:0 0 84px;scroll-snap-align:start;}}
.problem{display:flex;align-items:center;gap:clamp(14px,2vw,24px);background:var(--card);box-shadow:var(--ring);border-radius:10px;padding:clamp(18px,2.4vw,28px);}
.problem svg{flex:0 0 auto;width:clamp(52px,6vw,72px);height:auto;}
.problem .big{font-family:var(--card-font);font-size:clamp(20px,2.2vw,26px);font-weight:700;margin:0 0 6px;}
.problem .hint{margin:0 0 12px;}
.problem a{display:inline-flex;align-items:center;min-height:42px;padding:0 16px;border-radius:6px;background:var(--gold);color:#0a1020!important;font-size:14px;font-weight:500;text-decoration:none!important;}

/* ================= meta pane ================= */
.mhead{display:flex;align-items:baseline;justify-content:space-between;gap:10px;}
.mhead b{font:700 15px var(--card-font);letter-spacing:.04em;color:var(--tx);}
.mhead span{font-size:11px;color:var(--tx3);}
.mstats{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:10px 0 4px;}
.mstat{background:var(--card);box-shadow:var(--ring);border-radius:8px;padding:10px 12px;}
.mstat b{display:block;font:500 22px var(--ui);color:var(--tx);font-variant-numeric:tabular-nums;}
.mstat span{font-size:11px;color:var(--tx2);}
.mlabel{font:500 11px var(--ui);letter-spacing:.08em;text-transform:uppercase;color:var(--tx3);margin:14px 0 6px;}
.drow{display:grid;grid-template-columns:30px 1fr auto;gap:3px 10px;align-items:center;padding:8px 2px;box-shadow:inset 0 -1px 0 rgba(150,175,255,.1);text-decoration:none!important;color:var(--tx)!important;border-radius:6px;}
.drow:hover{background:var(--card);}
.drow .ic{width:30px;height:30px;border-radius:50%;overflow:hidden;grid-row:span 3;box-shadow:0 0 0 1px rgba(255,255,255,.15);}
.drow .ic img,.drow .ic .ph{width:100%;height:100%;object-fit:cover;display:block;} .drow .ic .ph{background:#22305c;}
.drow b{font-weight:500;font-size:13px;overflow-wrap:anywhere;}
.drow .p{font:500 13px var(--mono);text-align:right;}
.drow .bar{grid-column:2/4;height:3px;border-radius:2px;background:#22305c;overflow:hidden;}
.drow .bar i{display:block;height:100%;background:var(--gold);}
.drow .s{grid-column:2/4;font-size:11px;color:var(--tx3);}
.dchips{display:flex;flex-wrap:wrap;gap:6px;}
div[class*="st-key-metapanel_"] [data-testid="stButton"]{margin-top:24px;}
.dchip{font-size:12px;color:var(--tx2);background:var(--card);box-shadow:var(--ring);padding:3px 8px;border-radius:5px;display:inline-flex;align-items:center;gap:6px;}
.dchip .dot{width:7px;height:7px;border-radius:50%;}
.role{color:#8be39f;background:rgba(70,197,98,.12);}
.skel{height:44px;border-radius:8px;background:var(--card);box-shadow:var(--ring);opacity:.6;}

/* ================= Streamlit controls ================= */
[data-testid^="stBaseButton"]:not([data-testid*="segmented"]):not([data-testid*="pills"]),[data-testid^="stBaseLinkButton"]{
 background:var(--card)!important;border:0!important;box-shadow:var(--ring2)!important;border-radius:6px!important;padding:6px 14px!important;
 min-height:42px;font-weight:500;transition:box-shadow .12s ease;}
[data-testid^="stBaseButton"]:not([data-testid*="segmented"]):not([data-testid*="pills"]):hover,[data-testid^="stBaseLinkButton"]:hover{box-shadow:inset 0 0 0 1px var(--gold)!important;}
[data-testid^="stBaseButton"]:not([data-testid*="segmented"]):not([data-testid*="pills"]) p,[data-testid^="stBaseLinkButton"] p{color:var(--tx)!important;white-space:nowrap;font-size:13px;}
[data-testid^="stBaseButton"]:disabled{opacity:.4;}
[data-testid="stButtonGroup"] [role="radiogroup"],[data-testid="stButtonGroup"] [role="group"]{background:var(--card);box-shadow:var(--ring);border-radius:7px;padding:2px;width:fit-content;max-width:100%;gap:2px;flex-wrap:wrap;}
[data-testid="stButtonGroup"] button{background:transparent!important;border:0!important;border-radius:5px!important;padding:6px 12px!important;min-height:42px;min-width:42px;box-shadow:none!important;}
[data-testid="stButtonGroup"] button p{color:var(--tx2)!important;font-weight:500;font-size:13px;}
[data-testid="stButtonGroup"] button[aria-checked="true"],[data-testid="stButtonGroup"] button[aria-pressed="true"]{background:var(--raise)!important;box-shadow:inset 0 0 0 1px var(--gold)!important;}
[data-testid="stButtonGroup"] button[aria-checked="true"] p,[data-testid="stButtonGroup"] button[aria-pressed="true"] p{color:var(--tx)!important;}
.st-key-leftpane [data-testid="stElementContainer"]:has([data-testid="stButtonGroup"]),.st-key-leftpane [data-testid="stButtonGroup"]{width:100%!important;}
.st-key-leftpane [data-testid="stButtonGroup"] [role="radiogroup"]{width:100%;flex-wrap:nowrap;}
.st-key-leftpane [data-testid="stButtonGroup"] button{flex:1 1 0;}
[data-testid="stWidgetLabel"] p{font:500 11px var(--ui);letter-spacing:.08em;text-transform:uppercase;color:var(--tx3);}
[data-testid="stFileUploaderDropzone"]{background:var(--card);border:1px dashed rgba(255,255,255,.18);border-radius:8px;padding:16px 14px!important;
 flex-direction:column;align-items:center;justify-content:center;gap:10px;transition:border-color .2s ease;}
[data-testid="stFileUploaderDropzone"]:hover{border-color:var(--gold);}
[data-testid="stFileUploaderDropzoneInstructions"]{text-align:center;}
[data-testid="stFileUploaderDropzoneInstructions"] span{font-size:12px!important;color:var(--tx3)!important;}
[data-testid="stFileUploaderDropzone"] [data-testid="stIconMaterial"]{color:var(--tx2)!important;}
[data-testid="stCameraInput"]{border-radius:8px;overflow:hidden;}
[data-baseweb="select"]>div{background:var(--card)!important;border:0!important;box-shadow:var(--ring2);border-radius:6px!important;min-height:42px;}
[data-testid="stExpander"] details{background:var(--card);border:0!important;box-shadow:var(--ring);border-radius:8px;}
[data-testid="stExpander"] summary{border-radius:8px;min-height:42px;}
[data-testid="stAlert"]{border-radius:8px;border:none;}
[data-testid="stIconMaterial"]{display:inline-block;width:1em;overflow:hidden;white-space:nowrap;}
[data-testid="stFileUploaderDeleteBtn"] button{min-width:42px;min-height:42px;}
[data-testid="stHeaderActionElements"]{display:none;}
.st-key-leftpane [data-testid="stFileUploaderFile"]{font:400 12px var(--mono);}
.foot{margin:24px var(--gutter) 0;padding:20px 0 28px;box-shadow:inset 0 1px 0 rgba(150,175,255,.13);display:flex;flex-wrap:wrap;gap:8px 28px;
 justify-content:space-between;color:var(--tx3);font-size:12px;line-height:1.6;}
.foot b{color:var(--tx2);font-weight:600;font-family:var(--card-font);letter-spacing:.05em;}
.hasilpill{display:none;}
@media (max-width:640px){.hasilpill{position:fixed;z-index:999;left:50%;bottom:max(16px,env(safe-area-inset-bottom));display:inline-flex;align-items:center;gap:8px;
 min-height:46px;padding:0 20px 0 16px;border-radius:9999px;background:var(--gold);color:#0a1020!important;font-size:14px;font-weight:500;text-decoration:none!important;
 box-shadow:0 10px 24px -8px rgba(0,0,0,.7);transform:translateX(-50%);transition:opacity .25s ease,transform .25s cubic-bezier(.16,1,.3,1);}
 .hasilpill svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;}
 .hasilpill.gone{opacity:0;pointer-events:none;transform:translate(-50%,14px);}}

/* ================= scanning a photo ================= */
.scanstage{width:min(100%,520px);margin:clamp(8px,3vw,40px) auto 0;}
.scanshot{position:relative;overflow:hidden;border-radius:10px;background:#000;isolation:isolate;line-height:0;box-shadow:var(--ring2);}
.scanshot img{width:100%;max-height:60vh;object-fit:contain;display:block;filter:brightness(.78) saturate(1.1);}
.scanshot .grid{position:absolute;inset:0;z-index:1;opacity:.5;
 background:linear-gradient(rgba(70,197,98,.16) 1px,transparent 1px) 0 0/100% 12.5%,linear-gradient(90deg,rgba(70,197,98,.16) 1px,transparent 1px) 0 0/12.5% 100%;}
.scanshot .beam{position:absolute;inset:0;z-index:2;transform:translateY(-100%);animation:beam 2.4s cubic-bezier(.45,0,.55,1) infinite;
 background:linear-gradient(to bottom,transparent 55%,rgba(70,197,98,.3) 98%,#8be39f 99%,#46c562 100%);}
.scanshot .lock{position:absolute;inset:7%;z-index:3;animation:lock 1.8s cubic-bezier(.16,1,.3,1) infinite;--c:#46c562;--t:3px;--l:26px;
 background:
 linear-gradient(var(--c),var(--c)) 0 0/var(--l) var(--t),linear-gradient(var(--c),var(--c)) 0 0/var(--t) var(--l),
 linear-gradient(var(--c),var(--c)) 100% 0/var(--l) var(--t),linear-gradient(var(--c),var(--c)) 100% 0/var(--t) var(--l),
 linear-gradient(var(--c),var(--c)) 0 100%/var(--l) var(--t),linear-gradient(var(--c),var(--c)) 0 100%/var(--t) var(--l),
 linear-gradient(var(--c),var(--c)) 100% 100%/var(--l) var(--t),linear-gradient(var(--c),var(--c)) 100% 100%/var(--t) var(--l);
 background-repeat:no-repeat;}
.scansteps{display:flex;justify-content:center;gap:8px;margin-top:16px;}
.scansteps i{width:40px;height:40px;border-radius:8px;display:grid;place-items:center;background:var(--card);box-shadow:var(--ring);color:var(--tx3);opacity:.7;animation:step 3.6s linear infinite;}
.scansteps i:nth-child(2){animation-delay:1.2s}.scansteps i:nth-child(3){animation-delay:2.4s}
.scansteps svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;}
@keyframes beam{0%{transform:translateY(-100%)}100%{transform:translateY(100%)}}
@keyframes lock{0%{transform:scale(1.1);opacity:.35}60%,100%{transform:scale(1);opacity:1}}
@keyframes step{0%,33%{opacity:1;background:var(--gold);color:#0a1020;box-shadow:none}34%,100%{opacity:.7;background:var(--card);color:var(--tx3);box-shadow:var(--ring)}}
@media (prefers-reduced-motion:reduce){ .scanshot .beam{animation:none;transform:translateY(-50%)}.scanshot .lock{animation:none}
 div[class*="st-key-pair_"] [data-testid="stImageContainer"]::before{animation:none;display:none}}


/* ================= landing ================= */
.topbar .links{align-items:center;}
.topbar .links a.pill{display:inline-flex;align-items:center;min-height:34px;border-radius:170px;background:var(--gold);color:#0a1020!important;font-weight:500;font-size:13px;padding:0 14px;margin-left:8px;}
.topbar .links a.pill:hover{background:#e6b32e;color:#0a1020!important;}
.topbar .eye{width:28px;height:28px;display:block;}
@media (max-width:640px){.topbar .links a:not(.pill){display:none;}}
.lwrap{max-width:1160px;margin:0 auto;padding:0 24px;}
[data-stale="true"]:has(.lhero),[data-stale="true"]:has(.lband),[data-stale="true"]:has(.ldark),[data-stale="true"]:has(.lend),[data-stale="true"]:has(.st-key-tryit),.st-key-tryit[data-stale="true"]{display:none;}
.lhero{text-align:center;padding:clamp(40px,7vw,88px) 24px 0;}
.lhero h1{font:700 clamp(36px,7vw,88px)/1.04 var(--card-font);margin:0 auto;max-width:1100px;color:var(--tx);text-wrap:balance;}
.lhero p{font-size:clamp(16px,1.6vw,21px);line-height:1.4;color:var(--tx2);max-width:720px;margin:clamp(16px,2vw,24px) auto 0;}
.lcta{display:flex;gap:clamp(14px,2vw,26px);justify-content:center;align-items:center;flex-wrap:wrap;margin-top:clamp(20px,2.4vw,30px);}
.lcta a.pill{display:inline-flex;align-items:center;min-height:46px;border-radius:170px;background:var(--gold);color:#0a1020!important;font-weight:500;font-size:17px;padding:0 26px;text-decoration:none!important;}
.lcta a.pill:hover{background:#e6b32e;}
.lcta a.link{color:var(--tx);font-size:17px;text-decoration:none;min-height:42px;display:inline-flex;align-items:center;}
.lcta a.link:hover{text-decoration:underline;text-underline-offset:4px;}
.lstage{position:relative;margin:clamp(36px,6vw,72px) auto 0;max-width:1160px;aspect-ratio:100/52;border-radius:28px;background:radial-gradient(ellipse at 50% 100%,#14224a 0,#050a18 72%);overflow:hidden;box-shadow:var(--ring);}
.lshot{position:absolute;left:12%;top:9%;width:36%;aspect-ratio:1;border-radius:14px;overflow:hidden;box-shadow:var(--ring),0 40px 80px -30px #000;}
.lshot img{width:100%;height:100%;object-fit:cover;display:block;filter:brightness(.82);}
.lshot svg,.lvis svg.fr{position:absolute;inset:0;width:100%;height:100%;}
.lshot polygon{fill:rgba(70,197,98,.1);stroke:#46c562;stroke-width:1.5;vector-effect:non-scaling-stroke;animation:lpoly 6s ease-in-out infinite;}
.lgrid{position:absolute;inset:0;background:linear-gradient(rgba(70,197,98,.14) 1px,transparent 1px) 0 0/100% 12.5%,linear-gradient(90deg,rgba(70,197,98,.14) 1px,transparent 1px) 0 0/12.5% 100%;}
.lbeam{position:absolute;left:0;right:0;top:0;height:80px;transform:translateY(-100%);animation:lbeam 6s cubic-bezier(.45,0,.55,1) infinite;background:linear-gradient(to bottom,transparent,rgba(70,197,98,.3) 88%,#8be39f 98%,#46c562);}
.lbig{position:absolute;right:14%;top:5%;width:27%;aspect-ratio:59/86;transform:rotate(3deg);border-radius:10px;overflow:hidden;box-shadow:0 50px 90px -30px #000,0 0 0 1px rgba(150,175,255,.2);animation:lcard 6s ease-out infinite;}
.lbig img{width:100%;height:100%;object-fit:cover;display:block;}
.lmatch{position:absolute;left:50%;top:44%;transform:translateX(-50%);display:flex;gap:8px;align-items:center;background:rgba(5,10,24,.78);box-shadow:var(--ring2);border-radius:170px;padding:8px 14px;font-size:13px;white-space:nowrap;color:var(--tx);}
.lmatch svg{width:18px;height:18px;}
@keyframes lbeam{0%,8%{transform:translateY(-100%)}60%,100%{transform:translateY(760%)}}
@keyframes lpoly{0%,45%{fill:rgba(70,197,98,0)}55%,100%{fill:rgba(70,197,98,.12)}}
@keyframes lcard{0%,45%{opacity:.0;transform:rotate(3deg) translateY(14px)}62%,100%{opacity:1;transform:rotate(3deg)}}
.st-key-tryit{max-width:560px;margin:clamp(48px,7vw,88px) auto 0!important;padding:22px!important;background:var(--card);box-shadow:var(--ring2);border-radius:20px;}
.st-key-tryit .ttl{font:600 20px var(--ui);letter-spacing:-.01em;margin-bottom:2px;}
.lband{padding:clamp(72px,10vw,120px) 0 0;}
.stMarkdown .lband h2,.stMarkdown .ldark h2,.stMarkdown .lend h2{font:600 clamp(30px,4.6vw,56px)/1.07 var(--ui);letter-spacing:-.025em;margin:0;padding:0;max-width:820px;color:var(--tx);}
.stMarkdown .lband h2 span,.stMarkdown .ldark h2 span{color:var(--tx3);}
.stMarkdown .lend h2{font:700 clamp(32px,5vw,64px)/1.08 var(--card-font);margin:0 auto;max-width:900px;}
.stMarkdown .lhero h1{padding:0;}
.stMarkdown .ltile h3,.stMarkdown .lstep h4{padding:0;color:var(--tx);}
.ltiles{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:clamp(28px,4vw,56px);}
.ltile{position:relative;background:var(--card);border-radius:28px;padding:40px 40px 0;overflow:hidden;min-height:520px;box-shadow:var(--ring);}
.ltile h3{font:600 clamp(24px,2.4vw,32px)/1.13 var(--ui);letter-spacing:-.02em;margin:0 0 10px;}
.ltile p{font-size:17px;line-height:1.47;color:var(--tx2);margin:0;max-width:420px;}
.lvis{position:absolute;left:40px;right:40px;bottom:0;top:170px;}
.ltile.auto .lvis{position:static;margin:28px 0 40px;}
.lsm{position:relative;border-radius:14px 14px 0 0;overflow:hidden;width:100%;aspect-ratio:4/3;background:#000;box-shadow:var(--ring);}
.lsm img{width:100%;height:100%;object-fit:cover;display:block;filter:brightness(.85);}
.lsm svg{position:absolute;inset:0;width:100%;height:100%;}
table.lcodes{width:100%;border-collapse:collapse;font-size:15px;background:var(--void);border-radius:14px 14px 0 0;overflow:hidden;box-shadow:var(--ring);}
table.lcodes td{padding:14px 18px;box-shadow:inset 0 -1px 0 rgba(150,175,255,.1);}
table.lcodes td.c{font:500 16px var(--mono);}
table.lcodes td.d{font:400 14px var(--mono);color:var(--tx2);text-align:right;}
.ldecks{background:var(--void);border-radius:14px 14px 0 0;overflow:hidden;box-shadow:var(--ring);}
.ldeck{display:grid;grid-template-columns:40px 1fr auto;gap:5px 14px;align-items:center;padding:14px 18px;box-shadow:inset 0 -1px 0 rgba(150,175,255,.1);}
.ldeck img{width:40px;height:40px;border-radius:50%;grid-row:span 2;object-fit:cover;}
.ldeck b{font-weight:500;font-size:16px;}.ldeck .p{font:500 15px var(--mono);text-align:right;}
.ldeck .bar{grid-column:2/4;height:3px;border-radius:2px;background:#22305c;overflow:hidden;}.ldeck .bar i{display:block;height:100%;background:var(--gold);}
.lconf{display:grid;gap:14px;}
.lcr{display:flex;align-items:center;gap:18px;background:var(--void);border-radius:16px;padding:18px 22px;box-shadow:var(--ring);}
.lcr svg{width:40px;height:40px;flex:none;}.lcr b{font-weight:500;font-size:18px;display:block;margin-bottom:8px;}
.lcr .mtr i{width:18px;height:6px;}
.lcr.weak{outline:1px dashed rgba(255,107,94,.65);outline-offset:-1px;}
.ldark{background:var(--panel);margin-top:clamp(72px,10vw,120px);padding:clamp(72px,10vw,120px) 0;box-shadow:inset 0 1px 0 rgba(150,175,255,.1),inset 0 -1px 0 rgba(150,175,255,.1);}
.lsteps{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-top:clamp(28px,4vw,56px);}
.lstep{background:var(--void);border-radius:28px;padding:34px;box-shadow:var(--ring);min-height:240px;}
.lstep .ic{width:48px;height:48px;border-radius:14px;background:var(--card);box-shadow:var(--ring);display:grid;place-items:center;margin-bottom:22px;color:var(--gold);}
.lstep .ic svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;}
.lstep h4{font:600 24px/1.2 var(--ui);letter-spacing:-.02em;margin:0 0 8px;}.lstep p{margin:0;font-size:16px;line-height:1.5;color:var(--tx2);}
.lstats{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin-top:24px;}
.lstat{padding-top:34px;}.lstat b{display:block;font:600 clamp(40px,5vw,64px)/1 var(--ui);letter-spacing:-.03em;}
.lstat span{display:block;margin-top:10px;font-size:17px;color:var(--tx2);max-width:300px;line-height:1.4;}
.lfine{margin-top:28px;font-size:13px;color:var(--tx3);max-width:760px;line-height:1.5;}
.lend{text-align:center;padding:clamp(72px,10vw,140px) 24px clamp(64px,8vw,110px);}
.lend h2{font:700 clamp(32px,5vw,64px)/1.08 var(--card-font);margin:0 auto;max-width:900px;}
.lend p{color:var(--tx2);font-size:19px;margin:20px auto 0;max-width:620px;}
@media (max-width:899px){.ltiles,.lsteps,.lstats{grid-template-columns:1fr;gap:14px;}.ltile{min-height:440px;padding:26px 24px 0;border-radius:22px;}.lvis{left:24px;right:24px;top:150px;}
 .lstage{border-radius:20px;aspect-ratio:100/84;}.lshot{left:7%;width:56%;}.lbig{right:6%;width:36%;top:19%;}.lmatch{top:72%;font-size:12px;}.lstep{min-height:0;border-radius:22px;}.lstat{padding-top:18px;}}
@media (prefers-reduced-motion:reduce){.lbeam,.lshot polygon,.lbig{animation:none;}.lbeam{display:none;}.lbig{opacity:1;}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- data & cache
@st.cache_resource(show_spinner="Loading the model and gallery index (first run only)...")
def get_recognizer() -> Recognizer:
    return Recognizer()


@st.cache_resource(show_spinner=False)
def card_facts_index() -> dict:
    """Atribut, level, ATK/DEF, dsb. dari dump YGOPRODeck lokal."""
    data = json.loads((RAW_YGOPRO / "cardinfo_misc_latest.json").read_text(encoding="utf8"))["data"]
    keys = ("type", "frameType", "race", "attribute", "level", "linkval", "atk", "def", "archetype")
    return {c["id"]: {k: c.get(k) for k in keys} for c in data}


@st.cache_data(show_spinner=False)
def run_recognition(img_bytes: bytes):
    img = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("unreadable image")
    t0 = time.perf_counter()
    res = get_recognizer().recognize(img)
    return img, res, time.perf_counter() - t0


def card_row(passcode: int):
    return connect().execute("SELECT * FROM card WHERE passcode=?", (passcode,)).fetchone()


def japanese_name(konami_id) -> str:
    p = RAW_YGORES_CARD / f"{konami_id}.json"
    if konami_id and p.exists():
        return json.loads(p.read_text(encoding="utf8"))["cardData"].get("ja", {}).get("name", "")
    return ""


def asia_prints(konami_id, langs):
    marks = ",".join("?" * len(langs))
    rows = connect().execute(
        f"SELECT lang,code,date FROM print WHERE konami_id=? AND lang IN ({marks}) ORDER BY lang,date",
        (konami_id, *langs))
    return [dict(r) for r in rows]


def frame_color(frame_type: str) -> str:
    return FRAME_COLOR.get((frame_type or "").split("_")[0], "#9aa0ab")


@st.cache_data(ttl=3600, show_spinner=False)
def cached_meta(passcode: int):
    return meta_for_card(passcode)


@st.cache_data(ttl=86400, show_spinner=False)
def cached_thumb(card_id: str):
    p = thumbnail(card_id)
    return str(p) if p else None


@st.cache_data(ttl=86400, show_spinner=False)
def cached_deck_icon(cover_id: str):
    p = deck_icon(cover_id)
    return str(p) if p else None


@st.cache_data(show_spinner=False, max_entries=4096)
def thumb_uri(path: str, width: int = 220) -> str:
    """Gambar kecil sebagai data-URI JPEG (ringan untuk HTML)."""
    if not path:
        return ""
    im = cv2.imread(path)
    if im is None:
        return ""
    h, w = im.shape[:2]
    im = cv2.resize(im, (width, max(1, int(h * width / w))), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 84])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode() if ok else ""


# Kartu etalase hero: artwork klasik dari galeri lokal (versi yang paling dikenali dari tiap tipe).
HERO_PHOTO, HERO_CARD = "sample35_black_rose_hand_ae.webp", 73580471  # foto tangan + hasil cocoknya (Black Rose Dragon)


def _data_uri(im, width: int, q: int) -> str:
    h, w = im.shape[:2]
    im = cv2.resize(im, (width, max(1, int(h * width / w))), interpolation=cv2.INTER_AREA)
    return "data:image/jpeg;base64," + base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()).decode()


def draw_overview(img, results):
    vis = img.copy()
    thick = max(4, img.shape[1] // 220)
    font, scale, weight = cv2.FONT_HERSHEY_SIMPLEX, thick * 0.32, max(2, thick // 2)
    for n, r in enumerate(results, 1):
        cv2.polylines(vis, [r.quad.astype(np.int32)], True, (1, 206, 49), thick, cv2.LINE_AA)
        x, y = r.quad.mean(axis=0).astype(int)
        (tw, th), _ = cv2.getTextSize(str(n), font, scale, weight)
        cv2.circle(vis, (x, y), int(max(tw, th) * 0.95) + thick, (0, 202, 255), -1, cv2.LINE_AA)
        cv2.putText(vis, str(n), (x - tw // 2, y + th // 2), font, scale, (37, 32, 31), weight, cv2.LINE_AA)
    return cv2.cvtColor(vis, cv2.COLOR_BGR2RGB)


# ---------------------------------------------------------------- komponen HTML
def md(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


SCAN_STEPS = ('<svg viewBox="0 0 24 24"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/>'
              '<rect x="8" y="7" width="8" height="10" rx="1"/></svg>',
              '<svg viewBox="0 0 24 24"><rect x="4" y="6" width="9" height="13" rx="1.5"/><rect x="11" y="5" width="9" height="13" rx="1.5"/></svg>',
              '<svg viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="m9 12 2 2 4-4"/></svg>')


def scanner_html(img_bytes: bytes) -> str:
    """Foto unggahan dengan pemindai bergerak di atasnya (pengganti spinner)."""
    im = cv2.imdecode(np.frombuffer(img_bytes, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        return ""
    h, w = im.shape[:2]
    s = min(1.0, 900 / max(h, w))
    im = cv2.resize(im, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
    uri = "data:image/jpeg;base64," + base64.b64encode(cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()).decode()
    steps = "".join(f"<i>{svg}</i>" for svg in SCAN_STEPS)
    return (f'<div class="scanstage" role="status" aria-label="Scanning"><div class="scanshot"><img src="{uri}" alt="Photo being scanned">'
            f'<div class="grid"></div><div class="beam"></div><div class="lock"></div></div><div class="scansteps" aria-hidden="true">{steps}</div></div>')


PROBLEM_ICON = ('<svg viewBox="0 0 64 64" aria-hidden="true"><rect x="14" y="6" width="36" height="52" rx="5" fill="#14224a" stroke="#ff6b5e" stroke-width="2.4" stroke-dasharray="5 4"/>'
                '<path d="M25 25l14 14M39 25 25 39" stroke="#ff6b5e" stroke-width="3.4" stroke-linecap="round"/></svg>')


def problem_html(title: str, hint: str) -> str:
    return (f'<div class="problem" role="alert">{PROBLEM_ICON}<div><div class="big">{E(title)}</div><div class="hint">{E(hint)}</div>'
            f'<a href="#pindai">Try again</a></div></div>')


def conf_tier(inliers: int) -> str:
    """Tingkat keyakinan dari jumlah titik cocok (ambang sama dengan Recognizer): hi >=20, mid >=8, selain itu low."""
    return "hi" if inliers >= 20 else "mid" if inliers >= 8 else "low"


def meter_html(inliers: int) -> str:
    """Meter lima segmen tanpa angka; makin banyak segmen menyala makin kuat kecocokannya."""
    lit = sum(inliers >= th for th in (3, 8, 14, 20, 40))
    pips = "".join(f'<i class="{"on" if k < lit else ""}"></i>' for k in range(5))
    return f'<span class="mtr {conf_tier(inliers)}" role="img" aria-label="Match strength {lit} of 5">{pips}</span>'


SEAL = {
    "hi": ('<svg class="seal" viewBox="0 0 36 36" role="img" aria-label="Strong match"><path d="M18 2.5 31 7.5v9.5c0 8-5.4 13.6-13 16.5C10.4 30.6 5 25 5 17V7.5z" fill="#46c562"/>'
           '<path d="m11.5 18.2 4.5 4.5 8.5-9.2" fill="none" stroke="#0b140d" stroke-width="3"/></svg>'),
    "mid": ('<svg class="seal" viewBox="0 0 36 36" role="img" aria-label="Likely match"><path d="M18 2.5 31 7.5v9.5c0 8-5.4 13.6-13 16.5C10.4 30.6 5 25 5 17V7.5z" fill="#0b1430" stroke="#2fb7c9" stroke-width="2.4"/>'
            '<path d="m11.5 18.2 4.5 4.5 8.5-9.2" fill="none" stroke="#2fb7c9" stroke-width="3"/></svg>'),
    "low": ('<svg class="seal" viewBox="0 0 36 36" role="img" aria-label="Weak match"><path d="M18 2.5 31 7.5v9.5c0 8-5.4 13.6-13 16.5C10.4 30.6 5 25 5 17V7.5z" fill="#0b1430" stroke="#ff6b5e" stroke-width="2.4" stroke-dasharray="4 3.4"/>'
            '<path d="M14.2 14a3.9 3.9 0 1 1 5.6 3.5c-1.2.7-1.8 1.4-1.8 2.8" fill="none" stroke="#ff6b5e" stroke-width="2.8"/><circle cx="18" cy="25" r="1.7" fill="#ff6b5e"/></svg>'),
}


EYE = ('<svg class="eye" viewBox="0 0 48 48" fill="none" stroke="#d9a520" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
       '<path d="M4 22Q24 5 44 22Q24 39 4 22Z"/><circle cx="24" cy="22" r="6.5"/><circle cx="24" cy="22" r="2.6" fill="#d9a520"/>'
       '<path d="M20 31l-2 8q-1 3-5 2M44 22l3 3M6 13Q24 1 42 13"/></svg>')

# Detection polygons (percent of the photo) produced by the recognizer on sample28, for the landing tile.
LANDING_FRAMES = [[(7.1, 18.9), (34.5, 18.8), (33.9, 74.2), (4.9, 74.3)], [(35.9, 18.3), (63.1, 19.0), (64.5, 73.5), (35.7, 74.2)], [(72.2, 24.6), (89.8, 28.5), (94.3, 71.4), (66.7, 73.2)]]


def nav_html(landing: bool) -> str:
    links = ('<a href="#features">Matches</a><a href="#how">How it works</a><a class="pill" href="#try">Scan a card</a>'
             if landing else '<a href="#hasil">Results</a>')
    return f'<div class="topbar"><div class="brand">{EYE}DUEL SCANNER</div><div class="links">{links}</div></div>'


@st.cache_data(show_spinner=False)
def landing_parts() -> tuple[str, str]:
    """(hero section, sections below the scan card) for the landing page, built from local gallery data."""
    photo = cv2.imread(str(DATA / "samples" / HERO_PHOTO))
    card = cv2.imread(str(IMG_FULL / f"{HERO_CARD}.jpg"))
    photo4 = cv2.imread(str(DATA / "samples" / "sample28_three_jp_binder.webp"))
    quads = find_card_quads_v2(photo) if photo is not None else []
    if photo is None or card is None or not quads:
        return '<div class="lhero"><h1>Identify any card from a photo.</h1></div>', ""
    h, w = photo.shape[:2]
    poly = " ".join(f"{x * 100 / w:.1f},{y * 100 / h:.1f}" for x, y in np.asarray(quads[0].pts))
    hero = (f'<div class="lhero"><h1>Identify any card from a photo.</h1>'
            f'<p>Duel Scanner matches your photo against 14,876 Yu-Gi-Oh! cards, then shows the printed code, the decks that play it, '
            f'and where to check the price.</p>'
            f'<div class="lcta"><a class="pill" href="#try">Scan a card</a><a class="link" href="#how">See how it works ›</a></div>'
            f'<div class="lstage"><div class="lshot"><img src="{_data_uri(photo, 760, 78)}" alt="A hand holding a Yu-Gi-Oh! card"><div class="lgrid"></div>'
            f'<div class="lbeam"></div><svg viewBox="0 0 100 100" preserveAspectRatio="none"><polygon points="{poly}"/></svg></div>'
            f'<div class="lbig"><img src="{_data_uri(card, 520, 84)}" alt="Black Rose Dragon"></div>'
            f'<div class="lmatch">{SEAL["hi"].replace("seal", "")}Black Rose Dragon · CR09-AE039</div></div></div>')

    frames = "".join(f'<polygon points="{" ".join(f"{x},{y}" for x, y in q)}" fill="rgba(70,197,98,.14)" stroke="#46c562" stroke-width="2" '
                     f'vector-effect="non-scaling-stroke"/>' for q in LANDING_FRAMES)
    row = card_row(HERO_CARD)
    codes = "".join(f'<tr><td class="c">{E(p["code"])}</td><td><span class="reg {p["lang"]}">{REGION_NAME[p["lang"]][0]}</span></td>'
                    f'<td class="d">{E(p["date"] or "-")}</td></tr>' for p in asia_prints(row["konami_id"], ("ja", "ae"))[:5])
    decks = ""
    try:
        for s in meta_for_card(HERO_CARD)[0].deck_stats[:4]:
            icon = deck_icon(s.cover)
            ic = cv2.imread(str(icon)) if icon else None
            img = f'<img src="{_data_uri(ic, 80, 82)}" alt="">' if ic is not None else '<span style="width:40px;height:40px;border-radius:50%;background:#22305c;grid-row:span 2"></span>'
            decks += (f'<div class="ldeck">{img}<b>{E(s.name)}</b><span class="p">{s.pct_decks:g}%</span>'
                      f'<div class="bar"><i style="width:{min(100.0, s.pct_decks):.0f}%"></i></div></div>')
    except Exception:
        decks = ""

    def conf(tier: str, label: str, lit: int) -> str:
        pips = "".join(f'<i class="{"on" if k < lit else ""}"></i>' for k in range(5))
        return f'<div class="lcr{" weak" if tier == "low" else ""}">{SEAL[tier]}<div><b>{label}</b><span class="mtr {tier}">{pips}</span></div></div>'

    steps = [
        ('<svg viewBox="0 0 24 24"><path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/></svg>',
         "Detect", "Finds the card outline in your photo and flattens it, even when it is tilted or sleeved."),
        ('<svg viewBox="0 0 24 24"><rect x="4" y="6" width="9" height="13" rx="1.5"/><rect x="11" y="5" width="9" height="13" rx="1.5"/></svg>',
         "Match", "Compares the artwork with 14,876 reference cards using DINOv2 image features."),
        ('<svg viewBox="0 0 24 24"><path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="m9 12 2 2 4-4"/></svg>',
         "Verify", "Keeps only matches whose details line up geometrically, using SIFT and RANSAC."),
    ]
    steps_html = "".join(f'<div class="lstep"><div class="ic">{svg}</div><h4>{t}</h4><p>{d}</p></div>' for svg, t, d in steps)
    rest = (
        '<div class="lband" id="features"><div class="lwrap"><h2>Made for the cards in your hands. <span>Foil, sleeves, glare, and playmats included.</span></h2>'
        '<div class="ltiles">'
        f'<div class="ltile"><h3>Reads real photos.</h3><p>Not studio scans. Photos taken at the table, with fingers in the way.</p>'
        f'<div class="lvis"><div class="lsm"><img src="{_data_uri(photo4, 700, 80)}" alt="Three cards in a binder"><svg viewBox="0 0 100 100" preserveAspectRatio="none">{frames}</svg></div></div></div>'
        f'<div class="ltile"><h3>Knows the print.</h3><p>Printed codes for JP and AE, side by side, straight from your card.</p>'
        f'<div class="lvis" style="top:210px"><table class="lcodes">{codes}</table></div></div>'
        f'<div class="ltile"><h3>Shows who plays it.</h3><p>OCG deck usage, ranked, from Yu-Gi-Oh! Meta.</p>'
        f'<div class="lvis" style="top:190px"><div class="ldecks">{decks}</div></div></div>'
        f'<div class="ltile auto"><h3>Says when it\'s unsure.</h3><p>Every match carries a strength meter and a seal. Weak ones are flagged, not hidden.</p>'
        f'<div class="lvis"><div class="lconf">{conf("hi", "Strong match", 5)}{conf("mid", "Likely match", 3)}{conf("low", "Weak match", 1)}</div></div></div>'
        '</div></div></div>'
        '<div class="ldark" id="how"><div class="lwrap"><h2>Matching you can check. <span>Three steps, all visible in the result.</span></h2>'
        f'<div class="lsteps">{steps_html}</div>'
        '<div class="lstats"><div class="lstat"><b>14,876</b><span>reference cards in the gallery</span></div>'
        '<div class="lstat"><b>24 / 29</b><span>correct on real single-card photos, against the full gallery</span></div>'
        '<div class="lstat"><b>JP · AE</b><span>printed codes, with OCG meta from Yu-Gi-Oh! Meta</span></div></div>'
        '<div class="lfine">24 / 29 comes from our own 29 test photos, which were also used to tune the pipeline, so treat it as optimistic. '
        'Prices are links to stores you open yourself. Nothing is scraped.</div></div></div>'
        '<div class="lend"><h2>Try it with your own photo.</h2><p>Drop a photo of a card. It takes a few seconds.</p>'
        '<div class="lcta"><a class="pill" href="#try">Scan a card</a></div></div>')
    return hero, rest


def picker(label: str, n: int, key: str, fmt) -> int:
    """Hidden pills hold the selection; visible tiles carry data-pick and click the matching pill (see HASIL_JS)."""
    with st.container(key=f"pk_{key}"):
        val = st.pills(label, list(range(n)), format_func=fmt, default=0, key=key, label_visibility="collapsed")
    return 0 if val is None else int(val)


def det_rows(results, sel: int, key: str) -> str:
    out = []
    for k, r in enumerate(results):
        uri = thumb_uri(str(IMG_FULL / f"{r.best.image_id}.jpg"), 120)
        out.append(f'<div class="row{" sel" if k == sel else ""}" role="button" tabindex="0" data-pick="{key}" data-i="{k}">'
                   f'<img src="{uri}" alt=""><div><b>{E(r.best.name)}</b>{meter_html(r.best.inliers)}</div><span class="n">{k + 1}</span></div>')
    return "".join(out)


def cand_tiles(r, sel: int, key: str) -> str:
    out = []
    for k, c in enumerate(r.top):
        uri = thumb_uri(str(IMG_FULL / f"{c.image_id}.jpg"))
        out.append(f'<div class="cand{" sel" if k == sel else ""}" role="button" tabindex="0" data-pick="{key}" data-i="{k}">'
                   f'<div class="im"><img src="{uri}" alt="{E(c.name)}" loading="lazy"></div>{meter_html(c.inliers)}<div class="t">{E(c.name)}</div></div>')
    return f'<div class="cands">{"".join(out)}</div>'


def chosen_candidate(r, fid: str, i: int):
    sel = min(int(st.session_state.get(f"cand_{fid}_{i}") or 0), len(r.top) - 1)
    return sel, r.top[sel]


# ---------------------------------------------------------------- meta pane
def render_meta(passcode: int, key: str) -> None:
    md('<div class="mhead"><b>OCG META</b><span>Yu-Gi-Oh! Meta</span></div>')
    versions = cached_meta(passcode)
    if not versions:
        md('<div class="hint" style="margin-top:10px">No meta data for this card yet.</div>')
        return
    vkey = f"ver_{key}"
    sel = min(int(st.session_state.get(vkey) or 0), len(versions) - 1)
    if len(versions) > 1:
        with st.container(key=f"verpick_{key}"):
            sel = picker("Art version", len(versions), vkey,
                         lambda k: "Alternate art" if versions[k].alt_art else "Standard art")
    chosen = versions[sel]
    v = stats_version(versions, sel)

    rank = f"#{v.rank}" if v.rank else "-"
    md(f'<div class="mstats"><div class="mstat"><b>{rank}</b><span>Popularity rank</span></div>'
       f'<div class="mstat"><b>{len(v.decks)}</b><span>Decks playing it</span></div></div>')
    roles = [t for flag, t in ((v.handtrap, "Hand trap"), (v.engine, "Engine"), (v.floodgate, "Floodgate")) if flag]
    release = chosen.release or v.release
    extra = [f'<span class="dchip">OCG release {E(release)}</span>'] if release else []
    if roles or extra:
        md('<div class="dchips" style="margin-top:8px">' + "".join(f'<span class="dchip role">{r}</span>' for r in roles)
           + "".join(extra) + "</div>")

    if v.deck_stats:
        md('<div class="mlabel">Top decks</div>')
        rows = []
        for s in v.deck_stats:
            icon = thumb_uri(cached_deck_icon(s.cover) or "", 120)
            img = f'<img src="{icon}" alt="">' if icon else '<div class="ph"></div>'
            rows.append(
                f'<a class="drow" href="{E(s.page_url)}" target="_blank" rel="noopener"><div class="ic">{img}</div>'
                f'<b>{E(s.name)}</b><span class="p">{s.pct_decks:g}%</span>'
                f'<div class="bar"><i style="width:{min(100.0, s.pct_decks):.0f}%"></i></div>'
                f'<div class="s">{s.avg_copies:g} copies · {s.sample} decks</div></a>')
        md(f'<div>{"".join(rows)}</div>')
    others = [d for d in v.decks if d not in {s.name for s in v.deck_stats}]
    if others:
        md('<div class="mlabel">Also seen in</div>')
        more_key = f"more_{key}"
        expanded = bool(st.session_state.get(more_key))
        shown = others if expanded else others[:DECK_CHIPS]
        md('<div class="dchips">' + "".join(f'<span class="dchip">{E(d)}</span>' for d in shown) + "</div>")
        if len(others) > DECK_CHIPS:
            st.button("Show less ▴" if expanded else f"Show all ({len(others)}) ▾", key=f"btn_{more_key}",
                      on_click=lambda k=more_key, e=expanded: st.session_state.update({k: not e}))
    if not v.decks:
        md('<div class="hint" style="margin-top:10px">Not seen in any deck yet.</div>')
    md('<div style="height:6px"></div>')
    st.link_button("Open on Yu-Gi-Oh! Meta ↗", chosen.page_url, width="stretch")


# ---------------------------------------------------------------- one detected card
def render_card(i: int, r, fid: str, region_choice: str, secs: float) -> None:
    ckey = f"cand_{fid}_{i}"
    sel, cand = chosen_candidate(r, fid, i)
    row = card_row(cand.passcode)
    ja = japanese_name(row["konami_id"])
    facts = card_facts_index().get(row["passcode"], {})
    color = frame_color(row["frame_type"])
    tier = conf_tier(cand.inliers)
    label = {"hi": "strong match", "mid": "likely match", "low": "weak match"}[tier]
    md(f'<div id="hasil" class="hd"><div class="l">{SEAL[tier]}<span>Card {i + 1} · {label}</span></div><span class="t">{secs:.1f} s</span></div>')
    if tier == "low":
        md(f"<style>.st-key-pair_{i}{{outline:2px dashed #ff6b5e;outline-offset:6px;border-radius:10px;}}</style>")

    g1, g2 = st.columns([1.1, 1], gap="large")
    with g1, st.container(key=f"media_{i}"):
        versions = cached_meta(row["passcode"])
        with st.container(key=f"pair_{i}"):
            p1, p2 = st.columns(2)
            p1.image(cv2.cvtColor(r.card, cv2.COLOR_BGR2RGB), caption="Your photo", width="stretch")
            if versions:
                start = min(int(st.session_state.get(f"ver_{fid}_{i}_{cand.passcode}") or 0), len(versions) - 1)
                slides = [(v.image_url, "Alternate art" if v.alt_art else "Standard art") for v in versions]
                with p2:
                    md(carousel_html(slides, start, i))
                    md('<div class="refcap">Reference</div>')
            else:
                ref = IMG_FULL / f"{cand.image_id}.jpg"
                if ref.exists():
                    p2.image(str(ref), caption="Reference", width="stretch")

    with g2:
        md(f'<div class="kicker"><span class="sw" style="background:{color}"></span>{E(row["card_type"] or "")}'
           f'{" · " + E(facts.get("archetype")) if facts.get("archetype") else ""}</div>'
           f'<div class="cardname">{E(row["name_en"])}</div><div class="cardja">{E(ja) or "&nbsp;"}</div>'
           + facts_html(facts)
           + f'<div class="chips"><span class="chip">passcode {row["passcode"]}</span></div>')

    md('<div class="label">Printed codes</div>')
    prints = asia_prints(row["konami_id"], REGION_FILTER[region_choice]) if row["konami_id"] else []
    if not prints:
        md('<div class="hint">No printed codes for this selection.</div>')
    else:
        mk = f"codes_more_{fid}_{i}"
        expanded = bool(st.session_state.get(mk))
        shown = prints if expanded else prints[:CODE_ROWS]
        trs = "".join(f'<tr><td class="code">{E(p["code"])}</td><td><span class="reg {p["lang"]}">{REGION_NAME[p["lang"]][0]}</span></td>'
                      f'<td class="d">{E(p["date"] or "-")}</td></tr>' for p in shown)
        md(f'<table class="codes">{trs}</table>')
        if len(prints) > CODE_ROWS:
            st.button("Show less ▴" if expanded else f"Show {len(prints) - CODE_ROWS} more ▾", key=f"btn_{mk}",
                      on_click=lambda k=mk, e=expanded: st.session_state.update({k: not e}))

    md('<div class="label">Check prices</div>')
    with st.container(key=f"prices_{i}"):
        b1, b2, b3 = st.columns(3)
        b1.link_button("TCG Corner ↗", tcgcorner_url(row["name_en"]), width="stretch")
        if ja:
            b2.link_button("Yuyutei ↗", yuyutei_url(ja), width="stretch")
        else:
            b2.button("Yuyutei", disabled=True, key=f"noja_{fid}_{i}", width="stretch",
                      help="No Japanese name on file for this card")
        b3.link_button("Google ↗", google_url(row["name_en"]), width="stretch")

    md('<div class="label">Other matches</div>')
    md(cand_tiles(r, sel, ckey))
    picker("Pick a match", len(r.top), ckey, lambda k: f"#{k + 1}")


# ================================================================ page
samples = sorted(p.name for p in (DATA / "samples").iterdir() if p.suffix.lower() in SAMPLE_EXTS)
qs_sample = st.query_params.get("contoh")
FOOT = ('<div class="foot"><div><b>Duel Scanner</b> · Image Processing course project (CBIR). Matches are estimates.</div>'
        "<div>Images: YGOPRODeck · Prints: YGOResources · Meta: Yu-Gi-Oh! Meta · DINOv2 + SIFT/RANSAC</div></div>")


def scan_inputs() -> tuple[bytes | None, str]:
    """Source picker and its input widget; shared by the landing card and the left pane."""
    source = st.segmented_control("Photo source", SOURCES, default="Sample" if qs_sample in samples else "Upload",
                                  key="source", label_visibility="collapsed") or "Upload"
    if source == "Upload":
        up = st.file_uploader("Upload a card photo", type=["jpg", "jpeg", "png", "webp"], key="upl", label_visibility="collapsed")
        return (up.getvalue(), up.name) if up else (None, "")
    if source == "Camera":
        cam = st.camera_input("Take a card photo", key="cam", label_visibility="collapsed")
        return (cam.getvalue(), "camera photo") if cam else (None, "")
    pick = st.selectbox("Pick a sample photo", samples, key="pickbox", label_visibility="collapsed",
                        index=samples.index(qs_sample) if qs_sample in samples else 0)
    return (DATA / "samples" / pick).read_bytes(), pick


src_now = st.session_state.get("source") or ("Sample" if qs_sample in samples else "Upload")
has_input = (src_now == "Sample" or (src_now == "Upload" and st.session_state.get("upl") is not None)
             or (src_now == "Camera" and st.session_state.get("cam") is not None))

# Landing hanya sebelum foto pertama. Setelah masuk ke scanner, input yang kosong (foto lama dihapus, pindah sumber)
# tetap di scanner.
if not has_input and st.session_state.get("mode") != "app":
    st.session_state["mode"] = "landing"
    hero_html, rest_html = landing_parts()
    md(nav_html(True))
    md(hero_html)
    md('<div id="try" class="anchor"></div>')
    with st.container(key="tryit"):
        md('<div class="ttl">Scan a card</div>')
        scan_inputs()
    md(rest_html)
    components.html(hasil_bootstrap(False), height=0)
    md(FOOT)
    st.stop()

if st.session_state.get("mode") != "app":
    components.html(scroll_top_html(str(time.time_ns())), height=0)
st.session_state["mode"] = "app"
md(nav_html(False))
cols = st.columns([2.0, 5.9, 2.3], gap="small")
left = cols[0].container(key="leftpane")
center = cols[1].container(key="centerpane")
right = cols[2].container(key="rightpane")
stage = center.empty()

with left:
    md('<div class="cap">Input</div>')
    img_bytes, name = scan_inputs()

results, failed, fid, secs, img = None, False, "", 0.0, None
if img_bytes:
    stage.markdown(scanner_html(img_bytes), unsafe_allow_html=True)
    try:
        img, results, secs = run_recognition(img_bytes)
        fid = hashlib.md5(img_bytes).hexdigest()[:8]
    except Exception:
        failed = True
    stage.empty()

si = 0
with left:
    if results:
        st.image(draw_overview(img, results), width="stretch")
        md(f'<div class="file"><span>{E(name)}</span></div>')
    md('<div class="cap">Prints</div>')
    region_choice = st.segmented_control("Which prints?", list(REGION_FILTER), default="All", key="region",
                                         label_visibility="collapsed") or "All"
    if results:
        dkey = f"det_{fid}"
        si = min(int(st.session_state.get(dkey) or 0), len(results) - 1)
        md(f'<div class="cap">Detected · {len(results)}</div>' + det_rows(results, si, dkey))
        si = picker("Card", len(results), dkey, lambda k: f"#{k + 1}")
        if any(r.status == "kurang yakin" for r in results):
            st.warning("Some matches are weak. Try a closer photo or check the other matches.")

with center:
    if failed:
        md(problem_html("Couldn't read that photo", "Try a JPG, PNG or WEBP, or take it again."))
    elif not img_bytes:
        md('<div class="problem"><div class="big">Add a photo</div></div>')
    elif not results:
        md(problem_html("No card found", "Move closer, hold the camera straight, and avoid glare."))
    else:
        components.html(refcar_bootstrap(), height=0)
        render_card(si, results[si], fid, region_choice, secs)

with right:
    if results:
        top = chosen_candidate(results[si], fid, si)[1]
        with st.container(key=f"metapanel_{si}"):
            render_meta(top.passcode, f"{fid}_{si}_{top.passcode}")
    else:
        md('<div class="mhead"><b>OCG META</b><span>Yu-Gi-Oh! Meta</span></div><div class="skel"></div><div class="skel"></div>'
           '<div class="skel" style="height:120px"></div>')

md('<a class="hasilpill" href="#hasil"><svg viewBox="0 0 24 24"><path d="M12 5v14M6 13l6 6 6-6"/></svg>Results</a>')
fresh = bool(results) and st.session_state.get("scrolled_fid") != fid
if results:
    st.session_state["scrolled_fid"] = fid
components.html(hasil_bootstrap(fresh, f"{fid}{int(fresh)}"), height=0)
md(FOOT)
