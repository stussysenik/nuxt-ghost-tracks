## ADDED Requirements

### Requirement: Publish a single OpenAPI contract as source of truth
The system SHALL expose its HTTP API through a generated OpenAPI schema that fully describes every request and response DTO, and this schema SHALL be the single source from which all clients are generated. No client SHALL define hand-written DTOs that duplicate the contract.

#### Scenario: OpenAPI schema available
- **WHEN** the backend is running
- **THEN** it serves a complete, valid OpenAPI schema describing all generation, status, candidate, and export endpoints

#### Scenario: Clients generated from the schema
- **WHEN** a client is built
- **THEN** its API types and request methods are generated from the committed OpenAPI schema rather than authored by hand

### Requirement: Submit a generation job asynchronously
The system SHALL accept a generation request containing a drawing, a mode, and constraints, and SHALL respond immediately with a job identifier and an initial status without waiting for generation to finish.

#### Scenario: Job accepted
- **WHEN** a client posts a valid generation request
- **THEN** the system returns a job id with status `pending` or `running`

#### Scenario: Invalid request rejected before queuing
- **WHEN** a client posts a request missing a drawing or with an unsupported mode
- **THEN** the system returns a validation error and creates no job

### Requirement: Query generation job status and results
The system SHALL allow a client to retrieve a job's current status by its identifier, and once the job has succeeded SHALL return the ranked candidates; once failed SHALL return an error reason.

#### Scenario: Polling a running job
- **WHEN** a client requests the status of a job that is still processing
- **THEN** the system returns status `running` and no candidates yet

#### Scenario: Retrieving completed results
- **WHEN** a client requests a job that has succeeded
- **THEN** the system returns status `succeeded` together with the ranked candidate list

#### Scenario: Retrieving a failed job
- **WHEN** a client requests a job that has failed
- **THEN** the system returns status `failed` with a human-readable reason and no candidates

### Requirement: Keep the algorithm server-side
The API SHALL expose only inputs, job status, candidate results, and exports — never the generation algorithm, street-graph data, or scoring internals — so that no client bundle can contain the engine.

#### Scenario: No engine internals over the wire
- **WHEN** any API response is returned to a client
- **THEN** it contains only DTO data (jobs, candidates, geometry, exports) and never executable algorithm logic or raw graph datasets
