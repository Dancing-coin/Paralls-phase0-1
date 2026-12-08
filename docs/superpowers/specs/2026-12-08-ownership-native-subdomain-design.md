# Ownership Native Subdomain Design

**Status:** Approved for implementation under the user's explicit authorization to continue thread A autonomously.

## Intent

Represent native Resolver capability inside a stewarded Owner without reclassifying that Owner or adding a gameplay Owner. The immediate consumer is the existing Ownership-owned `credential_reference` package and its `credential_command@1` Resolver.

## Scope

- Add an immutable code registry for native subdomains keyed by `(owner_id, domain)`.
- Register Ownership's existing `credential_reference` Resolver and its credential FactType write pattern.
- Activate and validate a subdomain only when `load_pack` receives that registered Owner/domain pair and the package declares that Owner.
- Validate that declared Resolver models exist, retain the registered Owner, and write only registered subdomain FactTypes.
- Wire `load_credential_pack` to request the registered Ownership subdomain.
- Preserve existing Owner IDs, package data, persisted events, and legacy Credential compatibility behavior.

## Approaches

- Add subdomain metadata directly to `OwnerDeclaration`. This would conflate the top-level stewarded Owner classification with the native capability of one subdomain.
- Infer subdomains from package IDs or model names. This would make ownership authorization implicit and convention-dependent.
- Keep a separate explicit registry keyed by Owner and domain, and validate the package's Resolver against it. This keeps Owner classification separate and makes activation explicit. This is the selected approach.

## Acceptance

- `credential_reference` loads through the normal `load_credential_pack` entry point with `Ownership` as its Owner and `credential_command@1` recognized as the registered native subdomain Resolver.
- Missing registered Resolver models, Resolver Owner mismatch, and undeclared Owner-owned Resolver outputs are rejected with stable registry diagnostics.
- Existing package-loading behavior without an explicitly activated subdomain remains compatible.
- Targeted tests and the frozen Ownership and shared-replay selections pass on Python 3.12.2 with imports and temporary output rooted in the F-drive checkout/output directories.

## Constraints

No new gameplay Owner, persisted event, EventSchema, command route, Bond FactType, or Ownership write permission is introduced. Ownership Bond FactType and visibility contracts remain separate open M1-1 work.
