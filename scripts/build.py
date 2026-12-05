#!/usr/bin/env python3
"""Generate the static site from the public catalog and reviewed content."""
from pathlib import Path
from html import escape
from urllib.parse import urlparse, quote
import json
import re

ROOT = Path(__file__).resolve().parents[1]
HOST = "https://mjsplayground.github.io"
EMAIL = "mjsplayground90@gmail.com"
LANGS = ("es", "en")
CATALOG = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))

def e(value):
    return escape(str(value), quote=True)

def tr(lang, es, en):
    return es if lang == "es" else en

def route(lang, path="/"):
    return ("/en" if lang == "en" else "") + path

def product_path(product):
    return f"/{'apps' if product['type'] == 'app' else 'games'}/{product['slug']}/"

def local(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "mjsplayground.github.io" or parsed.query or parsed.fragment:
        raise ValueError(f"Not an approved portal URL: {url}")
    return parsed.path

def mail(subject=None):
    return "mailto:" + EMAIL + ("?subject=" + quote(subject) if subject else "")

def localized(value):
    return isinstance(value, dict) and all(isinstance(value.get(lang), str) and value[lang].strip() for lang in LANGS)

def validate_catalog():
    if CATALOG.get("schemaVersion") != 1 or not isinstance(CATALOG.get("products"), list):
        raise ValueError("Unsupported catalog structure")
    ids, routes = set(), set()
    for p in CATALOG["products"]:
        if p["id"] in ids or p["slug"] in routes or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p["slug"]):
            raise ValueError("Duplicate/invalid product identifier or slug")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", p["id"]):
            raise ValueError("Invalid product identifier")
        ids.add(p["id"]); routes.add(p["slug"])
        if p["type"] not in ("app", "game") or not p["name"].strip() or not localized(p["description"]):
            raise ValueError("Invalid product type/name/description")
        if p["status"] not in ("preview", "beta", "published", "archived"):
            raise ValueError("Drafts and unknown states must not enter the public catalog")
        if "statusLabel" in p and not localized(p["statusLabel"]):
            raise ValueError("Invalid localized status label")
        if not p["platforms"] or not all(isinstance(x, str) and x for x in p["platforms"]):
            raise ValueError("Missing platform")
        base = product_path(p)
        for key, suffix in (("pageUrl", ""), ("privacyUrl", "privacy/"), ("supportUrl", "support/")):
            if local(p[key]) != base + suffix:
                raise ValueError(f"Invalid canonical route {p['id']}: {key}")
        if not isinstance(p["accountRequired"], bool) or not isinstance(p["promotionEligible"], bool):
            raise ValueError("Explicit account and promotion flags required")
        if p["promotionEligible"] and p["status"] != "published":
            raise ValueError("Only published products can be promoted")
        if p["status"] == "published" and not p["storeLinks"]:
            raise ValueError("Published products require an approved official distribution link")
        for item in p["storeLinks"]:
            u = urlparse(item["url"])
            if u.scheme != "https" or u.netloc not in {"play.google.com", "apps.apple.com", "store.steampowered.com", "mjsplayground.itch.io"}:
                raise ValueError("Store destination not in allowlist")
        if p["accountRequired"]:
            if local(p["deleteAccountUrl"]) != base + "delete-account/":
                raise ValueError("Account product requires a real deletion resource")
            for lang in LANGS:
                if not (ROOT / "content" / p["slug"] / f"delete-account.{lang}.html").is_file():
                    raise ValueError("Account deletion page content missing")
        elif p.get("deleteAccountUrl"):
            raise ValueError("No fictional deletion route for products without accounts")
        for item in [{"url": p["iconUrl"]}, *p["screenshots"]]:
            path = local(item["url"])
            if not path.startswith(f"/assets/products/{p['slug']}/") or not (ROOT / path.lstrip("/")).is_file():
                raise ValueError(f"Missing genuine product media: {path}")
        if not p["screenshots"]:
            raise ValueError("Every displayed product needs genuine screenshots")
        for shot in p["screenshots"]:
            if shot["language"] not in LANGS or not localized(shot["alt"]):
                raise ValueError("Screenshot metadata invalid")
        for lang in LANGS:
            if not (ROOT / "content" / p["slug"] / f"privacy.{lang}.html").is_file():
                raise ValueError("Missing product privacy content")
            if not isinstance(p["features"][lang], list) or not all(isinstance(x, str) and x for x in p["features"][lang]):
                raise ValueError("Invalid localized features")

    announcements = CATALOG.get("announcements", [])
    if not isinstance(announcements, list):
        raise ValueError("Invalid announcements list")
    for item in announcements:
        if set(item) != {"id", "name", "type", "platforms", "status", "description"}:
            raise ValueError("Announcements must be informational only")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item["id"]) or item["id"] in ids:
            raise ValueError("Duplicate/invalid announcement identifier")
        ids.add(item["id"])
        if item["status"] != "in-development" or item["type"] not in ("app", "game") or not item["name"].strip() or not localized(item["description"]):
            raise ValueError("Invalid development announcement")
        if not item["platforms"] or not all(isinstance(x, str) and x for x in item["platforms"]):
            raise ValueError("Missing announcement platform")

def motto(lang):
    labels = tr(lang, ("Crear", "Fallar", "Aprender", "Emprender"), ("Create", "Fail", "Learn", "Build"))
    return '<div class="motto">' + '<span class="slash" aria-hidden="true">/</span>'.join(
        f'<span class="{cls}">{word}</span>' for cls, word in zip(("create", "fail", "learn", "build"), labels)
    ) + '</div>'

def button(url, label, primary=False):
    return f'<a class="button{" primary" if primary else ""}" href="{e(url)}">{e(label)}</a>'

def layout(lang, path, title, body, active="", desc="", canonical=None):
    nav = [("/", tr(lang,"Inicio","Home"), "home"), ("/apps/", tr(lang,"Aplicaciones","Apps"), "apps"),
           ("/games/", tr(lang,"Videojuegos","Games"), "games"), ("/about/", tr(lang,"Sobre mí","About"), "about"),
           ("/support/", tr(lang,"Contacto","Contact"), "support")]
    links = "".join(f'<a href="{route(lang, url)}"{" aria-current=page" if active == key else ""}>{label}</a>' for url,label,key in nav)
    other = "en" if lang == "es" else "es"
    seo = canonical or HOST + route(lang, path)
    return f'''<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{e(desc or title + ' · MJSPlayground')}">
  <meta name="theme-color" content="#a9d6b7">
  <title>{e(title)} | MJSPlayground</title>
  <link rel="canonical" href="{e(seo)}">
  <link rel="alternate" hreflang="es" href="{HOST + route("es", path)}">
  <link rel="alternate" hreflang="en" href="{HOST + route("en", path)}">
  <link rel="icon" href="/public/images/favicon.png" type="image/png">
  <link rel="stylesheet" href="/assets/site.css">
  <script src="/assets/site.js" defer></script>
</head>
<body>
  <a class="skip" href="#main">{tr(lang,"Saltar al contenido","Skip to content")}</a>
  <header class="site-header">
    <nav class="wrap navbar" aria-label="{tr(lang,"Navegación principal","Main navigation")}">
      <a class="brand" href="{route(lang)}"><img src="/public/images/favicon.png" alt="" width="66" height="44">MJSPlayground</a>
      <div class="nav-links">{links}</div>
      <div class="controls">
        <a class="control" href="{route(other, path)}" lang="{other}" hreflang="{other}" aria-label="{tr(lang,"English","Español")}">{other.upper()}</a>
        <button hidden class="control" type="button" data-theme-toggle aria-label="{tr(lang,"Cambiar tema","Change theme")}">☾</button>
      </div>
    </nav>
  </header>
  <main id="main" tabindex="-1">{body}</main>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <div>{motto(lang)}<small>© 2026 MJSPlayground</small></div>
      <div class="footer-links">
        <a href="{route(lang,"/support/")}">{tr(lang,"Contacto","Contact")}</a>
        <a href="{route(lang,"/privacy/")}">{tr(lang,"Privacidad","Privacy")}</a>
      </div>
    </div>
  </footer>
</body>
</html>
'''

def titleblock(lang, title, desc="", trail=""):
    crumb = f'<div class="breadcrumb"><a href="{route(lang)}">{tr(lang,"Inicio","Home")}</a> / {trail}</div>' if trail else ""
    return f'<div class="page-title">{crumb}<h1>{e(title)}</h1>{f"<p class=lead>{e(desc)}</p>" if desc else ""}</div>'

def status(lang,p):
    if p.get("statusLabel"):
        return e(p["statusLabel"][lang])
    return {"preview":tr(lang,"Ficha informativa","Product information"), "beta":tr(lang,"Beta pública","Public beta"),
            "published":tr(lang,"Publicado","Released"), "archived":tr(lang,"Archivado","Archived")}[p["status"]]

def platform(p):
    names = {"android":"Android","ios":"iOS","windows":"Windows","web":"Web","pc":"PC"}
    return " · ".join(names.get(x,x) for x in p["platforms"])

def icon(p):
    return f'<img class="product-icon" src="{e(local(p["iconUrl"]))}" alt="" width="64" height="64">'

def shots(p, lang):
    matched = [s for s in p["screenshots"] if s["language"] == lang]
    return matched or p["screenshots"]

def image_art(p, lang):
    images = shots(p, lang)
    if not images:
        return ""
    s = images[0]
    return f'<figure class="product-art"><img src="{e(local(s["url"]))}" alt="{e(s["alt"][lang])}" loading="lazy"></figure>'

def product_card(lang, p, featured=False):
    dest = route(lang, product_path(p))
    cls = "product-card" + (" featured" if featured else "") + (" no-shot" if not shots(p,lang) else "")
    return f'''<article class="{cls}">
      <div class="product-copy">
        <div class="product-name">{icon(p)}<div><h3>{e(p["name"])}</h3><p>{e(platform(p))} · {status(lang,p)}</p></div></div>
        <p>{e(p["description"][lang])}</p>
        <div class="actions">{button(dest,tr(lang,"Ver ficha","View product"),True)}</div>
      </div>{image_art(p,lang)}
    </article>'''

def announcements(lang, kind=None):
    entries = [a for a in CATALOG.get("announcements", []) if kind is None or a["type"] == kind]
    if not entries:
        return ""
    title = tr(lang,"En construcción","In development")
    cards = "".join(f'<article class="product-card no-shot"><div class="product-copy"><div class="product-name"><div><h3>{e(a["name"])}</h3><p>{e(platform(a))} · {title}</p></div></div><p>{e(a["description"][lang])}</p></div></article>' for a in entries)
    return f'<section class="section"><div class="section-heading"><h2>{title}</h2></div><div class="catalogue">{cards}</div></section>'

def listing(lang, kind):
    app = kind == "app"
    path = "/apps/" if app else "/games/"
    title = tr(lang,"Aplicaciones","Apps") if app else tr(lang,"Videojuegos","Games")
    products = [p for p in CATALOG["products"] if p["type"] == kind and p["status"] != "archived"]
    desc = tr(lang,"Herramientas para el día a día","Tools for everyday life") if app else tr(lang,"Videojuegos independientes","Independent games")
    cards = '<div class="catalogue">' + "".join(product_card(lang,p) for p in products) + '</div>' if products else f'<div class="empty-state"><p>{tr(lang,"Todavía no hay productos anunciados en esta sección.","No products have been announced in this section yet.")}</p></div>'
    return layout(lang,path,title,f'<div class="wrap">{titleblock(lang,title,desc,title)}<section class="section">{cards}</section>{announcements(lang,kind)}</div>',"apps" if app else "games",desc)

def home(lang):
    featured = [p for p in CATALOG["products"] if p["featured"] and p["status"] != "archived"]
    title = tr(lang,"Aplicaciones y videojuegos independientes","Independent apps and games")
    text = tr(lang,"Soy Mikel, profesor de informática y desarrollador. Aquí reúno los productos que creo fuera del aula, desde herramientas para el día a día hasta videojuegos.","I’m Mikel, a computing teacher and developer. Here you can find the products I create outside the classroom, from everyday tools to video games.")
    feat = ""
    if featured:
        feat = f'<section class="section" id="apps"><div class="section-heading"><h2>{tr(lang,"Productos destacados","Featured products")}</h2><a href="{route(lang,"/apps/")}">{tr(lang,"Ver aplicaciones","View apps")} →</a></div>' + "".join(product_card(lang,p,True) for p in featured) + '</section>'
    body = f'''<div class="wrap">
    <section class="hero home-hero" id="inicio">
      <div class="hero-text">{motto(lang)}<h1>{title}</h1><p class="lead">{text}</p>
      <div class="actions">{button(route(lang,"/apps/"),tr(lang,"Ver aplicaciones","Explore apps"),True)}{button(route(lang,"/games/"),tr(lang,"Ver videojuegos","Explore games"))}</div></div>
      <div class="brand-art"><img src="/public/images/favicon.png" alt="MJSPlayground" width="1536" height="1024"></div>
    </section>{feat}{announcements(lang)}
    <section class="section" id="proyecto"><h2 id="sobre-mi">{tr(lang,"Aprender haciendo","Learning by doing")}</h2><p class="lead">{tr(lang,"MJSPlayground nace de mi pasión por crear, aprender y llevar ideas a la práctica. También es una forma de compartir con mi alumnado el valor de experimentar.","MJSPlayground grew out of my passion for creating, learning and putting ideas into practice. It is also a way to share the value of experimentation with my students.")}</p><div class="actions">{button(route(lang,"/about/"),tr(lang,"Sobre mí","About me"))}</div></section>
    <section class="section" id="contacto"><h2>{tr(lang,"Hablemos","Get in touch")}</h2><p class="lead">{tr(lang,"Escríbeme a","Email me at")}</p><div class="actions"><a href="mailto:{EMAIL}">{EMAIL}</a></div></section>
    </div>'''
    return layout(lang,"/",title,body,"home",text)

def detail(lang,p):
    base = product_path(p)
    app = p["type"] == "app"
    cat = "/apps/" if app else "/games/"
    cat_title = tr(lang,"Aplicaciones","Apps") if app else tr(lang,"Videojuegos","Games")
    trail = f'<a href="{route(lang,cat)}">{cat_title}</a> / {e(p["name"])}'
    bg = "".join(f'<a class="button primary" href="{e(x["url"])}">{e(x["platform"])}</a>' for x in p["storeLinks"])
    links = button(route(lang,base+"privacy/"),tr(lang,"Política de privacidad","Privacy policy")) + button(route(lang,base+"support/"),tr(lang,"Contacto","Contact"))
    if p["accountRequired"]:
        links += button(route(lang,base+"delete-account/"),tr(lang,"Eliminar cuenta","Delete account"))
    images = shots(p,lang)
    gallery = ""
    if images:
        figures = "".join(f'<figure><a href="{e(local(s["url"]))}" aria-label="{e(s["alt"][lang])}"><img src="{e(local(s["url"]))}" alt="{e(s["alt"][lang])}" loading="lazy"></a></figure>' for s in images)
        note = tr(lang,"Capturas reales de la aplicación.","Real screenshots of the app.") if app else tr(lang,"Capturas reales del juego.","Real gameplay screenshots.")
        if any(s["language"] != lang for s in images):
            note += tr(lang," Interfaz en inglés."," Spanish interface.")
        gallery = f'<section class="section"><div class="section-heading"><h2>{tr(lang,"Capturas","Screenshots")}</h2></div><p class="screenshot-note">{note}</p><div class="screenshots">{figures}</div></section>'
    features = "".join(f"<li>{e(x)}</li>" for x in p["features"][lang])
    unavailable = f'<p class="status">{tr(lang,"El enlace de descarga aún no está disponible en esta web.","The download link is not yet available on this website.")}</p>' if not p["storeLinks"] else ""
    body = f'''<div class="wrap"><div class="page-title"><div class="breadcrumb"><a href="{route(lang)}">{tr(lang,"Inicio","Home")}</a> / {trail}</div></div>
    <section class="product-intro"><div>
      <div class="product-name">{icon(p)}<div><h1>{e(p["name"])}</h1><p>{e(platform(p))} · {status(lang,p)}</p></div></div>
      <p class="lead">{e(p["description"][lang])}</p>{unavailable}<div class="actions">{bg}{links}</div>
    </div>{image_art(p,lang)}</section>
    <section class="section"><div class="section-heading"><h2>{tr(lang,"Qué puedes hacer","What you can do")}</h2></div><ul class="feature-list">{features}</ul></section>{gallery}</div>'''
    return layout(lang,base,p["name"],body,"apps" if app else "games",p["description"][lang])

def privacy(lang, p):
    name = p["name"]
    base=product_path(p)
    title = tr(lang,f"Política de privacidad de {name}",f"{name} privacy policy")
    date = tr(lang,"Última actualización del texto original: 8 de abril de 2026","Original text last updated: 8 April 2026") if p["privacyUpdated"] == "2026-04-08" else p["privacyUpdated"]
    content=(ROOT/"content"/p["slug"]/f"privacy.{lang}.html").read_text(encoding="utf-8")
    notice = f'<p><a href="{base}privacy/">Original Spanish policy</a></p>' if lang=="en" else ""
    body=f'<div class="wrap reading">{titleblock(lang,title,date,f"<a href={route(lang,base)}>{e(name)}</a> / {tr(lang,'Privacidad','Privacy')}")}<article>{notice}{content}</article><div class="actions">{button(route(lang,base),tr(lang,"Volver a la ficha","Back to product"))}</div></div>'
    return layout(lang,base+"privacy/",title,body,"apps" if p["type"]=="app" else "games")

def support(lang,p=None):
    base=product_path(p) if p else "/"
    name=p["name"] if p else "MJSPlayground"
    path=base+"support/"
    title=tr(lang,f"Contacto de {name}",f"Contact {name}") if p else tr(lang,"Contacto","Contact")
    desc=tr(lang,f"Si tienes algo que contarme sobre {name}, escríbeme a",f"If you have anything to share about {name}, just email me at") if p else tr(lang,"Para lo que necesites, escríbeme a","Whatever you need, just email me at")
    trail=f'<a href="{route(lang,base)}">{e(name)}</a> / {tr(lang,"Contacto","Contact")}' if p else tr(lang,"Contacto","Contact")
    body=f'<div class="wrap contact">{titleblock(lang,title,trail=trail)}<p>{e(desc)}</p><a class="contact-mail" href="{e(mail(f"[{name}] Contacto"))}">{EMAIL}</a></div>'
    return layout(lang,path,title,body,"apps" if p and p["type"]=="app" else "games" if p else "support")

def about(lang):
    title=tr(lang,"Sobre mí","About me")
    text=tr(lang,"Me llamo Mikel y soy profesor de Formación Profesional de informática. Antes trabajé como programador en la empresa privada y ahora combino la experiencia técnica con una forma de enseñar muy práctica: aprender haciendo.","My name is Mikel and I'm a vocational computing teacher. I previously worked as a software developer in the private sector, and now combine technical experience with hands-on teaching: learning by doing.")
    more=tr(lang,"MJSPlayground es mi proyecto personal para seguir desarrollando aplicaciones y videojuegos fuera del aula, experimentar con nuevas ideas y compartir lo que aprendo. Mi filosofía sigue siendo la misma: crear, fallar, aprender y emprender.","MJSPlayground is my personal project for developing apps and games outside the classroom, experimenting with new ideas and sharing what I learn. My philosophy remains the same: create, fail, learn and build.")
    body=f'<div class="wrap">{titleblock(lang,title,trail=title)}<section class="about"><img src="/public/images/sobremi.jpeg" alt="{tr(lang,"Fotografía de Mikel","Photograph of Mikel")}" width="1999" height="2665"><div><h2>{tr(lang,"Hola, soy Mikel","Hi, I’m Mikel")}</h2><p>{text}</p><p>{more}</p>{motto(lang)}<div class="actions">{button(route(lang,"/support/"),tr(lang,"Escríbeme","Get in touch"),True)}</div></div></section></div>'
    return layout(lang,"/about/",title,body,"about")

def site_privacy(lang):
    title=tr(lang,"Privacidad del portal","Website privacy")
    body=f'''<div class="wrap reading">{titleblock(lang,title,trail=title)}<article>
    <h2>{tr(lang,"Alojamiento","Hosting")}</h2>
    <p>{tr(lang,"MJSPlayground es un sitio estático alojado en GitHub Pages. GitHub puede tratar información técnica de las visitas como proveedor de alojamiento. Consulta su información de privacidad:","MJSPlayground is a static website hosted on GitHub Pages. GitHub may process technical visitor information as the hosting provider. See its privacy information:")} <a href="https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement">GitHub</a>.</p>
    <h2>{tr(lang,"Preferencias y enlaces","Preferences and links")}</h2><p>{tr(lang,"El portal no incluye analítica ni rastreadores añadidos. El tema elegido puede guardarse localmente en tu navegador. Los enlaces externos se abren solo cuando los eliges.","The portal contains no added analytics or trackers. Your selected theme may be saved locally in your browser. External links are opened only when you choose them.")}</p>
    <h2>{tr(lang,"Contacto","Contact")}</h2><p>{tr(lang,"Si escribes por correo, utilizaré la información que compartas voluntariamente para atender tu mensaje. Las aplicaciones tienen sus propios documentos de privacidad, disponibles en sus fichas.","If you email me, I will use the information you voluntarily share to respond to your message. Apps have their own privacy documents, available on their product pages.")} <a href="mailto:{EMAIL}">{EMAIL}</a></p>
    </article></div>'''
    return layout(lang,"/privacy/",title,body)

def deletion(lang,p):
    base=product_path(p)
    title=tr(lang,f"Eliminar cuenta de {p['name']}",f"Delete {p['name']} account")
    content=(ROOT/"content"/p["slug"]/f"delete-account.{lang}.html").read_text(encoding="utf-8")
    return layout(lang,base+"delete-account/",title,f'<div class="wrap reading">{titleblock(lang,title)}<article>{content}</article></div>')

def output(path,html):
    target=ROOT / (path.strip("/") + ("/" if path.strip("/") else "") + "index.html")
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(html,encoding="utf-8")

def legacy_redirect(dest, title, home=False):
    url=HOST+dest
    options = ""
    code = ""
    if home:
        mapping={"#inicio":"/","#apps":"/apps/","#juegos":"/games/","#sobre-mi":"/about/","#proyecto":"/#proyecto","#contacto":"/support/"}
        options='<ul>'+''.join(f'<li><a href="{HOST+path}">{e(key[1:])}</a></li>' for key,path in mapping.items())+'</ul>'
        code=f'<script>const routes={json.dumps(mapping)};location.replace({json.dumps(HOST)}+(routes[location.hash]||"/"));</script>'
    return f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><link rel="canonical" href="{url}">{code}<meta http-equiv="refresh" content="0;url={url}"></head><body><main><h1>{e(title)}</h1><p>Esta página se ha trasladado. <a href="{url}">Ir a la nueva dirección</a>.</p>{options}</main></body></html>\n'

def main():
    validate_catalog()
    for lang in LANGS:
        output(route(lang),home(lang))
        for kind,path in (("app","/apps/"),("game","/games/")):
            output(route(lang,path),listing(lang,kind))
        output(route(lang,"/about/"),about(lang))
        output(route(lang,"/support/"),support(lang))
        output(route(lang,"/privacy/"),site_privacy(lang))
        for p in CATALOG["products"]:
            base=product_path(p)
            output(route(lang,base),detail(lang,p))
            output(route(lang,base+"privacy/"),privacy(lang,p))
            output(route(lang,base+"support/"),support(lang,p))
            if p["accountRequired"]:
                output(route(lang,base+"delete-account/"),deletion(lang,p))
    # Keep all historical incoming URLs. Policy is directly readable, not a redirect.
    (ROOT/"public/index.html").write_text(legacy_redirect("/","MJSPlayground",True),encoding="utf-8")
    (ROOT/"public/html/flowcash.html").write_text(legacy_redirect("/apps/flowcash/","FlowCash"),encoding="utf-8")
    flow=next((p for p in CATALOG["products"] if p["slug"]=="flowcash"),None)
    if flow:
        (ROOT/"public/html/flowcash-privacy.html").write_text(privacy("es",flow),encoding="utf-8")
    missing='<div class="wrap contact"><div class="page-title"><h1>404</h1><p class="lead">No encontramos esta página / Page not found</p><div class="actions"><a class="button primary" href="/">Inicio</a><a class="button" href="/en/">English home</a></div></div></div>'
    (ROOT/"404.html").write_text(layout("es","/404.html","Página no encontrada",missing),encoding="utf-8")
    (ROOT/"en/404.html").write_text(layout("en","/404.html","Page not found",missing),encoding="utf-8")
    print(f"Generated static ES/EN portal for {len(CATALOG['products'])} product(s)")

if __name__ == "__main__":
    main()
