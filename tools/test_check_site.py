#!/usr/bin/env python3
"""Exercise content and navigation guardrails through the standalone site check."""
from pathlib import Path
import shutil
import json
import re
import subprocess
import sys
import tempfile
import unittest


SITE = Path(__file__).resolve().parents[1]


class MastheadTests(unittest.TestCase):
    def test_wordmark_stays_together(self):
        # Firefox otherwise wraps the final S in the anonymous flex item.
        css = (SITE / 'style.css').read_text()
        brand = re.search(r'(?m)^\.brand\s*\{([^}]*)\}', css)
        self.assertRegex(brand[1], r'white-space:\s*nowrap')

    def test_project_links_and_assets(self):
        from urllib.parse import urljoin
        from xml.etree import ElementTree

        base = 'https://openradis.org/'
        self.assertTrue((SITE / 'logo-openradis.jpg').is_file())
        icons = ElementTree.parse(SITE / 'community.svg')
        links = {
            'github': ('GitHub', 'https://github.com/openradis'),
            'substack': ('Substack', 'https://openradis.substack.com/'),
        }
        for page in SITE.glob('*.html'):
            with self.subTest(page=page.name):
                # Visitors can reach the 404 page at any depth.
                url = base + ('a/b/missing' if page.name == '404.html' else page.name)
                masthead = page.read_text().split('<header class="masthead">', 1)[1].split('</header>', 1)[0]
                logo = re.search(r'<img src="([^"]+)"', masthead)
                self.assertEqual(urljoin(url, logo[1]), base + 'logo-openradis.jpg')
                for symbol, (name, destination) in links.items():
                    self.assertIsNotNone(icons.find(f'.//*[@id="{symbol}"]'))
                    self.assertEqual(masthead.count(f'href="{destination}"'), 1)
                    self.assertIn(f'aria-label="OpenRADIS on {name}"', masthead)
                    ref = re.search(rf'<use href="([^"]+#{symbol})"', masthead)
                    self.assertEqual(urljoin(url, ref[1]), base + 'community.svg#' + symbol)


class StatusLanguageTests(unittest.TestCase):
    def test_vendor_guides_stay_in_listing_and_sitemap_only(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            for provider in ["cloudfront", "bunny", "myra"]:
                cases = [
                    ('sitemap.xml', lambda s: re.sub(rf'\s*<url><loc>https://openradis.org/vendor-{provider}\.html</loc></url>', '', s), 'sitemap:'),
                    ('adopt.html', lambda s: s.replace(f'<a href="vendor-{provider}.html">', '<a href="adopt.html">'), 'listing must link every guide'),
                    ('index.html', lambda s: s.replace('<nav class="site-nav" aria-label="Site">', f'<nav class="site-nav" aria-label="Site"><a href="vendor-{provider}.html">Provider</a>'), 'vendor guide in global navigation'),
                    ('project.html', lambda s: s.replace('</main>', f'<a href="vendor-{provider}.html">Provider guide</a></main>'), 'provider listing only'),
                ]
                for name, mutate, rejection in cases:
                    with self.subTest(name=name):
                        path = copy / name
                        original = path.read_text()
                        altered = mutate(original)
                        self.assertNotEqual(original, altered)
                        path.write_text(altered)
                        result = subprocess.run([sys.executable, str(copy / 'tools/check_site.py')], capture_output=True, text=True)
                        path.write_text(original)
                        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                        self.assertIn(rejection, result.stdout)

    def test_provider_register_detects_missing_entries_status_promotions_and_wrong_destinations(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory) / 'site'
            shutil.copytree(SITE, site, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            cases = [
                ('providers.html', lambda s: re.sub(r'<tr id="google-cloud-cdn"[^>]*>.*?</tr>\n', '', s),
                 'provider-register differs'),
                ('providers.html', lambda s: s.replace('>Awaiting operator</td>',
                                                      '>Externally reproduced</td>', 1), 'provider-register differs'),
                ('providers.html', lambda s: s.replace('/blob/main/docs/providers/vercel.md',
                                                      '/blob/main/docs/providers/netlify.md', 1), 'provider-register differs'),
                ('providers.html', lambda s: s.replace('radis-vendor/issues', 'radis-vendor-preparation/issues'),
                 'canonical public destinations'),
                ('providers.html', lambda s: s.replace('template=provider-observation.yml', 'template=missing.yml'),
                 'link directly to the short provider observation form'),
                ('providers.html', lambda s: s.replace('<td>1 → 1</td>', '<td>1 → 2</td>'),
                 'reference-observation differs'),
                ('index.html', lambda s: s.replace('href="providers.html#register"', 'href="adopt.html#compatibility"'),
                 'link the provider register from the reader content'),
                ('spec.html', lambda s: s.replace('<a href="providers.html">Providers</a>', ''), 'site navigation'),
            ]
            for name, mutate, rejection in cases:
                with self.subTest(page=name, rejection=rejection):
                    path = site / name
                    original = path.read_text()
                    altered = mutate(original)
                    self.assertNotEqual(original, altered)
                    path.write_text(altered)
                    result = subprocess.run([sys.executable, str(site / 'tools/check_site.py')], capture_output=True, text=True)
                    path.write_text(original)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(rejection, result.stdout)

    def test_install_commands_match_signed_archive(self):
        import html

        def snippets(path):
            return [html.unescape(code) for code in re.findall(
                r'<pre[^>]*><code>(.*?)</code></pre>', (SITE/path).read_text(), re.S)]
        setup, _, standalone, _ = snippets('apt/index.html')
        commands = snippets('install.html')
        self.assertIn(setup, commands)
        self.assertIn(standalone, commands)
        for command in ('sudo apt install radis', 'sudo aptitude install radis', 'sudo apt install radis-check'):
            self.assertEqual(commands.count(command), 1)
            self.assertEqual((SITE/'install.html').read_text().count('<code>'+command+'</code>'), 1)
        self.assertEqual((SITE/'install.html').read_text().count('<pre data-copy='), len(commands))

    def test_copy_helper_is_local_and_deferred(self):
        from check_site import Page
        script = '<script defer src="copy.js"></script>'
        source = (SITE/'install.html').read_text()
        self.assertEqual(Page(source).copy_scripts, 1)
        for bad in ['<script src="copy.js"></script>', '<script defer src="//example.org/copy.js"></script>',
                    '<script defer src="copy.js" onload="alert(1)"></script>',
                    '<script defer src="copy.js">alert(1)</script>']:
            with self.subTest(bad=bad):
                self.assertTrue(Page(source.replace(script, bad)).script)

    def test_json_ld_rejects_executable_scripts(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            page = copy / 'index.html'
            original = page.read_text()
            block = re.search(r'<script type="application/ld\+json">(.*?)</script>', original, re.S)
            self.assertIsNotNone(block)
            cases = [
                (original, None),
                (original.replace(block[0], ''), 'one JSON-LD'),
                (original.replace(block[1], '{not json}'), 'invalid JSON-LD'),
                (original.replace(block[1], '[]'), 'must be an object'),
                (original.replace('type="application/ld+json"', 'type="module"'), 'JavaScript introduced'),
                (original.replace('type="application/ld+json"', 'src="metadata.json" type="application/ld+json"'), 'JavaScript introduced'),
                (original.replace('type="application/ld+json"', 'type="application/ld+json" onload="alert(1)"'), 'JavaScript introduced'),
                (original.replace('</head>', '<script>alert(1)</script></head>'), 'JavaScript introduced'),
                (original.replace(block[0], '').replace('</body>', block[0] + '</body>'), 'JavaScript introduced'),
            ]
            for altered, rejection in cases:
                with self.subTest(rejection=rejection, html=altered[:80]):
                    page.write_text(altered)
                    result = subprocess.run([sys.executable, str(copy / 'tools/check_site.py')], capture_output=True, text=True)
                    self.assertEqual(result.returncode, int(rejection is not None), result.stdout + result.stderr)
                    if rejection:self.assertIn(rejection, result.stdout)

    def test_json_ld_reuses_page_identity_and_reachable_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            page = copy / 'index.html'
            original = page.read_text()
            block = re.search(r'<script type="application/ld\+json">(.*?)</script>', original, re.S)
            for key,value,rejection in [
                ('description','An unsupported alternative story.','differs from page metadata'),
                ('url','https://unrelated.invalid/','differs from page metadata'),
                ('hasPart',[{'url':'https://openradis.org/missing.html'}],'not linked from visible pages'),
                ('about',[{'codeRepository':'https://github.com/openradis/missing'}],'not linked from visible pages'),
            ]:
                with self.subTest(key=key):
                    data = json.loads(block[1])
                    data[key] = value
                    page.write_text(original.replace(block[1], json.dumps(data)))
                    result = subprocess.run([sys.executable, str(copy / 'tools/check_site.py')], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(rejection, result.stdout)

    def test_reading_path_has_purpose_before_contents_and_an_onward_route(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            page = copy / 'contact.html'
            original = page.read_text()
            intro = re.search(r'<header class="doc-intro">.*?</header>', original, re.S)[0]
            onward = re.search(r'<nav class="next-steps".*?</nav>', original, re.S)[0]
            cases = [
                (original.replace(intro, '').replace('<div class="doc-body">', intro + '<div class="doc-body">'), 'purpose must precede'),
                (original.replace(onward, ''), 'onward reading paths'),
                (original.replace('aria-label="Continue reading"', 'aria-label=""'), 'onward reading paths'),
            ]
            for altered, rejection in cases:
                with self.subTest(rejection=rejection):
                    self.assertNotEqual(altered, original)
                    page.write_text(altered)
                    result = subprocess.run([sys.executable, str(copy / 'tools/check_site.py')], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(rejection, result.stdout)

    def test_navigation_rejects_dead_links_and_incomplete_contents(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            page = copy / 'future.html'
            original = page.read_text()
            menu = re.search(r'<nav class="toc".*?</nav>', original, re.S)[0]
            first_entry = re.search(r'<li>.*?</li>', menu, re.S)[0]
            first_heading_link = re.search(r'<a class="heading-link" href="[^"]+"', original)[0]
            cases = [
                (original.replace('</main>', '<a href="#">Go</a></main>'), 'empty link target'),
                (original.replace('</main>', '<a href="">Go</a></main>'), 'empty link target'),
                (original.replace('</main>', '<a href="#missing-section">Go</a></main>'), 'missing anchor'),
                (original.replace(menu, ''), 'labelled on-page navigation missing'),
                (original.replace(menu, menu.replace(first_entry, '')), 'cover the sections in reading order'),
                (original.replace(first_heading_link, '<a class="heading-link" href="#main"'), 'heading links must target their own sections'),
            ]
            for altered, rejection in cases:
                with self.subTest(rejection=rejection):
                    self.assertNotEqual(altered, original)
                    page.write_text(altered)
                    result = subprocess.run(
                        [sys.executable, str(copy / 'tools/check_site.py')],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(rejection, result.stdout)

    def test_release_lint_rejects_inconsistent_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            page = copy / 'implement.html'
            altered, count = re.subn(
                r'(&quot;emission_vendor&quot;:\s*)(\d+)',
                lambda m: m[1] + str(int(m[2]) + 1), page.read_text(),
            )
            self.assertEqual(count, 1)
            page.write_text(altered)
            result = subprocess.run(
                [sys.executable, str(copy / 'tools/lint_release_claims.py')],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn('visible inventory mismatch', result.stdout)

    def test_lifecycle_states_and_rejected_claims(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / 'site'
            shutil.copytree(SITE, copy, ignore=shutil.ignore_patterns('.git', '__pycache__'))
            page = copy / 'project.html'
            original = page.read_text()
            examples = [
                ('This is a pre-launch source review.', None),
                ('Experimental sources are public but unreleased.', None),
                ('The project-authored runner is not an independent checker.', None),
                ('LAUNCH-PLACEHOLDER', 'unresolved placeholder'),
                ('CONTACT-ROUTE-TBD', 'unresolved placeholder'),
                ('RADIS Consumer Profile 0.1: CERTIFIED', 'unsupported assertion'),
            ]
            for statement, rejection in examples:
                with self.subTest(statement=statement):
                    page.write_text(original.replace('</main>', f'<p>{statement}</p></main>'))
                    result = subprocess.run(
                        [sys.executable, str(copy / 'tools/check_site.py')],
                        capture_output=True, text=True, check=False,
                    )
                    if rejection is None:
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    else:
                        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                        self.assertIn(rejection, result.stdout)


if __name__ == '__main__':
    unittest.main()
