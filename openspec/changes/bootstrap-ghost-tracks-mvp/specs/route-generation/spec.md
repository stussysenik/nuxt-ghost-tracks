## ADDED Requirements

### Requirement: Generate ranked runnable route candidates from a canonical drawing
The system SHALL take a canonical polyline, a generation mode, and constraints, and produce an ordered list of route candidates where every candidate follows real, connected, walkable streets from the OpenStreetMap network. Each candidate SHALL include its road-snapped geometry, total route distance, a shape-fidelity score, and the placement (location, scale, rotation) used.

#### Scenario: Candidates follow real streets
- **WHEN** generation completes successfully for a valid drawing
- **THEN** every returned candidate's geometry consists only of segments that exist in the walkable street graph and form a connected path

#### Scenario: Candidates are ranked by fidelity and runnability
- **WHEN** multiple candidates are produced
- **THEN** they are ordered so that higher shape-fidelity and better runnability rank first

#### Scenario: No drawing, no generation
- **WHEN** generation is requested without a canonical polyline
- **THEN** the system returns a validation error and produces no candidates

### Requirement: Mode 1 — fit anywhere
The system SHALL support a mode that searches a configured region (a selected city or seeded anchors) over location, scale, and rotation to find the best-fitting placements for the drawing, without being constrained to the user's current location.

#### Scenario: Best placement found in a region
- **WHEN** Mode 1 generation runs for a drawing within a selected city
- **THEN** the system returns candidates whose placements maximize shape fidelity subject to the runnability constraints

#### Scenario: Free over scale and rotation
- **WHEN** Mode 1 evaluates placements
- **THEN** it considers multiple scales and rotations and may return candidates at different scales or rotations

### Requirement: Mode 2 — fit near me
The system SHALL support a mode that constrains placements to streets within a given radius of the user's location, and SHALL return a scored best-partial-match flagged as low fidelity when no high-fidelity fit exists in that area rather than failing.

#### Scenario: Local fit within radius
- **WHEN** Mode 2 generation runs with a user location and radius
- **THEN** every returned candidate lies entirely within the configured radius of that location

#### Scenario: Graceful partial match in a sparse grid
- **WHEN** Mode 2 cannot find a high-fidelity fit within the radius
- **THEN** the system returns the best available candidate marked as a low-fidelity partial match instead of returning an error

### Requirement: Enforce runnability constraints
The system SHALL apply runnability constraints to every candidate, including a target total-distance band and penalties for excessive self-overlap and backtracking, and SHALL exclude candidates that fall outside the configured distance band.

#### Scenario: Distance band enforced
- **WHEN** a candidate's total route distance falls outside the requested distance band
- **THEN** that candidate is excluded from the returned results

#### Scenario: Backtracking penalized in ranking
- **WHEN** two candidates have similar shape fidelity but one has more self-overlap
- **THEN** the candidate with less self-overlap ranks higher

### Requirement: Deterministic generation
The system SHALL produce identical ranked candidates for identical inputs and identical generation parameters, including all search-grid and seed settings.

#### Scenario: Reproducible candidates
- **WHEN** the same drawing, mode, constraints, and parameters are submitted twice
- **THEN** the two generations return the same ordered candidates within floating-point tolerance
