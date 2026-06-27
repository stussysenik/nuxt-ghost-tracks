## ADDED Requirements

### Requirement: Benchmark drawing dataset across a difficulty ladder
The system SHALL provide a versioned, in-repo benchmark dataset of drawings organized
into difficulty tiers — primitive shapes, letters/initials, complex line-art, and
arbitrary raster images — where each fixture pins its input (strokes, SVG path, or
image) and its expected properties so evaluation runs are reproducible offline and in
CI.

#### Scenario: Dataset spans every tier including images
- **WHEN** the benchmark dataset is loaded
- **THEN** it contains at least one fixture in each tier, and at least one fixture
  whose input is a raster image exercising image ingestion

#### Scenario: Fixtures are deterministic
- **WHEN** the same fixture is loaded twice
- **THEN** its input and expected properties are byte-identical across loads

### Requirement: Quantitative metric suite
The system SHALL score a generation result on four axes — shape fidelity, candidate
diversity, runnability, and cross-region robustness — and SHALL express each as a
numeric value comparable across drawings and scales.

#### Scenario: Fidelity is scale-normalized
- **WHEN** fidelity is computed for a candidate
- **THEN** it includes both an absolute Fréchet distance in meters and a value
  normalized by the placed shape size, so fidelity is comparable across scales

#### Scenario: Diversity penalizes near-identical candidates
- **WHEN** a generation returns candidates that are mutually near-identical in
  placement and route geometry
- **THEN** the diversity metric for that result is near its minimum

#### Scenario: Robustness reflects placement variance
- **WHEN** one drawing is evaluated across multiple seeded regions
- **THEN** robustness reports the variance of its fidelity across those regions

### Requirement: Scoreboard with regression gate
The system SHALL run every registered engine variant over the benchmark dataset and
emit a scoreboard of per-axis scores, and SHALL fail a CI check when the default
variant regresses on fidelity or diversity beyond a configured tolerance.

#### Scenario: Scoreboard covers all variants
- **WHEN** the scoreboard runner executes
- **THEN** it produces a table with one row per registered engine variant and one
  column per metric axis

#### Scenario: Regression fails CI
- **WHEN** a change lowers the default variant's fidelity or diversity beyond the
  configured tolerance versus the recorded baseline
- **THEN** the scoreboard CI check fails

### Requirement: Recorded baseline of the current engine
The system SHALL measure the existing MVP engine through the harness and record its
scores as the committed baseline against which all later engine variants are compared.

#### Scenario: Baseline is committed
- **WHEN** the baseline measurement runs against the current MVP engine
- **THEN** its per-axis scores are written to a committed baseline artifact

#### Scenario: Baseline exposes the degeneracy
- **WHEN** the baseline is recorded for a drawing whose candidates are identical
- **THEN** the recorded diversity score for that drawing is at or near its minimum

### Requirement: Evidence-gated variant promotion
The system SHALL make an engine variant the default only when it beats the recorded
baseline (and any prior default) on the scoreboard, so engine selection is determined
by measured evidence rather than assertion.

#### Scenario: A variant is promoted only on evidence
- **WHEN** a new engine variant is proposed as the default
- **THEN** promotion is allowed only if its scoreboard beats the current default on
  the gated axes without falling below tolerance on the others

#### Scenario: A non-improving variant is not promoted
- **WHEN** a variant does not beat the current default on the gated axes
- **THEN** it remains a non-default registered variant and the default is unchanged
