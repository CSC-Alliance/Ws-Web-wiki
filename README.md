# Ws-Web-wiki

[开发接手](docs/HANDOFF.md) · [重建路线](docs/ROADMAP.md) · [项目生命周期](docs/LIFECYCLE.md) · [工程进度](project/state.json)

The existing reader and v1–v4 contracts remain in place during the source rebuild.

**Bilingual Warframe knowledge engineering · Revision-addressable evidence · Static query distribution**

[Static reader source](site/index.html) · [v4 protocol](docs/read-v4.md) · [Release manifest](v4/manifest.json) · [Attribution and reuse](NOTICE.md)

Maintained by **CSC-Alliance**, Ws-Web-wiki is an independent community knowledge base for Simplified Chinese Warframe players, bot developers, and data consumers. It combines independently authored Chinese explanations with English source locators, game-object identifiers, and version-scoped evidence. The publication model separates editorial assertions, structured game facts, and historical source records so that downstream consumers can inspect each layer at the revision that produced it.

## Developer handoff

在仓库根目录执行 `python -B -X utf8 tools/project.py handoff`，一次检查工程记录并定位当前阶段、证据、阻塞和下一步。 初次接手请读 [项目规则](AGENTS.md) 和 [接手验收](docs/ACCEPTANCE.md)。

## System architecture

| Plane | Representation | Technical contract |
| :--- | :--- | :--- |
| **Provenance** | [Source lock](data/sources.lock.json), [module references](data/modules.json), [Wiki locators](data/wiki-index.json) | Source-specific revision identifiers, snapshot dates, and attribution survive normalization. |
| **Editorial knowledge** | [Editorial entries](data/entries.json), [references](data/references.json), [relational schema](data/schema.sql) | Original Chinese summaries and claim-level evidence are represented separately from game-object identities. |
| **Resolution** | [Unified v4 lookup](v4/lookup.json) | Stable entry IDs, bilingual aliases, typed candidates, and explicit ambiguity preserve distinctions between homonyms. |
| **Historical retrieval** | [v3 page directory](v3/pages.json) | Title, page ID, revision ID, redirects, and anchors identify records within the historical main-namespace snapshot. |
| **Distribution** | [v4 manifest](v4/manifest.json), [static application](site/index.html), [Python](examples/unified.py) and [JavaScript](examples/unified.mjs) readers | Manifest-bound JSON supports local and HTTPS retrieval through independent consumers. |
| **Editorial control** | [Local review studio](docs/studio.md), [maintenance protocol](docs/maintenance-v4.md) | Historical template alignment, terminology adjudication, and reviewer decisions remain in the local editorial workspace. |

## Versioned publication surfaces

| Schema | Surface | Intended use |
| :---: | :--- | :--- |
| **v1** | [Editorial pilot](docs/read-v1.md) · [Manifest](v1/manifest.json) | Stable query IDs, explicit associations, and field-level evidence for curated entries. |
| **v2** | [Structured atlas](docs/read-v2.md) · [Manifest](v2/manifest.json) | Bilingual entity cards, crafting recipes, ID-based retrieval, and revision comparison. |
| **v3** | [Historical reference](docs/read-v3.md) · [Manifest](v3/manifest.json) | A revision-addressable English Wiki directory derived from the April 2026 historical snapshot, plus independently authored Chinese guides and reverse indexes. |
| **v4** | [Unified query](docs/read-v4.md) · [Manifest](v4/manifest.json) | Bilingual resolution across editorial content, atlas records, domain datasets, and the historical page index. |

Release cardinalities, byte lengths, and hashes belong to the corresponding manifest. The module revision, Wiki snapshot date, Digital Extremes drop-table date, and PC patch version describe separate sources and retain separate temporal semantics.

## Entity resolution and domain semantics

An editorial entry ID identifies a knowledge record. A game ID identifies an in-game object. Names and aliases are search inputs, and a single label can produce multiple candidates. Consumers should resolve those candidates using entity type, game identity, or explicit selection before joining records. For example, a broad **Tau** query can resolve to both lore and update material.

| Domain | Preserved distinctions |
| :--- | :--- |
| **Acquisition and crafting** | Base Warframe blueprints, component recipes, deterministic acquisition routes, activity rewards, and conditional rotation sources. |
| **Mission rewards** | Activity entry point, phase or rotation, source-table row, and conditional reward probability. |
| **Void Relics** | Relic acquisition, refinement-specific opening rewards, and eligibility of relic eras in Omni Fissures. |
| **Tau and regional systems** | Normal and Steel Path reward contexts, regional enemy tables, bounty settlements, vendor exchanges, and patch-specific changes. |
| **Abilities and equipment** | Ability slot, upgrade relationship, equipment identity, Mod rank, and explicitly supported effect data. |
| **Historical evidence** | Revision locators and original Chinese explanations whose claims can be inspected independently of a current upstream page. |

## Integrity and consumption

Pin the manifest, lookup bundle, and historical directory to one full Git commit. The v4 manifest records the byte lengths and SHA-256 digests for the lookup bundle and the historical directory. Invalidate cache entries by full commit, or retain all manifest discriminators required by the [v4 contract](docs/read-v4.md). A failed validation should leave the last verified complete instance available to the consumer.

```text
https://raw.githubusercontent.com/CSC-Alliance/Ws-Web-wiki/<commit-sha>/
```

```python
from examples.unified import Query

query = Query(".")
result = query.resolve("Gauss Prime")
if result["status"] == "match":
    entry = query.get(result["ids"][0])
    print(entry["summary"], entry["path"])
else:
    print(result["status"], result["ids"])
```

The static reader loads its search index before fetching entry details. It loads the historical directory on demand and verifies data files against their declared byte lengths and digests. The [browser regression harness](tests/site-candidate.mjs) exercises lazy loading, corrupted-shard recovery, navigation, and throttled cold starts. Browser-side integrity checks validate artifact consistency at the selected revision.

## Verification and maintenance

| Verification layer | Reproduction command |
| :--- | :--- |
| Editorial, schema, provenance, and query contracts | `python -m unittest discover -s tests -v` |
| Published JavaScript readers | `node tests/reader.test.mjs`, `node tests/atlas.test.mjs`, `node tests/reference.test.mjs`, `node tests/unified.test.mjs` |
| Static application consistency | `python tools/site_public.py` |
| Local editorial preview generation | `python tools/wiki.py preview` |

The [verification workflow](.github/workflows/verify.yml) checks the committed data and publication boundary with read-only repository permissions. Source-backed reconstruction uses inputs that match the source locks; mutable upstream addresses can change between releases. See the [maintenance procedures](docs/maintenance.md) for collection and reconstruction, and the [v4 maintenance record](docs/maintenance-v4.md) for update-specific decisions.

## Community stewardship

Public records let players cite an explanation, let tool authors resolve a stable identity, and let later maintainers reproduce the evidence behind a correction. Long-term maintenance retains prior reader contracts, tracks source drift independently, and preserves revision locators when newer material supersedes a historical record. A correction should identify the entry ID, platform and game version, affected assertion, and a verifiable public source.

CSC-Alliance maintains this project independently of Digital Extremes. Public distribution covers the published reference artifacts and original editorial material. The [attribution and reuse notice](NOTICE.md) documents source-specific terms and the boundary around raw inputs, local review records, and derivative material.
