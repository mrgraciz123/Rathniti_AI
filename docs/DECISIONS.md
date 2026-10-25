# Rathniti AI — Decision Log

## D-001: Simulation-first
**Decision:** all initial fleet data is simulated.
**Reason:** ₹0 budget, no operator permission/data feed yet.
**Review when:** an authorized data source becomes available.

## D-002: Local-first architecture
**Decision:** run on the developer laptop before cloud deployment.
**Reason:** avoids paid hosting and reduces setup complexity.

## D-003: Transparent heuristics before machine learning
**Decision:** recommendations initially use explainable rules and later constraint optimization.
**Reason:** no reliable labelled dataset exists yet.

## D-004: Phone before custom hardware
**Decision:** use simulator/phone as first telemetry client; ESP32 is optional later.
**Reason:** prove the API and workflow before purchasing parts.

## D-005: Human approval
**Decision:** no automated dispatch, route change, or real-world control.
**Reason:** operational decisions require valid data, constraints and authorized human review.

## D-006: Privacy by default
**Decision:** no camera/audio or passenger identity data in the MVP.
**Reason:** unnecessary for the first fleet-management proof of concept.
