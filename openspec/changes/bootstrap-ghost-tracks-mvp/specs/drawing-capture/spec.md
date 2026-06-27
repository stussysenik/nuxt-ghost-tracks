## ADDED Requirements

### Requirement: Accept drawing input as strokes or SVG path
The system SHALL accept a user drawing expressed either as an ordered list of stroke point sequences or as a single SVG path string, and SHALL reject input that contains no drawable geometry.

#### Scenario: Freehand strokes accepted
- **WHEN** a client submits a drawing as one or more ordered arrays of `(x, y)` points
- **THEN** the system accepts it and proceeds to normalization

#### Scenario: SVG path accepted
- **WHEN** a client submits a drawing as a valid SVG path `d` string
- **THEN** the system parses it into points and proceeds to normalization

#### Scenario: Empty input rejected
- **WHEN** a client submits a drawing with no points or an empty path
- **THEN** the system rejects the request with a validation error and does not create a generation job

### Requirement: Normalize a drawing into a canonical polyline
The system SHALL convert any accepted drawing into a canonical polyline that is resampled to a fixed number of evenly spaced points and scale-normalized into a unit bounding box, so that generation input is deterministic and independent of input resolution or absolute size.

#### Scenario: Resampling to fixed point count
- **WHEN** a drawing is normalized with a configured resample count N
- **THEN** the canonical polyline contains exactly N points spaced at equal arc-length intervals

#### Scenario: Scale and translation invariance
- **WHEN** two drawings have identical shape but different absolute size or position
- **THEN** their canonical polylines are identical within floating-point tolerance

### Requirement: Deterministic normalization
The system SHALL produce identical canonical polylines for identical input drawings and identical normalization parameters.

#### Scenario: Same input yields same output
- **WHEN** the same drawing and the same resample count are normalized twice
- **THEN** the two canonical polylines are byte-for-byte equal
