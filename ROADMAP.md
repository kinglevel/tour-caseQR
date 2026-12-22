# CaseQR roadmap

## First public draft

- Publish the independently usable [codec](caseqr/), [vectors](vectors.json) and offline showroom together.
- Invite rental crews to test temporary labels across multiple jobs. Keep tour-specific information in external software.
- Compare exact metric and imperial records, custom departments and removable supports across inventory products.

## Optical field trials

- Test whole photographs of black, reflective and worn cases alongside tight crops. Record missed detections and false identities separately.
- Evaluate the same 200 mm marker at 5 m, then 10 m. These are targets. Report the precise layout, width convention, lighting, angle, motion, lens and resolution.
- Test rotations, partially covered labels, adjacent cases and mismatched layers. Record detection, coarse identity and complete verified reads separately.
- Compare the current compact white margin with larger margins before recommending permanent print runs.

## Version 2 experiment

The [version 2 draft](SPEC-v2.md) and its [three-layer carrier](optical/v2-carrier.md) aim at reading the identity of a 200 mm label at 10 m with an ordinary phone. They are built and simulated. Before version 2 can be recommended:

- Review the draft, including its open questions, and record the decision in the change log.
- Print the same record as version 1 and version 2 at 200 mm and photograph both at 5 m and 10 m, on black, reflective and worn cases. Report identity, middle and complete reads separately, and any wrong read.
- Test video and fixed cameras as well as stills. Motion blur at 10 m is not solved in a single frame.
- Confirm that readers of version 2 keep reading every version 1 label.

## Candidate and stable releases

Seek independent implementations and publish reproducible interoperability reports. Check how older labels survive reader upgrades, then use the [maturity process](GOVERNANCE.md#maturity-and-compatibility) to decide readiness. Evaluate scanner integration separately from the safety case for any automated equipment.

Inventory hosting, per-tour labels, route assignment, robot control and safety certification remain outside the identity format.
