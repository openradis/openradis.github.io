#!/usr/bin/env python3
"""Compile/run the guide's exact Rust blocks and deserialize its bridge configs.

Requires a canonical source checkout and cached Cargo dependencies (offline).
No provider clients are constructed, credentials read or API calls performed.
This is source validation, not live-provider verification or registry evidence.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import tempfile
import tomllib

from check_site import Page, SITE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical', required=True, type=Path)
    parser.add_argument('--target-dir', type=Path)
    args = parser.parse_args()
    root = args.canonical.resolve()
    packages = {
        'radis-core': root / 'crates/radis-core',
        'radis-http': root / 'crates/radis-http',
    }
    environment = os.environ.copy()
    if args.target_dir:
        environment['CARGO_TARGET_DIR'] = str(args.target_dir.resolve())
    with tempfile.TemporaryDirectory(prefix='radis-guide-check-') as directory:
        work = Path(directory)
        # Exercise the documented standalone dependency graph. Resolving the
        # monorepo's path dependencies hides missing registry overrides in the
        # displayed examples, even though those examples fail for readers.
        vendor_workspace = work / 'radis-vendor'
        shutil.copytree(root / 'vendor/radis-vendor', vendor_workspace,
                        ignore=shutil.ignore_patterns('target', '.git'))
        shutil.copy2(vendor_workspace / 'Cargo.toml.standalone',
                     vendor_workspace / 'Cargo.toml')
        packages['radis-vendor-core'] = vendor_workspace / 'crates/radis-vendor-core'
        bins = work / 'src/bin'
        bins.mkdir(parents=True)
        manifest = '[package]\nname = "radis-guide-check"\nversion = "0.0.0"\nedition = "2024"\n[dependencies]\nhttp = "1.1"\ntoml = "0.8"\n'
        for name, path in packages.items():
            manifest += f'{name} = {{ path = {json.dumps(str(path))} }}\n'
        vendor = vendor_workspace / 'crates/radis-vendor'
        manifest += f'radis-vendor = {{ path = {json.dumps(str(vendor))}, default-features = false, features = ["all"] }}\n'
        manifest += '[patch.crates-io]\n'
        for name in ['radis-core', 'radis-http']:
            manifest += f'{name} = {{ path = {json.dumps(str(packages[name]))} }}\n'
        (work / 'Cargo.toml').write_text(manifest)
        shutil.copy2(root / 'Cargo.lock', work / 'Cargo.lock')
        config_checks = []
        config_count = 0
        guide_names = []
        guide_manifests = []
        for path in sorted(SITE.glob('vendor-*.html')):
            slug = path.stem.removeprefix('vendor-')
            page = Page(path.read_text())
            # Fail on a stale or invented dependency in the displayed manifest.
            displayed = tomllib.loads(page.pre_text['rust-manifest'])
            assert displayed['dependencies']['http'] == '1.1'
            expected = {'radis-core', 'radis-http'} | ({'radis-vendor'} if slug in {'bunny', 'cloudfront'} else set())
            assert set(displayed['dependencies']) == expected | {'http'}
            for name in expected:
                sibling = 'radis-vendor' if name.startswith('radis-vendor') else 'openradis'
                dependency = {'path': f'../{sibling}/crates/{name}'}
                if name == 'radis-vendor':
                    dependency.update({'default-features': False, 'features': [slug]})
                assert displayed['dependencies'][name] == dependency
            expected_patches = {
                name: {'path': f'../openradis/crates/{name}'}
                for name in ['radis-core', 'radis-http']
            } if 'radis-vendor' in expected else {}
            assert displayed.get('patch', {}).get('crates-io', {}) == expected_patches, path
            # Build each displayed manifest separately: one page's features
            # must not make another page's incomplete manifest appear valid.
            guide = work / slug
            (guide / 'src').mkdir(parents=True)
            manifest_text = page.pre_text['rust-manifest']
            for name in expected:
                dependency = displayed['dependencies'][name]
                manifest_text = manifest_text.replace(json.dumps(dependency['path']),
                    json.dumps(str(vendor if name == 'radis-vendor' else packages[name])))
            (guide / 'Cargo.toml').write_text(manifest_text)
            (guide / 'src/main.rs').write_text(page.pre_text['rust-example'])
            shutil.copy2(root / 'Cargo.lock', guide / 'Cargo.lock')
            guide_manifests.append(guide / 'Cargo.toml')
            guide_names.append(slug)
            if 'bridge-config' in page.pre_text:
                config_count += 1
                config = page.pre_text['bridge-config']
                (work / f'{slug}.toml').write_text(config)
                adapter_type = {'cloudflare': 'CloudflareConfig', 'cloudfront': 'CloudFrontConfig',
                                'fastly': 'FastlyConfig', 'akamai': 'AkamaiConfig',
                                'bunny': 'BunnyConfig', 'myra': 'MyraConfig'}[slug]
                config_checks.append(f'''
    let config: radis_vendor::config::Config = toml::from_str(include_str!("../../{slug}.toml"))?;
    assert_eq!(config.listen.address.to_string(), "127.0.0.1:8091");
    assert_eq!(config.auth.invalidate_origins, ["https://docs.example"]);
    assert_eq!(config.targets.len(), 1);
    let target = &config.targets[0];
    assert_eq!(target.kind, "{slug}");
    let _: radis_vendor::adapters::{slug}::{adapter_type} = target.settings["{slug}"].clone().try_into()?;
''')
                if slug in {'bunny', 'myra'}:
                    command = shlex.split(page.pre_text['bridge-request'].replace('\\\n', ''))
                    headers = dict(command[i + 1].split(': ', 1) for i, arg in enumerate(command) if arg == '--header')
                    assert command[command.index('--request') + 1] == 'POST'
                    assert 'http://127.0.0.1:8091/vendor/invalidate' in command
                    assert headers['Content-Length'] == '0'
                    config_checks.append(f'''
    let event_groups = radis_http::parse_cache_group_invalidation({json.dumps(headers['Cache-Group-Invalidation'])})?;
    assert_eq!(event_groups.iter().map(|g| g.as_str()).collect::<Vec<_>>(),
        ["docs-example-article-42", "docs-example-articles-index"]);
    let event_origin = radis_http::parse_invalidation_origin_field({json.dumps(headers['RADIS-Invalidation-Origin'])})?;
    assert_eq!(event_origin.as_str(), config.auth.invalidate_origins[0]);
''')
                    if slug == 'myra':
                        config_checks.append('''
    let myra: radis_vendor::adapters::myra::MyraConfig = target.settings["myra"].clone().try_into()?;
    for group in event_groups { assert!(myra.resources.contains_key(group.as_str())); }
    assert_eq!(myra.resources["docs-example-article-42"], ["/article/42"]);
    assert_eq!(myra.resources["docs-example-articles-index"], ["/articles.html"]);
''')
        (bins / 'configs.rs').write_text('fn main() -> Result<(), Box<dyn std::error::Error>> {\n' + ''.join(config_checks) + '\nOk(())\n}\n')
        command = ['cargo', 'build', '--offline', '--manifest-path', str(work / 'Cargo.toml'), '--bins']
        subprocess.run(command, check=True, env=environment)
        subprocess.run(['cargo', 'run', '--offline', '--quiet', '--manifest-path', str(work / 'Cargo.toml'), '--bin', 'configs'],
                       check=True, env=environment, stdout=subprocess.DEVNULL)
        for guide_manifest in guide_manifests:
            subprocess.run(['cargo', 'run', '--offline', '--quiet', '--manifest-path', str(guide_manifest)],
                           check=True, env=environment, stdout=subprocess.DEVNULL)
        print(f'vendor examples: OK — {len(guide_names)} Rust examples through the standalone vendor graph with separate displayed feature sets; {config_count} typed bridge configurations and bunny/Myra request mappings; no provider calls')


if __name__ == '__main__':
    main()
