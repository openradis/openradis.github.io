# OpenRADIS website

Plain static HTML and a shared stylesheet for **openradis.org**. No JavaScript,
framework, webfonts, analytics, backend or build step is required.

The homepage includes one inline `application/ld+json` data block using
[Schema.org](https://schema.org/WebSite). It describes the website, draft
profile, reference edge, reading paths and license already documented here.
JSON-LD is metadata, not executable JavaScript or instructions to AI systems.
Keep its facts aligned with the visible pages and its links pointed at their
existing sources. It makes no claim about crawler support, indexing or release
availability. The site check permits this data block, validates its JSON and
links, and rejects other scripts except the optional local copy helper.

Mark a command or example with `<pre data-copy="short description"><code>`.
Include `<script defer src="copy.js"></script>` once in the head of pages
that use it. The button copies only the visible code text after a click.
It never reads the clipboard. If permission is denied, the text is selected
for manual copying. Commands and navigation work with scripts disabled.
Leave sample output and pseudocode unmarked. Keep the setup commands on
Install in sync with the signed archive. The tests compare the two copies.

## Reader journey

- `index.html`: one backend record, several cached views, an explicit group
  declaration and an invalidation using the same name. Show the mechanism
  before the Adopt / Operate / Implement routes. The application chooses the
  dependency membership; the receiving cache matches it. Keep the workload
  measurement secondary and link to its conditions on Operate.
- `install.html` lists the checker, Rust libraries and local demo. Link to it
  immediately after Home in every site menu. Verify each published version,
  platform and download checksum before changing its corresponding commands.
  The two masthead icons link directly to the GitHub organization and Substack.
- `adopt.html`: follow article 42 from its page and index declarations to an
  edit and the next read. Explain typed Rust construction alongside its HTTP
  representation. Distinguish
  response-carried events from provisional authenticated out-of-band requests,
  and receiving HTTP caches from framework caches and browser state.
- `providers.html` is the informative register for existing caches, CDNs and
  purge workers. The guide edit introduces it. The recorded four-route fixture
  has its own disclosure in the experiment section. Only the marked sections
  are generated. After reviewing a register or receipt change, run
  `python3 vendor/radis-vendor/tools/render_provider_register.py --site site --write`
  from the integration root. The checked-in HTML serves directly without a build.
- `vendor-cloudflare.html`, `vendor-cloudfront.html`, `vendor-fastly.html`,
  `vendor-akamai.html`, `vendor-varnish.html`, `vendor-ionos.html`,
  `vendor-myra.html`, `vendor-bunny.html`: dedicated Rust integration
  guides linked only from the provider listing in `adopt.html#compatibility`
  and `sitemap.xml`. Do not add global-menu, homepage or footer entries for
  these pages. Their own contents links and links back to the listing remain
  useful. Preserve the distinction between SDK compatibility emission,
  application-owned header mappings and operator-owned purge routes.
  IONOS remains a prospective integration. Myra and bunny have experimental
  adapters tested against local stubs; live-provider verification remains open. Each guide covers prerequisites, typed
  response/mutation names, configuration,
  next-read controls, failure/recovery and cleanup. Source-derived procedures
  and locally executable examples are not live-provider verification.
- `operate.html`: build the existing release binaries and offer the automatic
  `demo/walkthrough.sh` path before the manual three-terminal path. The script
  uses 2,000 requests and a 300 ms delay; the manual path uses 500 and 200 ms.
  Its origin-outage step is within freshness; the manual path separately waits
  for ordinary expiry. Both document prerequisites, scope, counters and cleanup.
  Checker output keeps its behavioral and full-profile labels together.
- `spec.html`: explain why a profile is needed beyond recognizing RFC fields,
  then distinguish standards, selected requirements and provisional bindings.
- `implement.html`: choose producer/consumer roles, connect one behavior to a
  test, then locate own-parser, behavioral and composite evidence and the exact
  artifact identity. The bridge checklist adds application integration checks;
  `bridge-verification.md` is its downloadable working copy. Do not hand-maintain
  another artifact inventory or introduce a certification badge.
- `project.html`: explain why delivery belongs in application design; make
  sovereignty concrete through declarations, recorded intent, configured
  destinations and the observable next read. Separate component roles,
  experimental sources, maturity, stewardship and operational trade-offs.
- `future.html`: concise optional integration briefs, each with usable inputs
  and an unresolved difficulty. Existing framework tag coordination is prior
  art, not an absent capability or a ready-made RADIS integration.
- `contact.html`: route reproducible disagreements to their component and
  suspected vulnerabilities to `security@openradis.org`. General inquiries
  go to `hello@openradis.org`. Technical discussions belong in the component
  repositories. The project-background section displays the existing social
  card and offers its original PNG for download. `404.html` recovers the main
  reader paths.

Document pages use the same purpose → contents → sections reading order.
Contents sit in the left column on desktop, below the introduction on narrow
screens. Each document ends with two relevant onward links. Keep existing
fragment IDs and linked heading text; no detached `#` links.

The empty `.nojekyll` file is intentional. GitHub Pages uses it to bypass
Jekyll when publishing this plain static tree from a branch. Keep it tracked;
it is a deployment marker, not a generated file. See the
[GitHub Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site#static-site-generators).
`.gitignore` excludes local Python environments, bytecode, logs and editor
temporary files. It does not hide `.nojekyll`, `.well-known/security.txt`,
`CNAME`, workflow files or the social card.

The pages explain the contract; the normative specification takes precedence.
A behavioral PASS alone is not the complete named Consumer Profile. The
required parsing evidence must exercise the implementation's own parser and
identify the same build and effective configuration as the behavioral run.
All applicable normative requirements still apply.

## Maintaining the website

Review the current branch and intended source revision before editing. Keep
changes limited to the intended website files and preserve unrelated changes.
The normative specification takes precedence over explanatory pages; update
links and run the checks below when changing a reader path.

Describe availability and verification from actual evidence. A calendar date
does not establish that a package, repository, contact route or service works.
Website content changes and hosting configuration are separate operations.

## Local preview

From this directory (the mirror root, or `site/` in the monorepo):

```sh
python3 -m http.server 8765 --bind 127.0.0.1
```

Open `http://127.0.0.1:8765/`. Stop the server with Ctrl-C. Inspect the main
reader paths at 360, 768 and 1440 pixels, light/dark preferences, 200% zoom,
keyboard-only navigation and print. Code and table regions can scroll; the
page itself should not overflow. Diagrams must remain understandable as text.
Home keeps its stable section IDs without visible self-link markers; its
calls to action lead to the walkthrough, demonstrations and source. Check
direct visits to `#dependency`, `#evidence` and `#boundary`. Reference-page
headings are themselves section links, with the original fragment IDs kept;
there are no detached `#` markers. A targeted heading is highlighted.
Check every sidebar destination and keyboard access to the bottom of long
menus, including short desktop viewports. On narrow screens the contents
follow the introduction and precede the sections; in print they disappear, while all headings remain.

## Checks

From this directory, with Python 3:

```sh
python3 tools/lint_release_claims.py
python3 tools/check_site.py
python3 tools/test_check_site.py
```

From the monorepo root, using its documented Python dependencies:

```sh
python3 tools/coverage/lint_retired_assertions.py
python3 tools/coverage/lint_public_facts.py
python3 tools/coverage/lint_links.py
python3 conformance/validate.py
python3 site/tools/check_site.py --canonical .
python3 tools/coverage/lint_public_facts.py --publish-gate
```

Validate the provider guides' exact Rust blocks and typed adapter configuration
with Python 3.11+, Cargo and cached dependencies (no provider calls):

```sh
python3 site/tools/check_vendor_examples.py --canonical . --target-dir /tmp/radis-guide-target
```

This check compiles against the identified local sources. It does not establish
registry availability, origin-handler integration, credential validity, VCL
compilation or live-provider behavior. Review those separately in each guide.

The canonical check derives counts and the digest from conformance artifacts
and compares the displayed identity. Update both profile pages when those
artifacts change. A successful publish-gate check validates its encoded checks;
it does not establish repository visibility, registry installation, mail
reception, HTTPS availability or authorization to publish.

Lifecycle descriptions such as “pre-launch” or “public but unreleased” are
valid when supported by the actual state. The structure lint must not reject
them. Review affirmative availability claims against identified publication
and anonymous-access evidence; a wording check cannot establish availability.

## Evidence and claims

Link behavior to the authoritative specification and examples to their source.
A private claim ledger can help locate evidence but is neither normative nor a
substitute for checking the actual revision. Historical performance figures
must carry their setup and scope where shown; never transfer them to a new
binary or describe cache hits as necessarily coalesced requests.

Do not claim IETF standardization, certification, production adoption,
independent implementations, comparative performance or guaranteed security
without direct evidence. Vendor tag compatibility is not verified purge
integration, and an acknowledgment is not global completion. Experimental
bridges have separate maturity and account-verification boundaries.

### Label component states explicitly

Keep the visible [component status table](project.html#7-status-and-maturity)
aligned with the component READMEs and identified evidence:

- **Draft 0.1:** the profile and its provisional bindings.
- **Reference implementation:** the SDK, edge and sync, with tests for their
  respective roles. This label alone asserts neither a published stable package
  nor a passing run on an unspecified build.
- **Project-authored verification tool:** `radis-check` evaluates behavioral
  requirements. A complete named Consumer Profile also needs own-parser and
  composite evidence, plus all applicable normative obligations.
- **Experimental / unreleased:** vendor bridges and evidence tools, outside
  stable v0.1. Local provider simulations and live-account verification are
  different evidence; live-account verification remains open.
- **Not shipped by this project:** dedicated Node.js/Bun and framework bridges.
  HTTP interoperability alone does not establish a ready-made, stable adapter.

Update a state when the release or test evidence changes, not when a date
arrives. Do not substitute “100% Verified” for scoped results. If a component
is described as stable or verified on a runtime/provider, identify the version,
configuration, checks and result that support the claim. Invite testers and
maintainers without implying that an unimplemented integration already exists.

The [bridge verification checklist](implement.html#bridge-verification) and
[Markdown working copy](bridge-verification.md) distinguish application hooks,
HTTP consumers, relays and provider APIs. Keep both versions consistent with
the normative profile. The browser checkboxes are unsaved working notes: no
JavaScript, storage, submission or generated report. Check their labels,
keyboard focus and Space-key operation when previewing, and verify the download.

`social-card.png` is the existing 1200 × 630 preview. Keep metadata accurate.
`.well-known/security.txt` retains its expiry and contact information; any
renewal requires current owner verification of the receiving route, not an
assumption that it is monitored. Never add private marketing or financial
material to the site.

## Owner publication checks

Follow the release playbook's ordering and authorization. At the transition,
verify the relevant source links, repository visibility, Pages source (`main`,
root), custom domain, DNS and HTTPS using current observations. A `CNAME` file
alone does not prove Pages is configured or a certificate is available. Check
the deployed site anonymously, including navigation and assets. Preserve the
existing settings unless the owner authorizes changing them.

## License

[MIT](LICENSE-MIT) OR [Apache-2.0](LICENSE-APACHE), at your option. Both complete
license texts are distributed with this website and match the canonical
repository's approved copies.

The release-claim lint delegates artifact consistency to `tools/check_site.py`.
Use `python3 site/tools/lint_release_claims.py --canonical .` from the monorepo
with `jsonschema` installed to compare against the canonical JSON and digest.
A standalone website run checks internal consistency only; it cannot establish
that the linked repositories or registry packages are publicly available.


Bunny and Myra follow the same six operational stages as the existing CDN
integration guides: scope, provider/mapping setup, typed Rust, committed-event
delivery, affected/unaffected reads, and failure/recovery/cleanup. Their entries
remain in `adopt.html#compatibility` and `sitemap.xml`, never in global navigation.
The site guard enforces that placement and the implemented-guide structure.
The example checker now builds every displayed Rust manifest separately so
feature unification cannot mask a missing dependency, and validates the
Bunny/Myra manual request fields against the typed configs and Myra resource map.
Canonical CI runs these checks; they make no provider calls. They do not replace
live account verification or a producer's durable vendor-delivery worker.
