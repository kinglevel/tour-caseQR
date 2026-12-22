# First public draft checklist

The maintainer chooses when to change visibility. Publishing the draft invites testing. It does not qualify the labels for permanent deployment.

## Before changing visibility

- Confirm the rights to release the original specifications, code, data and images. Verify the licence and credit external material. Recheck all branches, tags, issues, pull requests, author emails and Actions logs for sensitive material. Existing history becomes visible too.
- Verify that the exact commit to publish passes the hosted conformance workflow. Run `npm run test:all` and `python3 -B -m tools.check_references` with sibling clones.
- Confirm that published examples contain demonstration identities. Check the [security model](../SECURITY.md), [known optical limitation](../optical/README.md#dark-backgrounds) and [governance](../GOVERNANCE.md).
- Publish EventNaming first so the dictionary source is accessible. Verify EventColoring and EventNaming links without signing in. Then publish CaseQR. Neither project requires a shared database or the other repositories to run.

## Immediately after each visibility change

1. Under repository security settings enable private vulnerability reporting, secret scanning and push protection where available. Confirm that Dependabot alerts and security updates are still enabled.
2. Protect `main` against deletion and force pushes. In CaseQR require the `showroom` status check before merging. Check that the signed-out README, images, licence, issue forms and security contact work.
3. Check out the public repository in a clean directory. Run the operator quick start and decode the published example.
4. Create a GitHub **prerelease** from the verified CaseQR commit, for example `v0.1.0-draft.1`. Record the tag and date in the change log. Explain that this is a project snapshot of draft wire v1. Include the dark-background limitation and invite [field trials](../.github/ISSUE_TEMPLATE/field-test.md). Keep stable status for the [documented maturity process](../GOVERNANCE.md#maturity-and-compatibility).

See GitHub's [visibility guide](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).
