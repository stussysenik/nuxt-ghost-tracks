## ADDED Requirements

### Requirement: Export a candidate as GPX
The system SHALL export any chosen route candidate as a standards-compliant GPX file containing the ordered route points, suitable for import into common running and navigation apps.

#### Scenario: Valid GPX produced for a candidate
- **WHEN** a client requests GPX export for an existing candidate
- **THEN** the system returns a well-formed GPX document whose track points trace the candidate's road-snapped route in order

#### Scenario: Export of unknown candidate fails cleanly
- **WHEN** a client requests export for a candidate id that does not exist
- **THEN** the system returns a not-found error and no file

### Requirement: Provide map-preview geometry
The system SHALL provide a chosen candidate's geometry as GeoJSON so clients can render the route on a map, including both the road-snapped route and a reference rendering of the target shape placement.

#### Scenario: GeoJSON preview returned
- **WHEN** a client requests the preview geometry for a candidate
- **THEN** the system returns GeoJSON containing the snapped route line and the placed target outline

#### Scenario: Preview is coordinate-complete
- **WHEN** preview geometry is returned
- **THEN** all coordinates are valid WGS84 longitude/latitude pairs renderable without further transformation
