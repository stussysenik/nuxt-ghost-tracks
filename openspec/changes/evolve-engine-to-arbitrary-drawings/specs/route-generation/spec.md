## ADDED Requirements

### Requirement: Engine variants behind a stable interface
The system SHALL expose route generation through a stable internal engine interface so
that multiple algorithm variants can be registered, run, and compared without changing
the public API, and SHALL select the active default variant by configuration.

#### Scenario: Variants are interchangeable behind the API
- **WHEN** the active engine variant is changed by configuration
- **THEN** the public generation request and response contracts are unchanged

#### Scenario: The current engine is the baseline variant
- **WHEN** the engine registry is initialized
- **THEN** the existing MVP algorithm is available as a registered variant for
  baseline comparison

### Requirement: Shape-faithful fitting primitive
The system SHALL fit a drawing onto the street graph using a shape-faithful primitive
that preserves the geometry of the target curve between sampled points, rather than
connecting nearest-node snaps by shortest paths that minimize distance instead of
shape adherence.

#### Scenario: Fit preserves between-sample geometry
- **WHEN** a non-default shape-faithful variant generates a route for a curved drawing
- **THEN** the route follows the target curve's geometry between sampled points rather
  than taking a distance-minimizing shortcut that departs from the curve

#### Scenario: Routes still follow real connected streets
- **WHEN** a shape-faithful variant produces a candidate
- **THEN** the candidate's geometry consists only of real, connected segments of the
  walkable street graph

### Requirement: Candidate diversity
The system SHALL return candidates that are spatially and structurally distinct, so a
single generation yields genuinely different route options rather than near-duplicate
placements drawn from adjacent search-grid cells.

#### Scenario: Returned candidates are distinct
- **WHEN** a generation returns more than one candidate
- **THEN** the candidates differ in placement and route geometry beyond a configured
  minimum distinctness threshold

#### Scenario: Degenerate near-duplicate output is disallowed for the default
- **WHEN** the default engine variant would return candidates that are mutually
  near-identical
- **THEN** that result fails the diversity gate and is not an acceptable default-engine
  output

### Requirement: Engine quality is gated by evaluation
The system SHALL treat the evaluation scoreboard as the authority on engine quality:
an engine variant SHALL become the default only when it beats the recorded baseline on
the gated metric axes.

#### Scenario: Default engine has passed the board
- **WHEN** an engine variant is configured as the default
- **THEN** there exists a recorded scoreboard run in which that variant beats the
  baseline on the gated axes

### Requirement: Determinism preserved across variants
The system SHALL produce identical ranked candidates for identical inputs and
parameters under any given engine variant, including any variant that incorporates a
learned model, which SHALL run at inference only with pinned weights and fixed
preprocessing.

#### Scenario: Reproducible candidates per variant
- **WHEN** the same drawing, mode, constraints, parameters, and engine variant are
  submitted twice
- **THEN** the two generations return the same ordered candidates within floating-point
  tolerance

#### Scenario: Learned variant is deterministic at inference
- **WHEN** a learned engine variant generates candidates for identical inputs twice
- **THEN** it returns identical results, using pinned weights and no request-time
  randomness or training
