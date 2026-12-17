# Bridge verification checklist

Use this working copy with [Implement](https://openradis.org/implement.html#bridge-verification).
It records an integration's setup and observations, not a new conformance
scheme. The [normative profile](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md)
and [existing reports](https://github.com/openradis/radis-spec/blob/main/conformance/README.md)
define the applicable requirements and evidence.

Record an outcome and evidence for each applicable check. Use **not run** for
an untested path and **not applicable, with a reason** for a different role.
Unchecked items are not evidence of failure or success. Do not publish
credentials, account identifiers or private application data with a report.

## 1. Identify the integration

- [ ] Identify each role: producer emission, invalidation sender/relay,
  provider translation, caching consumer. A producer need not serve the
  provisional `/.well-known/radis/invalidate` endpoint.
- [ ] Record bridge and application source revisions; runtime/framework
  versions; consumer build, features and dependency lock; effective
  configuration; test date and commands. Keep private credentials redacted.
- [ ] Draw the actual path: application, middleware, proxies, receiving caches
  and any provider API. Record allowed content origins (scheme, host, port)
  separately from management addresses.
- [ ] Record specification revision and artifact identity with each conformance
  report. Label local simulated-provider tests, authorized live-account runs
  and untested paths separately. Check [component status](https://openradis.org/project.html#7-status-and-maturity).

## 2. Connect application dependencies to wire names

- [ ] Exercise real response hooks for at least two representations sharing a
  dependency: for example a page and an API response. Include list/index
  membership and an unrelated dependency where the integration supports them.
- [ ] Exercise the real mutation hook and verify it uses the same names.
  Membership comes from the application; neither RADIS nor this checklist
  discovers it from object types or URLs.
- [ ] Test case sensitivity, quoting/escaping, empty or malformed group fields
  and repeated field lines against the applicable artifacts. Consumers combine
  repeated group fields before parsing; they must not silently take one line.
  Emission and parsing are different roles—test the role the bridge implements.

Source: [group fields and opaque naming, §3.3](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#331-cache-groups).

## 3. Reach the intended receiving cache

- [ ] Run through the configured middleware and front proxy. Verify that the
  receiving cache stores and matches the declaration. A header seen only at
  the client does not establish that any cache acts on it.
- [ ] Preserve applicable `Cache-Control`, targeted cache policy and `Vary`.
  Test private/no-store responses and authenticated requests where applicable.
  A `Cache-Groups` field is not permission to cache a response.
- [ ] Preserve the configured public authority and scheme. Include each outer
  cache in the integration's scope or explicitly state that it is not covered;
  invalidating an inner RADIS edge does not automatically purge an outer CDN.

Sources: [HTTP policy, §3.1](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#31-cache-control-rfc-9111)
and the [edge deployment envelope](https://github.com/openradis/radis-edge/blob/main/DEPLOYMENT.md).

## 4. Exercise the right invalidation path

- [ ] For response-carried events, confirm that the mutation response actually
  crosses the receiving cache. Test that safe-method responses do not trigger
  invalidation; valid invalidation on unsafe-method responses applies even on
  error status codes. Do not make all invalidation depend on a `2xx` response.
- [ ] For an out-of-band §5 sender, send the group field and explicit
  `RADIS-Invalidation-Origin` to the configured endpoint. A relay preserves the
  named content origin; it does not replace it with its management address.
- [ ] If implementing a §5 receiver, test authentication before group parsing,
  missing/wrong credentials, forbidden origins, malformed fields and repeated
  singleton origin fields. Use existing normative cases and expected statuses.
  Check exact scope; do not widen scheme, host or port.
- [ ] Test wrong public-scheme/scope configuration in the deployment recipe.
  An authorized invalidation with no matching content can legitimately return
  `204`. Detect that it missed the intended representation by inspecting the
  next read, without inventing a protocol-wide rejection of empty matches.

Sources: [response-carried events, §3.3.2](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#332-cache-group-invalidation)
and [out-of-band invalidation, §5](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#5-out-of-band-invalidation).

## 5. Observe the application round trip

- [ ] Warm the related and unrelated responses. Record response content,
  cache-status information and origin counters before the mutation.
- [ ] Change data through the actual application, deliver the invalidation,
  then read again. Confirm affected content is current or successfully
  validated before reuse. Confirm the unrelated group is not invalidated.
- [ ] Repeat with the same group name under another content origin. Verify
  that invalidation of one origin does not invalidate the other.
- [ ] Compare ordinary expiry with explicit invalidation during an origin
  outage. The applicable stale policy may permit serving time-stale content;
  it must not permit reuse of explicitly invalidated content without
  successful validation. Record what actually happened, not only an HTTP
  acknowledgment or a cache's self-description.

Sources: [invalidation and retained data, §3.3.6](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#336-invalidation-marks-stale-it-does-not-destroy)
and [the observable fence, §5.3.1](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#531-what-204-promises-the-observable-fence).

## 6. Exercise delivery failure and recovery

- [ ] Test timeout, unreachable target and repeated delivery. A repeat can
  invalidate a later refill and still consumes resources; logical idempotence
  is not zero cost.
- [ ] If claiming durable intent, stop the sender after a committed mutation,
  restart it and show recovery of the recorded intent. Test rollback too.
  An outbox preserves intent; it does not guarantee immediate delivery.
- [ ] For a §5 fan-out, use distinct target credentials and make one target
  fail. Require the expected `204` from every configured target for success.
  Do not turn `200`, `202`, timeouts or errors into a RADIS `204`.
- [ ] Record partial application and who retries. `radis-sync` has no durable
  queue, quorum or internal retries; a failed fan-out can follow successful
  invalidations at some targets. It is not a global atomic transaction.

Sources: [§5.3.1](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#531-what-204-promises-the-observable-fence),
[sync](https://github.com/openradis/radis-sync#readme)
and the [transactional example](https://github.com/openradis/radis/tree/main/examples/fullstack-postgres).

## 7. Attach the evidence your role needs

- [ ] For a producer mechanism, run its applicable emission suites and satisfy
  the corresponding normative requirements. State which mechanisms you emit.
- [ ] For a named Consumer Profile claim, run the complete required parsing
  suite through the parser used by that implementation and the complete
  behavioral suite. Tie both to the same build and effective configuration
  with the existing composite-report schema and exact artifact identity.
- [ ] Distinguish a passing filtered run from a passing canonical suite.
  Missing authentication capability or other incomplete evidence cannot
  establish the complete profile. All applicable normative obligations still
  apply, including emission requirements when a consumer emits.
- [ ] Retain the application round-trip tests as separate evidence.
  `radis-check` is project-authored and runs a controlled origin. A consumer
  PASS does not verify the framework's actual response/mutation hooks, rule
  out shared interpretation errors or prove all HTTP/security behavior.

Source: [conformance, §8](https://github.com/openradis/radis-spec/blob/main/spec/delivery-profile.md#8-conformance).
Use the [site's derived inventory](https://openradis.org/implement.html#inventory), not a copied count
that can become stale in this working document.

## 8. Additional checks for provider bridges

The vendor repository supplies the [four-route fixture, report format and recovery exercise](https://github.com/openradis/radis-vendor/blob/main/verification/README.md). Operators can use an existing purge worker or a separately implemented adapter.

- [ ] Test the target-specific namespace, escaping/projection, length and
  cardinality limits, and any collision or loss of naming information.
  Verify the actual purge call; vendor-compatible tag emission alone is not
  verified purge integration.
- [ ] Record API scope, permissions and configured completion policy. Test
  rejection, timeout and partial failure with local controlled responses.
- [ ] If running against an authorized live account, identify the adapter
  build, configuration, date, provider operation and sampled read path without
  publishing credentials. Keep simulated tests explicitly labeled as such.
- [ ] Separate provider acceptance, provider-reported completion and observed
  reads. Samples do not prove that every provider edge has stopped serving
  a representation, or that the RADIS fence has been met.
- [ ] Preserve the API boundary: `radis-vendor` exposes
  `POST /vendor/invalidate`, not the profile's §5 endpoint. Its successful
  response is `202`, including provider-reported completion. Do not relabel
  it as `204` or claim RADIS consumer conformance for the bridge.

Source: [experimental vendor bridge](https://github.com/openradis/radis-vendor#readme).
Node.js and Bun are runtimes; Cloudflare and Fastly are provider targets.
Record the actual implementation and role instead of treating all four as
interchangeable kinds of adapter.

## Keep a scoped result

Record the tested path, observations, failures, untested paths and attached
reports. Use an evidence-based state such as experimental with local tests,
or verified on the identified configuration for the listed checks. Do not
turn checklist completion into “100% verified,” certification or a stable
release claim. A new build, runtime or provider configuration needs its own
assessment.
