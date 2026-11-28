# P4 Tile Dictionary Codec for RGB Screen Sequences

Piotr Wyszyński · Technical note

The P4 codec stored the pixels of **256 Android screenshots from 13 applications in 28,677,463 bytes**. The source PNG files totalled 52,870,926 bytes. Giving Zstandard access to earlier images from the same application produced a smaller archive of 25,126,784 bytes. Both archives reproduced the geometry, order and RGB digest of every selected image.

![Total storage for the original 256 images and P4 versus grouped Zstandard on two snapshot-test suites](figures/screen-archives.png)

## What the codec stores

P4 starts with an empty dictionary for each application. It tiles each image in raster order. A previously unseen tile adds its RGB pixels to the stream and dictionary. A subsequent exact match is encoded by its integer identifier. Tags and identifiers share one compressed segment and new pixels occupy a separate compressed segment. A decoder builds the same dictionary as it reads. Historical identifiers, frame boundaries and size fields are included in the measured stream. The nominal tile is 16 × 16 pixels, with smaller rectangles at image edges.

## Results by comparison

| Input and comparison | Reference | Candidate | Interpretation |
| --- | ---: | ---: | --- |
| 256 screens, sum of PNGs → P4 | 52,870,926 B | 28,677,463 B | 45.76% smaller than storing the PNG files individually |
| Same 256 screens, P4 → grouped Zstandard | 28,677,463 B | 25,126,784 B | 3,550,679 B smaller with Zstandard (12.381% of P4) |
| Same 256 screens, historical delta → delta with shifts | 28,504,546 B | 28,097,194 B | The shift option reduced size by 407,352 B in this implementation |
| 19 Firefox screens, stronger control → control with all three custom options | 716,751 B | 716,751 B | No additional bytes saved on this post hoc subset |

The Zstandard control beat P4 in all 13 separately accounted application groups. The control uses one Zstandard stream per application, level 9, long-distance matching, a 128 MiB window, a checksum and one thread. It encodes the width, height and RGB bytes of each frame in order. Containers, application lengths and dimensions are included. Payload accounting excludes software distribution and external filenames for both methods. These measurements compare size without matching CPU, memory or random-access requirements. [Per-application results](data/per_application.csv) · [Extraction order and RGB reference hashes](data/frames.tsv)

The 19-screen control chose among lossless WebP, Zstandard with earlier images as dictionaries, and copying an identical past frame. All four resulting comparison streams were byte-identical on that subset. A separate decoder again matched the 19 reference RGB hashes. An external diagnostic on 36 frames from three demonstration GIFs also favoured continuous Brotli-11 (2,183,049 B) over P4 (3,530,271 B). Those inputs were decoded GIF rasters and had already been inspected. [Additional comparisons](data/comparisons.csv)

## Transfer to Android screenshot tests

Two complete Paparazzi test classes were chosen as examples of state variation and UI resource variation. Each class starts with an empty history for both codecs. Order within a class is lexicographic by filename. All twelve PNGs were fully opaque RGBA. The recovered dimensions and RGB samples matched every original. Sixteen-by-sixteen tiles and the original grouped Zstandard settings were fixed before measuring these files.

| Snapshot test class | Frames | Separate PNGs | P4 | Grouped Zstandard |
| --- | ---: | ---: | ---: | ---: |
| KeypadViewTest (four variants of the same keypad) | 4 | 80,009 B | 44,970 B | 50,772 B |
| ResourcesTest (resource, language and layout variants) | 8 | 398,720 B | 245,226 B | 239,454 B |

P4 was 11.43% smaller on the keypad and 2.41% larger on the resource suite than grouped Zstandard. Summing the two independent archive pairs gives a 30-byte difference in favour of P4. The two test classes were chosen for their different content, not as a random sample of mobile interfaces. A CI archive that must preserve alpha, original PNG bytes, or direct access to individual frames has additional requirements. [Measured archives](data/paparazzi_results.csv) · [Input manifest](data/paparazzi_inputs.csv) · [Paparazzi snapshot tests](https://github.com/cashapp/paparazzi)

## Scope and related work

The study uses a fixed subset of the public DroidTask collection. Each application has 19 or 20 selected screens ordered by the saved filenames. The material was already used during development. The experiment reproduces the RGB pixels and dimensions, not PNG metadata or a running application session. The 45.76% figure applies to the selected sequence and its original PNGs. A different screen stream, memory budget or latency target can change the ranking.

Earlier remote-display systems used tile references and caches. The RFC for RFB describes a related tiling scheme. These references establish the historical context for the method. They were not executed as performance comparators. [DroidTask data overview](https://github.com/MobileLLM/DroidTask_DataOverview) · [Earlier tile-cache description, US9026615B1](https://patents.google.com/patent/US9026615B1/en) · [RFB, RFC 6143](https://www.rfc-editor.org/rfc/rfc6143)

## Reproduce the comparison

From the repository root, create the Python 3.12 virtual environment and install the pinned dependencies as shown in the [README](README.md#try-it). Then run the example. It generates three small frames, encodes them into a file, decodes it and verifies the original dimensions and RGB bytes.

```sh
.venv/bin/python reproduction/example.py
```

The first command recomputes the main totals from the 256-row manifest and the 13 application groups with Python's standard library. For a full replay, obtain the reference DroidTask ZIP from the authors’ AutoDroid dataset distribution and use Python with Pillow, NumPy and python-zstandard. [Dataset download in the authors’ README](https://github.com/MobileLLM/AutoDroid/blob/newbranch/README.md) The saved control used python-zstandard 0.25.0 with libzstd 1.5.7. All named output files must be new paths.

```sh
python3 verify.py
.venv/bin/python reproduction/rebuild_p4.py --zip /path/to/DroidTask.zip --output rebuilt.p4
.venv/bin/python reproduction/compare_zstd.py encode control.zsc --p4 rebuilt.p4
.venv/bin/python reproduction/compare_zstd.py verify control.zsc
```

The historical P4 and dataset digests are supplied below. The original PNG byte total comes from the historical table. In the later verification the retained 28,677,463-byte P4 stream supplied the pixels and the manifest supplied the independent target hashes. Re-encoding the recovered pixels reproduced the historical P4 bytes and SHA-256 exactly. The Zstandard decoder independently read its new stream in a separate process. The package distributes the frame ledger, checksums and source code. Original images are obtained separately under their applicable terms. [Archive digests](data/stream_hashes.json) · [Zstandard documentation](https://github.com/meta/zstd/blob/v1.5.7/programs/zstd.1.md)

For the two additional snapshot suites, check out Paparazzi commit `30aa6403fede1a3e1af8c35444f9e734599764ad` and run the command below with Pillow, NumPy and python-zstandard. The runner verifies the source PNG digests, rejects transparency and checks both decoders.

```sh
.venv/bin/python reproduction/compare_goldens.py /path/to/paparazzi
```

[Measurement provenance, source versions and dataset credits](PROVENANCE.md)
