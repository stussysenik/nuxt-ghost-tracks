## ADDED Requirements

### Requirement: Accept an arbitrary raster image as drawing input
The system SHALL accept an arbitrary raster image as a drawing input alongside the
existing freehand-stroke and SVG-path inputs, and SHALL convert it into the same
canonical, resampled, scale-normalized polyline used by generation.

#### Scenario: Image produces a canonical polyline
- **WHEN** a valid raster image containing a discernible shape is submitted
- **THEN** the system produces a canonical polyline equivalent in form to one produced
  from strokes, suitable as generation input

#### Scenario: Image input does not change response contract
- **WHEN** generation is requested from an image input
- **THEN** the candidate and job response shapes are identical to those for stroke or
  SVG-path inputs

### Requirement: Deterministic vectorization
The system SHALL vectorize an image with fixed parameters so that identical image
bytes yield byte-identical canonical polylines, choosing a contour-tracing path for
filled/edged imagery and a skeletonization path for thin line-art and handwriting.

#### Scenario: Reproducible vectorization
- **WHEN** the same image bytes are vectorized twice
- **THEN** the two canonical polylines are byte-identical

#### Scenario: Line-art is skeletonized, not double-outlined
- **WHEN** a thin-stroke line drawing or handwriting image is vectorized
- **THEN** each stroke is traced as a single centerline rather than as two parallel
  contour edges

### Requirement: Multi-stroke ordering
The system SHALL trace an image that contains multiple disconnected components into an
ordered list of strokes with a deterministic ordering, so the resulting polyline is
traversable in a stable sequence.

#### Scenario: Disconnected components become ordered strokes
- **WHEN** an image contains multiple disconnected marks
- **THEN** the vectorizer emits them as an ordered list of strokes in a deterministic
  order

### Requirement: Graceful failure on unvectorizable input
The system SHALL reject an image that contains no discernible drawable geometry with
the same empty-drawing error semantics used elsewhere in the drawing pipeline, rather
than producing a degenerate or empty route.

#### Scenario: Blank image is rejected
- **WHEN** a blank or near-uniform image with no discernible shape is submitted
- **THEN** the system returns an empty-drawing validation error and produces no
  candidates
