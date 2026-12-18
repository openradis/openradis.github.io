#!/usr/bin/env python3
"""Check the static reader journey; optionally compare canonical artifacts.

Run from either repository: python3 site/tools/check_site.py (integration)
 or python3 tools/check_site.py (website). --canonical /path/to/monorepo
 adds facts derived from the actual JSON, never a second hardcoded inventory.
"""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote, urljoin
import argparse
import hashlib
import subprocess
import sys
import json
import re
import xml.etree.ElementTree as ET

SITE = Path(__file__).resolve().parents[1]
class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.ids=[]; self.links=[]; self.h1=0; self.script=False; self.meta={}
        self.copy_scripts=0; self.copy_labels=[]; self.in_copy_script=False
        self.skip=False; self.main=False; self.current=0; self.heading_ids=[]
        self.heading_links=[]; self.toc_labels=[]; self.toc_links=[]; self.in_toc=False
        self.doc_order=[]; self.next_labels=[]; self.next_links=[]; self.in_next=False
        self.pre_text={}; self.active_pre=None; self.title=''; self.in_title=False
        self.json_ld=[]; self.in_json_ld=False; self.in_head=False
        self.main_links=[]; self.in_main=False
        self.site_links=[]; self.in_site_nav=False
        self.vendor_listing_links=[]; self.in_vendor_listing=False
        self.feed(source)
    def handle_starttag(self, tag, pairs):
        a=dict(pairs)
        if tag=='head':self.in_head=True
        if tag=='nav' and 'site-nav' in a.get('class','').split():self.in_site_nav=True
        if tag=='table' and a.get('id')=='provider-guides':self.in_vendor_listing=True
        if 'id' in a:self.ids.append(a['id'])
        if tag=='header' and 'doc-intro' in a.get('class','').split():self.doc_order.append('intro')
        if tag=='div' and 'doc-body' in a.get('class','').split():self.doc_order.append('body')
        if tag=='nav' and 'toc' in a.get('class','').split():
            self.in_toc=True
            self.doc_order.append('toc')
            self.toc_labels.append(a.get('aria-label',''))
        if tag=='nav' and 'next-steps' in a.get('class','').split():
            self.in_next=True
            self.next_labels.append(a.get('aria-label',''))
        if tag=='a':
            self.links.append(a.get('href',''))
            if self.in_site_nav:self.site_links.append(a.get('href',''))
            if self.in_main:self.main_links.append(a.get('href',''))
            if self.in_vendor_listing:self.vendor_listing_links.append(a.get('href',''))
            if self.in_toc:self.toc_links.append(a.get('href',''))
            if self.in_next:self.next_links.append(a.get('href',''))
            if 'heading-link' in a.get('class','').split():self.heading_links.append(a.get('href',''))
            self.skip |= a.get('class')=='skip-link' and a.get('href')=='#main'
            self.current += a.get('aria-current')=='page'
        if tag=='h1':self.h1+=1
        if tag=='h2':self.heading_ids.append(a.get('id'))
        if tag=='main':self.in_main=True;self.main=a.get('id')=='main' and a.get('tabindex')=='-1'
        if tag=='script':
            # A narrowly allowed inline data block does not execute JavaScript.
            if self.in_head and pairs==[('type','application/ld+json')]:
                self.json_ld.append('')
                self.in_json_ld=True
            elif self.in_head and pairs==[('defer', None), ('src', 'copy.js')]:
                self.copy_scripts+=1
                self.in_copy_script=True
            else:self.script=True
        if tag=='pre' and 'data-copy' in a:self.copy_labels.append(a['data-copy'])
        if tag=='meta':self.meta[a.get('name',a.get('property',''))]=a.get('content','')
        if tag=='pre':self.active_pre=a.get('id')
        if tag=='title':self.in_title=True
    def handle_data(self, text):
        if self.in_copy_script and text.strip():self.script=True
        if self.in_json_ld:
            self.json_ld[-1]+=text
            return
        if self.active_pre:self.pre_text[self.active_pre]=self.pre_text.get(self.active_pre,'')+text
        if self.in_title:self.title+=text
    def handle_endtag(self, tag):
        if tag=='main':self.in_main=False
        if tag=='head':self.in_head=False
        if tag=='script':self.in_json_ld=False;self.in_copy_script=False
        if tag=='nav':self.in_toc=False;self.in_next=False;self.in_site_nav=False
        if tag=='table':self.in_vendor_listing=False
        if tag=='pre':self.active_pre=None
        if tag=='title':self.in_title=False

def check_home_metadata(pages, check):
    home=pages['index.html']
    check(len(home.json_ld)==1,'index.html: one JSON-LD website description required')
    if len(home.json_ld)!=1:return
    try:
        data=json.loads(home.json_ld[0])
    except json.JSONDecodeError as error:
        check(False,f'index.html: invalid JSON-LD: {error}')
        return
    if not isinstance(data,dict):
        check(False,'index.html: JSON-LD must be an object')
        return
    check(data.get('@context')=='https://schema.org' and data.get('@type')=='WebSite',
          'index.html: JSON-LD must describe the website using Schema.org')
    for key,meta in [('name','og:site_name'),('url','og:url'),('description','description')]:
        check(data.get(key)==home.meta.get(meta),f'index.html: JSON-LD {key} differs from page metadata')
    # Metadata should point to the same sources readers can reach through HTML.
    linked={urljoin('https://openradis.org/'+name,href)
            for name,page in pages.items() for href in page.links}
    linked.add(home.meta.get('og:url'))
    def visit(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key in {'url','codeRepository','citation'} and isinstance(item,str):
                    check(item in linked,f'index.html: JSON-LD URL is not linked from visible pages: {item}')
                visit(item)
        elif isinstance(value,list):
            for item in value:visit(item)
    visit(data)

OBSERVATION_FORM = "provider-observation.yml"


def check_provider_register(pages, check):
    name = "providers.html"
    check(name in pages, "missing provider register page")
    if name not in pages:
        return
    for page_name, page in pages.items():
        destinations = [urljoin("https://openradis.org/" + page_name, href) for href in page.site_links]
        check(destinations.count("https://openradis.org/" + name) == 1, f"{page_name}: provider register missing from site navigation")
    for source in ("index.html", "adopt.html", "spec.html"):
        links = pages[source].main_links
        if source == "index.html":
            linked = f"{name}#register" in links
        else:
            linked = any(link.split("#")[0] == name for link in links)
        check(linked, f"{source}: link the provider register from the reader content")
    register = pages[name]
    check(f"https://github.com/openradis/radis-vendor/issues/new?template={OBSERVATION_FORM}" in register.main_links,
          "providers.html: link directly to the short provider observation form")
    check(register.heading_ids == ["participation-paths", "register", "experiment", "evidence", "contribute"],
          "providers.html: retain the five reader sections and their permanent anchors")
    check(all("-preparation" not in href and "/radis-monorepo/" not in href and "/radis-marketing/" not in href
              for href in register.links), "providers.html: use canonical public destinations")
    source = (SITE / name).read_text(encoding="utf-8")
    for label in ("provider-register", "reference-observation"):
        pattern = rf"^<!-- BEGIN {label} sha256=([a-f0-9]{{64}}) -->\n(.*?)\n<!-- END {label} -->$"
        blocks = re.findall(pattern, source, re.M | re.S)
        check(len(blocks) == 1 and hashlib.sha256(blocks[0][1].encode("utf-8")).hexdigest() == blocks[0][0],
              f"providers.html: {label} differs from its generated contents")


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--canonical',type=Path);args=ap.parse_args()
    pages={p.name:Page(p.read_text()) for p in SITE.glob('*.html')};errors=[]
    vendor_pages={name for name in pages if name.startswith('vendor-')}
    def check(condition, message):
        if not condition:errors.append(message)
    for name,p in pages.items():
        check(p.h1==1 and p.main and p.skip,f'{name}: heading/main/skip landmarks')
        check(not p.script,f'{name}: JavaScript introduced')
        check(p.copy_scripts==int(bool(p.copy_labels)),f'{name}: load the local copy helper once on pages with snippets')
        check(all(p.copy_labels) and len(p.copy_labels)==len(set(p.copy_labels)),f'{name}: give each copy control a distinct label')
        if p.copy_labels:check((SITE/'copy.js').is_file(), 'copy.js is missing')
        if name!='index.html':check(not p.json_ld,f'{name}: JSON-LD belongs on the homepage')
        check(len(p.ids)==len(set(p.ids)),f'{name}: duplicate IDs')
        check(all(p.heading_ids),f'{name}: heading without stable ID')
        check(bool(p.meta.get('description')) and p.meta.get('og:image')=='https://openradis.org/social-card.png',f'{name}: metadata')
        check(p.current==int(name!='404.html' and name not in vendor_pages),f'{name}: current navigation')
        base = 'https://openradis.org/' + ('nested/missing' if name == '404.html' else name)
        menu = [urljoin(base, href) for href in p.site_links]
        check(menu[1:2] == ['https://openradis.org/install.html'] and menu.count('https://openradis.org/install.html') == 1,
              f'{name}: link Install once after Home')
        if name not in ['index.html','404.html']:
            check(p.heading_links==['#'+anchor for anchor in p.heading_ids if anchor],
                  f'{name}: heading links must target their own sections')
        if name not in ['index.html','404.html']:
            check(len(p.toc_labels)==1 and all(p.toc_labels),f'{name}: labelled on-page navigation missing')
            check(p.toc_links==['#'+anchor for anchor in p.heading_ids if anchor],
                  f'{name}: on-page navigation must cover the sections in reading order')
            check(p.doc_order==['intro','toc','body'],f'{name}: purpose must precede contents and sections')
            check(len(p.next_labels)==1 and all(p.next_labels) and len(p.next_links)==2,
                  f'{name}: two labelled onward reading paths required')
        for href in p.links:
            u=urlsplit(href)
            if u.scheme or u.netloc:continue
            check(bool(href.strip()) and not href.rstrip().endswith('#'),f'{name}: empty link target {href!r}')
            destination=(SITE/unquote(u.path)) if u.path else SITE/name
            check(destination.exists(),f'{name}: missing {href}')
            if u.fragment and destination.name in pages:
                check(unquote(u.fragment) in pages[destination.name].ids,f'{name}: missing anchor {href}')
        text=(SITE/name).read_text()
        # Lifecycle states can be truthful. Availability claims require review
        # against publication evidence, not a ban on cautious status language.
        # Authorship qualifications need editorial review: a substring ban
        # would also reject "not an independent checker". Reject the concrete
        # certification badge the project does not issue, not cautious prose.
        for pattern in [r'LAUNCH-PLACEHOLDER',r'CONTACT-ROUTE-TBD',r'RADIS Consumer Profile 0\.1: CERTIFIED']:
            check(not re.search(pattern,text,re.I),f'{name}: unresolved placeholder or unsupported assertion {pattern}')
    check_home_metadata(pages,check)
    check_provider_register(pages,check)
    # Provider guides are intentionally discoverable through the listing and
    # sitemap, with no entries in the global menu or unrelated reading paths.
    def vendor_target(href, source):
        url=urlsplit(urljoin('https://openradis.org/'+source,href))
        return unquote(url.path).lstrip('/') if url.netloc=='openradis.org' else None
    listing={vendor_target(link,'adopt.html') for link in pages['adopt.html'].vendor_listing_links}
    check(listing==vendor_pages,'vendor guides: listing must link every guide exactly by its page path')
    for name in vendor_pages - {'vendor-ionos.html'}:
        page = pages[name]
        check(len(page.heading_ids) == 6 and page.heading_ids[-4:] == ['rust', 'invalidation', 'verify', 'recovery'],
              f'{name}: implemented integration requires all six setup/delivery/verification/recovery stages')
        check({'rust-manifest', 'rust-example'} <= page.pre_text.keys(), f'{name}: executable Rust example missing')
        if name != 'vendor-varnish.html':
            check('bridge-config' in page.pre_text, f'{name}: complete bridge configuration missing')
    for name,page in pages.items():
        for link in page.site_links:
            check(vendor_target(link,name) not in vendor_pages,f'{name}: vendor guide in global navigation')
        for link in page.links:
            target=vendor_target(link,name)
            if target in vendor_pages and target!=name:
                check(name=='adopt.html' and link in page.vendor_listing_links,
                      f'{name}: vendor guide must be linked from the provider listing only')
    try:
        sitemap=ET.parse(SITE/'sitemap.xml')
        locations=[element.text for element in sitemap.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        expected={'https://openradis.org/'+name for name in pages if name!='404.html'}
        check(len(locations)==len(set(locations)) and set(locations)==expected,
              'sitemap: include every reader page once, including vendor guides, and exclude 404')
    except (OSError,ET.ParseError) as error:
        check(False,f'sitemap: cannot read valid XML: {error}')
    check(len({p.title for p in pages.values()})==len(pages),'page titles must be unique')
    for page,anchor in [('adopt.html','pieces'),('operate.html','challenge'),('implement.html','summary'),('project.html','sovereignty'),('project.html','name'),('project.html','invalidation-api')]:
        check(anchor in pages[page].ids,f'legacy anchor lost: {page}#{anchor}')
    summary=json.loads(pages['implement.html'].pre_text['summary'])
    digest=summary['artifact_set_digest']
    check(digest in (SITE/'spec.html').read_text(),'profile and implement digest mismatch')
    # Read the visible inventory as well as the machine-readable block.
    visible=(SITE/'implement.html').read_text()
    inventory={'parsing-groups':'parsing_cache_groups',
               'emission-cache-control':'emission_cache_control',
               'emission-cache-groups':'emission_cache_groups',
               'emission-vendor':'emission_vendor'}
    for filename,key in inventory.items():
        row=re.search(rf'{filename}\.json</code></a></td><td>(\d+)</td>',visible)
        check(row is not None and int(row[1])==summary['artifacts'][key],
              f'implement.html: visible inventory mismatch for {filename}')
    prose=(SITE/'spec.html').read_text()
    breakdown=re.search(r'(\d+) parsing, (\d+) cache-control emission, (\d+) group emission, (\d+) vendor emission',prose)
    keys=['parsing_cache_groups','emission_cache_control','emission_cache_groups','emission_vendor']
    check(breakdown is not None and list(map(int,breakdown.groups()))==[summary['artifacts'][k] for k in keys],
          'spec.html: parsing/emission breakdown differs from implement inventory')

    if args.canonical:
        vendor = args.canonical.resolve() / "vendor/radis-vendor"
        check((vendor / ".github/ISSUE_TEMPLATE" / OBSERVATION_FORM).is_file(),
              "providers.html: linked provider observation form is missing from the vendor repository")
        result = subprocess.run([sys.executable, str(vendor / "tools/render_provider_register.py"), "--site", str(SITE)],
                                capture_output=True, text=True)
        check(result.returncode == 0, result.stderr.strip() or "provider register differs from its canonical sources")
        public_vendor = "https://github.com/openradis/radis-vendor/blob/main/"
        if "providers.html" in pages:
            for href in pages["providers.html"].links:
                if href.startswith(public_vendor):
                    check((vendor / unquote(href[len(public_vendor):].split("#")[0])).is_file(),
                          f"providers.html: unknown vendor source {href}")
        c=args.canonical/'conformance'
        suites={p.stem:len(json.loads(p.read_text())['cases']) for p in c.glob('*.json')}
        cases=[json.loads(p.read_text()) for p in (c/'behavior').glob('bhv-*.json')]
        expected={'static_total':sum(suites.values()),'parsing_cache_groups':suites['parsing-groups'],'emission_cache_control':suites['emission-cache-control'],'emission_cache_groups':suites['emission-cache-groups'],'emission_vendor':suites['emission-vendor'],'behavioral_scenarios':len(cases),'behavioral_steps':sum(len(s['steps']) for s in cases)}
        check(summary['artifacts']==expected,'machine inventory disagrees with canonical artifacts')
        # Reuse the existing canonical digest implementation.
        import importlib.util
        spec=importlib.util.spec_from_file_location('validate',c/'validate.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        check(digest==mod.artifact_set_digest(),'digest disagrees with canonical artifacts')
        for name in ['spec.html','implement.html']:
            text=(SITE/name).read_text()
            check(f'{expected["static_total"]} static cases' in text,f'{name}: static inventory absent')
        for name in ['spec.html','implement.html','operate.html']:
            text=(SITE/name).read_text()
            check('project-authored black-box checker' in text,f'{name}: checker authorship absent')
            check('Consumer Profile 0.1: NOT EVALUATED' in text,f'{name}: behavioral/profile boundary absent')
        # Check linked canonical section anchors using GitHub's heading spelling.
        prose=(args.canonical/'spec/delivery-profile.md').read_text()
        anchors=set()
        for line in prose.splitlines():
            if line.startswith('#'):
                heading=re.sub(r'^#+\s+','',line).lower().replace('`','')
                anchors.add(re.sub(r'[^\w\- ]','',heading).replace(' ','-'))
        for name,p in pages.items():
            for link in p.links:
                if 'radis-spec/blob/main/spec/delivery-profile.md#' in link:
                    check(urlsplit(link).fragment in anchors,f'{name}: normative fragment {link}')
    if errors:
        print('\n'.join(errors));return 1
    print(f'site structure: OK — {len(pages)} pages; landmarks, anchors, metadata, JSON-LD, optional local copy controls, claims'+('; canonical artifact identity' if args.canonical else ''))
    return 0
if __name__=='__main__':raise SystemExit(main())
