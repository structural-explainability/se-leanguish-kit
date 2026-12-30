# Introduction to the Theories

Structural Explainability studies a question that comes before most explanations:
what is being described, and is it still the same thing?

A pump is repaired, moved, and given a new number in a new system.
A maintenance record, an inspection report, and an asset register each describe it.
Before anyone can explain a failure or assign a cause,
the records have to be about the same pump.
People and systems often settle that point without saying how.

The Structural Explainability (SE) theories state such choices precisely,
so that their consequences can be worked out and checked.
Each theory is written in Lean, a language in which a computer checks every proof.

## Problems the theories investigate

- Which parts make up one thing, and where does one thing end and another begin?
- When do two names or records refer to the same thing?
- What kinds of change are there, and what does each one affect?
- Which changes does a thing survive, and which ones replace it?
- What happens when two parties use different criteria for sameness?
- Does a system treat things as its own rules say it should?
- What can people who disagree about an explanation still share?
- Is the available evidence able to settle a claim at all?

## Six ideas

**Identity** concerns what counts as one thing, and as the same thing.
The answer depends on a criterion.
A software product can stay the same product through an upgrade,
while the installed file does not stay the same file.

**Reference** is how a name, number, or record picks something out.
Two records can refer to one machine under different numbers.
If nobody has established that they do,
it does not follow that they refer to different machines.

**Change** can be described without deciding what it means for identity.
Replacing a part, moving a machine, and splitting a record are different kinds of change.

**Persistence** is continuing to be the same thing through change.
Stated commitments about what is the same and what is distinct can require an answer,
forbid it, or leave it undetermined.

**Interpretation** assigns meaning to what was recorded.
Two interpretations can agree on what happened and disagree on why.
An interpretation can also merge things that the original record kept apart.

**Evidence** is what an evaluator can actually obtain.
If two possible situations would produce the same evidence,
that evidence cannot show which one occurred.

## What the theories do and do not establish

A Lean proof shows that a conclusion follows from the definitions and assumptions as written.
It does not show that a criterion is the right one for real pumps, records, or software.
That takes evidence and judgment from the field concerned.

## How the theories depend on each other

An arrow leads from a theory to one that builds on it:
the Lean source of the second theory uses the Lean source of the first.
A line marked “related” has no arrow.
The repository declares that relationship,
but its Lean source does not use the other theory.

An arrow is a dependency between sources. It is not a logical implication.
Results in one theory do not automatically hold in the next.

<!-- BEGIN GENERATED THEORY MAP: tools/theory_map.py -->

```mermaid
flowchart TB
    individuation["Individuation"]
    coreference["Coreference"]
    transformation["Transformation"]
    persistence["Persistence"]
    transformation_persistence["Transformation Persistence"]
    identity_regimes["Identity Regimes"]
    operational_identity["Operational Identity"]
    interpretive_kernel["Interpretive Kernel"]
    neutral_substrate["Neutral Substrate"]
    common_ground["Common Ground"]
    structural_explainability["Structural Explainability"]
    structural_assurability["Structural Assurability"]
    neutral_substrate --> individuation
    persistence --> individuation
    neutral_substrate --> coreference
    persistence --> coreference
    transformation --> transformation_persistence
    persistence --> transformation_persistence
    neutral_substrate --> identity_regimes
    persistence --> identity_regimes
    persistence --> operational_identity
    neutral_substrate --> common_ground
    neutral_substrate --> structural_explainability
    identity_regimes --> structural_explainability
    persistence --> structural_explainability
    structural_assurability --> structural_explainability
    operational_identity --> structural_explainability
    common_ground --> structural_explainability
    individuation -. related .- coreference
    neutral_substrate -. related .- interpretive_kernel
    transformation -. related .- interpretive_kernel
```

| Theory | Builds on | Also related |
| --- | --- | --- |
| [Individuation](https://structural-explainability.github.io/se-theory-individuation/leanguish/) | Neutral Substrate, Persistence | None |
| [Coreference](https://structural-explainability.github.io/se-theory-coreference/leanguish/) | Neutral Substrate, Persistence | Individuation |
| [Transformation](https://structural-explainability.github.io/se-theory-transformation/leanguish/) | None | None |
| [Persistence](https://structural-explainability.github.io/se-theory-persistence/leanguish/) | None | None |
| [Transformation Persistence](https://structural-explainability.github.io/se-theory-transformation-persistence/leanguish/) | Transformation, Persistence | None |
| [Identity Regimes](https://structural-explainability.github.io/se-theory-identity-regimes/leanguish/) | Neutral Substrate, Persistence | None |
| [Operational Identity](https://structural-explainability.github.io/se-theory-operational-identity/leanguish/) | Persistence | None |
| [Interpretive Kernel](https://structural-explainability.github.io/se-theory-interpretive-kernel/leanguish/) | None | Neutral Substrate, Transformation |
| [Neutral Substrate](https://structural-explainability.github.io/se-theory-neutral-substrate/leanguish/) | None | None |
| [Common Ground](https://structural-explainability.github.io/se-theory-common-ground/leanguish/) | Neutral Substrate | None |
| [Structural Explainability](https://structural-explainability.github.io/se-theory-structural-explainability/leanguish/) | Neutral Substrate, Identity Regimes, Persistence, Structural Assurability, Operational Identity, Common Ground | None |
| [Structural Assurability](https://structural-explainability.github.io/se-theory-structural-assurability/leanguish/) | None | None |

<!-- END GENERATED THEORY MAP -->

Each link opens the Leanguish pages for that theory.
The map is generated from each repository's `lakefile.toml` and `SE_MANIFEST.toml`.

## How to read Leanguish pages

Leanguish is an English reading of a Lean definition or theorem statement.
It follows the Lean closely, so it can sound more formal than ordinary English.

1. **Read the introduction** at the top of the theory's first page.
2. **Review the starred names** under “Start here”, then the list of Lean files.
   Each name has a short description.
3. **Open an entry** to read its full description.
4. **Read the Leanguish beside the Lean.**
   The reading keeps the structure of the Lean statement.
5. **Follow an underlined name** when you need to know what it means.
   Its entry opens in place, and names inside it open the same way.
   “Hide” returns you to the word you pressed.
6. **Open the proof** when you want to know why a statement holds.
   You can understand what a theorem states without reading its proof.

Each entry keeps three sources apart.

| Row         | What it is                                                 |
| ----------- | ---------------------------------------------------------- |
| Description | A short explanation from the repository's reference tables |
| Leanguish   | A reading produced from the Lean by fixed rules            |
| Lean        | The original, which is authoritative                       |

“Not yet available” means that the reading rules do not cover that entry yet.
Its description and its Lean are still shown.

For the conventions, such as what square brackets mean, see [Architecture](architecture.md).
