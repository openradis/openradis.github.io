# Connecting openradis.org to GitHub Pages

Verify the domain for the organization and retain the ownership record.
Enable Pages on the designated website repository, select the publication
source and save `openradis.org` as its custom domain **before** pointing
the web records at GitHub. A committed CNAME file alone does not establish
a working custom domain. Follow the [verification guide](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)
and [current GitHub Pages DNS instructions](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site).

## Web records to verify

Compare these with the current hosting instructions. Preserve mail and
other unrelated records.

| Type  | Name | Value                  | TTL   |
|-------|------|------------------------|-------|
| A     | @    | 185.199.108.153        | 10800 |
| A     | @    | 185.199.109.153        | 10800 |
| A     | @    | 185.199.110.153        | 10800 |
| A     | @    | 185.199.111.153        | 10800 |
| CNAME | www  | openradis.github.io.   | 10800 |

The repository's `CNAME` file and the Pages custom domain both use
`openradis.org`. At Gandi, enter `www` as the DNS record name and
`openradis.github.io.` as its target, including the final dot. The target
routes requests to GitHub. Once Pages is active with the apex domain,
it redirects `www.openradis.org` to `https://openradis.org/`.

Optional, if you want IPv6 (recommended, same four-way pattern):

| Type | Name | Value                |
|------|------|----------------------|
| AAAA | @    | 2606:50c0:8000::153  |
| AAAA | @    | 2606:50c0:8001::153  |
| AAAA | @    | 2606:50c0:8002::153  |
| AAAA | @    | 2606:50c0:8003::153  |

## Reader checks

```sh
dig +short A openradis.org
dig +short AAAA openradis.org
dig +short TXT _github-pages-challenge-openradis.openradis.org
dig +short CNAME www.openradis.org
curl -fsSI https://openradis.org/
curl -fsSIL https://www.openradis.org/
curl -fsS https://openradis.org/.well-known/security.txt
```

Allow for DNS and certificate delays. Enable HTTPS enforcement when the
certificate is ready. Verify the canonical apex, www redirect, reporting
contact and provider register from a signed-out browser.
