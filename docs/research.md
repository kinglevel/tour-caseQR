# Field research and design implications

These sources inform the proposal. They do not define a common road case QR standard.

## Which height belongs on the sticker?

[Flightcase Warehouse's 20U rack](https://www.flightcasewarehouse.co.uk/type/product.asp?item=20u-rack-case-flight-case-2891-2604) lists 527 × 724 × 1089 mm including castors, removable front and rear doors, and four swivel castors with two brakes. This is a useful test case for multiple openings and mixed brakes.

[A used Ciro rack listing](https://www.kleinanzeigen.de/s-anzeige/ciro-cases-profi-flightcase-rackcase-inkl-rollbrett-60x55x109cm/3586196321-168-1918) reports 1090 mm with its board and 940 mm without. These are seller measurements, useful as an example only. [d&b's touring cart manual](https://www.dbaudio.com/assets/products/downloads/manuals-documentation/accessories/dbaudio-rigging-manual-ccl-1.3-en.pdf#page=21) illustrates another arrangement where one cart carries multiple cabinets.

**Proposal for the Ciro example.** Encode 940 mm on the case. If the board is tagged, its QR can identify it separately. The case may reference the board, the board may reference the case, or both may do so. Report 1090 mm for the observed combination. The 150 mm difference is the added height. It need not equal the board's full height if feet or rails nest. A board can also extend beyond the case sideways.

For truck planning, use the outer bounds of all objects in their assembled positions. A single case scan cannot establish whether a support is present. If the combination cannot be observed or otherwise established, mark assembled dimensions unknown. Two nearby UUIDs alone do not prove attachment.

## Wheel geometry

[Blickle's castor tables](https://www.blickle.com/-/media/project/blickle/global-web/service/mediathek/katalogkapitel/pdf-dokumente/en/g16-chapter-8.pdf#page=16) distinguish wheel diameter, installed height and swivel offset. One 125 mm wheel assembly is 150 mm tall with a 38 mm offset. Measure overall case height directly. For a swivel wheel, the pivot is stable while the axle moves. Decide whether to include swivel clearance in the bounding box and how to round fractional dimensions.

## Vision and label production

[OpenCV's pose estimation example](https://docs.opencv.org/3.4.12/dc/d2c/tutorial_real_time_pose.html) matches known 3D points to image points. A decoded identity supplies dimensions. A universal face marker identifies a face. Neither gives known physical sticker corners when sticker size and placement vary. A camera can use visible case corners or depth measurements. An obscured, symmetric case may have several plausible orientations.

[DENSO WAVE](https://www.qrcode.com/en/about/version.html) documents how payload size and error correction affect QR density. Keep the format compact and test realistic wheel layouts at working distances. Preserve the [four-module quiet zone](https://www.qrcode.com/en/howto/code.html) at the operator's chosen print size.

## Identity and operations

[UUIDv4](https://www.rfc-editor.org/rfc/rfc9562.html#section-5.4) is a candidate for local issuance. The UUID version and encoding remain open. A practical maintenance rule would retain the UUID and replace all identity labels after a geometry change.

GS1 distinguishes a [reusable asset](https://support.gs1.org/support/solutions/articles/43000734292-what-is-the-main-use-of-global-returnable-asset-identifier-grai-in-gs1-transport-logistics-) from a [logistics unit](https://ref.gs1.org/glossary/sscc). [Rentman](https://support.rentman.io/hc/en-us/articles/36232279237010-Best-Practices-How-to-Process-Equipment-Returns-Efficiently) groups cases and contents for returns. [EasyCargo](https://help.easycargo3d.com/article/59/loading-pallets) uses weight and handling restrictions alongside dimensions. Keep these operational records separate from the permanent label.

## Two distances in one frame

[RFC 9562](https://www.rfc-editor.org/rfc/rfc9562.html) defines UUID text, binary and URN representations. A [phone scanning library](https://developers.google.com/ml-kit/reference/ios/mlkitbarcodescanning/api/reference/Classes/MLKBarcode) can return raw text. Identifying a UUID as a road case requires additional context.

[Chou and Wang (2024)](https://www.mdpi.com/1424-8220/24/10/3055) demonstrated different near and far messages in a single printed symbol. This is a feasibility example. Test actual case payloads on printed labels at near, intermediate and far ranges, including oblique angles and wear. Check identity consistency, missed reads and incorrect decodes separately.

## Parcel automation lessons

| Practice | CaseQR implication |
| --- | --- |
| [USPS IMpb](https://postalpro.usps.com/shipping/impb/) carries routing information for automated sorting alongside tracking. | A short department code can help a crew sort offline by permanent home department. |
| [GS1 logistic labels, §2.3](https://www.gs1.org/docs/tl/GS1_Logistic_Label_Guideline.pdf#page=11) separate data that changes at different stages. | Keep an override for the current show in a local manifest keyed by UUID. Keep the printed home department independent of the current show. |
| [UPS describes MaxiCode](https://www.ups.com/media/en/gb/eng_autumn_2002_forum.pdf#page=4). [MaxiCode mode 2](https://www.afpconsortium.org/uploads/1/1/8/4/118458708/bcoca-reference-10.pdf#page=138) gives primary routing data stronger error correction than secondary data. | Protect the coarse layer more heavily. This is a precedent for prioritizing data, not evidence of distance separation. |
| [Cognex parcel tunnels](https://www.cognex.com/ko-kr/library/media/ondemandwebinars/slides/cognex_webinar_what_you_missed_at_modex_april_2020_slides.pdf#page=19) combine multi-face reading and dimensioning. | Test adjacent moving cases, duplicate labels, occlusion and detached boards. Match reads to physical objects before comparing observed and encoded dimensions. |

A parcel label generally describes one shipment. A touring case can carry many loads over its life. For the proposed one-frame design, changing any printed field requires replacing the label. If the fine read fails, report identity only plus any verified coarse fields. Never infer contents from a name.

## Imperial dimension storage experiment

[NIST's historical conversion tables](https://nvlpubs.nist.gov/nistpubs/Legacy/MP/nbsmiscellaneouspub121.pdf#page=21) cover binary inch fractions through 64ths. One integer count of 1/64 inch represents all of them exactly. Product catalogues also publish decimal inches. Compare these published exterior spans in inches using exact arithmetic. Sizes include the shared flags byte and three dimensions only.

| Product | Published spans (in) | Current bytes | 64ths with fallback | Hundredths with fallback |
| --- | --- | ---: | ---: | ---: |
| [Gator G-TOUR 6U](https://gatorco.com/product/g-tour-6u/) | 25.75 × 21.5 × 13 | 15 | 7 | 7 |
| [EWI PA12U on casters](https://www.audiopile.net/PAU) | 24¾ × 25¾ × 31¾ | 19 | 7 | 7 |
| [Pelican 1615 Air](https://business.pelican.com/us/en/product/cases/1615) | 32.58 × 18.40 × 11.02 | 19 | 19 | 7 |

Adopted in the draft dimension codec after testing these examples. Keep the fine-layer unit bit. Use two reserved bits for a shared fine-layer scale (whole units, 64ths, hundredths, reserved). For each candidate scale, count two bytes per axis when its scaled value is an exact integer from 1 through 65535. Otherwise use the existing six-byte fraction in base units. Choose the smallest total, preferring whole units then 64ths on ties. The result ranges from 7 to 19 bytes. Existing readers reject nonzero reserved bits, so version the change before release.

A synthetic 19⅛ × 18.40 × 11.02 inch example takes 11 bytes using hundredths plus one exact fraction. Never round onto a grid. The three examples illustrate different formats and do not estimate market prevalence or optical range. Preserve the chosen input values. Published metric and imperial figures can differ after conversion.

## Touring footprints

The generator offers manufacturer examples as shortcuts. These catalogues show several packing families, so CaseQR stores the actual measurements and assigns no standard size code.

| Width × depth (cm) | Published example |
| --- | --- |
| 80 × 60 | [NSP PTS 80](https://theflightcasecompany.com/pts-80-trunk-flight-case) lists approximate external dimensions of 800 × 600 × 750 mm. |
| 120 × 60 | [NSP Truck Pack 1200](https://theflightcasecompany.com/truck-pack-1200mm-road-trunk) lists external dimensions of 1200 × 600 × 735 mm. |
| 60 × 58, 90 × 58, 120 × 58 | [Amptown TRANSflex TFN](https://www.amptown-cases.de/en/product/transflex/) lists lengths of 600, 900 and 1200 mm with a common 580 mm width. The shortcuts place the long edge along the front. |

Check the closed case against the selected footprint and measure height including permanent wheels. Presets leave height alone. The 20 mm depth difference between the two families matters for truck packing. A mirrored four-wheel layout keeps its measured corner insets when resized. Check the actual hardware before printing, especially on custom layouts where the editor keeps absolute mount coordinates.
