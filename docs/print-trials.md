# Print and camera field trial

**Status: protocol only.** No physical materials or printers have been validated. Use temporary demonstration labels. Keep the underlying digital file and an unedited photo for comparison. [GS1's guidance on barcode print quality and verification](https://ref.gs1.org/guidelines/2d-in-retail/) gives background on print quality. CaseQR uses an experimental carrier and this exercise does not confer a barcode grade or certification.

## Prepare comparable prints

1. Choose one fixed trunk and one rack in the showroom. Keep the same demonstration IDs for every repeat of a given target. Save expected coarse and fine hex from the inspector. Verify the SVG in the local scanner first.
2. Print the same artwork at 100, 150 and 200 mm marker widths, actual size without fit-to-page. Confirm printed width with a ruler. Width includes the white margin. The complete label is 161/113 times the width. Use suitable stock for each size.
3. Compare direct thermal, thermal transfer, laser and printed matte or glossy vinyl. Record printer model, resolution, stock, speed, darkness and laminate. Compare identical stock with and without lamination when possible. Make at least three independent prints for each combination you test.
4. Use a loupe or macro photo to inspect both polarities of the [eight symbols](../examples/cells.svg). Check for filled white dots, merged black corners, broken borders and cuts into the white margin. The nominal fine square is width / 113, about 0.885 mm on a 100 mm marker. Measure ink spread separately from camera blur.

## Photograph and score

- Place the label on a dark case and on a light backing. Start square-on in even light. Change one variable at a time, including side angle, glare, shadow, motion and wear. Photograph the actual print rather than a screen.
- Record a close shot, then 1, 3 and 5 m where practical. Include 10 m as an exploratory target for the 200 mm print. Note lens, actual resolution, distance, angle, exposure and lighting. Keep uncropped images, then retry with a crop to isolate detection failures.
- Use the [scanner](operator-guide.md#scan-a-label) or `npm run --silent decode -- photo.jpg --json`. Compare returned hex against the expected frames. Count no reads, correct identity only, both exact and any wrong accepted data separately. Stop and investigate any wrong accepted identity before deployment.
- Ask crew members to read the name and department from a stack without relying on colour. Record whether the footer remains legible at arm's length. Keep these observations separate from optical decode scores.

## Compare version 1 and version 2

The [version 2 experiment](../SPEC-v2.md) has not been printed. Its first trial answers one question: does the identity of a 200 mm label read at 10 m where version 1 does not?

1. In the generator, make one demonstration record and export it twice at 200 mm, once with **V1** and once with **V2 experimental** under **Label format**. Print both on the same printer and stock, actual size. Each fits an A4 sheet. The complete version 2 label is 168/120 times the width, and its smallest printed square is width / 120, about 1.67 mm.
2. Mount them side by side on the same case, so every photograph holds both under the same light.
3. Photograph at 3, 5, 7.5 and 10 m with the 1× lens, square-on and from about 40° to the side. Take stills and a slow walking video in 4K.
4. Scan each uncropped photograph. For version 2 the scanner reports `identity`, `summary` or `complete`. Record per label and distance: no read, identity, name and dimensions, complete, and any wrong accepted data.
5. In [simulation](../optical/v2-carrier.md#what-to-expect) version 2 gives the identity flat and tilted at 10 m and version 1 does not. Name and dimensions are expected from about 5 m, and complete reads closer than 2.5 m for both. Report where the print differs.

Record one row per attempt in the [CSV template](print-trials.csv). Use the [field report template](../.github/ISSUE_TEMPLATE/field-test.md) to share anonymized results and failures. Do not share real customer labels, location metadata or identifiable warehouse backgrounds.
