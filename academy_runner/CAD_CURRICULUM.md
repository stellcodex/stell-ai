# SolidWorks VBA Academy

## Sequence
1. VBA types, error handling, COM lifecycle and SI units.
2. Sketch constraints, dimensions and feature creation.
3. Extrusion, fillets, shell and topology-aware selections.
4. Assemblies, mates, configurations and custom properties.
5. Drawings, BOM and STEP/Parasolid export.
6. Regression testing, rebuild errors and safe document lifecycle.

## CAD-001
Create an open-top box with outer dimensions 100 x 100 x 30 mm,
2 mm side and bottom thickness and 10 mm outside vertical corner radius.
Use a new disposable document. Export Parasolid XT and reimport independently.
Measure geometry from the resulting B-rep, not macro variables.
Check solid validity, open top, wall and bottom thickness, outer radius and
bounding dimensions. Tolerance is 0.05 mm for this exercise.
Additionally review VBA syntax, API usage, parametrization and error handling.
Never count an unexecuted check as passed.

## Windows bridge contract (not implemented)
A dedicated licensed Windows test host must execute approved macros under a
restricted disposable account, without production credentials or user files.
A trusted measurement adapter must bind results to the candidate hash, test
manifest version and exported artifact hash. The scheduler must not accept
candidate-generated measurement reports. No automatic execution until the
host isolation and report authentication are verified.
Official API reference: https://help.solidworks.com/
