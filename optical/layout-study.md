# Does a different dot pattern or finder improve recognition?

**Keep the current printed square.** The tested whitening mask spread out the dots but reduced complete reads near the resolution limit. A longer L improved rotation ranking under one specific kind of damage. The existing rotation fallback already recovered those frames.

## Paired experiment

The AMP RACK example has 117 zero padding bytes in a 160-byte fine frame. Each zero byte produces four consecutive top-left dots before parity. Regular regions are therefore expected. Other barcode designs evaluate visual runs when selecting masks, as illustrated in [Nayuki's QR encoder](https://github.com/nayuki/QR-Code-generator/blob/master/java/src/main/java/io/nayuki/qrcodegen/QrCode.java). The CaseQR carrier uses corner positions, so its behaviour needs a separate measurement.

Run `.venv/bin/python -B optical/layout_study.py --trials 100` from the repository root. See the [experiment](layout_study.py) and [full CSV](layout_study.csv). The study compares four layouts on the same scenes. The five published vectors repeat across 100 camera seeds in each of 11 conditions, yielding 1,100 paired scenes and 4,400 renders.

- **Control** uses the current 3 × 3 tile and eight-cell L.
- **Whitening** flips tile axes using two deterministic bits per cell (NumPy default generator, seed 746). This XORs the fine corner index after Reed–Solomon encoding. It preserves the first 28 cells, both seven-byte signatures, every coarse centre and the decoded bytes. Only the lab reader knows to undo it. Existing readers could lose fine data on such a label.
- **Long L** extends both arms from eight to fourteen cells inside the perimeter. The comparison reader uses the corresponding finder mask. All layouts still try all four rotations.
- **Combined** applies both changes. It gave the same complete-read counts as whitening alone.

Widths refer to the active perimeter in pixels. The simulation includes random angle and subpixel phase, blur and noise. The ink-spread proxy expands dark pixels using a 2 × 2 minimum filter after rendering. The worn-corner trial erases the original L footprint, leaving the extra segments of the longer variant. These are deliberately narrow stress tests.

## Results

| Condition | Current full reads | Whitened full reads |
| --- | ---: | ---: |
| Flat, 166 px | 87/100 | 69/100 |
| Oblique, 205 px | 11/100 | 6/100 |
| Oblique, 222 px | 98/100 | 100/100 |
| All conditions | 696/1,100 | 675/1,100 |

Whitening gained 10 complete reads and lost 31. Every layout recovered all 1,100 coarse frames. No incorrect accepted frames were observed. On worn finders, the longer L improved correct first-choice rotation from 0/100 to 100/100. Both versions ultimately decoded all 100. On the other conditions, both ranked the correct rotation first every time.

One mask, five records and a specific damage model cannot establish a universal result. First-choice rotation counts do not measure runtime or human recognizability. Test physical prints and varied wear before revisiting the carrier. The production generator and scanner use neither experimental change.
