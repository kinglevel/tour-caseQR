# CaseQR interoperability with MVR and GDTF

Recommendation for an optional offline exporter. Keep the optical payload unchanged. A crew can generate a scene from scans and a local placement plan without a registry, internet connection or fixture library.

## MVR for placement

- Represent a case as a generic [MVR SceneObject](https://github.com/mvrdevelopment/spec/blob/main/mvr-spec.md#node-definition-sceneobject) with the CaseQR name. For one physical asset appearing exactly once, use its existing non-nil UUID as the object UUID if unique in the scene. Deduplicate repeated scans. For multiple planned placements, give each instance its own UUID and keep a local mapping to the asset.
- Use the [MVR Matrix](https://github.com/mvrdevelopment/spec/blob/main/mvr-spec.md#node-definition-matrix) for pose. MVR uses right-handed, Z-up coordinates and millimetres. Convert inches by exactly 25.4. Obtain position and rotation from the plan or observed placement. An identity scan alone cannot locate a case.
- Reuse repeated geometry through [Symdef](https://github.com/mvrdevelopment/spec/blob/main/mvr-spec.md#node-definition-symdef). Assign the shared definition its own UUID. Distinguish the outside clearance envelope from a model of the body and wheels. Label a bounding-only proxy as approximate.
- [UserData](https://github.com/mvrdevelopment/spec/blob/main/mvr-spec.md#node-definition-userdata) can hold a provider-specific copy of home department, format version, precise dimensions and accessory links. The specification warns that applications may discard this data. Keep an offline sidecar keyed by scene object UUID for reliable reimport. A compatibility link alone never establishes a physical attachment.

## GDTF for type descriptions

The [GDTF 1.2 draft](https://github.com/mvrdevelopment/spec/blob/main/gdtf-spec.md) defines FixtureTypeID for a device **type**. Keep the physical case UUID separate. A case named MAC AURA gives no evidence that specific fixtures are inside. Any fixture type or contents references belong in the packing manifest.

[GDTF models](https://github.com/mvrdevelopment/spec/blob/main/gdtf-spec.md#model) support Cube and Cylinder primitives and express model dimensions in metres. Use explicit geometry for wedges and trapezoids when accurate shape matters. GDTF uses a centre-base origin. For aligned axes, convert CaseQR points in millimetres to a centre-base frame in metres using `((x − W/2)/1000, (y − D/2)/1000, z/1000)` where W and D describe the same envelope as the origin. Account separately for any model base offset.

## Suggested acceptance check

Export two identical 600 × 400 × 500 mm cases with different UUIDs. Verify one reusable model, two distinct placed objects, and a centre-base point of (300, 200, 0) mm mapping to (0, 0, 0) m. Repeat with a 19-inch span (482.6 mm or 0.4826 m). Remove provider metadata and confirm that the original exact records can still be recovered from the local mapping when scene UUIDs survive.
