#!/usr/bin/env python3
"""Builds the static Viavo site (VIA-472) into the repository root.

  python3 -I _build/build.py            # base URL from VIAVO_BASE_URL or the default below

Sources: _build/content/<lang>.json (page copy), _build/site.css, _build/site.js,
_build/legal-src/** (the legal texts, copied verbatim into the new layout), assets/** (images, fonts, badges).
Outputs: language homes and answer pages, press, legal pages and localized support.
ops/ (the internal report, VIA-399) is never touched. Root files for search (sitemap, robots, llms.txt) belong
to VIA-473; every page carries a <!-- seo:head --> marker for their additions.
"""
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qr as qrcode  # noqa: E402  _build/qr.py

# One place for the address: canonical, hreflang and og:url must be absolute, so a new domain is this one line.
BASE_URL = os.environ.get('VIAVO_BASE_URL', 'https://viavo.app').rstrip('/')
APP_ID = '6761760437'
PT = '127870899'  # App Store Connect provider token (providerId) for campaign links, from VIA-474; clicks show in ASC → Analytics → Campaigns

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / '_build'

# Code, URL folder, hreflang, native and English names, direction and Open Graph locale.
LANGS = [
    ('ar', 'ar', 'ar', 'العربية', 'Arabic', 'rtl', 'ar_AR'),
    ('bg', 'bg', 'bg', 'Български', 'Bulgarian', 'ltr', 'bg_BG'),
    ('zh-hans', 'zh-hans', 'zh-Hans', '简体中文', 'Chinese Simplified', 'ltr', 'zh_CN'),
    ('zh-hant', 'zh-hant', 'zh-Hant', '繁體中文', 'Chinese Traditional', 'ltr', 'zh_TW'),
    ('hr', 'hr', 'hr', 'Hrvatski', 'Croatian', 'ltr', 'hr_HR'),
    ('cs', 'cs', 'cs', 'Čeština', 'Czech', 'ltr', 'cs_CZ'),
    ('nl', 'nl', 'nl', 'Nederlands', 'Dutch', 'ltr', 'nl_NL'),
    ('en', '', 'en', 'English', 'English', 'ltr', 'en_US'),
    ('fr', 'fr', 'fr', 'Français', 'French', 'ltr', 'fr_FR'),
    ('de', 'de', 'de', 'Deutsch', 'German', 'ltr', 'de_DE'),
    ('el', 'el', 'el', 'Ελληνικά', 'Greek', 'ltr', 'el_GR'),
    ('he', 'he', 'he', 'עברית', 'Hebrew', 'rtl', 'he_IL'),
    ('hi', 'hi', 'hi', 'हिन्दी', 'Hindi', 'ltr', 'hi_IN'),
    ('hu', 'hu', 'hu', 'Magyar', 'Hungarian', 'ltr', 'hu_HU'),
    ('id', 'id', 'id', 'Bahasa Indonesia', 'Indonesian', 'ltr', 'id_ID'),
    ('it', 'it', 'it', 'Italiano', 'Italian', 'ltr', 'it_IT'),
    ('ja', 'ja', 'ja', '日本語', 'Japanese', 'ltr', 'ja_JP'),
    ('ko', 'ko', 'ko', '한국어', 'Korean', 'ltr', 'ko_KR'),
    ('pl', 'pl', 'pl', 'Polski', 'Polish', 'ltr', 'pl_PL'),
    ('pt', 'pt', 'pt', 'Português', 'Portuguese', 'ltr', 'pt_BR'),
    ('ro', 'ro', 'ro', 'Română', 'Romanian', 'ltr', 'ro_RO'),
    ('ru', 'ru', 'ru', 'Русский', 'Russian', 'ltr', 'ru_RU'),
    ('sr', 'sr', 'sr-Latn', 'Srpski', 'Serbian', 'ltr', 'sr_RS'),
    ('sk', 'sk', 'sk', 'Slovenčina', 'Slovak', 'ltr', 'sk_SK'),
    ('sl', 'sl', 'sl', 'Slovenščina', 'Slovenian', 'ltr', 'sl_SI'),
    ('es', 'es', 'es', 'Español', 'Spanish', 'ltr', 'es_ES'),
    ('sv', 'sv', 'sv', 'Svenska', 'Swedish', 'ltr', 'sv_SE'),
    ('th', 'th', 'th', 'ไทย', 'Thai', 'ltr', 'th_TH'),
    ('tr', 'tr', 'tr', 'Türkçe', 'Turkish', 'ltr', 'tr_TR'),
    ('uk', 'uk', 'uk', 'Українська', 'Ukrainian', 'ltr', 'uk_UA'),
    ('ur', 'ur', 'ur', 'اردو', 'Urdu', 'rtl', 'ur_PK'),
    ('vi', 'vi', 'vi', 'Tiếng Việt', 'Vietnamese', 'ltr', 'vi_VN'),
]
L = {x[0]: dict(zip(('code', 'folder', 'hreflang', 'native', 'english', 'dir', 'og'), x)) for x in LANGS}
SITE_ONLY = {'bg'}
GAP = ['pl', 'cs', 'sk', 'ro', 'el', 'hu', 'hr', 'sr', 'uk']  # Siri does not speak these (apple.com feature availability, VIA-466)
# Pages that open with the Siri band (their language has no Siri, or the global English page). Elsewhere Siri speaks the
# reader's language, so a general, smaller band about the nine sits further down, without a screen.
STORY = set(GAP) | {'en'}
LATIN_HEADLINES = {'en', 'hr', 'cs', 'sk', 'nl', 'fr', 'de', 'hu', 'id', 'it', 'pl', 'pt', 'ro', 'sr', 'es', 'sv', 'tr', 'vi'}

APPS = [
    ('nav', ['Apple Maps', 'Google Maps', 'Waze']),
    ('music', ['Apple Music', 'Spotify', 'YouTube Music', 'Amazon Music', 'Deezer', 'Apple Podcasts']),
    ('radio', ['Simple Radio', 'TuneIn', 'iHeartRadio']),
    ('msg', ['WhatsApp', 'SMS', 'Telegram', 'Slack']),
    ('home', ['HomeKit', 'Calendar', 'Reminders']),
]
APP_ICON = {'Apple Maps': 'apple_maps', 'Google Maps': 'google_maps', 'Waze': 'waze', 'Apple Music': 'apple_music',
            'Spotify': 'spotify', 'YouTube Music': 'youtube_music', 'Amazon Music': 'amazon_music', 'Deezer': 'deezer',
            'Apple Podcasts': 'apple_podcasts', 'Simple Radio': 'simple_radio', 'TuneIn': 'tunein', 'iHeartRadio': 'iheartradio',
            'WhatsApp': 'whatsapp', 'Telegram': 'telegram', 'Slack': 'slack', 'HomeKit': 'home', 'Calendar': 'calendar',
            'Reminders': 'reminders'}
GROUP_ICONS = ['road', 'music', 'people', 'plans', 'more', 'carplay']
CONVO = [('route', 'road'), ('places', 'pin'), ('music', 'music'), ('messages', 'people')]

SYMBOLS = '''<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-road" viewBox="0 0 24 24"><path d="M12 3.5 18.5 19.5 12 16 5.5 19.5Z"/></symbol>
<symbol id="i-music" viewBox="0 0 24 24"><path d="M9 17.5V5.5l10-2v12"/><circle cx="6.5" cy="17.5" r="2.5"/><circle cx="16.5" cy="15.5" r="2.5"/></symbol>
<symbol id="i-people" viewBox="0 0 24 24"><path d="M5 4.5h14a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5H10l-4.5 3.5v-3.5H5A1.5 1.5 0 0 1 3.5 15V6A1.5 1.5 0 0 1 5 4.5Z"/></symbol>
<symbol id="i-plans" viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/></symbol>
<symbol id="i-more" viewBox="0 0 24 24"><rect x="4" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.8"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.8"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.8"/></symbol>
<symbol id="i-pin" viewBox="0 0 24 24"><path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/></symbol>
<symbol id="i-carplay" viewBox="0 0 24 24"><rect x="3" y="4.5" width="18" height="12.5" rx="2.5"/><circle cx="12" cy="10.75" r="2.75"/><path d="M9 20h6"/></symbol>
<symbol id="i-down" viewBox="0 0 24 24"><path d="M12 4v11M7 10.5l5 5 5-5M5 19.5h14"/></symbol>
<symbol id="i-phone" viewBox="0 0 24 24"><rect x="6.5" y="2.5" width="11" height="19" rx="2.5"/><path d="M10.5 18.5h3"/></symbol>
<symbol id="i-voice" viewBox="0 0 24 24"><path d="M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4"/></symbol>
</defs></svg>'''
MARK = ('<svg class="mark" viewBox="6 3 92 92" aria-hidden="true"><g><path d="M34 27 L62 85 L90 27" opacity=".2"/>'
        '<path d="M24 19 L52 77 L80 19" opacity=".45"/><path d="M14 11 L42 69 L70 11"/></g></svg>')
BRAND = re.compile(r'((?:[֐-׿؀-ۿ]+-)?(?:Viavo Plus|Viavo|Siri|CarPlay|App Store|ChatGPT|Gemini|iPhone|AI))')

e = html.escape


def brandsafe(s):
    """Escapes text and keeps Latin brand words on one line, isolated from the surrounding direction (RTL pages)."""
    return BRAND.sub(r'<span class="nw">\1</span>', e(s))


def rel(depth):
    return '../' * depth


def store_url(lang, campaign=None):
    q = f'ct={campaign or "site-" + lang}' + (f'&pt={PT}&mt=8' if PT else '')
    return f'https://apps.apple.com/app/viavo/id{APP_ID}?{q}'


def page_url(lang, path=''):
    f = L[lang]['folder']
    return f'{BASE_URL}/{f + "/" if f else ""}{path}'


def exists(p):
    return (ROOT / p).exists()


def picture(base, widths, sizes, alt, r, w, h, eager=False, cls='', hidden=False):
    srcs = lambda ext: ', '.join(f'{r}assets/img/{base}-{x}.{ext} {x}w' for x in widths)
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<picture{" hidden" if hidden else ""}{f" class={cls}" if cls else ""}>'
            f'<source type="image/avif" srcset="{srcs("avif")}" sizes="{sizes}">'
            f'<source type="image/webp" srcset="{srcs("webp")}" sizes="{sizes}">'
            f'<img src="{r}assets/img/{base}-{widths[0]}.webp" width="{w}" height="{h}" alt="{e(alt)}" {load} decoding="async"></picture>')


def css(r):
    fonts = (ROOT / 'assets/fonts/fonts.css').read_text()
    fonts = re.sub(r'url\(([^)]+\.woff2)\)', lambda m: f'url({r}assets/fonts/{m.group(1)})', fonts)
    body = (SRC / 'site.css').read_text()
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    body = re.sub(r'\s*\n\s*', '', body)
    return re.sub(r'/\*.*?\*/\s*', '', fonts).replace('\n', '') + body


JS_VERSION = None
ANSWER_LINKS = {}  # lang -> [(slug, label)], filled in main() from _build/seo/pages
# Answer pages (VIA-473), live since the owner's yes on 2026-11-03; VIAVO_ANSWERS=0 builds without them.
ANSWERS_LIVE = os.environ.get('VIAVO_ANSWERS', '1') == '1'


def auto_lang_script(available):
    """Root page only: send a visitor whose browser prefers one of our languages to /<lang>/, before anything paints.
    A language picked by hand (stored by site.js) wins over the browser; English or no match stays on /."""
    folders = {L[c]['code']: L[c]['folder'] for c in sorted(available) if L[c]['folder']}
    js = (
        "(function(){try{var F=%s,s=localStorage.getItem('viavo-lang');"
        "if(/[?&]lang=en(&|$)/.test(location.search)){localStorage.setItem('viavo-lang','en');return}"
        "function pick(t){t=(t||'').toLowerCase();var b=t.split('-')[0];"
        "if(b==='zh')return /-(tw|hk|mo|hant)/.test(t)?'zh-hant':'zh-hans';"
        "if(b==='iw')return 'he';if(b==='bs')return 'hr';if(b==='en')return 'en';"
        "return F[b]?b:null}"
        "var c=s;if(!c){var ls=navigator.languages||[navigator.language];for(var i=0;i<ls.length;i++){c=pick(ls[i]);if(c)break}}"
        "if(c&&c!=='en'&&F[c]){try{if(localStorage.getItem('viavo_team')!=='1'&&!navigator.webdriver){"
        "var id=sessionStorage.getItem('viavo_s');if(!id){var u=crypto.getRandomValues(new Uint8Array(16)),t='';"
        "for(var k=0;k<16;k++)t+=String.fromCharCode(u[k]);id=btoa(t).replace(/\\+/g,'-').replace(/\\//g,'_').replace(/=+$/,'');sessionStorage.setItem('viavo_s',id)}"
        "var Q=new URLSearchParams(location.search);navigator.sendBeacon('https://mjepxubktjnrkliidnzj.supabase.co/functions/v1/site-hit',"
        "new Blob([JSON.stringify({e:'lang_auto',p:location.pathname,l:'en',s:id,r:document.referrer,us:Q.get('utm_source')||'',"
        "um:Q.get('utm_medium')||'',uc:Q.get('utm_campaign')||'',ct:'',tz:Intl.DateTimeFormat().resolvedOptions().timeZone||'',"
        "bl:navigator.language||''})],{type:'text/plain'}))}}catch(x){}"
        "try{sessionStorage.setItem('viavo_redirect_ref',document.referrer?new URL(document.referrer).hostname:'')}catch(x){}"
        "location.replace(F[c]+'/'+location.search+location.hash)}}catch(e){}})();"
    ) % json.dumps(folders, separators=(',', ':'))
    return f'<script>{js}</script>\n'


def head(lang, title, desc, canonical, r, alternates='', og_image=None, og_title=None, early=''):
    li = L[lang]
    preload = ''
    if lang in LATIN_HEADLINES:
        preload = (f'<link rel="preload" href="{r}assets/fonts/space-grotesk-latin.woff2" as="font" type="font/woff2" crossorigin>'
                   f'<link rel="preload" href="{r}assets/fonts/manrope-latin.woff2" as="font" type="font/woff2" crossorigin>')
    og = og_image or f'{BASE_URL}/assets/og/{lang}.jpg'
    return f'''<!doctype html>
<html lang="{li["hreflang"]}" dir="{li["dir"]}">
<head>
<meta charset="utf-8">
{early}<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
{alternates}<meta property="og:type" content="website">
<meta property="og:site_name" content="Viavo">
<meta property="og:title" content="{e(og_title or title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{li["og"]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0B0C10">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#F4F3EF">
<link rel="icon" href="{r}assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{r}assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{r}assets/apple-touch-icon.png">
{preload}<style>{css(r)}</style>
<script src="{r}assets/site.js?v={JS_VERSION}" defer></script>
<!-- seo:head -->
</head>
'''


def header(T, lang, r, available, here=None, page_paths=None, campaign=None):
    items = []
    for code, *_ in LANGS:
        if code not in available:
            continue
        cur = ' aria-current="true"' if code == lang else ''
        href = r + (page_paths or {}).get(code, L[code]['folder'] + '/' if L[code]['folder'] else '')
        items.append(f'<li><a href="{href}" lang="{L[code]["hreflang"]}" hreflang="{L[code]["hreflang"]}"{cur}>{L[code]["native"]}</a></li>')
    home = r + (L[lang]['folder'] + '/' if L[lang]['folder'] and lang in available else '')
    press_cur = ' aria-current="page"' if here == 'press' else ''
    safety_cur = ' aria-current="page"' if here == 'safety' else ''
    return f'''<a class="skip" href="#main">{e(T["skip"])}</a>
<header class="hdr"><div class="wrap">
<a class="logo" href="{home}" aria-label="Viavo">{MARK}<span>viavo</span></a>
<nav class="nav" aria-label="Viavo"><a href="{home}#features">{e(T["nFeatures"])}</a><a href="{safety_href(lang, r)}"{safety_cur}>{e(safety_copy(lang)["nav"])}</a><a href="{home}#languages">{e(T["nLanguages"])}</a><a href="{r}press/"{press_cur}>{e(T["nPress"])}</a></nav>
<div class="hdr-r">
<details class="lang"><summary aria-label="{e(T["nLangMenu"])}"><span>{L[lang]["native"]}</span><span class="chev"></span></summary><ul>{"".join(items)}</ul></details>
<a class="btn-store" href="{e(store_url(lang, campaign))}">App Store</a>
</div></div></header>
'''


def badge(lang, r, campaign=None, cls='badge'):
    if not exists(f'assets/badges/{lang}.svg'):
        return f'<a class="{cls} store-text" href="{e(store_url(lang, campaign))}">{{alt}}</a>'
    return f'<a class="{cls}" href="{e(store_url(lang, campaign))}"><img src="{r}assets/badges/{lang}.svg" alt="{{alt}}" width="160" height="54"></a>'


def qr(lang, T, r, campaign=None):
    name = campaign or lang
    if not exists(f'assets/qr/{name}.svg'):
        return ''
    return f'<div class="qr"><img data-qr-dir="{r}assets/qr/" src="{r}assets/qr/{name}.svg" alt="" width="64" height="64" loading="lazy"><span>{e(T["scan"])}</span></div>'


def footer(T, lang, r, available, campaign=None):
    home = r + (L[lang]['folder'] + '/' if L[lang]['folder'] and lang in available else '')
    ru = lang in ('ru', 'uk')
    def legal(section):
        locale = 'ru' if ru else lang
        suffix = f'{locale}/' if (SRC / 'legal-src' / section / locale / 'index.html').is_file() else ''
        return f'{r}{section}/{suffix}'
    folder = L[lang]['folder'] + '/' if L[lang]['folder'] else ''
    answers = ''.join(f'<a href="{r}{folder}{slug}/">{e(label)}</a>' for slug, label in ANSWER_LINKS.get(lang, []))
    langs = ''.join(f'<li><a href="{r}{L[c]["folder"] + "/" if L[c]["folder"] else ""}" lang="{L[c]["hreflang"]}">{L[c]["native"]}</a></li>'
                    for c, *_ in LANGS if c in available)
    return f'''<footer class="wrap grid ftr">
<div class="brand"><a class="logo" href="{home}" aria-label="Viavo">{MARK}<span>viavo</span></a><small>{brandsafe(T["eyebrow"])}</small>{badge(lang, r, campaign or "site-" + lang + "-footer").replace("{alt}", e(T["badgeAlt"]))}</div>
<nav aria-label="{e(T["fPrivacy"])}"><a href="{legal("privacy")}">{e(T["fPrivacy"])}</a><a href="{legal("terms")}">{e(T["fTerms"])}</a><a href="{legal("messengers")}">{e(T["fMessengers"])}</a><a href="{legal("support")}">{e(T["fSupport"])}</a><a href="{r}press/">{e(T["fPress"])}</a><a href="{safety_href(lang, r)}">{e(safety_copy(lang)["nav"])}</a>{answers}</nav>
<ul class="fl">{langs}</ul>
<div class="bot"><span>© 2026 Viavo</span><span>{brandsafe(T["tm"])}</span></div>
</footer>
'''


def mbar(T, lang, r):
    b = badge(lang, r, f'site-{lang}-bar').replace('{alt}', e(T['badgeAlt']))
    return (f'<div class="mbar" aria-hidden="false"><img class="ai" src="{r}assets/icon-120.png" alt="" width="40" height="40" loading="lazy">'
            f'<span class="t">Viavo<br><small style="font-weight:500;color:var(--cap)">{brandsafe(T["eyebrow"])}</small></span>{b}</div>')


def phone_lang(lang):
    return lang if exists(f'assets/img/phone-{lang}-route-660.webp') else 'en'


# The hero's "it's done" card: a real CarPlay frame in the speaking state, with the driver's phrase, Viavo's reply (the text
# the real app said, from the copy) and what happened. Shown only where carplay-<lang>-speaking exists; HERO_TALK=0 hides it.
HERO_TALK = os.environ.get('HERO_TALK', '1') == '1'  # owner's yes 2026-11-03


def speaking_screen(lang):
    for k in (f'carplay-{lang}-speaking', f'carplay-{lang}-night-speaking'):
        if exists(f'assets/img/{k}-1080.webp'):
            return k
    return None


def hero_screen(lang):
    for k in (f'carplay-{lang}-idle', f'carplay-{lang}-night-speaking', f'carplay-{lang}-listening'):
        if exists(f'assets/img/{k}-1080.webp'):
            return k
    return 'carplay-en-idle'


# Czech and Slovak typesetting keeps one-letter words (v, k, s, z, a, i, o, u) with the next word.
NBSP_LANGS = {'cs', 'sk'}


def typeset(lang, page):
    if lang not in NBSP_LANGS:
        return page
    headpart, body = page.split('</head>', 1)
    fix = lambda m: re.sub(r'(?<=[\s(>])([vkszaiouVKSZAIOU]) ', '\\1\u00a0', m.group(0))
    return headpart + '</head>' + re.sub(r'>[^<]+<', fix, body)


def home(lang, T, available):
    depth = 1 if L[lang]['folder'] else 0
    r = rel(depth)
    alts = ''.join(f'<link rel="alternate" hreflang="{L[c]["hreflang"]}" href="{page_url(c)}">\n' for c, *_ in LANGS if c in available)
    alts += f'<link rel="alternate" hreflang="x-default" href="{page_url("en")}">\n'
    m = T['meta']
    early = auto_lang_script(available) if lang == 'en' else ''
    out = [head(lang, m['title'], m['description'], page_url(lang), r, alts, og_title=m['ogTitle'], early=early), '<body>', SYMBOLS,
           header(T, lang, r, available)]
    alt_badge = e(T['badgeAlt'])
    q = T['qo'], T['qc']

    # hero
    talk = speaking_screen(lang) if HERO_TALK else None
    talk_card = ''
    if talk:
        talk_card = (f'<div class="talk" style="--q:\'{q[0]}\' \'{q[1]}\'"><p class="drv"><q>{e(T["examples"][0])}</q></p>'
                     f'<p class="via"><span class="who">Viavo</span>{brandsafe(T["replies"][0])}</p>'
                     f'<p class="done"><svg aria-hidden="true"><use href="#i-road"/></svg><span>{brandsafe(T["done"][0])}</span></p></div>')
    out.append(f'''<main id="main">
<section class="hero" id="top"><div class="wrap">
<h1 class="h1"><span>{brandsafe(T["h1a"])}</span> <span class="b">{brandsafe(T["h1b"])}</span></h1>
<p class="lead">{brandsafe(T["sub"])}</p>
<div class="cta-row">{badge(lang, r, f"site-{lang}-hero").replace("{alt}", alt_badge)}{qr(lang, T, r)}</div>
<p class="hero-demo"><a class="ul" href="#say">{e(T["demoLabel"])}</a></p>
<div class="hero-shot{"" if lang in STORY else " solo"}{" talking" if talk else ""}"><div class="glow"></div><div class="car"><div class="scr">{picture(talk or hero_screen(lang), (1080, 1920), "(max-width:760px) 230vw, 1060px", T["heroAlt"], r, 1920, 1080, eager=True)}</div></div>{talk_card}</div>
</div></section>
''')

    # Siri band: start with the page's own language when Siri lacks it
    order = ([lang] + [g for g in GAP if g != lang]) if lang in GAP else GAP
    words = [T['bandWords'][g] for g in order]
    shots = ''.join(picture(f'carplay-{g}-listening', (1080, 1920), '(max-width:760px) 230vw, 760px',
                            f'Viavo, CarPlay, {L[g]["english"]}', r, 1920, 1080, hidden=i > 0) for i, g in enumerate(order))
    names = T.get('langNames') or {}
    rows = ''.join(f'<div class="{"on" if i == 0 else ""}"><b lang="{L[g]["hreflang"]}">{L[g]["native"]}</b><span>{e(names.get(g, L[g]["english"]))}</span></div>'
                   for i, g in enumerate(order))
    general = ''
    folder_ = L[lang]['folder'] + '/' if L[lang]['folder'] else ''
    band_more = ''.join(f'<p class="more"><a class="ul" href="{r}{folder_}{slug}/">{e(label)} →</a></p>'
                        for slug, label in ANSWER_LINKS.get(lang, []) if slug == 'siri')
    if lang in STORY:
        out.append(f'''<section class="band" id="story" data-words='{e(json.dumps(words, ensure_ascii=False))}'><div class="wrap grid">
<div class="car"><div class="scr">{shots}</div></div>
<div class="txt"><h2 class="h2">{brandsafe(T["bandPre"])}<span class="w">{e(words[0])}</span>{e(T["bandPost"])} <span class="t">{brandsafe(T["bandTail"])}</span></h2>
<p class="lead">{brandsafe(T["bandSub"])}</p>{band_more}
<div class="gap">{rows}</div></div>
</div></section>
''')
    elif lang not in SITE_ONLY:
        plain = rows.replace('<div class="on">', '<div>')
        general = (f'<section class="sec band-g" id="story"><div class="wrap"><h2 class="h2">{brandsafe(T["bandSub"])}</h2>'
                   f'<div class="gap">{plain}</div></div></section>\n')

    # it does it
    pl = phone_lang(lang)
    exs = ''.join(f'''<button class="ex" type="button" aria-pressed="{"true" if i == 0 else "false"}"><q>{e(T["examples"][i])}</q>
<span class="rep"><span class="who">Viavo</span><span class="said">{brandsafe(T["replies"][i])}</span>
<span class="done"><svg aria-hidden="true"><use href="#i-{icon}"/></svg><span>{brandsafe(T["done"][i])}</span></span></span></button>''' for i, (scr, icon) in enumerate(CONVO))
    phones = ''.join(picture(f'phone-{pl}-{scr}', (660,), '300px', T['examples'][i], r, 1320, 2868, hidden=i > 0) for i, (scr, _) in enumerate(CONVO))
    out.append(f'''<section class="sec say" id="say" style="--q:'{q[0]}' '{q[1]}'"><div class="wrap grid">
<div class="txt"><h2 class="h2">{brandsafe(T["say"])}</h2><p class="lead">{brandsafe(T["sayLead"])}</p><div class="convo">{exs}</div>
<div class="demo-download">{badge(lang, r, f"site-{lang}-demo").replace("{alt}", alt_badge)}{qr(lang, T, r)}</div></div>
<div class="ph"><div class="phone"><div class="scr">{phones}<div class="island"></div></div></div></div>
</div></section>
''')
    out.append(safety_block(lang, r))

    # features
    cards = ''
    for i, (title, points, eg) in enumerate(T['groups']):
        egt = eg if GROUP_ICONS[i] == 'carplay' else q[0] + eg + q[1]
        lis = ''.join(f'<li>{brandsafe(p)}</li>' for p in points)
        more = (f'<p class="more"><a class="ul" href="#whatsapp">{brandsafe(T["whatsapp"]["title"])} →</a></p>'
                if GROUP_ICONS[i] == 'people' else '')
        cards += (f'<div class="card"><div class="ico"><svg aria-hidden="true"><use href="#i-{GROUP_ICONS[i]}"/></svg></div>'
                  f'<div class="in"><h3>{brandsafe(title)}</h3><ul>{lis}</ul>{more}<p class="eg">{brandsafe(egt)}</p></div></div>')
    out.append(f'<section class="sec" id="features"><div class="wrap grid cards"><h2 class="h2">{brandsafe(T["can"])}</h2>{cards}</div></section>\n')
    out.append(general)

    # works with
    chips = ''.join(f'<button type="button" data-cat="{c}" aria-pressed="{"true" if c == "all" else "false"}">{e(T["cats"][c])}</button>'
                    for c in ['all'] + [a for a, _ in APPS])
    tiles = ''
    for cat, names_ in APPS:
        for n in names_:
            src = f'{r}assets/img/app-{APP_ICON[n]}-112.webp' if n in APP_ICON else f'{r}assets/img/app-sms.svg'
            tiles += f'<li data-cat="{cat}"><img src="{src}" alt="" width="56" height="56" loading="lazy">{e(T["appNames"].get(n, n))}</li>'
    out.append(f'''<section class="sec works" id="works"><div class="wrap grid">
<div class="txt"><h2 class="h2">{brandsafe(T["works"])}</h2><p class="lead">{brandsafe(T["worksSub"])}</p><p class="more"><a class="ul" href="#whatsapp">{brandsafe(T["whatsapp"]["title"])} →</a></p></div>
<div class="apps"><div class="chips">{chips}</div><ul class="tiles">{tiles}</ul></div>
</div></section>
''')

    # WhatsApp availability and setup, localized alongside the feature and FAQ copy.
    wa = T['whatsapp']
    guides = ''.join(f'<p><a href="{r}{folder_}{slug}/">{e(label)}</a></p>'
                     for slug, label in ANSWER_LINKS.get(lang, []) if slug == 'whatsapp-carplay')
    out.append(f'''<section class="sec works" id="whatsapp"><div class="wrap grid">
<div class="txt"><h2 class="h2">{brandsafe(wa["title"])}</h2><p class="lead">{brandsafe(wa["availability"])}</p></div>
<div class="prose"><p>{brandsafe(wa["receive"])}</p><p>{brandsafe(wa["send"])}</p><p>{brandsafe(wa["setup"])}</p>{guides}
<p><a href="{r}messengers/{"ru/" if lang in ('ru', 'uk') else ""}">{e(T["lMessages"])}</a></p></div>
</div></section>
''')

    # languages
    cells = ''
    for c, *_ in LANGS:
        if c in SITE_ONLY:
            continue
        dot = '<span class="dot" aria-hidden="true"></span>' if c in GAP and lang not in SITE_ONLY else ''
        tag = 'a' if c in available else 'div'
        href = f' href="{r}{L[c]["folder"] + "/" if L[c]["folder"] else ""}"' if c in available else ''
        cells += f'<li><{tag}{href} lang="{L[c]["hreflang"]}"><b>{L[c]["native"]}</b><span lang="{L[lang]["hreflang"]}">{e(names.get(c, L[c]["english"]))}</span>{dot}</{tag}></li>'
    out.append(f'''<section class="sec langs" id="languages"><div class="wrap grid">
<div class="txt"><h2 class="h2">{brandsafe(T["langsTitle"])}</h2><p class="legend">{'<span class="dot"></span>' if lang not in SITE_ONLY else ''}<span>{brandsafe(T["legend"])}</span></p></div>
<ul class="lgrid">{cells}</ul>
</div></section>
''')

    # steps
    steps = ''.join(f'<div class="step"><span class="n">0{i + 1}</span><h3>{brandsafe(t)}</h3><p>{brandsafe(x)}</p></div>'
                    for i, (t, x) in enumerate(T['stepItems']))
    out.append(f'<section class="sec" id="start"><div class="wrap grid steps"><h2 class="h2">{brandsafe(T["steps"])}</h2>{steps}</div></section>\n')

    # faq
    ru = lang in ('ru', 'uk')
    qas = ''
    for i, item in enumerate(T['faqItems']):
        qq, aa = item[0], item[1]
        links = ''
        if i == 0:
            links = ''.join(f'<div class="links"><a class="ul" href="{r}{folder_}{slug}/">{e(label)} →</a></div>'
                            for slug, label in ANSWER_LINKS.get(lang, []) if slug != 'siri')
        if i == len(T['faqItems']) - 1:
            links = (f'<div class="links"><a class="ul" href="{r}privacy/{"ru/" if ru else ""}">{e(T["lPrivacy"])}</a>'
                     f'<a class="ul" href="{r}messengers/{"ru/" if ru else ""}">{e(T["lMessages"])}</a></div>')
        if qq == T['whatsapp']['title']:
            links = f'<div class="links"><a class="ul" href="#whatsapp">{brandsafe(qq)} →</a></div>'
        qas += f'<details{" open" if i == 0 else ""}><summary><span>{brandsafe(qq)}</span><span class="pm" aria-hidden="true"></span></summary><div class="a"><p>{brandsafe(aa)}</p>{links}</div></details>'
    out.append(f'<section class="sec faq" id="faq"><div class="wrap grid"><h2 class="h2">{brandsafe(T["faq"])}</h2><div class="qa">{qas}</div></div></section>\n')

    # download
    out.append(f'''<section class="dl" id="download"><div class="wrap">
<img class="appicon" src="{r}assets/icon-208.png" alt="" width="104" height="104" loading="lazy">
<h2 class="h2">{brandsafe(T["cta"])}</h2><p class="lead">{brandsafe(T["ctaSub"])}</p>
<div class="cta-row">{badge(lang, r, f"site-{lang}-cta").replace("{alt}", alt_badge)}{qr(lang, T, r)}</div>
</div></section>
</main>
''')
    out.append(footer(T, lang, r, available))
    out.append(mbar(T, lang, r))
    out.append('</body>\n</html>\n')
    return ''.join(out)


SAFETY = {}
SOURCES = []
RISK = (('dial', 12.2), ('text', 6.1), ('reach', 4.8), ('talk', 2.2))
RISK_ORDER = ('dial', 'text', 'reach', 'talk', 'base')
RISK_TOP = max(v for _, v in RISK)


def safety_copy(lang):
    return SAFETY.get(lang) or SAFETY['en']


def safety_href(lang, r):
    f = L[lang]['folder'] if lang in SAFETY else ''
    return f'{r}{f + "/" if f else ""}safety/'


def source(key):
    return next((i + 1, s) for i, s in enumerate(SOURCES) if s['id'] == key)


def cited(text, S):
    def ref(m):
        n, _ = source(m.group(1))
        return f'<sup class="ref"><a href="#src-{n}" aria-label="{e(S["source"])} {n}">{n}</a></sup>'
    return re.sub(r'\[\[(\w+)\]\]', ref, brandsafe(text))


def uncited(text):
    return brandsafe(re.sub(r'\s*\[\[\w+\]\]', '', text))


def risk_bars(S, keys, fixes=None):
    value = dict(RISK, base=1)
    rows = ''
    for k in keys:
        fix = f'<span class="bfix"><span class="who">{e(S["with"])}</span>{brandsafe(fixes[k])}</span>' if fixes and k in fixes else ''
        rows += (f'<li{" class=base" if k == "base" else ""}><span class="bl">{brandsafe(S["risk"][k])}</span>'
                 f'<span class="bt"><span class="bf" style="--p:{value[k] / RISK_TOP:.3f}"></span><span class="bv">{e(S["x"][k])}</span></span>{fix}</li>')
    return f'<ol class="bars">{rows}</ol>'


def dots(total, marked, cls):
    return f'<div class="dots {cls}" aria-hidden="true">' + ''.join('<i class="m"></i>' if i >= total - marked else '<i></i>' for i in range(total)) + '</div>'


def road(S):
    segs = ''.join(f'<span class="sg"><i>{e(S["sec"].format(n=k))}</i><b></b><i>{e(S["m"].format(n=25 * k))}</i></span>' for k in range(1, 6))
    return f'<div class="road" aria-hidden="true">{segs}</div>'


def safety_block(lang, r):
    S = safety_copy(lang)
    H = S['home']
    C = H['chart']
    links = ' · '.join(f'<a href="{e(src["url"])}" rel="noopener">{e(src["short"])}</a>' for src in (source(k)[1] for k in ('dingus', 'dingus19')))
    cards = (f'<div class="sf wide"><figure><h3>{brandsafe(C["title"])}</h3><figcaption class="l">{brandsafe(C["sub"])}</figcaption>{risk_bars(S, RISK_ORDER)}'
             f'<p class="note">{uncited(C["handsfree"])}</p><p class="src">{e(S["page"]["sourcesTitle"])}: {links}</p></figure>'
             f'<p class="fix"><span class="who">{e(S["with"])}</span>{brandsafe(C["fix"])}</p></div>')
    for tile in H['tiles']:
        _, src = source(tile['src'])
        cards += (f'<div class="sf"><figure><p class="n">{e(tile["n"])}</p><figcaption class="l">{uncited(tile["label"])}</figcaption>{dots(100, 7, "d100")}'
                  f'<p class="src">{e(S["source"])}: <a href="{e(src["url"])}" rel="noopener">{e(src["short"])}</a></p></figure>'
                  f'<p class="fix"><span class="who">{e(S["with"])}</span>{brandsafe(tile["fix"])}</p></div>')
    return f'''<section class="safety" id="safety"><div class="wrap">
<p class="eyebrow">{brandsafe(H["eyebrow"])}</p><h2 class="h2">{brandsafe(H["title"])}</h2><p class="lead">{brandsafe(H["lead"])}</p>
<div class="sfacts">{cards}</div>
<div class="s-how"><p>{brandsafe(H["how"])}</p><a class="ul" href="{safety_href(lang, r)}">{brandsafe(H["more"])} →</a></div>
</div></section>
'''


def safety_page(lang, T, available):
    S = safety_copy(lang)
    P = S['page']
    folder = L[lang]['folder']
    rel_path = (folder + '/' if folder else '') + 'safety/'
    r = rel(rel_path.count('/'))
    langs = [c for c, *_ in LANGS if c in available and c in SAFETY]
    url = lambda c: f'{BASE_URL}/{(L[c]["folder"] + "/" if L[c]["folder"] else "")}safety/'
    alts = ''.join(f'<link rel="alternate" hreflang="{L[c]["hreflang"]}" href="{url(c)}">\n' for c in langs)
    alts += f'<link rel="alternate" hreflang="x-default" href="{url("en")}">\n'
    campaign = f'site-{lang}-safety'
    page_paths = {c: (L[c]['folder'] + '/' if L[c]['folder'] else '') + 'safety/' for c in langs}
    out = [head(lang, P['title'], P['description'], url(lang), r, alts), '<body>', SYMBOLS,
           header(T, lang, r, available, here='safety', page_paths=page_paths, campaign=campaign)]
    c = lambda key: cited(P[key], S)
    fix = lambda key: f'<p class="fix"><span class="who">{e(S["with"])}</span>{brandsafe(P[key])}</p>'
    steps = lambda items: ''.join(f'<li><span>{brandsafe(x)}</span></li>' for x in items)
    points = ''.join(f'<li>{cited(x, S)}</li>' for x in P['points'])
    srcs = ''.join(f'<li id="src-{i + 1}"><span>{e(s["cite"])}</span> <a href="{e(s["url"])}" rel="noopener">{e(re.sub(r"^https?://(www\.)?", "", s["url"]).split("/")[0])}</a></li>'
                   for i, s in enumerate(SOURCES))
    out.append(f'''<main id="main" class="sp">
<section class="hero"><div class="wrap">
<p class="eyebrow">{brandsafe(P["eyebrow"])}</p>
<h1 class="h1"><span>{brandsafe(P["h1a"])}</span> <span class="b">{brandsafe(P["h1b"])}</span></h1>
<p class="lead">{c("lead")}</p>
</div></section>
<section class="sec"><div class="wrap grid sp-row">
<div class="txt"><h2 class="h2">{brandsafe(P["scaleTitle"])}</h2><p class="lead">{c("scaleText")}</p></div>
<figure class="fig">{dots(53, 0, "d53")}<figcaption>{c("scaleCaption")}</figcaption></figure>
</div></section>
<section class="sec"><div class="wrap grid sp-row">
<div class="txt"><h2 class="h2">{brandsafe(P["riskTitle"])}</h2><p class="lead">{c("riskLead")}</p></div>
<figure class="fig"><figcaption>{c("riskCaption")}</figcaption>{risk_bars(S, RISK_ORDER, P["riskFix"])}<p class="note">{c("riskHandsfree")}</p></figure>
</div></section>
<section class="sec"><div class="wrap grid sp-row">
<div class="txt"><h2 class="h2">{brandsafe(P["eyesTitle"])}</h2><p class="lead">{c("eyesText")}</p><p class="lead">{c("eyesMore")}</p></div>
<figure class="fig">{road(S)}<figcaption>{c("eyesCaption")}</figcaption>{fix("eyesFix")}</figure>
</div></section>
<section class="sec"><div class="wrap grid sp-row">
<div class="txt"><h2 class="h2">{brandsafe(P["lawsTitle"])}</h2><p class="lead">{c("lawsText")}</p></div>
<figure class="fig">{dots(100, 7, "d100")}<figcaption>{c("lawsCaption")}</figcaption>{fix("lawsFix")}</figure>
</div></section>
<section class="sec"><div class="wrap grid sp-viavo">
<div class="txt"><h2 class="h2">{brandsafe(P["viavoTitle"])}</h2><p class="lead">{c("viavoLead")}</p></div>
<div class="flows"><div class="flow off"><h3><svg aria-hidden="true"><use href="#i-phone"/></svg><span>{brandsafe(P["phoneTitle"])}</span></h3><ol>{steps(P["phoneSteps"])}</ol><p class="eyes">{brandsafe(P["phoneEyes"])}</p></div>
<div class="flow on"><h3><svg aria-hidden="true"><use href="#i-voice"/></svg><span>{brandsafe(P["viavoName"])}</span></h3><ol>{steps(P["viavoSteps"])}</ol><p class="eyes">{brandsafe(P["viavoEyes"])}</p></div></div>
<ul class="pts">{points}</ul>
</div></section>
<section class="sec srcs-sec" id="sources"><div class="wrap grid">
<h2 class="h2">{brandsafe(P["sourcesTitle"])}</h2><ol class="srcs">{srcs}</ol>
</div></section>
<section class="dl"><div class="wrap">
<img class="appicon" src="{r}assets/icon-208.png" alt="" width="104" height="104" loading="lazy">
<h2 class="h2">{brandsafe(P["ctaTitle"])}</h2><p class="lead">{brandsafe(T["ctaSub"])}</p>
<div class="cta-row">{badge(lang, r, campaign).replace("{alt}", e(T["badgeAlt"]))}{qr(lang, T, r)}</div>
</div></section>
</main>
''')
    out.append(footer(T, lang, r, available, campaign))
    out.append(mbar(T, lang, r))
    out.append('</body>\n</html>\n')
    return rel_path, typeset(lang, ''.join(out))


def press(T, available):
    lang, r = 'en', '../'
    m = T['meta']
    out = [head(lang, m['pressTitle'], m['pressDescription'], f'{BASE_URL}/press/', r), '<body>', SYMBOLS,
           header(T, lang, r, available, here='press', page_paths={'en': 'press/'})]
    p = json.loads((SRC / 'content/press.json').read_text())
    facts = ''.join(f'<div class="fact"><span>{e(k)}</span><b>{brandsafe(v)}</b></div>' for k, v in p['facts'])
    tile = lambda href, img, label, cls: f'<a href="{href}" download><span class="tile {cls}">{img}</span><span>↓ {e(label)}</span></a>'
    icon = f'<img src="{r}assets/icon-208.png" alt="" width="76" height="76" style="border-radius:17px" loading="lazy">'
    mark = f'<img src="{r}assets/press/viavo-mark.svg" alt="" width="64" height="64" loading="lazy">'
    wm_d = f'<img src="{r}assets/press/viavo-wordmark-light.png" alt="" width="110" height="59" loading="lazy">'
    wm_l = f'<img src="{r}assets/press/viavo-wordmark-dark.png" alt="" width="110" height="59" loading="lazy">'
    assets = (f'<div class="asset"><div class="t"><b>App icon</b><span>PNG · SVG</span></div><div class="tw">'
              f'{tile(r + "assets/press/viavo-app-icon-1024.png", icon, "PNG 1024 px", "dk")}{tile(r + "assets/press/viavo-app-icon.svg", icon, "SVG", "lt")}</div></div>'
              f'<div class="asset"><div class="t"><b>Mark</b><span>SVG · PNG</span></div><div class="tw">'
              f'{tile(r + "assets/press/viavo-mark.svg", mark, "SVG", "dk")}{tile(r + "assets/press/viavo-mark-1024.png", mark, "PNG 1024 px", "lt")}</div></div>'
              f'<div class="asset"><div class="t"><b>Wordmark</b><span>PNG</span></div><div class="tw">'
              f'{tile(r + "assets/press/viavo-wordmark-light.png", wm_d, "On dark", "dk")}{tile(r + "assets/press/viavo-wordmark-dark.png", wm_l, "On light", "lt")}</div></div>')
    cps = ''.join(f'<div class="shot cp"><a class="im" href="{r}assets/press/{f}.png" download>{picture(f, (1080,), "(max-width:760px) 100vw, 384px", label, r, 1920, 1080)}</a>'
                  f'<div class="row"><span>{e(label)}</span><span>PNG</span></div></div>' for f, label in p['carplay'])
    ips = ''.join(f'<div class="shot ip"><a class="im" href="{r}assets/press/{f}.png" download>{picture(f, (660,), "(max-width:760px) 50vw, 180px", label, r, 1320, 2868)}</a>'
                  f'<div class="row"><span>{e(label)}</span></div></div>' for f, label in p['phone'])
    says = ''.join(f'<li><q>{e(q_)}</q><span>{brandsafe(res)}</span></li>' for q_, res in p['says'])
    zips = ''.join(f'<a class="pill" href="{r}assets/press/viavo-screens-{c}.zip" download lang="{L[c]["hreflang"]}">{e(n)} <span style="color:var(--cap)">ZIP</span></a>'
                   for c, n in p['shotsLangs'])
    why = ''.join(f'<p class="lead">{brandsafe(x)}</p>' for x in p['why'])
    out.append(f'''<main id="main" class="press">
<section class="hero" style="text-align:start"><div class="wrap">
<h1 class="h1">{e(p["title"])}</h1><p class="lead intro">{brandsafe(p["lead"])}</p>
</div></section>
<section class="sec"><div class="wrap grid why"><div class="txt"><h2 class="h2">{e(p["whyTitle"])}</h2>{why}</div>
<figure class="vid"><video controls preload="none" playsinline poster="{r}assets/press/viavo-preview-en-poster.jpg" width="886" height="1920"><source src="{r}assets/press/viavo-preview-en.mp4" type="video/mp4"></video>
<figcaption><a class="ul" href="{r}assets/press/viavo-preview-en.mp4" download>{e(p["videoTitle"])}</a> · {e(p["videoCaption"])}</figcaption></figure></div></section>
<section class="sec"><div class="wrap"><h2 class="h2">{e(p["saysTitle"])}</h2><ul class="says" style="--q:'\u201c' '\u201d'">{says}</ul><p class="lead" style="margin-top:24px">{brandsafe(p["saysNote"])}</p></div></section>
<section class="sec"><div class="wrap grid facts"><h2 class="h2">{e(p["factsTitle"])}</h2>{facts}</div></section>
<section class="sec"><div class="wrap grid kit"><div class="hd"><h2 class="h2">{e(p["logosTitle"])}</h2><a class="pill" href="{r}assets/press/viavo-press-kit.zip" download><svg width="18" height="18" style="fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round" aria-hidden="true"><use href="#i-down"/></svg>{e(p["zip"])}</a></div>{assets}</div></section>
<section class="sec shots"><div class="wrap grid"><h2 class="h2" style="grid-column:1/-1">{e(p["shotsTitle"])}</h2>
<p class="cap">{e(p["shotsLangsNote"])}</p><div class="zips">{zips}</div>
<p class="cap">CarPlay · 1920 × 1080 PNG</p>{cps}<p class="cap">iPhone · 1320 × 2868 PNG</p>{ips}</div></section>
<section class="contact"><div class="wrap"><h2 class="h2">{e(p["contactTitle"])}</h2><p class="lead">{brandsafe(p["contact"])}</p>
<a class="mail" href="{r}support/">{e(p["contactLink"])}</a></div></section>
</main>
''')
    out.append(footer(T, lang, r, available))
    out.append('</body>\n</html>\n')
    return ''.join(out)


def not_found(T, available):
    """GitHub Pages serves /404.html for unknown paths at any depth, so its links are absolute."""
    r = BASE_URL + '/'
    page_head = head('en', 'Page not found · Viavo', T['meta']['description'], BASE_URL + '/', r)
    page_head = page_head.replace(f'<link rel="canonical" href="{BASE_URL}/">\n', '<meta name="robots" content="noindex">\n')
    out = [page_head, '<body>', SYMBOLS,
           header(T, 'en', r, available)]
    out.append(f'''<main id="main"><section class="hero" style="padding-block:120px"><div class="wrap">
<p class="eyebrow">404</p><h1 class="h1"><span>This page took a wrong turn.</span></h1>
<p class="lead">The address may have changed when the site moved. Start from the home page or pick your language below.</p>
<div class="cta-row"><a class="btn-store" style="height:48px;padding:0 24px;font-size:16px" href="{r}">Viavo home</a></div>
</div></section></main>
''')
    out.append(footer(T, 'en', r, available))
    out.append('</body>\n</html>\n')
    return ''.join(out)


# ---------------------------------------------------------------- answer pages (texts from VIA-473)
# _build/seo/pages/<lang>/<slug>.md: front matter + a small Markdown subset (## headings, paragraphs, - / 1. lists,
# pipe tables, **bold**, *italic*, [text](url), a bare "[...]" line = the App Store button, <!-- notes --> dropped).
# The last section made of "**Question?** answer" paragraphs becomes the FAQ (and its FAQPage JSON-LD).

def read_answer(path):
    text = path.read_text()
    _, fm, body = text.split('---\n', 2)
    meta = {}
    for line in fm.splitlines():
        if ':' in line and not line.startswith(' '):
            k, v = line.split(':', 1)
            v = v.split('   #')[0].strip()
            meta[k.strip()] = v[1:-1] if len(v) > 1 and v[0] == v[-1] == '"' else v
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    return meta, body.strip()


def inline(t):
    t = e(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])', r'<em>\1</em>', t)
    t = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', r'<a href="\2">\1</a>', t)
    return t


def answer_blocks(body):
    blocks, cur = [], []
    for line in body.splitlines():
        if not line.strip():
            if cur: blocks.append(cur); cur = []
        else:
            cur.append(line)
    if cur: blocks.append(cur)
    return blocks


def answer_page(lang, slug, meta, body, T, available, pages):
    li = L[lang]
    folder = li['folder']
    rel_path = (folder + '/' if folder else '') + slug + '/'
    r = rel(rel_path.count('/'))
    canonical = f'{BASE_URL}/{rel_path}'
    same = [c for c in pages.get(slug, []) if c in available]
    alts = ''
    if len(same) > 1:
        alts = ''.join(f'<link rel="alternate" hreflang="{L[c]["hreflang"]}" href="{BASE_URL}/{(L[c]["folder"] + "/" if L[c]["folder"] else "") + slug}/">\n' for c in same)
        if 'en' in same:
            alts += f'<link rel="alternate" hreflang="x-default" href="{BASE_URL}/{slug}/">\n'
    campaign = f'{lang}-{slug}'
    blocks = answer_blocks(body)
    # split into sections by h2
    sections, cur = [], {'h2': None, 'blocks': []}
    for b in blocks:
        if b[0].startswith('## '):
            sections.append(cur); cur = {'h2': b[0][3:].strip(), 'blocks': [b[1:]] if len(b) > 1 else []}
        else:
            cur['blocks'].append(b)
    sections.append(cur)
    is_q = lambda b: len(b) == 1 and re.match(r'^\*\*[^*]+\*\*\s', b[0])
    faq_idx = max((i for i, sct in enumerate(sections) if sct['h2'] and sum(1 for b in sct['blocks'] if is_q(b)) >= 2), default=None)
    faq = []
    out_html = []
    for i, sct in enumerate(sections):
        if sct['h2']:
            out_html.append(f'<h2>{inline(sct["h2"])}</h2>')
        for b in sct['blocks']:
            first = b[0]
            if i == faq_idx and is_q(b):
                m = re.match(r'^\*\*([^*]+)\*\*\s+(.*)$', first)
                q_, a_ = m.group(1).strip(), m.group(2).strip()
                faq.append((q_, a_))
                out_html.append(f'<div class="qa-item"><h3>{inline(q_)}</h3><p>{inline(a_)}</p></div>')
            elif all(l.startswith('|') for l in b):
                rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in b]
                head_, body_ = rows[0], [x for x in rows[2:]]
                th = ''.join(f'<th scope="col">{inline(c)}</th>' for c in head_)
                trs = ''.join('<tr>' + ''.join((f'<th scope="row">{inline(c)}</th>' if j == 0 else f'<td>{inline(c)}</td>') for j, c in enumerate(x)) + '</tr>' for x in body_)
                out_html.append(f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
            elif all(re.match(r'^- ', l) for l in b):
                out_html.append('<ul>' + ''.join(f'<li>{inline(l[2:])}</li>' for l in b) + '</ul>')
            elif all(re.match(r'^\d+\. ', l) for l in b):
                out_html.append('<ol>' + ''.join(f'<li>{inline(re.sub(r"^\d+\. ", "", l))}</li>' for l in b) + '</ol>')
            elif len(b) == 1 and re.match(r'^\[[^\]]+\]$', first):
                label = first[1:-1]
                download = badge(lang, r, campaign).replace('{alt}', e(label))
                out_html.append(f'<div class="ans-cta cta-row">{download}{qr(lang, T, r, campaign)}</div>')
            else:
                para = ' '.join(b)
                cls = ' class="short"' if not out_html and para.startswith('**') else (' class="note"' if para.startswith('*') and not para.startswith('**') else '')
                out_html.append(f'<p{cls}>{inline(para)}</p>')
    jsonld = ''
    if faq:
        plain = lambda t: re.sub(r'\*+', '', t)
        data = {'@context': 'https://schema.org', '@type': 'FAQPage',
                'mainEntity': [{'@type': 'Question', 'name': plain(q_), 'acceptedAnswer': {'@type': 'Answer', 'text': plain(a_)}} for q_, a_ in faq]}
        jsonld = '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
    page_head = head(lang, meta['title'], meta['description'], canonical, r, alts).replace('<!-- seo:head -->', '<!-- seo:head -->\n' + jsonld)
    page_paths = {code: (L[code]['folder'] + '/' if L[code]['folder'] else '') + slug + '/' for code in same}
    out = [page_head, '<body>', SYMBOLS, header(T, lang, r, available, page_paths=page_paths, campaign=campaign)]
    home_href = r + (folder + '/' if folder else '')
    if slug == 'whatsapp-carplay':
        out_html.append(f'<p><a href="{home_href}#say">{e(T["demoLabel"])}</a></p>')
    out.append(f'''<main id="main" class="answer">
<div class="wrap ans-head"><p class="eyebrow"><a href="{home_href}">Viavo</a></p><h1>{inline(meta["h1"])}</h1></div>
<div class="wrap"><article class="prose ans">{"".join(out_html)}</article></div>
</main>
''')
    out.append(footer(T, lang, r, available, campaign))
    out.append('</body>\n</html>\n')
    return rel_path, typeset(lang, ''.join(out))


def answer_index():
    """{slug: [lang, ...]} and (lang, slug) -> (meta, body) for every answer page."""
    pages, data = {}, {}
    for f in sorted((SRC / 'seo/pages').glob('*/*.md')):
        lang, slug = f.parent.name, f.stem
        meta, body = read_answer(f)
        pages.setdefault(slug, []).append(lang)
        data[(lang, slug)] = (meta, body)
    return pages, data


def answer_label(meta):
    return meta.get('link_label') or meta['title'].split(':')[0].strip()


LEGAL_UI = {
    'en': {'privacy': 'Privacy Policy', 'terms': 'Terms', 'messengers': 'How Viavo handles your messages', 'support': 'Support',
           'contents': 'Contents'},
    'ru': {'privacy': 'Конфиденциальность', 'terms': 'Условия', 'messengers': 'Как Viavo обращается с сообщениями', 'support': 'Поддержка',
           'contents': 'Содержание'},
    'bg': {'privacy': 'Поверителност (EN)', 'terms': 'Условия (EN)', 'messengers': 'Съобщения (EN)', 'support': 'Помощ',
           'contents': 'Съдържание'},
}


def slug(text, i):
    return f's{i}'


def legal(path, T, available):
    """Wraps a legal page's verbatim text in the new layout; only the chrome around it changes."""
    src = (SRC / 'legal-src' / path / 'index.html').read_text()
    lang = path.partition('/')[2] or 'en'
    base = path.split('/')[0]
    depth = path.count('/') + 1
    r = rel(depth)
    title = re.search(r'<title>(.*?)</title>', src, re.S).group(1).strip()
    body = src.split('</header>', 1)[1].split('<footer>', 1)[0].strip()
    h1 = re.search(r'<h1>(.*?)</h1>', body, re.S).group(1)
    body = body.replace(f'<h1>{h1}</h1>', '', 1).strip()
    meta = ''
    mm = re.match(r'<p class="meta">(.*?)</p>', body, re.S)
    if mm:
        meta, body = mm.group(1), body[mm.end():].strip()
    toc, n = [], 0

    def anchor(m):
        nonlocal n
        n += 1
        toc.append((f's{n}', re.sub(r'<[^>]+>', '', m.group(1))))
        return f'<h2 id="s{n}">{m.group(1)}</h2>'
    body = re.sub(r'<h2>(.*?)</h2>', anchor, body, flags=re.S)
    # links inside the texts stay as they were: they were written for the same paths
    ui = LEGAL_UI[lang]
    tabs = []
    for key in ('privacy', 'terms', 'messengers', 'support'):
        target = f'{r}{key}/' + (f'{lang}/' if (SRC / 'legal-src' / key / lang / 'index.html').exists() else '')
        cur = ' aria-current="page"' if key == base else ''
        tabs.append(f'<a href="{target}"{cur}>{e(ui[key])}</a>')
    variants = {'en': f'{base}/'}
    variants.update({item.parent.name: f'{base}/{item.parent.name}/' for item in sorted((SRC / 'legal-src' / base).glob('*/index.html'))})
    other = ''.join(f'<a class="alt-lang" href="{r}{target}" hreflang="{code}">{e(L[code]["native"])}</a>'
                    for code, target in variants.items() if code != lang)
    toc_html = ''.join(f'<li><a href="#{i}">{e(t)}</a></li>' for i, t in toc)
    canonical = f'{BASE_URL}/{path}/'
    alts = ''
    if len(variants) > 1:
        alts = ''.join(f'<link rel="alternate" hreflang="{code}" href="{BASE_URL}/{target}">\n'
                       for code, target in {**variants, 'x-default': variants['en']}.items())
    TT = T[lang] if lang in T else T['en']
    desc = re.sub(r'<[^>]+>', '', meta)[:155] if meta else title
    out = [head(lang, title, desc, canonical, r, alts, og_image=f'{BASE_URL}/assets/og/{lang}.jpg'), '<body>', SYMBOLS,
           header(TT, lang, r, available, page_paths=variants)]
    toc_block = (f'<nav class="toc" aria-label="{e(ui["contents"])}"><b>{e(ui["contents"])}</b><ol>{toc_html}</ol></nav>' if toc else '')
    toc_m = (f'<details class="toc-m"><summary>{e(ui["contents"])}<span class="chev"></span></summary><ol>{toc_html}</ol></details>' if toc else '')
    out.append(f'''<main id="main">
<div class="wrap doc-nav"><nav class="tabs">{"".join(tabs)}</nav>{other}</div>
<div class="wrap doc-head"><h1>{h1}</h1>{f'<p class="meta">{meta}</p>' if meta else ''}{toc_m}</div>
<div class="wrap grid doc">{toc_block}<article class="prose">{body}</article></div>
</main>
''')
    out.append(footer(TT, lang, r, available))
    out.append('</body>\n</html>\n')
    return ''.join(out)


def main():
    global JS_VERSION
    js = (SRC / 'site.js').read_text()
    (ROOT / 'assets/site.js').write_text(js)
    JS_VERSION = hashlib.sha1(js.encode()).hexdigest()[:8]
    content = {}
    for c, *_ in LANGS:
        f = SRC / 'content' / f'{c}.json'
        if f.exists():
            content[c] = json.loads(f.read_text())
    en = content['en']
    available = set(content)
    for c in available:
        f = SRC / 'content/safety' / f'{c}.json'
        if f.exists():
            SAFETY[c] = json.loads(f.read_text())
    SOURCES.extend(json.loads((SRC / 'content/safety/sources.json').read_text()))
    pages, answers = answer_index() if ANSWERS_LIVE else ({}, {})
    for (lang_, slug), (meta, _) in answers.items():
        ANSWER_LINKS.setdefault(lang_, []).append((slug, answer_label(meta)))
    for c in SAFETY:
        rel_path, page = safety_page(c, {**en, **content[c]}, available)
        (ROOT / rel_path).mkdir(parents=True, exist_ok=True)
        (ROOT / rel_path / 'index.html').write_text(page)
    qr_dir = ROOT / 'assets/qr'
    qr_dir.mkdir(exist_ok=True)
    for token in ('seo-google-answers', 'seo-google-whatsapp', 'seo-google-site', 'google-paid-qr', 'ads-paid-qr'):
        (qr_dir / f'{token}.svg').write_text(qrcode.svg(qrcode.build(store_url('en', token))))
    for (lang_, slug), (meta, body) in answers.items():
        if re.search(r'^\[[^\]]+\]$', body, flags=re.M):
            campaign = f'{lang_}-{slug}'
            (qr_dir / f'{campaign}.svg').write_text(qrcode.svg(qrcode.build(store_url(lang_, campaign))))
        rel_path, page = answer_page(lang_, slug, meta, body, {**en, **content.get(lang_, {})}, available, pages)
        (ROOT / rel_path).mkdir(parents=True, exist_ok=True)
        (ROOT / rel_path / 'index.html').write_text(page)
    for c in available:
        (ROOT / f'assets/qr/{c}.svg').write_text(qrcode.svg(qrcode.build(store_url(c, f'site-{c}-qr'))))
    for c, T in content.items():
        TT = {**en, **T}
        out = ROOT / (L[c]['folder'] or '.') / 'index.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        page = typeset(c, home(c, TT, available))
        jsonld = SRC / 'seo/jsonld' / f'{c}.html'  # schema.org blocks from VIA-473
        if jsonld.exists():
            page = page.replace('<!-- seo:head -->', '<!-- seo:head -->\n' + jsonld.read_text().strip(), 1)
        out.write_text(page)
    (ROOT / 'press').mkdir(exist_ok=True)
    (ROOT / 'press/index.html').write_text(press(en, available))
    (ROOT / '404.html').write_text(not_found(en, available))
    for f in (SRC / 'seo/root').glob('*'):  # robots.txt, sitemap.xml, llms.txt, IndexNow key — owned by VIA-473
        (ROOT / f.name).write_bytes(f.read_bytes())
    for source in sorted((SRC / 'legal-src').rglob('index.html')):
        path = source.parent.relative_to(SRC / 'legal-src').as_posix()
        (ROOT / path).mkdir(parents=True, exist_ok=True)
        (ROOT / path / 'index.html').write_text(legal(path, content, available))
    print('built', sorted(available), 'base', BASE_URL)


if __name__ == '__main__':
    main()
